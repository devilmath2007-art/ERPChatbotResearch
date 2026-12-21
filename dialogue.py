"""Single research dialogue state machine, adapted from 02_16_6/02_16_7.

This is not Java session management or authorization. No business executor exists.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field, replace
from datetime import date
from uuid import uuid4
import re

from nlu import Nlu, Interpretation, Entity, ExecutionGate, refresh, resolve_org

YES = {"새 질문으로 전환", "응", "네", "예", "맞아", "맞아요", "yes", "y"}
NO = {"이전 질문 계속", "아니", "아니요", "아니야", "no", "n"}
BOTH = {"둘 다", "둘다", "모두", "두 가지 모두"}
LABELS = {"intent": "업무 의도", "operations": "조회 동작", "as_of": "기준일", "measures": "계산 기준",
          "organization": "조직 확인", "scope": "회사 또는 조직 범위",
          "pay_basis": "월급/연봉 구분", "period": "급여 분석 기간(시작~종료)",
          "filter_operator": "금액 비교 조건", "resolve_conflict": "조건 충돌 확인"}


@dataclass
class PendingQuestion:
    id: str
    kind: str
    fields: list[str]
    choices: dict[str, tuple[str, ...]] = field(default_factory=dict)


@dataclass
class Task:
    id: str
    interpretation: Interpretation
    questions_asked: int = 0  # Questions issued by this task only.
    status: str = "ACTIVE"
    budget_used: int = 0  # Shared episode allowance, inherited on approved switch.


@dataclass(frozen=True)
class Choice:
    """Display/reference contract only; never an authorization capability."""
    choiceId: str
    kind: str
    label: str
    targetSlots: tuple[str, ...]
    choiceValue: object
    taskId: str
    questionId: str
    stateRevision: int
    candidateVersion: str
    enabled: bool = True


@dataclass
class Reply:
    status: str
    interpretation: Interpretation | None
    pending: PendingQuestion | None
    questions_asked: int
    max_clarifications: int
    revision: int
    task_id: str | None
    message: str
    execution_gate: ExecutionGate = field(default_factory=ExecutionGate)
    suggested_questions: list[Choice] = field(default_factory=list)
    quick_replies: list[Choice] = field(default_factory=list)
    choice_counts: dict = field(default_factory=dict)
    clarification_budget_used: int = 0


class Dialogue:
    def __init__(self, nlu: Nlu, *, max_clarifications=3, batch_questions=True, research_actions=("COUNT", "LIST")):
        if type(max_clarifications) is not int or max_clarifications < 1:
            raise ValueError("max_clarifications must be a positive integer")
        self.nlu = nlu
        self.max_clarifications = max_clarifications
        self.batch_questions = batch_questions
        self.tasks: dict[str, Task] = {}
        self.active_task_id = None
        self.pending = None
        self.switch_candidate = None
        self.proposed_changes = {}
        self.revision = 0
        self._turns = {}
        self._auto_turn = 0
        # The active task carries the episode budget, including approved switches.
        # Task-local questions_asked can be smaller; a fresh episode starts at 0.
        self.clarification_budget_used = 0
        self.research_actions = tuple(a for a in ("COUNT", "LIST") if a in research_actions)
        self._view_id = str(uuid4())
        self._choices = {}
        self._last_reply = None

    @property
    def current(self):
        return self.tasks.get(self.active_task_id)

    @property
    def clarification_budget_used(self):
        return self.current.budget_used if self.current else self._idle_budget

    @clarification_budget_used.setter
    def clarification_budget_used(self, value):
        if self.current:
            self.current.budget_used = value
        else:
            self._idle_budget = value

    def snapshot(self):
        return deepcopy({"tasks": self.tasks, "active_task_id": self.active_task_id,
                         "pending": self.pending, "switch_candidate": self.switch_candidate,
                         "revision": self.revision})

    def _reply(self, status, message, *, include_current=True):
        task = self.current
        result = deepcopy(Reply(status, task.interpretation if task and include_current else None,
                              self.pending if include_current else None,
                              task.questions_asked if task and include_current else 0,
                              self.max_clarifications, self.revision,
                              task.id if task and include_current else None, message))
        result.clarification_budget_used = self.clarification_budget_used
        if include_current:
            self._decorate(result)
        return result

    def _limit(self):
        self.current.status = "LIMIT_REACHED"
        self.pending, self.switch_candidate = None, None
        self.proposed_changes.clear()
        return self._reply("CLARIFICATION_LIMIT", f"재질문 한도 {self.max_clarifications}회에 도달했습니다. 확인한 조건은 비실행 초안으로만 보존합니다. 실제 조회는 하지 않았습니다.")

    def _question(self, kind, fields, choices, message, status="CLARIFICATION_REQUIRED"):
        if self.clarification_budget_used >= self.max_clarifications:
            return self._limit()
        self.current.questions_asked += 1
        self.clarification_budget_used += 1
        self.pending = PendingQuestion(str(uuid4()), kind, list(fields), choices)
        return self._reply(status, message)

    def _advance(self):
        draft = self.current.interpretation
        if (draft.intent_candidate is None and draft.operations == ["COUNT"]
                and draft.evidence.get("operations", {}).get("origin") == "USER_CONFIRMED"):
            # Explicitly selecting the existing headcount action is intent evidence.
            draft.intent_candidate = "EMP_COUNT"
        value = refresh(self.current.interpretation)
        if value.parse_status == "TARGET_UNRESOLVED":
            self.pending = None
            self.current.status = "BLOCKED"
            return self._reply("TARGET_UNRESOLVED", "업무 대상을 확인하지 못했습니다. 허용된 조직을 다시 확인해 주세요. 조회는 실행하지 않습니다.")
        if not value.missing_required:
            self.pending = None
            self.current.status = "READY"
            return self._reply("ANALYSIS_READY", "질문 해석 완료. 실제 Java 권한·데이터·도구 검증 대기 상태이며 ERP 조회는 실행하지 않습니다.")
        if self.proposed_changes:
            return self._question("CONFLICT", ["resolve_conflict"], {"confirmation": ("YES", "NO")},
                                  "기존 조건과 다릅니다. 새 조건으로 변경할까요? (응/아니)")
        fields = value.missing_required if self.batch_questions else value.missing_required[:1]
        # Resolve an uncertain organization before offering unrelated choices.
        if "organization" in fields:
            fields = ["organization"]
        choices = {}
        if "organization" in fields:
            choices['organization'] = tuple(f"{o.dataset}/{o.id}" for e in value.organizations
                                             if e.selected is None for o in e.candidates)
        if "operations" in fields:
            choices['operations'] = ("COUNT", "LIST")
        if "measures" in fields:
            choices['measures'] = ("HEADCOUNT", "FTE")
        labels = " / ".join(LABELS.get(f, f) for f in fields)
        options = " / ".join(f"{key}: {', '.join(vals)}" for key, vals in choices.items())
        return self._question("SLOTS", fields, choices,
                              f"확인할 항목: {labels}. {options} 한 번에 여러 조건을 답해도 됩니다. 조회는 아직 실행하지 않습니다.",
                              "ENTITY_CONFIRMATION_REQUIRED" if fields == ["organization"] else "CLARIFICATION_REQUIRED")

    def _start(self, value, *, continuing_episode=False):
        budget = self.clarification_budget_used if continuing_episode else 0
        if self.current and self.current.status in {"ACTIVE", "READY"}:
            self.current.status = "SUSPENDED"
        task = Task(str(uuid4()), deepcopy(value), budget_used=budget)
        self.tasks[task.id] = task
        self.active_task_id = task.id
        # Bounded, session-local research drafts; not persistent conversation history.
        while len(self.tasks) > 2:
            del self.tasks[next(iter(self.tasks))]
        self.pending, self.switch_candidate = None, None
        self.proposed_changes.clear()
        if value.parse_status in {"OUT_OF_SCOPE", "IN_DOMAIN_UNSUPPORTED"}:
            task.status = "BLOCKED"
            message = ("최고·최저·순위·차이·조건 필터 또는 실적 비교 분석은 아직 챗봇에 연결되지 않았습니다. 기존 조회 기능은 사용할 수 있습니다."
                       if "ANALYTICS_OPERATION_UNAVAILABLE" in value.hold_reasons
                       else "지원 범위 밖이거나 현재 업무 도구가 지원하지 않는 요청입니다. 실행하지 않습니다.")
            return self._reply(value.parse_status, message)
        if value.scope_decision == "UNRECOGNIZED":
            task.status = "BLOCKED"
            return self._reply("TARGET_UNRESOLVED", "업무 대상을 확인하지 못했습니다. 임의 의도로 실행하지 않습니다.")
        return self._advance()

    def _independent(self, incoming):
        if incoming.parse_status in {"OUT_OF_SCOPE", "IN_DOMAIN_UNSUPPORTED"}:
            return True
        lookup = {"EMP_REPORT", "EMP_LIST", "EMP_TREND", "DEPT_STATS", "DEPT_PERFORMANCE", "DEPT_LIST", "DEPT_HEADCOUNT", "DEPT_SALARY_AVG"}
        draft = self.current.interpretation
        if incoming.intent_candidate in lookup and (incoming.employee_query is not None and incoming.employee_query != draft.employee_query or draft.intent_candidate != incoming.intent_candidate):
            return True
        old = {e.text for e in self.current.interpretation.organizations}
        new = {e.text for e in incoming.organizations}
        if new and new != old:
            return True
        if incoming.scope and incoming.scope != self.current.interpretation.scope:
            return True
        # A fresh financial/tenure request is independent, not a date/measure answer.
        return bool(incoming.filters and incoming.operations and
                    incoming.filters != self.current.interpretation.filters)

    def _ask_switch(self, *, unconfirmed_input=None):
        # One source of truth: approval and this message refer to the existing
        # switch_candidate. Unconfirmed input is explanatory, never merged.
        active = self.current.interpretation.text
        candidate = self.switch_candidate.text
        message = ""
        if unconfirmed_input is not None:
            message = (f"'{unconfirmed_input}' 입력의 의미를 아직 확정하지 못했습니다. "
                       "현재 질문이나 전환 후보에 반영하지 않았습니다.\n")
        message += (f"현재 진행 중인 질문: {active}\n"
                    f"전환 대기 질문: {candidate}\n"
                    f"'{candidate}' 질문으로 전환하시겠습니까? (응/아니)")
        return self._question("SWITCH", [], {"confirmation": ("YES", "NO")},
                              message, "ASK_SWITCH_CONFIRMATION")

    def _set(self, name, value, evidence):
        if value is None or value == []:
            return
        draft = self.current.interpretation
        old = getattr(draft, name)
        if old and old != value:
            self.proposed_changes[name] = deepcopy(value)
            if name not in draft.conflicts:
                draft.conflicts.append(name)
        else:
            setattr(draft, name, deepcopy(value))
            draft.evidence[name] = deepcopy(evidence)

    def _merge(self, incoming):
        draft = self.current.interpretation
        if (incoming.intent_candidate == "EMP_COUNT" and incoming.operations == ["COUNT"]
                and incoming.legacy_reason in {"EXPLICIT_EMPLOYEE_OPERATION", "COUNT_EMPLOYEE", "SCALE_EMPLOYEE"}
                and draft.operations in ([], ["COUNT"])
                and (not draft.operations or draft.intent_candidate is None)):
            # A slot-only draft's model guess is not a confirmed operation.
            draft.intent_candidate = "EMP_COUNT"
            draft.evidence["intent_candidate"] = deepcopy(incoming.evidence.get("intent_candidate", {}))
        if incoming.intent_candidate in {"EMP_REPORT", "EMP_LIST", "EMP_TREND", "DEPT_STATS", "DEPT_PERFORMANCE", "DEPT_LIST", "DEPT_HEADCOUNT", "DEPT_SALARY_AVG"}:
            for name in ("employee_query", "intent_candidate"):
                self._set(name, getattr(incoming, name), incoming.evidence.get(name, {}))
        for name in ("operations", "organizations", "scope", "as_of", "period", "measures", "pay_basis", "filters"):
            self._set(name, getattr(incoming, name), incoming.evidence.get(name, {}))
        if incoming.as_of or incoming.period:
            draft.ambiguities = [a for a in draft.ambiguities if a not in {"INVALID_DATE", "INVALID_PERIOD", "AMBIGUOUS_DATE"}]
        for ambiguity in incoming.ambiguities:
            if ambiguity not in draft.ambiguities:
                draft.ambiguities.append(ambiguity)
        if draft.pay_basis:
            draft.filters = [replace(f, pay_basis=draft.pay_basis) if f.field == "SALARY" else f for f in draft.filters]
        operator = incoming.evidence.get('operator_answer')
        unknown = [f for f in draft.filters if f.operator == "UNKNOWN"]
        if operator and len(unknown) == 1:
            draft.filters = [replace(f, operator=operator) if f == unknown[0] else f for f in draft.filters]
        draft.evidence['last_turn'] = incoming.turn_id

    def _organization_answer(self, text, turn_id):
        value = self.current.interpretation
        unresolved = [e for e in value.organizations if e.selected is None]
        candidates = [o for e in unresolved for o in e.candidates]
        selected = []
        first_word = text.lower().split(maxsplit=1)[0]
        if text.lower() in NO:
            value.organizations = [replace(e, status="REJECTED", candidates=(), selected=None) if e.selected is None else e for e in value.organizations]
            value.hold_reasons.append("ENTITY_REJECTED")
            self.pending = None
            self.current.status = "BLOCKED"
            return self._reply("TARGET_UNRESOLVED", "제시한 조직을 확정하지 않았습니다. 실제 조회는 하지 않습니다.")
        if value.candidate_version != self.nlu.candidate_version:
            return self._reply("STALE_TURN", "조직 후보 상태가 오래되어 재확인이 필요합니다.", include_current=False)
        if first_word in YES and len(candidates) == 1:
            selected = candidates
        else:
            # Display limits never determine identity. Stable IDs and exact
            # names are resolved across the complete injected allowlist.
            selected = [o for o in self.nlu.allowed_orgs if text == f"{o.dataset}/{o.id}"]
            if not selected:
                selected = [o for o in self.nlu.allowed_orgs if text == o.id]
            if not selected:
                entity = resolve_org(text, self.nlu.allowed_orgs)
                if entity.status == "AMBIGUOUS":
                    target = self._organization_target()
                    if target is not None:
                        value.organizations[target] = entity
                    return self._advance()
                selected = [entity.selected] if entity.selected is not None else []
            if len(selected) > 1:
                return self._advance()
        if not selected:
            return None
        remainder = text.split(maxsplit=1)[1] if first_word in YES and len(text.split(maxsplit=1)) == 2 else ""
        incoming = self.nlu.analyze(remainder, turn_id=turn_id) if remainder else None
        if incoming is not None and "MODEL_ERROR" in incoming.hold_reasons:
            return self._reply("MODEL_ERROR", "모델 의도 분류에 실패했습니다. 기존 조건을 유지하며 조회는 실행하지 않습니다.", include_current=False)
        if not self._confirm_organization(selected[0], turn_id):
            return self._advance()
        if incoming is not None:
            self._merge(incoming)
        self.pending = None
        return self._advance()

    def _process(self, text, turn_id):
        if not text:
            result = self.view()
            result.status, result.message = "EMPTY", "질문을 입력해 주세요."
            return result
        if text == "새로 시작":
            result = self._start(Interpretation(text="", turn_id=turn_id, candidate_version=self.nlu.candidate_version))
            result.status = "WELCOME"
            result.message = "새 task를 시작했습니다. 이전 조건은 이어받지 않습니다. 새 업무 질문을 입력하거나 연구 해석 예시를 선택하세요."
            return result
        if text in {"취소", "새 질문", "처음부터"}:
            if self.current:
                self.current.status = "CANCELLED"
            self.pending, self.switch_candidate = None, None
            self.proposed_changes.clear()
            return self._reply("CANCELLED", "현재 질문을 취소했습니다. 조회는 하지 않았습니다.")
        if text.lower() in {"exit", "quit", "종료"}:
            return self._reply("EXIT", "종료")
        if self.pending and self.pending.kind == "SWITCH":
            if text.lower() in YES:
                candidate = self.switch_candidate
                return self._start(candidate, continuing_episode=True)
            if text.lower() in NO:
                self.switch_candidate, self.pending = None, None
                result = self._advance()
                if result.status != "CLARIFICATION_LIMIT":
                    result.status = "RESUME_PREVIOUS"
                    result.message = "이전 질문을 복원했습니다. " + result.message
                return result
            incoming = self.nlu.analyze(text, turn_id=turn_id)
            if "MODEL_ERROR" in incoming.hold_reasons:
                return self._reply("MODEL_ERROR", "모델 의도 분류에 실패했습니다. 기존 조건을 유지하며 조회는 실행하지 않습니다.", include_current=False)
            if self._independent(incoming) and incoming.scope_decision != "UNRECOGNIZED":
                self.switch_candidate = deepcopy(incoming)
                return self._ask_switch()
            return self._ask_switch(unconfirmed_input=text)
        if self.pending and self.pending.kind == "CONFLICT":
            if text.lower() in YES | NO:
                if text.lower() in YES:
                    for key, val in self.proposed_changes.items():
                        setattr(self.current.interpretation, key, deepcopy(val))
                        self.current.interpretation.evidence[key] = {"origin": "USER_CONFIRMED", "turn_id": turn_id}
                self.proposed_changes.clear()
                self.current.interpretation.conflicts.clear()
                self.pending = None
                return self._advance()
        expected = self.pending.fields if self.pending else ()
        if self.pending and self.pending.fields == ["organization"]:
            response = self._organization_answer(text, turn_id)
            if response:
                return response
        if self.pending and re.search(r"둘\s*다|두\s*가지\s*모두|모두", text):
            groups = [(k, v) for k, v in self.pending.choices.items() if k in {"operations", "measures"} and len(v) == 2]
            if len(groups) == 1:
                key, offered = groups[0]
                incoming = self.nlu.analyze(text, turn_id=turn_id, expected=expected)
                if "MODEL_ERROR" in incoming.hold_reasons:
                    return self._reply("MODEL_ERROR", "모델 의도 분류에 실패했습니다. 기존 조건을 유지하며 조회는 실행하지 않습니다.", include_current=False)
                if self._independent(incoming):
                    self.switch_candidate = deepcopy(incoming)
                    return self._ask_switch()
                self._merge(incoming)
                self.current.interpretation.ambiguities = [a for a in self.current.interpretation.ambiguities if a != "SELECTION_CONTEXT_REQUIRED"]
                setattr(self.current.interpretation, key, list(offered))
                self.current.interpretation.evidence[key] = {"origin": "USER_CONFIRMED", "turn_id": turn_id, "choices": offered}
                self.pending = None
                return self._advance()
            # Keep existing slots; "both" cannot silently select multiple groups.
            return self._advance()
        incoming = self.nlu.analyze(text, turn_id=turn_id, expected=expected)
        if "MODEL_ERROR" in incoming.hold_reasons:
            return self._reply("MODEL_ERROR", "모델 의도 분류에 실패했습니다. 기존 조건을 유지하며 조회는 실행하지 않습니다.", include_current=False)
        if self.current and self.current.status == "LIMIT_REACHED":
            clear_request = bool(incoming.operations and (incoming.organizations or incoming.filters or incoming.scope == "COMPANY"))
            unsupported_request = incoming.parse_status in {"OUT_OF_SCOPE", "IN_DOMAIN_UNSUPPORTED"}
            if clear_request or unsupported_request:
                return self._start(incoming)
            # LIMIT_REACHED is terminal: never merge an ambiguous fragment into
            # the closed draft or redisplay its sensitive slots/candidates.
            result = self._reply("CLARIFICATION_LIMIT", "이전 task는 한도로 종료되었습니다. 독립된 새 질문을 입력하거나 새로 시작을 선택하세요.")
            result.interpretation = None
            return result
        if (self.current and not self.pending and self.current.status == "BLOCKED"
                and any(e.selected is None for e in self.current.interpretation.organizations)
                and incoming.organizations and all(e.selected is not None for e in incoming.organizations)
                and not incoming.filters and (not incoming.operations or incoming.legacy_reason == "ORGANIZATION_LOOKUP")):
            # A bare, confirmed allowed organization is a recovery answer, not
            # a replacement query. Preserve the original operation/time/filter.
            self._confirm_organization(incoming.organizations[0].selected, turn_id)
            return self._advance()
        if self.pending and self._independent(incoming):
            self.switch_candidate = deepcopy(incoming)
            return self._ask_switch()
        if self.pending:
            self._merge(incoming)
            self.pending = None
            return self._advance()
        if text in BOTH:
            incoming.scope_decision = "ERP_CANDIDATE"
            incoming.ambiguities.append("SELECTION_CONTEXT_REQUIRED")
            incoming.hold_reasons.append("SELECTION_CONTEXT_REQUIRED")
        return self._start(incoming)

    def reply(self, message, *, turn_id=None, expected_revision=None):
        text = message.strip()
        if turn_id is not None and turn_id in self._turns:
            previous_text, previous = self._turns[turn_id]
            if previous_text != text:
                return self._reply("TURN_CONFLICT", "동일 turnId의 내용이 일치하지 않습니다.", include_current=False)
            if previous.revision != self.revision:
                return self._reply("STALE_TURN", "현재 상태보다 오래된 턴입니다.", include_current=False)
            return deepcopy(previous)
        if expected_revision is not None and expected_revision != self.revision:
            return self._reply("STALE_TURN", "오래된 상태의 응답을 폐기했습니다.", include_current=False)
        self._auto_turn += 1
        turn_id = turn_id or f"turn-{self._auto_turn}"
        if text:
            self.revision += 1
        response = self._process(text, turn_id)
        self._last_reply = deepcopy(response)
        self._turns[turn_id] = (text, deepcopy(response))
        # Research replay cache is bounded and cleared by invalidate_context.
        if len(self._turns) > 64:
            del self._turns[next(iter(self._turns))]
        return response

    def invalidate_context(self, *, nlu=None):
        """Mock contract hook only; not a Java permission/session implementation."""
        self.revision += 1
        self.tasks.clear()
        self.active_task_id = None
        self.pending, self.switch_candidate = None, None
        self.proposed_changes.clear()
        self._turns.clear()
        self._choices.clear()
        self._last_reply = None
        self._view_id = str(uuid4())
        self.clarification_budget_used = 0
        if nlu is not None:
            self.nlu = nlu
        return self._reply("VALIDATION_PENDING", "연구용 문맥을 무효화했습니다. 실제 Java 세션·권한 연동은 미구현입니다.", include_current=False)


    def view(self):
        """Redisplay has no NLU calls, state changes or clarification cost."""
        if self._last_reply is None:
            self._last_reply = self._reply("WELCOME", "질문을 입력하거나 연구 해석 예시를 선택하세요. 실제 ERP 조회는 하지 않습니다.")
        return deepcopy(self._last_reply)

    def _decorate(self, reply):
        self._choices.clear()
        if reply.status in {"CANCELLED", "EXIT"}:
            return
        task_id = reply.task_id or self._view_id
        question_id = self.pending.id if self.pending else self._view_id + '/' + str(self.revision)

        def add(kind, label, slots, value, action):
            choice = Choice(str(uuid4()), kind, label, tuple(slots), deepcopy(value),
                            task_id, question_id, self.revision, self.nlu.candidate_version)
            self._choices[choice.choiceId] = (choice, action)
            (reply.quick_replies if kind == "QUICK_REPLY" else reply.suggested_questions).append(choice)

        if reply.status == "CLARIFICATION_LIMIT":
            add("QUICK_REPLY", "새로 시작", [], "START_NEW", ("CONTROL", "새로 시작"))
            return
        value = reply.interpretation
        unresolved = value and any(e.selected is None for e in value.organizations)
        recovery = reply.status == "TARGET_UNRESOLVED" and unresolved
        allowed = list(self.nlu.allowed_orgs)
        if unresolved:
            priority = {(o.dataset, o.id) for e in value.organizations for o in e.candidates}
            allowed.sort(key=lambda o: ((o.dataset, o.id) not in priority, o.dataset, o.id))
        if recovery or (self.pending and self.pending.fields == ["organization"]):
            reply.message = "요청하신 조직은 현재 조회 가능한 목록에서 확인되지 않거나 확인이 필요합니다. 후보를 선택하거나 조직명을 다시 입력해 주세요. 실제 조회는 하지 않습니다."
            for org in allowed[:3]:
                label = org.name
                if sum(o.name == org.name for o in allowed) > 1:
                    label += f" ({org.dataset}/{org.id})"
                add("SUGGESTED_QUESTION" if recovery else "QUICK_REPLY", label,
                    ["organizations"], {"dataset": org.dataset, "id": org.id}, ("ORG", org))
            reply.choice_counts = {"shown": min(3, len(allowed)), "total": len(allowed),
                                   "hasMore": len(allowed) > 3, "searchSupported": False}
        elif reply.status in {"WELCOME", "TARGET_UNRESOLVED", "OUT_OF_SCOPE", "IN_DOMAIN_UNSUPPORTED"}:
            for org in allowed[:3]:
                if self.research_actions:
                    action = self.research_actions[0]
                    add("SUGGESTED_QUESTION", f"연구 해석 예시: {org.name} " + ("인원수" if action == "COUNT" else "직원 명단"),
                        ["organizations", "operations"], {"dataset": org.dataset, "id": org.id, "operation": action},
                        ("EXAMPLE", (org, action)))
            if not allowed:
                reply.message += " 허용 조직 후보가 없습니다. 조직명을 직접 다시 입력해 주세요."
        if self.pending:
            if self.pending.kind in {"SWITCH", "CONFLICT"}:
                for label, semantic in (("새 질문으로 전환" if self.pending.kind == "SWITCH" else "변경 확인", "응"),
                                        ("이전 질문 계속" if self.pending.kind == "SWITCH" else "기존 조건 유지", "아니")):
                    add("QUICK_REPLY", label, ["confirmation"], "YES" if semantic == "응" else "NO", ("CONTROL", semantic))
            else:
                for key, labels in (("operations", (("인원수", "COUNT"), ("직원 명단", "LIST"))),
                                    ("measures", (("실제 직원 수", "HEADCOUNT"), ("FTE", "FTE")))):
                    if key in self.pending.fields:
                        offered = tuple(v for _, v in labels if key != "operations" or v in self.research_actions)
                        for label, val in labels:
                            if val in offered:
                                add("QUICK_REPLY", label, [key], [val], ("SLOT", (key, [val])))
                        if len(offered) == 2:
                            add("QUICK_REPLY", "둘 다 (" + LABELS[key] + ")", [key], list(offered), ("SLOT", (key, list(offered))))
                if "as_of" in self.pending.fields:
                    for label, val in (("현재", self.nlu.business_date.isoformat()),
                                       ("작년 말", date(self.nlu.business_date.year - 1, 12, 31).isoformat())):
                        add("QUICK_REPLY", label, ["as_of"], val, ("SLOT", ("as_of", val)))
                    add("QUICK_REPLY", "직접 입력", ["as_of"], None, ("MANUAL", None))
            add("QUICK_REPLY", "취소", [], "CANCEL", ("CONTROL", "취소"))

    def _organization_target(self, org=None):
        """Identify one unresolved mention; never overwrite other mentions."""
        unresolved = [i for i, e in enumerate(self.current.interpretation.organizations)
                      if e.selected is None]
        if len(unresolved) == 1:
            return unresolved[0]
        matching = [i for i in unresolved if org in self.current.interpretation.organizations[i].candidates]
        return matching[0] if len(matching) == 1 else None

    def _confirm_organization(self, org, turn_id):
        """Shared typed/text confirmation. Research allowlist, not ERP grants."""
        if (not self.current or self.current.status not in {"ACTIVE", "BLOCKED"}
                or org not in self.nlu.allowed_orgs
                or self.current.interpretation.candidate_version != self.nlu.candidate_version
                or (self.pending and (self.pending.kind != "SLOTS" or self.pending.fields != ["organization"]))):
            return False
        target = self._organization_target(org)
        if target is None:
            return False
        value = self.current.interpretation
        # Replace only the identified unresolved mention; confirmed entities and
        # other unresolved mentions remain intact. Dataset + ID deduplicates.
        confirmed = any(e.selected and (e.selected.dataset, e.selected.id) == (org.dataset, org.id)
                        for e in value.organizations)
        value.organizations = [e for i, e in enumerate(value.organizations) if i != target]
        if not confirmed:
            value.organizations.insert(target, Entity(org.name, "CONFIRMED", (org,), org, "USER_CONFIRMED"))
        value.evidence['organizations'] = {"origin": "USER_CONFIRMED", "turn_id": turn_id}
        self.pending = None
        return True

    def choose(self, choice_id, *, task_id, question_id, state_revision, candidate_version, turn_id=None):
        """Consume server-held typed values, never reclassify display text.

        IDs/versions are research consistency checks, not authentication/grants.
        """
        signature = (choice_id, task_id, question_id, state_revision, candidate_version)
        if turn_id in self._turns:
            previous_signature, previous = self._turns[turn_id]
            if signature == previous_signature and previous.revision == self.revision:
                return deepcopy(previous)
            return self._reply("STALE_CHOICE", "중복 또는 오래된 선택입니다.", include_current=False)
        entry = self._choices.get(choice_id)
        if not entry:
            return self._reply("STALE_CHOICE", "현재 질문의 선택지를 다시 확인하세요.", include_current=False)
        choice, action = entry
        if (not choice.enabled or signature[1:] != (choice.taskId, choice.questionId, choice.stateRevision, choice.candidateVersion)
                or self.revision != state_revision or self.nlu.candidate_version != candidate_version):
            return self._reply("STALE_CHOICE", "대화·질문·후보 버전이 일치하지 않습니다.", include_current=False)
        kind, value = action
        org = value if kind == "ORG" else value[0] if kind == "EXAMPLE" else None
        if org is not None and org not in self.nlu.allowed_orgs:
            return self._reply("STALE_CHOICE", "현재 허용 후보가 아닙니다.", include_current=False)
        self.revision += 1
        self._auto_turn += 1
        turn_id = turn_id or f"choice-{self._auto_turn}"
        if kind == "CONTROL":
            result = self._process(value, turn_id)
        elif kind == "MANUAL":
            result = self._reply("CLARIFICATION_REQUIRED", "기준일을 YYYY-MM-DD 형식으로 직접 입력해 주세요.")
        elif kind == "EXAMPLE":
            org, operation = value
            draft = Interpretation(text=choice.label, turn_id=turn_id)
            draft.scope_decision = "ERP_CANDIDATE"
            draft.scope = "ORGANIZATION"
            draft.targets = ["ORGANIZATION"]
            draft.module_candidates = ["EMP", "EMP3"]  # Candidates, not registered tools.
            draft.organizations = [Entity(org.name, "CONFIRMED", (org,), org, "USER_CONFIRMED")]
            draft.operations = [operation]
            for slot in ("organizations", "operations", "scope"):
                draft.evidence[slot] = {"origin": "USER_CONFIRMED", "turn_id": turn_id, "choice_id": choice_id}
            draft.candidate_version = self.nlu.candidate_version
            result = self._start(draft)
        elif kind == "ORG":
            org = value
            self._confirm_organization(org, turn_id)
            result = self._advance()
        else:
            key, val = value
            self._set(key, val, {"origin": "USER_CONFIRMED", "turn_id": turn_id})
            self.pending = None
            result = self._advance()
        self._last_reply = deepcopy(result)
        self._turns[turn_id] = (signature, deepcopy(result))
        if len(self._turns) > 64:
            del self._turns[next(iter(self._turns))]
        return result

"""Bounded internal interpretation adapter. No ERP access or execution permission.

Java owns the session, revision and authorized organization snapshot. Replaying
its bounded transcript reuses Dialogue transitions/budget without Python sessions.
Only the trusted local FastAPI process invokes this entry point, never a shell.
"""
import os
import sys
import time

_TIMING = os.environ.get("ERP_WORKER_TIMING") == "1"

def _timing(stage, start=None):
    if _TIMING:
        now = time.perf_counter_ns()
        # Fixed stage names/numbers only; never log input, paths, credentials or model output.
        sys.stderr.write('{"worker_timing":"%s","at_ns":%d,"elapsed_ms":%.3f}\n' %
                         (stage, now, (now - start) / 1_000_000 if start is not None else 0))
        sys.stderr.flush()

_timing("entry")
_import_started = time.perf_counter_ns()
from datetime import date
import json
import re
_timing("stdlib_imports", _import_started)

_import_started = time.perf_counter_ns()
from dialogue import Dialogue
from model_store import load_model
from nlu import Nlu, Organization
_timing("dialogue_nlu_imports", _import_started)

if _TIMING:
    import builtins
    _original_import = builtins.__import__
    def _timed_import(name, globals=None, locals=None, fromlist=(), level=0):
        watched = globals is not None and globals.get("__name__") == "model_store" and name in {
            "sklearn", "joblib", "sklearn.pipeline", "sklearn.feature_extraction.text", "sklearn.svm"}
        started = time.perf_counter_ns() if watched else None
        result = _original_import(name, globals, locals, fromlist, level)
        if watched:
            _timing("import:" + name, started)
        return result
    builtins.__import__ = _timed_import


def interpret(request, model):
    if set(request) - {"defaultAsOf"} != {"requestId", "dataset", "businessDate", "candidateVersion", "organizations", "messages"}:
        raise ValueError("Invalid contract")
    dataset = request["dataset"]
    if not isinstance(dataset, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,64}", dataset):
        raise ValueError("Invalid dataset")
    messages, orgs = request["messages"], request["organizations"]
    if not isinstance(messages, list) or not 1 <= len(messages) <= 16:
        raise ValueError("Transcript limit")
    if not isinstance(orgs, list) or not 1 <= len(orgs) <= 500:
        raise ValueError("Organization limit")
    if any(set(o) != {"id", "name"} or not isinstance(o["id"], str) or not isinstance(o["name"], str)
           or not o["id"] or not 1 <= len(o["name"]) <= 200 for o in orgs):
        raise ValueError("Invalid organization snapshot")
    dialogue = Dialogue(Nlu(business_date=date.fromisoformat(request["businessDate"]),
                           default_as_of=date.fromisoformat(request["defaultAsOf"]) if request.get("defaultAsOf") is not None else None,
                           allowed_orgs=[Organization(o["id"], o["name"], dataset) for o in orgs],
                           candidate_version=request["candidateVersion"], model=model))
    for i, message in enumerate(messages):
        if not isinstance(message, str) or not 1 <= len(message.strip()) <= 1000:
            raise ValueError("Invalid message")
        date_only_without_pending = bool(re.fullmatch(r"\s*\d{4}-\d{2}-\d{2}\s*", message)) and not (
            dialogue.pending and "as_of" in dialogue.pending.fields)
        if date_only_without_pending:
            # Do not create a new pending task from an otherwise standalone date.
            reply = dialogue._reply("TARGET_UNRESOLVED",
                                    "날짜만으로 새 조회를 실행하지 않습니다. 조회할 조직과 질문을 함께 입력해 주세요.",
                                    include_current=False)
        else:
            reply = dialogue.reply(message, turn_id=f"java-{i}")
    value = reply.interpretation
    # Restrict this adapter, not the underlying research NLU, to direct headcount.
    unsupported = bool(re.search(r"하위|FTE|환산|겸직|하위포함", (value.text if value else "") + " " + messages[-1], re.I))
    status = reply.status
    department_list = bool(value and value.intent_candidate == "DEPT_LIST"
                           and value.operations == ["LIST"] and bool(value.targets)
                           and set(value.targets).issubset({"DEPARTMENT", "ORGANIZATION"}))
    employee_report = bool(value and (value.intent_candidate in {"EMP_REPORT", "EMP_TREND", "DEPT_STATS", "DEPT_PERFORMANCE"}
                                      or value.intent_candidate == "EMP_LIST" and value.employee_query is not None))
    salary_average = bool(value and value.intent_candidate == "DEPT_SALARY_AVG"
                          and value.operations == ["AVERAGE"] and value.measures == ["ANNUAL_BASE"]
                          and not value.organizations and not value.filters and not value.period)
    salary_rank = bool(value and value.intent_candidate == "DEPT_SALARY_RANK"
                       and value.operations in (["MAX"], ["MIN"])
                       and value.measures == ["ANNUAL_BASE"]
                       and not value.organizations and not value.filters and not value.period
                       and value.as_of is not None)
    headcount_rank = bool(value and value.intent_candidate == "DEPT_HEADCOUNT_RANK"
                          and value.operations in (["MAX"], ["MIN"])
                          and value.measures == ["HEADCOUNT"]
                          and not value.organizations and not value.filters and not value.period
                          and value.as_of is not None)
    if value and status != "ASK_SWITCH_CONFIRMATION" and ((unsupported and not salary_average) or len(value.organizations) > 1 or value.filters or (value.period and not employee_report)
                  or (not department_list and not employee_report and not salary_average and not salary_rank and not headcount_rank and any(op != "COUNT" for op in value.operations))
                  or (bool(value.measures) if department_list else (not salary_average and not salary_rank and not headcount_rank and any(measure != "HEADCOUNT" for measure in value.measures)))):
        status = "UNSUPPORTED"
    # organizations always contains selected IDs only. Empty DEPT_LIST selection means
    # "all currently authorized" to Java, never a Python-provided authorization list.
    result = {
        "apiVersion": 1, "requestId": request["requestId"], "dataset": dataset,
        "message": ("요청하신 분석 연산은 현재 챗봇 조회 기능에 연결되지 않았습니다. 기존 부서별 조회를 이용해 주세요."
                    if status == "UNSUPPORTED" else reply.message[:2000]),
        "candidateVersion": request["candidateVersion"], "status": status,
        "intent": value.intent_candidate if value else None,
        "operations": value.operations if value else [], "as_of": value.as_of if value else None,
        "measures": value.measures if value else [],
        "organizations": [{"dataset": e.selected.dataset, "id": e.selected.id}
                          for e in value.organizations if e.selected] if value else [],
        "missing_required": value.missing_required if value else [],
        "budget_used": reply.clarification_budget_used, "max_clarifications": reply.max_clarifications,
        "gate_allowed": reply.execution_gate.allowed,
    }
    if value and value.intent_candidate in {"EMP_REPORT", "EMP_LIST", "EMP_TREND", "DEPT_STATS", "DEPT_PERFORMANCE"}:
        result["employee_query"] = value.employee_query or ""
        if value.period:
            result["query_period"] = list(value.period)
    return result


def main():
    try:
        started = time.perf_counter_ns()
        raw = sys.stdin.buffer.read(65_537)
        if len(raw) > 65_536:
            raise ValueError("Input limit")
        request = json.loads(raw.decode("utf-8"))
        _timing("input_json", started)
        started = time.perf_counter_ns()
        model = load_model()
        _timing("model_load_total", started)
        started = time.perf_counter_ns()
        result = interpret(request, model)
        _timing("nlu_dialogue", started)
        started = time.perf_counter_ns()
        output = json.dumps(result, ensure_ascii=True)
        _timing("serialize_json", started)
        started = time.perf_counter_ns()
        print(output, flush=True)
        _timing("stdout_flush", started)
        return 0
    except Exception:
        # No traceback, credentials, original question or arbitrary model output.
        print('{"code":"INTERPRETATION_UNAVAILABLE"}')
        return 2
    finally:
        if _TIMING:
            builtins.__import__ = _original_import


def serve():
    """Reuse only the trusted model. Each line creates a fresh interpretation/dialogue."""
    from uuid import UUID
    try:
        started = time.perf_counter_ns()
        model = load_model()
        _timing("model_load_total", started)
        print('{"apiVersion":1,"status":"READY"}', flush=True)
        while True:
            raw = sys.stdin.buffer.readline(65_537)
            if not raw:
                return 0
            if len(raw) > 65_536 or not raw.endswith(b"\n"):
                raise ValueError("Input limit")
            request = json.loads(raw.decode("utf-8"))
            UUID(request["requestId"])
            started = time.perf_counter_ns()
            result = interpret(request, model)
            _timing("nlu_dialogue", started)
            started = time.perf_counter_ns()
            print(json.dumps(result, ensure_ascii=True), flush=True)
            _timing("stdout_flush", started)
            # No transcript/candidate snapshot is kept while waiting for another line.
            del raw, request, result
            re.purge()  # NLU's dictionary-bounded regex cache can contain organization names.
    except Exception:
        print('{"code":"INTERPRETATION_UNAVAILABLE"}', flush=True)
        return 2
    finally:
        if _TIMING:
            builtins.__import__ = _original_import


if __name__ == "__main__":
    raise SystemExit(serve() if sys.argv[1:] == ["--serve"] else main())

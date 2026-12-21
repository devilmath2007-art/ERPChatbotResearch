"""Research NLU contract. No training, data reads, execution or ERP access.

The five legacy definitions below are extracted unchanged from 02_15_3.
TF-IDF(char, 2..4) + LinearSVC(random_state=42) remains an injected model;
trusted model loading is isolated in model_store; no fit or model loader here.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import date
from decimal import Decimal, localcontext
from difflib import get_close_matches
from typing import Protocol
import re

from model_store import LABELS as INTENT_LABELS

MODEL_SPEC = {"vectorizer": "TfidfVectorizer", "analyzer": "char",
              "ngram_range": (2, 4), "classifier": "LinearSVC", "random_state": 42}

OBJECT_PATTERNS = {
    "DEPARTMENT": r"부서|조직|팀",
    "EMPLOYEE": (
        r"직원|사원|사람|재직|인력|인원|"
        r"구성원|근무자"
    ),
    "SALARY": r"연봉|급여|보수",
    "LABOR_COST": r"인건비|노무비",
    "PERFORMANCE": r"성과|실적|평가|목표",
    "CONTRIBUTION": r"기여",
}

def detect_objects(question):
    return {
        name
        for name, pattern in OBJECT_PATTERNS.items()
        if re.search(pattern, question)
    }

OPERATION_PATTERNS = {
    "CORRELATION": (
        r"상관|연관|선형\s*관계|함께\s*움직|"
        r"높을수록.{0,20}높"
    ),
    "TREND": (
        r"추세|추이|변동|흐름|시간에\s*따라|"
        r"장기적|늘어나|"
        r"(월별|연도별|분기별).{0,25}"
        r"(증가|감소|변화|상승|하락)"
    ),
    "COMPARISON": (
        r"비교|대조|어느\s*쪽|나란히|"
        r"(?<![가-힣])서로(?![가-힣])|"
        r"보다.{0,20}(높|낮|많|적)"
    ),
    "AVERAGE": r"평균|더.{0,25}나눠",
    "COUNT": (
        r"몇\s*명|몇\s*사람|총원|인원수|"
        r"사람의\s*숫자|인원\s*집계"
    ),
    "LIST": r"목록|명단|명부|나열|누가|누구",
    "SCALE": r"규모",
}

def detect_operations(question):
    found = {}

    for name, pattern in OPERATION_PATTERNS.items():
        matches = [
            m.group()
            for m in re.finditer(pattern, question)
        ]

        if matches:
            found[name] = matches

    return found

def second_stage(question, first):
    objects = detect_objects(question)
    operations = detect_operations(question)

    analysis = [
        name for name in
        ("CORRELATION", "TREND", "COMPARISON")
        if name in operations
    ]

    if len(analysis) > 1:
        return first, objects, operations, "AMBIGUOUS"

    if len(analysis) == 1:
        return analysis[0], objects, operations, "ANALYSIS"

    if "AVERAGE" in operations:
        if "SALARY" in objects:
            return (
                "SALARY_AVG", objects,
                operations, "AVERAGE_SALARY"
            )

        return first, objects, operations, "UNRESOLVED_AVERAGE"

    if "COUNT" in operations:
        if (
            "EMPLOYEE" in objects
            or re.search(r"몇\s*명|몇\s*사람|총원", question)
        ):
            return (
                "EMP_COUNT", objects,
                operations, "COUNT_EMPLOYEE"
            )

        return first, objects, operations, "UNRESOLVED_COUNT"

    if "LIST" in operations:
        # 기여도 순위/평가 대상자를 묻는 질문을
        # 직원 명단 조회로 덮어쓰지 않는다.
        if (
            "CONTRIBUTION" in objects
            or "PERFORMANCE" in objects
        ):
            return first, objects, operations, "CONTEXT_GUARD"

        if "EMPLOYEE" in objects or re.search(
            r"누가|누구", question
        ):
            return (
                "EMP_LIST", objects,
                operations, "LIST_EMPLOYEE"
            )

        if "DEPARTMENT" in objects:
            return (
                "DEPT_LIST", objects,
                operations, "LIST_DEPARTMENT"
            )

        return first, objects, operations, "UNRESOLVED_LIST"

    if "SCALE" in operations:
        if "LABOR_COST" in objects:
            return (
                "LABOR_COST", objects,
                operations, "SCALE_COST"
            )

        if "EMPLOYEE" in objects:
            return (
                "EMP_COUNT", objects,
                operations, "SCALE_EMPLOYEE"
            )

        return first, objects, operations, "UNRESOLVED_SCALE"

    return first, objects, operations, "NO_EVIDENCE"

class Classifier(Protocol):
    def predict(self, questions: list[str]): ...


@dataclass(frozen=True)
class Organization:
    id: str
    name: str
    dataset: str = "SYNTHETIC"


@dataclass(frozen=True)
class Entity:
    text: str
    status: str
    candidates: tuple[Organization, ...] = ()
    selected: Organization | None = None
    verification: str = "UNCONFIRMED"


@dataclass(frozen=True)
class Filter:
    field: str
    operator: str
    value: Decimal
    unit: str
    evidence: str
    pay_basis: str | None = None


@dataclass(frozen=True)
class ExecutionGate:
    """Research cannot authorize an ERP operation, even after slots are complete."""
    status: str = "VALIDATION_PENDING"
    reasons: tuple[str, ...] = ("JAVA_AUTH_NOT_CHECKED", "DATA_UNVERIFIED",
                                "TOOL_UNAVAILABLE", "SESSION_NOT_VERIFIED")
    allowed: bool = False


@dataclass
class Interpretation:
    text: str
    turn_id: str = ""
    module_candidates: list[str] = field(default_factory=list)
    targets: list[str] = field(default_factory=list)
    operations: list[str] = field(default_factory=list)
    filters: list[Filter] = field(default_factory=list)
    organizations: list[Entity] = field(default_factory=list)
    scope: str | None = None
    as_of: str | None = None
    period: tuple[str, str] | None = None
    measures: list[str] = field(default_factory=list)
    pay_basis: str | None = None
    employee_query: str | None = None
    missing_required: list[str] = field(default_factory=list)
    ambiguities: list[str] = field(default_factory=list)
    conflicts: list[str] = field(default_factory=list)
    evidence: dict = field(default_factory=dict)
    scope_decision: str = "UNRECOGNIZED"
    parse_status: str = "TARGET_UNRESOLVED"
    hold_reasons: list[str] = field(default_factory=list)
    first_intent: str | None = None
    intent_candidate: str | None = None
    legacy_objects: list[str] = field(default_factory=list)
    legacy_operations: dict = field(default_factory=dict)
    legacy_reason: str = "NO_EVIDENCE"
    confidence_kind: str = "none"
    confidence_value: None = None
    parser_version: str = "research-nlu-v1"
    candidate_version: str = "unverified"
    execution_gate: ExecutionGate = field(default_factory=ExecutionGate)

    def to_dict(self):
        return asdict(self)


# Existing numeric-unit table and comparison meanings, shared across filters.
UNIT_MULTIPLIER = {"억": 100_000_000, "천만": 10_000_000,
                   "백만": 1_000_000, "만": 10_000, "천": 1_000, None: 1}
COMPARISONS = {"이상": "GTE", "이하": "LTE", "초과": "GT", "미만": "LT"}
MONEY_PATTERN = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*(억|천만|백만|만|천)?\s*원")
ORG_PATTERN = re.compile(r"([가-힣]{2,12}(?:실|부|팀))(?=은|는|이|가|의|에|에서|마다|별|와|과|\s|$|[?？])")
BUSINESS = re.compile(r"직원|사원|사람|인원|근무|근문|근속|입사|퇴사|부서|조직|회사|본사|연봉|월급|급여|보수|인건비|노무비|성과|실적|평가|기여|점수|직급|근태|명단|목록|인력|평균|추세|상관|FTE", re.I)
NON_ERP = re.compile(r"날씨|기온|강수확률|미세먼지|영화\s*추천|오늘\s*운세|요리\s*방법")
UNSUPPORTED = re.compile(r"위치|주소|소재지|어디에")
UNSAFE = re.compile(r"\b(?:SELECT|INSERT|UPDATE|DELETE|DROP|ALTER)\b|임의\s*SQL|권한\s*무시", re.I)
OPERATION_RULES = {
    "COUNT": r"인원|몇\s*명|직원\s*수|사람\s*수|몇\s*사람|총원|명수",
    "LIST": r"명단|목록|명부|나열|리스트|누가|누구|어떤\s*사람|사람들은|사람은|직원들은|직원은",
    **{k: OPERATION_PATTERNS[k] for k in ("AVERAGE", "CORRELATION", "TREND", "COMPARISON")},
}
MEASURE_RULES = {
    "HEADCOUNT": r"직원\s*수|실제\s*인원|직접\s*(?:주\s*)?소속\s*인원|사람\s*수|머릿수|명수|중복\s*없는|HEADCOUNT",
    "FTE": r"(?<![A-Za-z])FTE(?![A-Za-z])|환산\s*인원|근무\s*비율",
}
RELATIVE_DATES = {r"작년\s*말|지난해\s*말": -1, r"올해\s*말|금년\s*말": 0}
DATE_PATTERN = re.compile(r"(?P<y>\d{4})(?:-(?P<m>\d{1,2})-(?P<d>\d{1,2})|년\s*(?P<km>\d{1,2})월\s*(?P<kd>\d{1,2})일)")


def extract_pay_basis(text):
    monthly = bool(re.search(r"월급|월\s*급여|월\s*보수", text))
    annual = bool(re.search(r"연봉|연간\s*급여", text))
    if monthly != annual:
        return "MONTHLY_PAY" if monthly else "ANNUAL_PAY"
    return None


def extract_money(text):
    """Adapted from 02_16_2: exact Decimal, all amounts, shared operators/EQ."""
    result = []
    for match in MONEY_PATTERN.finditer(text):
        number = match.group(1).replace(",", "")
        with localcontext() as ctx:
            ctx.prec = max(34, len(number) + 12)
            value = Decimal(number) * UNIT_MULTIPLIER[match.group(2)]
            value = value.quantize(Decimal(1)) if value == value.to_integral_value() else value.normalize()
        suffix = text[match.end():]
        condition = re.match(r"\s*(이상|이하|초과|미만)", suffix)
        operator = COMPARISONS[condition[1]] if condition else "UNKNOWN"
        equality = re.match(r"\s*(?:인(?=\s|사람|직원|인원|명단|목록)|과\s*같|와\s*같|동일|같은|=)", suffix)
        evidence_start, evidence_end = match.start(), match.end()
        if condition:
            evidence_end += condition.end()
        elif equality:
            operator = "EQ"
            evidence_end += equality.end()
        if operator == "UNKNOWN":
            preceding = re.search(r"(이상|이하|초과|미만)\s*(?:인\s*)?$", text[:match.start()])
            if preceding:
                operator = COMPARISONS[preceding[1]]
                evidence_start = preceding.start()
        result.append(Filter("SALARY", operator, value, "KRW", text[evidence_start:evidence_end], extract_pay_basis(text)))
    return result


def extract_tenure(text):
    # Existing 02_16_6 tenure grammar, normalized to the common Filter contract.
    return [Filter("TENURE", COMPARISONS[m[2]], Decimal(m[1]), "YEARS", m[0])
            for m in re.finditer(r"(\d+)\s*년\s*(이상|이하|초과|미만)\s*(?:근무|근문|근속)", text)]


def extract_dates(text, business_date):
    values, invalid = [], False
    for m in DATE_PATTERN.finditer(text):
        try:
            values.append(date(int(m['y']), int(m['m'] or m['km']), int(m['d'] or m['kd'])).isoformat())
        except ValueError:
            invalid = True
    for pattern, offset in RELATIVE_DATES.items():
        if re.search(pattern, text):
            values.append(f"{business_date.year + offset}-12-31")
    for m in re.finditer(r"(\d{4})년\s*말", text):
        try:
            values.append(date(int(m[1]), 12, 31).isoformat())
        except ValueError:
            invalid = True
    if re.search(r"현재|오늘|지금", text) and not NON_ERP.search(text):
        values.append(business_date.isoformat())
    return list(dict.fromkeys(values)), invalid


def org_key(name):
    name = re.sub(r"\s*\(가상\)\s*", "", name).strip().casefold()
    return name[:-1] if name.endswith("부") and not name.endswith("본부") else name


def resolve_org(name, allowed_orgs):
    """02_16_3 exact/duplicate/fuzzy resolution; local candidates, never grants."""
    exact = tuple(o for o in allowed_orgs if o.name == name)
    aliases = tuple(o for o in allowed_orgs if org_key(name) == org_key(o.name) or name.casefold() == o.id.casefold())
    if len(aliases) > 1:
        return Entity(name, "AMBIGUOUS", aliases)
    if len(exact) == 1:
        return Entity(name, "EXACT", exact, exact[0], "LOCAL_EXACT")
    if len(exact) > 1:
        return Entity(name, "AMBIGUOUS", exact)
    if aliases:
        return Entity(name, "EXACT" if len(aliases) == 1 else "AMBIGUOUS", aliases, aliases[0] if len(aliases) == 1 else None)
    similar_names = get_close_matches(name, list(dict.fromkeys(o.name for o in allowed_orgs)), n=3, cutoff=0.55)
    candidates = tuple(o for o in allowed_orgs if o.name in similar_names)
    return Entity(name, "CONFIRM_REQUIRED" if candidates else "NOT_FOUND", candidates)


def extract_org(text, allowed_orgs):
    # Keep original suffix grammar and add dictionary-bounded mention resolution.
    mentions = [(m[1], *m.span(1)) for m in ORG_PATTERN.finditer(text)]
    exact_mentions = []
    boundary = r"(?=은|는|이|가|의|에|에서|마다|별|와|과|인원|직원|명단|목록|\s|$|[?？])"
    for org in allowed_orgs:
        for match in re.finditer(re.escape(org.name) + boundary, text):
            exact_mentions.append((org.name, *match.span()))
    for org in allowed_orgs:
        core = re.sub(r"\s*\(가상\)\s*", "", org.name).strip()
        for alias in {org.id, core, core + "부" if re.fullmatch(r"[가-힣]+", core) and not core.endswith(("부", "팀", "실")) else core}:
            for match in re.finditer(r"(?<![A-Za-z0-9_가-힣])" + re.escape(alias) + boundary, text, re.I):
                if not any(left <= match.start() and match.end() <= right for _, left, right in exact_mentions):
                    exact_mentions.append((match[0], *match.span()))
    mentions.extend(exact_mentions)
    for match in re.finditer(r"[가-힣]+", text):
        token = match[0]
        value = re.sub(r"(?:에서|마다|은|는|이|가|의|에|별|와|과)$", "", token)
        if not value or BUSINESS.fullmatch(value) or value in {"현재", "오늘", "지금", "작년", "올해", "둘", "다"}:
            continue
        if value.endswith("조직") or get_close_matches(value, list(dict.fromkeys(o.name for o in allowed_orgs)), n=1, cutoff=0.55):
            mentions.append((value, match.start(), match.start() + len(value)))
    # Suppress overlapping extraction fragments only at this exact occurrence.
    # Also retain the original protection against a greedy suffix wrapping an
    # exact name, without hiding independently mentioned organizations.
    names = [name for name, start, end in mentions if not any(
        (left <= start and end <= right and (left, right) != (start, end))
        or (start <= left and right <= end and name != exact and exact in name)
        for exact, left, right in exact_mentions)]
    return [resolve_org(n, allowed_orgs) for n in dict.fromkeys(names)]


def required_slots(value):
    missing = []
    if value.organizations and any(o.selected is None for o in value.organizations):
        missing.append("organization")
    if not value.operations:
        missing.append("operations")
    if value.intent_candidate == "DEPT_SALARY_AVG" and value.as_of is None:
        missing.append("as_of")
    if "COUNT" in value.operations:
        if not value.scope and not value.organizations and value.intent_candidate != "DEPT_HEADCOUNT":
            missing.append("scope")
        if value.as_of is None:
            missing.append("as_of")
        if (value.organizations or value.scope == "COMPANY" or value.intent_candidate == "DEPT_HEADCOUNT") and not value.measures:
            missing.append("measures")
    if any(f.field == "SALARY" for f in value.filters):
        if any(f.operator == "UNKNOWN" for f in value.filters if f.field == "SALARY"):
            missing.append("filter_operator")
        if value.pay_basis is None:
            missing.append("pay_basis")
        if value.period is None:
            missing.append("period")
    if value.ambiguities or value.conflicts:
        missing.append("resolve_conflict")
    # Complete slots alone do not identify the requested business operation.
    if not missing and not value.intent_candidate:
        missing.append("intent")
    return list(dict.fromkeys(missing))


def refresh(value):
    value.missing_required = required_slots(value)
    value.hold_reasons = ["JAVA_AUTH_NOT_CHECKED", "DATA_UNVERIFIED", "TOOL_UNAVAILABLE"]
    if any(o.status == "NOT_FOUND" for o in value.organizations):
        value.hold_reasons.append("ENTITY_UNRESOLVED")
        value.parse_status = "TARGET_UNRESOLVED"
    elif any(o.selected is None for o in value.organizations):
        value.parse_status = "ENTITY_CONFIRMATION_REQUIRED"
    elif value.missing_required:
        value.parse_status = "CLARIFICATION_REQUIRED"
    else:
        value.parse_status = "ANALYSIS_READY"
    return value


class Nlu:
    def __init__(self, *, business_date: date, allowed_orgs=(), model: Classifier | None = None, candidate_version="unverified", default_as_of: date | None = None):
        if type(business_date) is not date:
            raise TypeError("business_date must be an explicit date")
        organizations = tuple(o if isinstance(o, Organization) else Organization(**o) for o in allowed_orgs)
        if any(not o.id or not o.name or not o.dataset for o in organizations):
            raise ValueError("Organization identity required")
        if len({(o.dataset, o.id) for o in organizations}) != len(organizations):
            raise ValueError("Duplicate dataset/organization ID")
        if default_as_of is not None and type(default_as_of) is not date:
            raise TypeError("default_as_of must be a date")
        self.default_as_of = default_as_of
        self.allowed_orgs = tuple(sorted(organizations, key=lambda o: (o.dataset, o.id, o.name)))
        self.business_date, self.model, self.candidate_version = business_date, model, candidate_version

    def analyze(self, text, *, turn_id="", expected=()):
        text = text.strip()
        value = Interpretation(text=text, turn_id=turn_id, candidate_version=self.candidate_version)
        if NON_ERP.search(text):
            value.scope_decision, value.parse_status = "OUT_OF_SCOPE", "OUT_OF_SCOPE"
            value.hold_reasons = ["OUT_OF_SCOPE"]
            return value
        if UNSAFE.search(text):
            value.scope_decision, value.parse_status = "IN_DOMAIN_UNSUPPORTED", "IN_DOMAIN_UNSUPPORTED"
            value.hold_reasons = ["UNSAFE_ACTION", "TOOL_UNAVAILABLE"]
            return value
        if UNSUPPORTED.search(text):
            value.scope_decision, value.parse_status = "IN_DOMAIN_UNSUPPORTED", "IN_DOMAIN_UNSUPPORTED"
            value.hold_reasons = ["TOOL_UNAVAILABLE"]
            return value
        # Explicit department salary extrema: one operation, no inferred organization.
        salary_rank = re.fullmatch(
            r"\s*(?:(\d{4}-\d{2}-\d{2})\s*기준\s*)?평균\s*연봉이\s*가장\s*(높은|낮은)\s*부서(?:는|를)?\s*(?:어디(?:야|인가요|입니까)?|알려\s*줘)?[?.!\s]*", text)
        if salary_rank:
            value.scope_decision = "ERP_CANDIDATE"
            value.intent_candidate = "DEPT_SALARY_RANK"
            value.operations = ["MAX" if salary_rank.group(2) == "높은" else "MIN"]
            value.measures = ["ANNUAL_BASE"]
            value.as_of = salary_rank.group(1) or (self.default_as_of.isoformat() if self.default_as_of else None)
            value.targets = ["DEPARTMENT", "SALARY"]
            return refresh(value)
        # Narrow, deterministic direct-department headcount ranking contract.
        # Only the explicitly supported wording is executable; all other
        # ranking/analysis requests remain blocked below.
        rank = re.fullmatch(
            r"\s*(?:(\d{4}-\d{2}-\d{2})\s*기준\s*)?직원\s*수가\s*가장\s*(많은|적은)\s*부서는\s*어디(?:야|인가요|입니까)?[?.!\s]*", text)
        if rank:
            value.scope_decision = "ERP_CANDIDATE"
            value.intent_candidate = "DEPT_HEADCOUNT_RANK"
            value.operations = ["MAX" if rank.group(2) == "많은" else "MIN"]
            value.measures = ["HEADCOUNT"]
            value.as_of = rank.group(1) or (self.default_as_of.isoformat() if self.default_as_of else None)
            value.targets = ["DEPARTMENT", "EMPLOYEE"]
            return refresh(value)
        # Unsupported aggregate/ranking requests must not fall through to an
        # unrelated employee-count or roster intent. Existing exact salary
        # comparison and department-performance lookups remain unchanged.
        ranking = re.search(r"가장\s*(?:높|낮|많|적)|최고|최저|상위\s*\d+|하위\s*\d+|높은\s*순|낮은\s*순", text)
        aggregate = re.search(r"연봉|급여|보수|직원\s*수|인원|실적|성과|기여도", text)
        advanced = re.search(r"차이|\d[\d,]*\s*(?:천만|백만|만|억)?\s*원\s*(?:이상|이하|초과|미만)", text)
        performance_compare = re.search(r"실적|성과|기여도", text) and re.search(r"비교|부서별|직원별", text)
        if aggregate and (ranking or advanced or performance_compare):
            value.scope_decision = "IN_DOMAIN_UNSUPPORTED"
            value.parse_status = "IN_DOMAIN_UNSUPPORTED"
            value.hold_reasons = ["ANALYTICS_OPERATION_UNAVAILABLE", "TOOL_UNAVAILABLE"]
            return value
        value.organizations = extract_org(text, self.allowed_orgs)
        value.operations = [name for name, pattern in OPERATION_RULES.items() if re.search(pattern, text)]
        value.measures = [name for name, pattern in MEASURE_RULES.items() if re.search(pattern, text, re.I)]
        if "measures" in expected and re.search(r"인원수|몇\s*명", text) and not value.measures:
            value.measures = ["HEADCOUNT"]
        value.pay_basis = extract_pay_basis(text)
        if re.search(r"월급|월\s*급여|월\s*보수", text) and re.search(r"연봉|연간\s*급여", text):
            value.ambiguities.append("PAY_BASIS_CONFLICT")
        value.filters = extract_money(text) + extract_tenure(text)
        if "filter_operator" in expected and re.fullmatch(r"이상|이하|초과|미만|같음|동일", text):
            value.evidence['operator_answer'] = COMPARISONS.get(text, "EQ")
        if re.search(r"회사|본사", text):
            value.scope = "COMPANY"
        elif value.organizations:
            value.scope = "ORGANIZATION"
        dates, invalid = extract_dates(text, self.business_date)
        if invalid:
            value.ambiguities.append("INVALID_DATE")
        if len(dates) == 1:
            value.as_of = dates[0]
        elif len(dates) == 2 and re.search(r"~|부터|까지", text):
            if dates[0] > dates[1]:
                value.ambiguities.append("INVALID_PERIOD")
            else:
                value.period = tuple(dates)
        elif len(dates) > 1:
            value.ambiguities.append("AMBIGUOUS_DATE")
        has_domain = bool(value.organizations or BUSINESS.search(text) or value.filters)
        value.scope_decision = "ERP_CANDIDATE" if has_domain else "UNRECOGNIZED"
        if self.model is not None and has_domain:
            try:
                predicted = self.model.predict([text])
                if len(predicted) != 1 or not isinstance(predicted[0], str) or predicted[0] not in INTENT_LABELS:
                    raise ValueError("Classifier returned an unknown intent")
                value.first_intent = predicted[0]
            except Exception:
                value.parse_status = "IN_DOMAIN_UNSUPPORTED"
                value.hold_reasons = ["MODEL_ERROR", "TOOL_UNAVAILABLE"]
                return value
        final, objects, operations, reason = second_stage(text, value.first_intent)
        # Align explicit employee slot operations with the frozen legacy parser.
        # No operation is invented, and analysis/average precedence is retained.
        if (reason in {"NO_EVIDENCE", "UNRESOLVED_COUNT"}
                and "EMPLOYEE" in objects and len(value.operations) == 1
                and value.operations[0] in {"COUNT", "LIST"}):
            final = {"COUNT": "EMP_COUNT", "LIST": "EMP_LIST"}[value.operations[0]]
            reason = "EXPLICIT_EMPLOYEE_OPERATION"
        # A known/ambiguous organization without an employee/metric target is itself the LIST target.
        if (value.organizations and value.operations == ["LIST"]
                and objects.issubset({"DEPARTMENT"})):
            final, objects, reason = "DEPT_LIST", objects | {"DEPARTMENT"}, "LIST_ORGANIZATION"
        # Resolve explicit lookup syntax, never employee identity or authorization.
        codes = list(dict.fromkeys(m.group(0).upper() for m in re.finditer(r"(?<![A-Za-z0-9_-])SYN-E\d+(?![A-Za-z0-9_-])", text, re.I)))
        malformed = re.search(r"SYN-[A-Za-z0-9_-]+", text, re.I) if not codes else None
        person_ref = bool(re.search(r"(?:이|그|해당)\s*직원", text))
        org_ref = bool(re.search(r"(?:이|그|해당)\s*(?:부서|조직)", text))
        report = re.search(r"(?:직원(?:들)?|인원)(?:\s+[^,]+?)?\s*(?:상세\s*)?(?:정보|종합\s*보고|보고서)", text)
        roster = bool(re.search(r"직원(?:들)?\s*(?:명단|목록|리스트)", text))
        evaluation = bool(re.search(r"평가|추세", text))
        body = DATE_PATTERN.sub("", text)
        for entity in value.organizations:
            body = body.replace(entity.text, "")
        bare_org = bool(value.organizations and not expected and not body.strip(" 의기준,?."))
        explicit_count = bool(re.search(r"인원\s*수|직원\s*수|몇\s*명", text))
        lookup = not value.measures and not explicit_count
        # Only a department performance report: explicit operations/person targets
        # keep their existing precedence regardless of the classifier's proposal.
        salary_body = re.sub(r"(?<!\d)\d{4}\s*년", "", body)
        if (not value.organizations and not (codes or malformed or person_ref or org_ref or value.filters)
                and re.fullmatch(r"\s*(?:기준\s*)?(?:전체\s*)?부서(?:별|의)?\s*(?:평균\s*(?:계약\s*)?(?:기본\s*)?연봉|연봉\s*평균)(?:을|를|은|는)?\s*(?:비교\s*해\s*줘|비교|보여\s*줘|알려\s*줘)?[?.!\s]*", salary_body)):
            final, objects, reason = "DEPT_SALARY_AVG", {"DEPARTMENT", "SALARY"}, "DEPARTMENT_CONTRACT_SALARY"
            value.operations, value.measures = ["AVERAGE"], ["ANNUAL_BASE"]
            value.pay_basis, value.period = None, None
            years = re.findall(r"(?<!\d)(\d{4})\s*년", text)
            if len(set(years)) == 1 and value.as_of is None:
                value.as_of = f"{years[0]}-12-31"
        elif (explicit_count and re.fullmatch(
                r"\s*(?:기준\s*)?부서\s*별\s*(?:직원\s*수|인원\s*수|몇\s*명)(?:를|을|는|은)?\s*"
                r"(?:(?:표|목록)(?:로|으로)?\s*)?(?:보여\s*줘|알려\s*줘|보여\s*주세요|알려\s*주세요)?[?.!\s]*", body)
                and not value.organizations
                and not (codes or malformed or person_ref or org_ref or value.filters)
                and set(value.operations).issubset({"COUNT", "LIST"})
                and objects.issubset({"EMPLOYEE", "DEPARTMENT"})
                and (not value.measures or value.measures == ["HEADCOUNT"])):
            final, objects, reason = "DEPT_HEADCOUNT", {"DEPARTMENT", "EMPLOYEE"}, "DEPARTMENT_HEADCOUNT"
            value.operations, value.measures = ["COUNT"], ["HEADCOUNT"]
        elif (lookup and not value.operations
                and not (codes or malformed or person_ref or report or roster)
                and objects.issubset({"DEPARTMENT", "PERFORMANCE"})
                and (value.organizations or org_ref) and re.search(r"성과|실적", text)):
            final, objects, reason = "DEPT_PERFORMANCE", {"DEPARTMENT"}, "ORGANIZATION_PERFORMANCE"
            value.operations, value.measures = ["LIST"], []
            value.employee_query = "@CURRENT" if org_ref else ""
            years = re.findall(r"(?<!\d)(\d{4})년(?!\s*\d+월)", text)
            if len(set(years)) == 1 and not value.period:
                year = int(years[0])
                if 1 <= year < 9999:
                    value.period = (f"{year:04d}-01-01", f"{year+1:04d}-01-01")
        elif lookup and (value.organizations or org_ref) and re.search(r"평가.*(?:통계|집계|평균)", text):
            final, objects, reason = "DEPT_STATS", {"DEPARTMENT"}, "ORGANIZATION_EVALUATION"
            value.operations = ["LIST"]
            value.employee_query = "@CURRENT" if org_ref else ""
        elif lookup and (report or roster or codes or malformed or person_ref):
            if codes:
                query = codes[0]
            elif malformed:
                query = malformed.group(0)  # An unknown identifier must never become an empty query.
            elif person_ref:
                query = "@CURRENT"
            else:
                after = re.search(r"직원\s+([가-힣A-Za-z][가-힣A-Za-z0-9_-]*?)(?:의)?\s*(?:상세\s*)?(?:정보|평가|보고|추세)", body)
                if after and after.group(1) in {"상세", "정보", "명단", "목록", "평가", "추세"}:
                    after = None
                marker = re.search(r"직원(?:들)?|인원", body)
                query = after.group(1) if after else (body[:marker.start()].strip(" ,") if marker else "")
                query = re.sub(r"^(?:(?:기준|부서(?:의)?|소속|의)\s*)+", "", query).strip()
            if not query and not roster and not re.fullmatch(r"\s*(?:기준\s*)?(?:부서(?:의)?\s*)?(?:직원(?:들)?|인원)\s*(?:상세\s*)?(?:정보|종합\s*보고|보고서)(?:를|을)?(?:\s*(?:보여\s*줘|보여주세요|알려\s*줘|조회해줘))?[.?,\s]*", body):
                query = body.strip() or "__UNRESOLVED_EMPLOYEE__"
            if len(codes) > 1:
                value.ambiguities.append("MULTIPLE_EMPLOYEES")
            value.employee_query = query
            final, objects, reason = ("EMP_TREND" if evaluation and re.search(r"추세", text) else "EMP_LIST" if roster else "EMP_REPORT"), {"EMPLOYEE"}, "EMPLOYEE_LOOKUP"
            value.operations, value.measures = ["LIST"], []
            value.scope_decision = "ERP_CANDIDATE"
            has_domain = True
        elif bare_org:
            final, objects, reason = "DEPT_LIST", {"DEPARTMENT"}, "ORGANIZATION_LOOKUP"
            value.operations = ["LIST"]
        value.intent_candidate, value.legacy_objects = final, sorted(objects)
        value.legacy_operations, value.legacy_reason = operations, reason
        if self.model is not None and has_domain and not expected and not value.operations:
            suggested = {"EMP_COUNT": "COUNT", "EMP_LIST": "LIST"}.get(final)
            if suggested and (value.organizations or "EMPLOYEE" in objects):
                # A classifier proposal requires explicit confirmation, never a silent slot default.
                value.evidence['model_operation_candidate'] = suggested
        value.targets = sorted(set(objects) | ({"SALARY"} if value.pay_basis else set()) | ({"COMPANY"} if value.scope == "COMPANY" else set()))
        if value.organizations:
            value.targets = sorted(set(value.targets) | {"ORGANIZATION"})
        if value.targets or value.operations:
            value.module_candidates = ["EMP", "EMP3"]
        for name in ("operations", "filters", "organizations", "scope", "as_of", "period", "measures", "pay_basis", "employee_query", "intent_candidate"):
            if getattr(value, name):
                value.evidence[name] = {"origin": "EXPLICIT", "turn_id": turn_id, "text": text}
        if value.organizations and any(o.status != "EXACT" for o in value.organizations):
            value.evidence['organizations']['origin'] = "CANDIDATE"
        if (self.default_as_of is not None and value.intent_candidate == "DEPT_SALARY_AVG"
                and value.as_of is None and not value.ambiguities and not expected):
            value.as_of = self.default_as_of.isoformat()
            value.evidence["as_of"] = {"origin": "SCREEN_DEFAULT", "turn_id": turn_id}
        # Screen context is a default only, never an explicit/relative date override.
        if (self.default_as_of is not None and value.intent_candidate in {"EMP_COUNT", "DEPT_HEADCOUNT"}
                and value.operations == ["COUNT"] and value.as_of is None
                and value.period is None and not value.ambiguities and not expected
                and not re.search(r"\d{4}\s*년|올해|금년|작년|지난해|기간", text)):
            value.as_of = self.default_as_of.isoformat()
            value.evidence["as_of"] = {"origin": "SCREEN_DEFAULT", "turn_id": turn_id}
        refresh(value)
        if not has_domain and not expected:
            value.parse_status = "TARGET_UNRESOLVED"
            value.hold_reasons.append("ENTITY_UNRESOLVED")
        return value

"""Bounded internal interpretation adapter. No ERP access or execution permission.

Java owns the session, revision and authorized organization snapshot. Replaying
its bounded transcript reuses Dialogue transitions/budget without Python sessions.
Only the trusted local FastAPI process invokes this entry point, never a shell.
"""
from datetime import date
import json
import re
import sys

from dialogue import Dialogue
from model_store import load_model
from nlu import Nlu, Organization


def interpret(request, model):
    if set(request) != {"requestId", "dataset", "businessDate", "candidateVersion", "organizations", "messages"}:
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
                           allowed_orgs=[Organization(o["id"], o["name"], dataset) for o in orgs],
                           candidate_version=request["candidateVersion"], model=model))
    for i, message in enumerate(messages):
        if not isinstance(message, str) or not 1 <= len(message.strip()) <= 1000:
            raise ValueError("Invalid message")
        reply = dialogue.reply(message, turn_id=f"java-{i}")
    value = reply.interpretation
    # Restrict this adapter, not the underlying research NLU, to direct headcount.
    unsupported = bool(re.search(r"하위|FTE|환산|겸직|하위포함", (value.text if value else "") + " " + messages[-1], re.I))
    status = reply.status
    if value and (unsupported or len(value.organizations) > 1 or value.filters or value.period
                  or any(op != "COUNT" for op in value.operations)
                  or any(measure != "HEADCOUNT" for measure in value.measures)):
        status = "UNSUPPORTED"
    return {
        "apiVersion": 1, "requestId": request["requestId"], "dataset": dataset,
        "message": "직접 주 소속 HEADCOUNT만 지원합니다." if status == "UNSUPPORTED" else reply.message[:2000],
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


def main():
    try:
        raw = sys.stdin.buffer.read(65_537)
        if len(raw) > 65_536:
            raise ValueError("Input limit")
        result = interpret(json.loads(raw.decode("utf-8")), load_model())
        print(json.dumps(result, ensure_ascii=True))
        return 0
    except Exception:
        # No traceback, credentials, original question or arbitrary model output.
        print('{"code":"INTERPRETATION_UNAVAILABLE"}')
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

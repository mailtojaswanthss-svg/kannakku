"""Opt-in live text benchmark. No participant or microphone data.

Set KANNAKKU_LIVE_SARVAM=1 and SARVAM_API_KEY; python -m experiments.evaluate_orchestration
prints JSON lines. Review responses alongside automatic scores, especially clarification quality.
"""
import json
import os
import time
from pathlib import Path
from unittest.mock import patch

import app
from kannakku import navigation, sarvam
from kannakku.notebook import empty, take_turn

PROBLEM = "4x+6=30"
RIGHT = [PROBLEM, "4x=24", "x=6"]
WRONG = [PROBLEM, "4x=36", "x=9"]


def cases():
    for line in Path(__file__).with_name("orchestration_holdout.txt").read_text(encoding="utf-8-sig").splitlines():
        if not line or line.startswith("#"):
            continue
        if line.startswith("["):
            kind = line[1:-1]
        else:
            expected, _, words = line.partition("|")
            yield kind, expected if words else "", words or expected


def fixture(kind, language):
    state, lesson, recent = empty(), None, []
    lines = [PROBLEM]
    if kind in ("read", "read_all", "check"):
        lines = RIGHT
    elif kind in ("why", "again"):
        lines = WRONG
    elif kind in ("record", "partial", "ambiguous", "navigation"):
        lines = []
    for line in lines + (["why"] if kind == "again" else []):
        result = take_turn(line, state, language=language)
        state, lesson = result["notebook"], result.get("topic")
        recent.append({"action": result["action"], "lesson": lesson})
    return {"language": language, "recent": json.dumps(recent), "topic": json.dumps(lesson), "notebook": json.dumps(state)}


def grade(kind, expected, before, result):
    if not result.get("notebook"):
        return False
    state = result["notebook"]
    action, lesson = result["action"], result.get("topic") or {}
    lines, pending = state["lines"], state["pending"] or {}
    same = before["lines"] == lines
    if kind in ("new_equation", "record", "edit"):
        proposal = pending.get("proposal") or (lines[-1]["meaning"] if lines else {})
        equation = proposal.get("left", "") + "=" + proposal.get("right", "")
        if pending:
            allowed = {"record": {"new", "add"}, "edit": {"edit"}, "new_equation": {"new"}}[kind]
            return same and pending.get("confirm") in allowed and equation == expected
        return len(lines) == 1 and equation == expected and action == ("edit" if kind == "edit" else "add")
    if kind == "new":
        return (same and action == "ask" and not pending.get("proposal") and not pending.get("line")
                and not pending.get("options") and pending.get("replace_id") is None) or action in ("new", "practice")
    if not same:
        return False
    if kind == "ambiguous":
        return action == "ask" and len(pending.get("options", [])) == 2
    if pending:
        return False
    text = " ".join(p["text"] for p in result["say"])
    maths = [p["maths"] for p in result["say"] if "maths" in p]
    if kind == "read":
        return maths == RIGHT[int(expected)-1].split("=")
    if kind == "read_all":
        return maths == [side for row in RIGHT for side in row.split("=")]
    if kind == "check":
        if action != "check" or not result["say"]:
            return False
        verdict = take_turn("check", before, language=result["say"][0]["language"])
        return text == " ".join(p["text"] for p in verdict["say"])
    if kind == "why":
        return lesson.get("topic") == "mistake" and lesson.get("line") == 2
    if kind == "again":
        return lesson.get("times") == 2 and lesson.get("topic") == "mistake"
    if kind in ("concept", "hint"):
        return lesson.get("topic") == (expected or "hint")
    if kind == "partial":
        return "equal" in text.lower() or "சமம்" in text or "ஈக்குவல்" in text
    return kind == "domain" and action == "refuse"


def main():
    if os.getenv("KANNAKKU_LIVE_SARVAM") != "1" or not os.getenv("SARVAM_API_KEY"):
        raise SystemExit("Requires live opt-in and configured credentials.")
    client = app.app.test_client()
    calls, plans = [], []
    post, classify = sarvam._post, sarvam.student_intent

    def tracked(*args, **kwargs):
        calls.append(kwargs.get("json", {}).get("model", "other"))
        return post(*args, **kwargs)

    def trace(*args):
        plan = classify(*args)
        plans.append(plan["intent"])
        return plan

    with patch.object(sarvam, "_post", tracked), patch.object(sarvam, "student_intent", trace):
        for number, (kind, expected, words) in enumerate(cases(), 1):
            language = "ta-IN" if any("\u0b80" <= c <= "\u0bff" for c in words) else "en-IN"
            data = fixture(kind, language)
            calls.clear()
            plans.clear()
            start = time.perf_counter()
            if kind == "navigation":
                reply = navigation.navigate(words, "home", [], lambda: app.budget.spend("127.0.0.1", app.RUPEES_PER_COMMAND))
                ok, action = reply == expected, "navigate"
            else:
                result = client.post("/api/turn", data=dict(data, text=words)).get_json()
                action = result.get("action", "error")
                reply = " ".join(p["text"] for p in result.get("say", []))
                ok = grade(kind, expected, json.loads(data["notebook"]), result)
            print(json.dumps([number, kind, ok, round(time.perf_counter()-start, 3), calls, plans, action, reply],
                             ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()

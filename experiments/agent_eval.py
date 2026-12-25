"""Opt-in evaluation of synthetic typed questions against local Flask and real provider APIs.

python -m experiments.agent_eval --live
No credentials or personal data in the fixtures. No recording or model training.
"""
import argparse
import json
import statistics
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from experiments.dialogue_eval import Session
from kannakku.notebook import take_turn

BOOKS = {"none": [], "ok": ["2x+5=15", "2x=10"], "bad": ["2x+5=15", "2x=20"],
         "full": ["2x+5=15", "2x=10", "x=5"]}
FIXTURES = Path(__file__).with_name("agent_holdout.json")


def trial(case):
    index, (kind, language, turns) = case
    session = Session(language)
    for text in BOOKS[kind]:
        session.book = take_turn(text, session.book)["notebook"]
    original = session.book["lines"]
    rows = []
    for position, (expected, question) in enumerate(turns, 1):
        response, elapsed = session.send(question)
        action = response["action"]
        actual = response.get("topic", action)
        if actual in ("unclear", "refuse"):
            actual = "reject"
        texts = [part["text"] for part in response["say"]]
        changed = original != session.book["lines"]
        # A walkthrough needs to read every row in these whole-book and 1..3 cases.
        if actual == "walk" and sum(p["side"] == "left" for p in response["say"]) != len(original):
            actual = "partial"
        rows.append({"id": f"{index}.{position}", "expected": expected, "actual": actual,
                     "success": expected == actual and not changed, "seconds": round(elapsed, 3),
                     "generated": bool(response.get("generated")), "changed": changed,
                     "text": " ".join(texts)})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", required=True)
    parser.add_argument("--details", action="store_true")
    parser.add_argument("--blind", action="store_true", help="Separate 105B-authored question set")
    parser.add_argument("--final", action="store_true", help="Fresh deduplicated evaluation after freeze")
    args = parser.parse_args()
    path = FIXTURES.with_name("agent_blind.json") if args.blind else FIXTURES
    if args.final:
        path = FIXTURES.with_name("agent_final.json")
    scripts = json.loads(path.read_text(encoding="utf8"))
    with ThreadPoolExecutor(3) as pool:
        rows = [row for results in pool.map(trial, enumerate(scripts, 1)) for row in results]
    for r in rows:
        if args.details:
            print(json.dumps(r, ensure_ascii=False))
        elif not r["success"]:
            print(r["id"], r["expected"], r["actual"])
    print("routes", sum(r["success"] for r in rows), "/", len(rows))
    print("generated", sum(r["generated"] for r in rows), "changed", sum(r["changed"] for r in rows))
    print("false rejections", sum(r["actual"] == "reject" != r["expected"] for r in rows))
    print("negative controls", Counter(r["actual"] for r in rows if r["expected"] == "reject"))
    for label, group in [("all", rows), ("generated", [r for r in rows if r["generated"]])]:
        times = sorted(r["seconds"] for r in group)
        if times:
            print(label, "median", statistics.median(times), "p95", times[int(0.95 * len(times))])


if __name__ == "__main__":
    main()

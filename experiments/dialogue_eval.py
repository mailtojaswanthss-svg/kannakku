"""Run with python -m experiments.dialogue_eval [--live] [--speech].
Synthetic scripts. Live mode spends credits on routing. Speech also pays for Bulbul and Saaras.
"""
import argparse
import io
import json
import statistics
import time
from pathlib import Path
from unittest.mock import patch

import app as web
from kannakku import sarvam
from kannakku.notebook import empty

CASES = json.loads(Path(__file__).with_name("dialogue_cases.json").read_text(encoding="utf8"))


class Session:
    def __init__(self, language):
        self.language = language
        self.client = web.app.test_client()
        self.book = empty()
        self.token = ""

    def send(self, question, speech=False):
        data = dict(language=self.language, dialogue=self.token, notebook=json.dumps(self.book))
        if speech:
            data["audio"] = io.BytesIO(sarvam.speak(question, self.language)), "synthetic.wav"
        else:
            data["text"] = question
        start = time.perf_counter()
        response = self.client.post("/api/turn", data=data)
        elapsed = time.perf_counter() - start
        if response.status_code != 200:
            raise RuntimeError(response.status_code)
        result = response.get_json()
        self.book = result["notebook"]
        self.token = result["dialogue"]
        return result, elapsed


def evaluate(speech=False, cases=CASES):
    times, errors = [], []
    for index, script in enumerate(cases):
        session = Session("ta-IN" if index in (2, 3) else "en-IN")
        for text, expected in script:
            before = session.book["lines"]
            result, elapsed = session.send(text, speech)
            times.append(elapsed)
            actual = result.get("topic", result["action"])
            if actual == "scale":
                actual = "balance"  # more specific multiplicative balance explanation
            if actual == "confirm" and not any(p.get("maths") for p in result["say"]):
                actual = "example offer"
            if expected.endswith("?"):
                if actual == "confirm" and before == session.book["lines"]:
                    result, elapsed = session.send("yes")
                    actual = result["action"] + "?"
                    times[-1] += elapsed
            elif expected not in ("add", "undo", "edit") and before != session.book["lines"]:
                actual = "unexpected change"
            if actual != expected:
                errors.append((index, text, expected, actual))
                print("miss", errors[-1])
    print("routing", len(times) - len(errors), "/", len(times),
          "median seconds", round(statistics.median(times), 3),
          "p95", round(sorted(times)[int(0.95 * len(times))], 3))
    return errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--speech", action="store_true")
    parser.add_argument("--extra", action="store_true", help="Separate paraphrase set")
    parser.add_argument("--validation", action="store_true", help="New prompts after initial development")
    args = parser.parse_args()
    cases = json.loads(Path(__file__).with_name("dialogue_extra.json").read_text(encoding="utf8")) if args.extra else CASES
    if args.validation:
        cases = json.loads(Path(__file__).with_name("dialogue_validation.json").read_text(encoding="utf8"))
    if args.speech and not args.live:
        parser.error("--speech requires --live")
    if args.live:
        evaluate(args.speech, cases)
    else:
        with patch.object(sarvam, "_post", side_effect=sarvam.SarvamError("offline")):
            evaluate(cases=cases)

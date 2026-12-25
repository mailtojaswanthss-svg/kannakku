"""Opt-in synthetic Sarvam loop. No recordings, no human participants.
Run python -m experiments.dialogue_speech --live. Uses paid API calls.
"""
import argparse
import statistics
import time

from experiments.dialogue_eval import Session
from kannakku import sarvam

SCRIPTS = {
    "en-IN": [
        ("Two x plus five equals fifteen.", "confirm"),
        ("Two x equals twenty.", "confirm"),
        ("What mistake did I make?", "mistake"),
        ("Can you explain that differently?", "mistake"),
        ("Why should I subtract instead of add?", "inverse"),
        ("Edit line two, two x equals ten.", "confirm"),
        ("What does coefficient mean?", "coefficient"),
        ("Help me.", "coefficient"),
        ("I don't understand.", "coefficient"),
    ],
    "ta-IN": [
        ("டூ எக்ஸ் பிளஸ் ஃபைவ் ஈக்வல்ஸ் ஃபிஃப்டீன்.", "confirm"),
        ("டூ எக்ஸ் ஈக்வல்ஸ் டுவென்டி.", "confirm"),
        ("நான் என்ன தப்பு பண்ணினேன்?", "mistake"),
        ("வேற மாதிரி சொல்லுங்க.", "mistake"),
        ("ஏன் கூட்டாமல் கழிக்க வேண்டும்?", "inverse"),
        ("coefficient na enna?", "coefficient"),
        ("எனக்கு புரியவில்லை.", "coefficient"),
        ("கொஞ்சம் help பண்ணுங்க.", "coefficient"),
    ],
}


def run():
    times, first = [], []
    hits = 0
    for language, script in SCRIPTS.items():
        session = Session(language)
        for text, expected in script:
            before = session.book["lines"]
            result, elapsed = session.send(text, speech=True)
            times.append(elapsed)
            route = result.get("topic", result["action"])
            sides = [p["maths"] for p in result["say"] if "maths" in p]
            hits += route == expected and before == session.book["lines"] and (route != "confirm" or bool(sides))
            part = result["say"][0]
            start = time.perf_counter()
            sarvam.speak(part["text"], part["language"])
            first.append(elapsed + time.perf_counter() - start)
            print(result["heard"], route, round(elapsed, 2), round(first[-1], 2),
                  " ".join(p["text"] for p in result["say"])[:130], flush=True)
            if result["action"] == "confirm":
                wanted = ["2x+5", "15"] if not before else ["2x", "10" if text.startswith("Edit") else "20"]
                # No automatic approvals in the product. Simulate a student checking the read-back.
                accept = sides == wanted
                print("preview", sides, "wanted", wanted, "accepted", accept)
                session.send("yes" if accept else "no")
                if not accept and expected == "confirm":
                    correction = ("edit line 2, " if text.startswith("Edit") else "") + "=".join(wanted)
                    proposal, _ = session.send(correction)
                    assert proposal["action"] == "confirm"
                    session.send("yes")
    print("routes", hits, "/", len(times), "median turn, first WAV", statistics.median(times), statistics.median(first))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", required=True, action="store_true")
    parser.parse_args()
    run()

"""Measures the real app: how often it hears an equation right, how it checks steps, and how fast it replies.

1. Make a folder for each person: voices/measure/<name>/
2. Put their clips in it, one equation per clip, with any file name.
3. Add said.txt there, with one row per clip and the equation they really said:
       01: 3x - 4 = 11
       02: (x + 1)/2 = 3
4. Run:  .\\.venv\\Scripts\\python.exe experiments\\measure.py

The numbers go to experiments/RESULTS.md, without names or equations. The clips that failed are listed
in voices/measure/details.csv, which git ignores. Each clip costs less than 1 rupee of credits.
"""

import csv
import json
import logging
import math
import re
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from statistics import median

import requests
from werkzeug.serving import make_server

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import app as web  # noqa: E402
from experiments.saaras_test import LINES  # noqa: E402
from kannakku.limits import Budget  # noqa: E402
from kannakku.parser import parse, read_side  # noqa: E402
from tests.test_checker import RIGHT, WRONG  # noqa: E402

CLIPS = ROOT / "voices" / "measure"
RESULTS = ROOT / "experiments" / "RESULTS.md"
LANGUAGE = "ta-IN"
TARGET_CORRECT = 0.95
TARGET_SECONDS = 3

HEARD, ASKED, REPEAT, WRONG_LINE, FAILED = "right at once", "right after one question", "asked to repeat", "wrong", "service failed"
OUTCOMES = (HEARD, ASKED, REPEAT, WRONG_LINE, FAILED)


# ---------------------------------------------------------------- the clips

def read_equation(text: str) -> dict:
    """Read a typed equation in normal maths order. Raises ValueError."""
    left, right = re.sub(r"\s", "", text).lower().replace("−", "-").replace("×", "*").replace("÷", "/").split("=")
    read_side(left)
    read_side(right)
    return {"left": left, "right": right}


def same(a: dict, b: dict) -> bool:
    return all(read_side(a[side]) == read_side(b[side]) for side in ("left", "right"))


def find_clips(folder: Path) -> list[dict]:
    """Match every row of said.txt with its clip. Stop on any mistake, so no clip is left out quietly."""
    clips = []
    for answers in sorted(folder.glob("*/said.txt")):
        files = {path.stem: path for path in answers.parent.iterdir() if path != answers}
        for number, row in enumerate(answers.read_text(encoding="utf-8-sig").splitlines(), 1):
            if not row.strip():
                continue
            name, _, equation = row.partition(":")
            try:
                clips.append({"person": answers.parent.name, "file": files.pop(name.strip()), "truth": read_equation(equation)})
            except KeyError:
                sys.exit(f"{answers}, row {number}: there is no clip called {name.strip()}, or it is listed twice.")
            except ValueError:
                sys.exit(f"{answers}, row {number}: write it like  01: (x + 1)/2 = 3")
        if files:
            sys.exit(f"{answers}: these clips have no row: {', '.join(sorted(files))}")
    missing = [path.name for path in folder.glob("*") if path.is_dir() and not (path / "said.txt").exists()]
    if missing:
        sys.exit(f"These folders have no said.txt: {', '.join(missing)}")
    return clips


def is_new(truth: dict) -> bool:
    """We built the parser with the 10 test lines, so they must not count in the main score."""
    return not any(same(truth, option) for said, _ in LINES.values() for option in parse(said))


# ---------------------------------------------------------------- talking to the real app

class App:
    """Runs the real app on this computer and times each part of it."""

    def __enter__(self):
        logging.getLogger("werkzeug").setLevel(logging.ERROR)
        self.old = web.budget, web.sarvam.transcribe, web.sarvam.speak
        web.budget = Budget(math.inf, math.inf)
        self.times: dict[str, float] = {}
        web.sarvam.transcribe = self.timed(self.old[1], lambda *_: "saaras")
        web.sarvam.speak = self.timed(self.old[2], lambda text, *_: text)
        self.server = make_server("127.0.0.1", 0, web.app, threaded=True)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *_):
        self.server.shutdown()
        web.budget, web.sarvam.transcribe, web.sarvam.speak = self.old

    def timed(self, call, name):
        def run(*args):
            start = time.perf_counter()
            try:
                return call(*args)
            finally:
                self.times[name(*args)] = time.perf_counter() - start
        return run

    def turn(self, book: dict | None = None, text: str | None = None, clip: Path | None = None) -> dict:
        form = {"notebook": (None, json.dumps(book or {"lines": [], "pending": None, "history": []})),
                "language": (None, LANGUAGE)}
        if clip:
            form["audio"] = ("clip", clip.read_bytes())
        else:
            form["text"] = (None, text)
        return requests.post(f"{self.url}/api/turn", files=form, timeout=90).json()

    def speak(self, part: dict) -> bool:
        body = {"text": part["text"], "language": part["language"]}
        return requests.post(f"{self.url}/api/speak", json=body, timeout=90).ok

    def add(self, text: str, book: dict | None = None) -> dict:
        """Type an equation, and answer "Did you mean" with the meaning in normal maths order."""
        return self.settle(self.turn(book, text=text), read_equation(text))

    def settle(self, reply: dict, truth: dict) -> dict:
        """If the app asked which meaning, answer like a student who knows what they said."""
        if reply.get("action") == "ask":
            for word, option in zip(("first", "second"), reply["notebook"]["pending"]["options"]):
                if same(option, truth):
                    return self.turn(reply["notebook"], text=word)
        return reply


def try_clip(app: App, clip: dict) -> dict:
    """Send one clip, get the first sound back, and score the proposed equation before confirmation."""
    app.times.clear()
    start = time.perf_counter()
    reply = app.turn(clip=clip["file"])
    with ThreadPoolExecutor(8) as pool:  # the page will also ask for all the parts together
        sounds = [pool.submit(app.speak, part) for part in reply["say"]]
        spoken = sounds[0].result()
        total = time.perf_counter() - start
    saaras, bulbul = app.times.get("saaras", 0), app.times.get(reply["say"][0]["text"], 0)
    result = {**clip, "heard": reply.get("heard", ""), "seconds": None}
    if reply["error"] or not spoken:
        return {**result, "outcome": FAILED}
    result["seconds"] = {"total": total, "Saaras": saaras, "our code": total - saaras - bulbul, "Bulbul": bulbul}
    if reply["action"] == "confirm":
        sides = [part["maths"] for part in reply["say"] if "maths" in part]
        if len(sides) != 2:
            return {**result, "outcome": REPEAT}
        proposed = dict(left=sides[0], right=sides[1])
        return {**result, "outcome": HEARD if same(proposed, clip["truth"]) else WRONG_LINE}
    lines = app.settle(reply, clip["truth"])["notebook"]["lines"]
    if not lines:
        return {**result, "outcome": REPEAT}
    if not same(lines[0]["meaning"], clip["truth"]):
        return {**result, "outcome": WRONG_LINE}
    return {**result, "outcome": HEARD if reply["action"] == "add" else ASKED}


def try_steps(app: App, steps: list) -> Counter:
    """Type a question and one step into the app, and count what it says about the step."""
    said = Counter()
    for (p, q, r, t), (p2, q2, r2, t2) in steps:
        book = app.add(f"{_side(p, q)} = {_side(r, t)}")["notebook"]
        lines = app.add(f"{_side(p2, q2)} = {_side(r2, t2)}", book)["notebook"]["lines"]
        said[lines[1]["status"] if len(lines) == 2 else "not understood"] += 1
    return said


def _side(p: int, q: int) -> str:
    """5, 3 gives 5x + 3, and 0, -4 gives -4."""
    x = {0: "", 1: "x", -1: "-x"}.get(p, f"{p}x")
    if not x:
        return str(q)
    return x if q == 0 else f"{x} {'+' if q > 0 else '-'} {abs(q)}"


# ---------------------------------------------------------------- the report

def likely_range(right: int, total: int) -> tuple[float, float]:
    """The 95% range (Wilson). With few clips it is wide, which is honest."""
    z, share = 1.96, right / total
    middle, spread = share + z * z / (2 * total), z * math.sqrt(share * (1 - share) / total + z * z / (4 * total * total))
    return (middle - spread) / (1 + z * z / total), (middle + spread) / (1 + z * z / total)


def _met(met: bool) -> str:
    return "Target met" if met else "**TARGET MISSED**"


def say_clips(title: str, results: list[dict], has_target: bool) -> list[str]:
    counts = Counter(r["outcome"] for r in results)
    scored = len(results) - counts[FAILED]
    lines = [f"## {title}", ""]
    if not scored:
        return [*lines, "**Not measured yet.** There are no clips.", ""]
    right = counts[HEARD] + counts[ASKED]
    low, high = likely_range(right, scored)
    people = len({r["person"] for r in results})
    lines += [f"**{right} of {scored} equations right ({right / scored:.0%})**, from {people} "
              f"{'person' if people == 1 else 'people'}. The real score is probably between {low:.0%} and {high:.0%}.", ""]
    if has_target:
        lines += [f"{_met(right / scored >= TARGET_CORRECT)}: {TARGET_CORRECT:.0%} right.", ""]
    lines += ["| What happened | Clips |", "|---|---|", *(f"| {name.capitalize()} | {counts[name]} |" for name in OUTCOMES), ""]
    tamil = [r for r in results if r["outcome"] != FAILED and re.search("[\u0B80-\u0BFF]", r["heard"])]
    if tamil:
        ok = sum(r["outcome"] in (HEARD, ASKED) for r in tamil)
        lines += [f"In the {len(tamil)} clips where Tamil words were heard, {ok} were right.", ""]
    return lines


def say_steps(right: Counter, wrong: Counter) -> list[str]:
    total_right, total_wrong = right.total(), wrong.total()
    return ["## Checking steps", "", "Typed into the real app. These are made-up questions, not students' work.", "",
            f"- Wrong steps called ok: **{wrong['ok']} of {total_wrong}**. {_met(wrong['ok'] == 0)}: 0.",
            f"- Right steps called wrong: **{right['check']} of {total_right}**.",
            f"- Steps the app could not judge: {total_right + total_wrong - sum(c['ok'] + c['check'] for c in (right, wrong))} "
            f"of {total_right + total_wrong}.", ""]


def say_times(results: list[dict]) -> list[str]:
    times = [r["seconds"] for r in results if r["seconds"]]
    lines = ["## Speed", ""]
    if not times:
        return [*lines, "**Not measured yet.** There are no clips.", ""]
    totals = [t["total"] for t in times]
    parts = {name: median(t[name] for t in times) for name in ("Saaras", "our code", "Bulbul")}
    return [*lines, f"From sending the clip to having the first sound, {len(times)} clips: "
            f"middle **{median(totals):.1f} s**, slowest **{max(totals):.1f} s**. "
            f"{_met(max(totals) < TARGET_SECONDS)}: under {TARGET_SECONDS} s.", "",
            "| Part | Middle time |", "|---|---|", *(f"| {name} | {value:.2f} s |" for name, value in parts.items()), "",
            f"Slowest part: {max(parts, key=parts.get)}.", "",
            "The app ran on our laptop. A phone and a web host will add time that is not counted here.", ""]


def report(results: list[dict], right: Counter, wrong: Counter) -> str:
    new, old = [r for r in results if is_new(r["truth"])], [r for r in results if not is_new(r["truth"])]
    return "\n".join([
        "# Results", "", f"Measured on {date.today():%d %B %Y} by `experiments/measure.py`. Do not edit the numbers by hand.", "",
        *say_clips("New equations", new, has_target=True),
        "Right means the app saved the equation the person wrote down. If it asked \"Did you mean\", we answered for them.", "",
        *say_clips("The 10 test lines", old, has_target=False),
        "We built the parser with these lines, so this score is easier. Do not use it as our accuracy.", "",
        *say_steps(right, wrong), *say_times(results)])


def save_details(path: Path, results: list[dict]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["person", "clip", "said", "heard", "outcome"])
        for r in results:
            if r["outcome"] not in (HEARD, ASKED):
                writer.writerow([r["person"], r["file"].name, f"{r['truth']['left']} = {r['truth']['right']}", r["heard"], r["outcome"]])


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    CLIPS.mkdir(parents=True, exist_ok=True)
    clips = find_clips(CLIPS)
    print(f"{len(clips)} clips found.")
    with App() as app:
        results = [try_clip(app, clip) for clip in clips]
        text = report(results, try_steps(app, RIGHT), try_steps(app, WRONG))
    save_details(CLIPS / "details.csv", results)
    RESULTS.write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()

"""Can Saaras hear our maths? Sends the 10 test lines to Saaras and lets a person score them.

Put clips in recordings/<name>/01.m4a to 10.m4a, then run:
    .\\.venv\\Scripts\\python.exe experiments\\saaras_test.py

Results are saved in experiments/results.csv, which git ignores. It is safe to run again:
finished clips are not sent twice, and your marks are kept.
"""

import csv
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
RECORDINGS = ROOT / "recordings"
RESULTS = ROOT / "experiments" / "results.csv"

URL = "https://api.sarvam.ai/speech-to-text"
MODEL = "saaras:v4"
MODES = ("verbatim", "codemix")
LANGUAGE = "ta-IN"  # with "unknown", Saaras once wrote a Tamil clip in Telugu script
KEYTERMS = ["x", "plus", "minus", "equals", "into", "by", "whole by",
            "கூட", "கூட்டினா", "இருந்து", "கழிச்சா"]
FILE_TYPE = "application/octet-stream"  # required; Saaras then works out the audio format itself
TIMEOUT_SECONDS = 20
RETRY_WAITS = (1, 3)  # seconds before the first and second retry

LINES = {  # number: (what to say, what it should mean)
    1: ("Two x plus five equals fifteen", "2x+5=15"),
    2: ("Three x minus four equals eleven", "3x-4=11"),
    3: ("Five x plus three equals two x plus twenty-four", "5x+3=2x+24"),
    4: ("Minus two x equals eight", "-2x=8"),
    5: ("x by four equals minus three", "x/4=-3"),
    6: ("x plus one, whole by two, equals three", "(x+1)/2=3"),
    7: ("x plus one by two equals three", "two meanings, only the words matter"),
    8: ("Two into x plus three equals ten", "two meanings, only the words matter"),
    9: ("Rendu x kooda anju koottina pathinanju", "2x+5=15"),
    10: ("Moonu x-la irundhu naalu kazhicha pathinonnu", "3x-4=11"),
}
FIELDS = ["person", "line", "mode", "said", "heard", "language", "seconds", "usable", "clip"]


def transcribe(clip: Path, mode: str, key: str) -> tuple[str, str, float]:
    """Send one clip to Saaras. Returns the text, the language and the time taken."""
    form = {"model": MODEL, "mode": mode, "language_code": LANGUAGE,
            "keyterms": json.dumps(KEYTERMS, ensure_ascii=False)}
    for wait in (*RETRY_WAITS, None):
        reply = requests.post(URL, headers={"api-subscription-key": key}, data=form,
                              files={"file": (clip.name, clip.read_bytes(), FILE_TYPE)},
                              timeout=TIMEOUT_SECONDS)
        if reply.status_code not in (429, 500, 503) or wait is None:
            break
        time.sleep(wait)
    if reply.status_code in (401, 402, 403):
        sys.exit(f"Sarvam refused the key or the credits are finished (status {reply.status_code}).")
    if not reply.ok:
        raise RuntimeError(f"status {reply.status_code}: {reply.text[:200]}")
    body = reply.json()
    return body["transcript"], body.get("language_code") or "", reply.elapsed.total_seconds()


def find_clips(folder: Path) -> dict[tuple[str, int], Path]:
    """Find recordings/<name>/<01 to 10>.<any audio type>."""
    clips = {}
    for path in sorted(folder.glob("*/*")):
        number = int(path.stem) if path.stem.isdecimal() else 0
        spot = (path.parent.name, number)
        if number not in LINES:
            print(f"Skipped {path.parent.name}/{path.name}: name it 01 to 10.")
        elif spot in clips:
            print(f"Skipped {path.parent.name}/{path.name}: line {number} already has a clip.")
        else:
            clips[spot] = path
    return clips


def load(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def save(path: Path, rows: list[dict]) -> None:
    """Write a new file first, then swap it in, so a crash cannot lose the marks."""
    draft = path.with_name("draft." + path.name)
    with draft.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    draft.replace(path)


def send_new_clips(clips: dict, rows: list[dict], results: Path, key: str) -> list[dict]:
    """Send only clips we have no result for. A clip that was recorded again is sent again."""
    for (person, line), clip in clips.items():
        clip_id = hashlib.sha256(clip.read_bytes()).hexdigest()[:12]
        for mode in MODES:
            spot = [person, str(line), mode]
            old = [r for r in rows if [r["person"], r["line"], r["mode"]] == spot]
            if old and old[0]["clip"] == clip_id:
                continue
            try:
                heard, language, seconds = transcribe(clip, mode, key)
            except (requests.RequestException, RuntimeError) as error:
                print(f"{person} line {line} {mode}: failed, run again to retry. {error}")
                continue
            rows = [r for r in rows if r not in old]
            rows.append({"person": person, "line": str(line), "mode": mode, "said": LINES[line][0],
                         "heard": heard, "language": language, "seconds": f"{seconds:.2f}",
                         "usable": "", "clip": clip_id})
            save(results, rows)
            print(f"{person} line {line} {mode}: {heard}")
    return rows


def ask_for_marks(rows: list[dict], results: Path) -> None:
    waiting = [r for r in rows if not r["usable"]]
    if not waiting:
        return
    print("\nIs each one usable? Say y only if every number, sign and maths word is right.")
    print("Digits, symbols and Tamil script are all fine. y = yes, n = no, Enter = decide later.")
    for row in waiting:
        print(f"\n{row['person']}, line {row['line']}, {row['mode']}")
        print(f"  Said:   {row['said']}")
        print(f"  Means:  {LINES[int(row['line'])][1]}")
        print(f"  Heard:  {row['heard']}")
        answer = input("  Usable? ").strip().lower()
        if answer in ("y", "n"):
            row["usable"] = answer
            save(results, rows)


def show_score(rows: list[dict]) -> None:
    print("\nScore")
    for mode in MODES:
        marks = [r["usable"] for r in rows if r["mode"] == mode]
        print(f"  {mode}: {marks.count('y')} usable, {marks.count('n')} not usable, "
              f"{marks.count('')} not marked, {len(marks)} clips")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    load_dotenv(ROOT / ".env")
    key = os.getenv("SARVAM_API_KEY", "").strip()
    if not key:
        sys.exit("No key found. Put SARVAM_API_KEY in the .env file.")
    clips = find_clips(RECORDINGS)
    if not clips:
        sys.exit("No clips found. Put them in recordings/<your name>/ as 01 to 10.")
    try:
        rows = send_new_clips(clips, load(RESULTS), RESULTS, key)
        ask_for_marks(rows, RESULTS)
    except PermissionError:
        sys.exit("Cannot save results.csv. Close it in Excel, then run this again.")
    show_score(rows)


if __name__ == "__main__":
    main()

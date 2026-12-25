"""Does Prism understand what a student says they did in a step? Uses credits, less than 3 rupees.

    .venv\\Scripts\\python.exe experiments/measure_moves.py

We wrote the sentences ourselves, before the prompt. They are typed, not spoken.
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from kannakku import sarvam  # noqa: E402

SENTENCES = json.loads((ROOT / "tests/step_sentences.json").read_text(encoding="utf-8"))


def main() -> None:
    with ThreadPoolExecutor(4) as pool:
        got = [move or "none" for move in pool.map(sarvam.choose_move, (heard for *_, heard in SENTENCES))]
    wrong = [(language, heard, want, move) for (language, want, heard), move in zip(SENTENCES, got) if move != want]
    silent = sum(move == "none" for *_, move in wrong)
    print(f"{len(got) - len(wrong)} of {len(got)} right, {len(wrong) - silent} wrong, {silent} \"I didn't get that\"")
    for row in wrong:
        print("  {}: {}: wanted {}, got {}".format(*row))


if __name__ == "__main__":
    main()

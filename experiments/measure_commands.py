"""How well does the app understand unusual commands? Uses credits, less than 5 rupees.

    .venv\\Scripts\\python.exe experiments/measure_commands.py

We wrote these sentences ourselves, after the prompts and the limit were fixed. They are typed, not spoken.
It compares Sarvam 105B alone, as the app did before, with Prism choosing first, as it does now.
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kannakku import sarvam  # noqa: E402
from kannakku.notebook import empty, take_turn  # noqa: E402

NOTHING = (None, None)  # the app should say "I didn't get that"
SENTENCES = [
    ("take me through what I did", ("read_all", None)), ("I lost track, what are my steps", ("read_all", None)),
    ("could I hear my sum from the start", ("read_all", None)), ("naan ezhudhina ellam kaatunga", ("read_all", None)),
    ("என் கணக்கை முழுசா படிச்சு சொல்லுங்க", ("read_all", None)), ("which lines did I save", ("read_all", None)),
    ("how did line two go", ("read_line", 2)), ("I want to hear the third line", ("read_line", 3)),
    ("moonaavadhu line ah konjam vaasinga", ("read_line", 3)), ("முதல் வரியில என்ன இருந்துச்சு", ("read_line", 1)),
    ("what was my first step again", ("read_line", 1)),
    ("I didn't catch that", ("repeat", None)), ("say again please I was not listening", ("repeat", None)),
    ("sorry what", ("repeat", None)), ("too fast, once more", ("repeat", None)),
    ("puriyala, thirumba sollunga", ("repeat", None)), ("என்ன சொன்னீங்க காதுல விழல", ("repeat", None)),
    ("is everything right till now", ("check", None)), ("tell me if I slipped somewhere", ("check", None)),
    ("are my steps correct", ("check", None)), ("ellam correct ah pannirukkena", ("check", None)),
    ("எங்கயாவது தப்பு பண்ணிட்டேனா", ("check", None)), ("do my lines agree with each other", ("check", None)),
    ("line three needs changing", ("edit", 3)), ("I said line two wrongly, I will say it again", ("edit", 2)),
    ("moonaavadhu line ah thiruthanum", ("edit", 3)), ("ரெண்டாவது வரிய மாத்தணும்", ("edit", 2)),
    ("replace the third line", ("edit", 3)),
    ("one second", NOTHING), ("is it lunch time yet", NOTHING), ("I like this app", NOTHING),
    ("this sum is hard", NOTHING), ("let me think about the third line", NOTHING), ("call my brother", NOTHING),
    ("okay okay", NOTHING), ("konjam iru yosikkaren", NOTHING), ("அப்புறம் பாக்கலாம்", NOTHING),
    ("give me a hint", NOTHING), ("should I divide by three now", NOTHING), ("open the window", NOTHING),
    ("I will read it myself", NOTHING), ("the teacher will check it tomorrow", NOTHING),
    ("how many marks is this question", NOTHING), ("don't change anything", NOTHING),
]


def only_105b(heard: str, line_count: int) -> dict | None:
    command = sarvam.interpret_command(heard)
    action, line = command["action"], command["line"]
    if line is not None and line > line_count:
        return None
    if action == "read":
        action = "read_all" if line is None else "read_line"
    return {"action": action, "line": line} if action in ("read_all", "read_line", "repeat", "check", "edit") else None


def ask(read_command, heard: str) -> tuple:
    try:
        command = read_command(heard, 3)
    except sarvam.SarvamError:
        return NOTHING
    return (command["action"], command["line"]) if command else NOTHING


def reaches_ai(heard: str, book: dict) -> bool:
    asked = []
    take_turn(heard, book, None, lambda *words: asked.append(words))
    return bool(asked)


def main() -> None:
    book = empty()
    for line in ("5x + 3 = 2x + 24", "3x = 27", "x = 9"):
        book = take_turn(line, book)["notebook"]
    tried = [(heard, want) for heard, want in SENTENCES if reaches_ai(heard, book)]
    print(f"{len(tried)} of {len(SENTENCES)} sentences reach the AI. Our own rules answer the others, and they are not counted.")
    for name, read_command in (("105B alone", only_105b), ("Prism, then 105B", sarvam.read_command)):
        with ThreadPoolExecutor(4) as pool:
            got = list(pool.map(lambda pair: ask(read_command, pair[0]), tried))
        right = sum(g == want for g, (_, want) in zip(got, tried))
        silent = sum(g != want and g == NOTHING for g, (_, want) in zip(got, tried))
        print(f"\n{name}: {right} right, {len(tried) - right - silent} did the wrong thing, {silent} \"I didn't get that\"")
        for g, (heard, want) in zip(got, tried):
            if g != want:
                print(f"  {heard}: wanted {want}, got {g}")


if __name__ == "__main__":
    main()

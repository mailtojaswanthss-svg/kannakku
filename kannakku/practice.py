"""Makes practice questions, a little harder each time, or more of the kind where the student slipped.

Our own code makes them, so each has one whole-number answer, and they cost nothing.
"""

import random

from kannakku.parser import read_side
from kannakku.slips import amount

LADDER = ("divide", "move", "both", "bracket", "fraction")  # from easy to hard
FIRST = "move"
# Which questions practise each slip in slips.py
FOR_SLIP = {"sign": "move", "lost": "move", "joined": "move", "numbers": "move", "x_part": "both", "bracket": "bracket",
            "one_side": "divide", "opposite": "divide", "took_away": "divide", "upside_down": "divide", "minus": "divide"}


def make(kind: str) -> dict:
    """One question, such as 2x + 5 = 15."""
    x, times, number = random.randint(2, 9), random.randint(2, 6), random.randint(1, 9)
    sign = random.choice("+-")
    after = number if sign == "+" else -number
    if kind == "divide":
        return {"left": f"{times}x", "right": str(times * x)}
    if kind == "move":
        return _question(f"{times}x{sign}{number}", times * x + after) or make(kind)
    if kind == "both":
        more = times + random.randint(1, 4)
        end = more * x + after - times * x
        return _question(f"{more}x{sign}{number}", f"{times}x+{end}") if end > 0 else make(kind)
    if kind == "bracket":
        return _question(f"{times}(x{sign}{number})", times * (x + after)) or make(kind)
    if kind == "fraction":
        return _question(f"(x{sign}{number})/{times}", (x + after) // times) if x + after >= times and \
            (x + after) % times == 0 else make(kind)
    raise ValueError(kind)


def _question(left: str, right: int | str) -> dict | None:
    return {"left": left, "right": str(right)} if isinstance(right, str) or right > 0 else None


def kind_of(question: dict) -> str:
    text = question["left"] + question["right"]
    if "/" in text:
        return "fraction"
    if "(" in text:
        return "bracket"
    left, right = (amount(read_side(question[side])) for side in ("left", "right"))
    if left[0] and right[0]:
        return "both"
    return "move" if (left if left[0] else right)[1] else "divide"


def choose_kind(question: dict | None, slip: str | None, finished: bool) -> str:
    """The student's last slip decides. After a clean finish, go one step up."""
    if slip:
        return FOR_SLIP[slip]
    if question is None:
        return FIRST
    try:
        kind = kind_of(question)
    except ValueError:
        return FIRST
    return LADDER[min(LADDER.index(kind) + finished, len(LADDER) - 1)]

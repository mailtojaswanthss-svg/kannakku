"""Makes practice questions, a little harder each time, or more of the kind where the student slipped.
Also solves an example of the same kind, with other numbers, when the student says "teach me".

Our own code makes them, so each has one whole-number answer, and they cost nothing.
"""

import random
from fractions import Fraction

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


def example(kind: str, question: dict | None) -> list[tuple[str, dict]]:
    """A worked example: [(name of the sentence to say first, equation)]. Never the student's question or its answer."""
    avoid = solution(question) if question else None
    made = make(kind)
    while solution(made) == avoid:  # the same question has the same answer, so this keeps both out
        made = make(kind)

    x = solution(made)
    left, right = (amount(read_side(made[side])) for side in ("left", "right"))
    steps = [("teach_start", made)]
    if kind == "bracket":
        steps.append(("teach_bracket", {"left": f"{left[0]}x{int(left[1]):+}", "right": made["right"]}))
    if kind == "fraction":
        inside, under = made["left"][1:].split(")/")
        steps.append(("teach_fraction", {"left": inside, "right": str(right[1] * int(under))}))
        left = (1, 0)  # x is alone after the next step
    times = left[0] - right[0]
    if kind != "divide":
        steps.append(("teach_both" if kind == "both" else "teach_move",
                      {"left": "x" if times == 1 else f"{times}x", "right": str(times * x)}))
    if times != 1:
        steps.append(("teach_divide", {"left": "x", "right": str(x)}))
    return steps


def solution(question: dict) -> Fraction | None:
    """The x that fits, or None if there is not exactly one."""
    try:
        left, right = (amount(read_side(question[side])) for side in ("left", "right"))
        return (right[1] - left[1]) / (left[0] - right[0])
    except (ValueError, ZeroDivisionError):
        return None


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

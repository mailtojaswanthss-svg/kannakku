"""Makes practice questions, a little harder each time, or more of the kind where the student slipped.
Sums without x are asked as "x = 1/2 + 1/3", so the same checker can check every step.
Also solves an example of the same kind, with other numbers, when the student says "teach me".

Our own code makes them, so each has one simple answer, and they cost nothing.
"""

import random
import re
from fractions import Fraction
from math import gcd, lcm

from kannakku.checker import has_x
from kannakku.parser import read_side
from kannakku.slips import amount

LADDER = ("divide", "move", "both", "bracket", "fraction")  # from easy to hard
SUMS = ("long_division", "add_fractions")  # without x, also from easy to hard
FIRST = "move"
# Which questions practise each slip in slips.py
FOR_SLIP = {"sign": "move", "lost": "move", "joined": "move", "numbers": "move", "x_part": "both", "bracket": "bracket",
            "one_side": "divide", "opposite": "divide", "took_away": "divide", "upside_down": "divide", "minus": "divide"}


# What make() makes. The browser sends an open example back, so steps() must refuse anything else
MADE = re.compile(r"(\d{1,2}x([+-]\d)?|\d\(x[+-]\d\)|\(x[+-]\d\)/\d)=(\d{1,3}|\dx\+\d{1,3})")
DIVISION = re.compile(r"(\d{2,3})/([2-9])")
FRACTIONS = re.compile(r"([1-9])/([2-9])([+-])([1-9])/([2-9])")


def make(kind: str) -> dict:
    """One question, such as 2x + 5 = 15."""
    if kind == "long_division":
        by = random.randint(3, 9)
        made = {"left": "x", "right": f"{by * random.randint(12, 49)}/{by}"}
        return made if _sum_steps(made) else make(kind)
    if kind == "add_fractions":
        one, two = (f"{random.randint(1, 5)}/{random.randint(2, 6)}" for _ in range(2))
        made = {"left": "x", "right": f"{one}{random.choice('+-')}{two}"}
        return made if _sum_steps(made) else make(kind)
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


def example(kind: str, *lines: dict | None) -> dict:
    """The question of a worked example. Never one of these lines of the student, and never with an answer to them."""
    avoid = {value for line in lines if line for value in _answers(line)}
    made = make(kind)
    while solution(made) in avoid:  # the same question has the same answer, so this keeps both out
        made = make(kind)
    return made


def _answers(line: dict) -> list[Fraction | None]:
    """The x that fits. Without x, the value of each side."""
    if has_x(line):
        return [solution(line)]
    return [solution({"left": "x", "right": line[side]}) for side in ("left", "right")]


def _sum_steps(made: dict) -> list[tuple[str, dict]] | None:
    """Work out 84/4 as 80/4 + 4/4, and 1/2 + 1/3 as 3/6 + 2/6. None if it is not a sum that make() makes."""
    if made["left"] != "x":
        return None
    if match := DIVISION.fullmatch(made["right"]):
        big, by = int(match[1]), int(match[2])
        tens, ones = divmod(big // by, 10)
        if big % by or not tens or not ones:
            return None
        steps = [("teach_split", f"{tens * 10 * by}/{by}+{ones * by}/{by}"), ("teach_share", f"{tens * 10}+{ones}"), ("teach_add", str(big // by))]
    elif match := FRACTIONS.fullmatch(made["right"]):
        a, b, c, d = (int(match[i]) for i in (1, 2, 4, 5))
        under = lcm(b, d)
        one, two = a * under // b, c * under // d
        top = one + two if match[3] == "+" else one - two
        if b == d or a >= b or c >= d or gcd(a, b) > 1 or gcd(c, d) > 1 or top < 1 or gcd(top, under) > 1:
            return None
        steps = [("teach_same", f"{one}/{under}{match[3]}{two}/{under}"), ("teach_tops", f"{top}/{under}")]
    else:
        return None
    return [("teach_start", made), *((name, {"left": "x", "right": right}) for name, right in steps)]


def steps_of(made: dict) -> list[tuple[str, dict]]:
    """Solve a question from make(): [(name of the sentence to say first, equation)]. Raises ValueError for anything else."""
    if steps := _sum_steps(made):
        return steps
    x = solution(made) if MADE.fullmatch(f"{made['left']}={made['right']}") else None
    if x is None or x.denominator != 1 or x < 1:
        raise ValueError("not one of our questions")
    kind = kind_of(made)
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


def one_easier(question: dict | None) -> str:
    """The kind of question one step down from this one."""
    kind = choose_kind(question, None, False)
    ladder = SUMS if kind in SUMS else LADDER
    return ladder[max(ladder.index(kind) - 1, 0)]


def _question(left: str, right: int | str) -> dict | None:
    return {"left": left, "right": str(right)} if isinstance(right, str) or right > 0 else None


def kind_of(question: dict) -> str:
    text = question["left"] + question["right"]
    sums = [question[side] for side in ("left", "right") if "x" not in question[side]]
    if len(sums) == 2 or (len(sums) == 1 and "/" in sums[0] and "x" in question.values()):  # x = 1/2 + 1/3 is a sum too
        return "add_fractions" if any(amount(read_side(side))[1].denominator > 1 for side in sums) else "long_division"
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
    try:
        kind = kind_of(question) if question else FIRST
    except ValueError:
        kind, finished = FIRST, False
    if slip and kind not in SUMS:
        return FOR_SLIP[slip]
    ladder = SUMS if kind in SUMS else LADDER
    return ladder[min(ladder.index(kind) + finished, len(ladder) - 1)]

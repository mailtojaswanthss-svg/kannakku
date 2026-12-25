"""Finds what a student really did to get from one matching line to the next. Exact maths, never an AI model.

It is for "let me explain": the student says what they did, Prism picks which move they described,
and we compare that with the moves found here. Both lines are the student's own, so this gives nothing away.
"""

from kannakku.parser import read_side
from kannakku.slips import Amount, amount, opens_bracket

VAGUE = {"combine"}  # "I worked it out" is true of every step


def find_moves(above: dict, line: dict) -> set[str]:
    """The names in sarvam.MOVES that fit this step. Both lines must have the same one solution. Empty if we can't tell."""
    old = [read_side(above[side]) for side in ("left", "right")]
    new = [read_side(line[side]) for side in ("left", "right")]
    try:
        left, right, new_left, new_right = map(amount, (*old, *new))
    except ValueError:
        return set()
    straight, swapped = _changes(left, right, new_left, new_right), {"swap"} | _changes(right, left, new_left, new_right)
    fewest = min(len(straight), len(swapped))  # 5 = x to x = 5 is one swap, and not three other changes
    moves = set().union(*(way for way in (straight, swapped) if len(way) == fewest))
    if any(map(opens_bracket, old)) and not any(map(opens_bracket, new)):
        moves.add("expand")
    if moves - {"expand", "swap"}:
        moves.add("move")
    return moves | VAGUE


def _changes(left: Amount, right: Amount, new_left: Amount, new_right: Amount) -> set[str]:
    """What was added to both sides, and then what both sides were multiplied by. The right side fits by itself."""
    times = (new_left[0] - new_right[0]) / (left[0] - right[0])
    added = [new / times - old for new, old in zip(new_left, left)]
    moves = {"add" if part > 0 else "subtract" for part in added if part}
    if times.numerator not in (1, -1) or times == -1:
        moves.add("multiply")
    if times.denominator != 1 or times == -1:  # changing every sign is times or by minus 1
        moves.add("divide")
    return moves

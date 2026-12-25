"""Finds what a student really did to get from one matching line to the next. Exact maths, never an AI model.

It is for "let me explain": the student says what they did, Prism picks which move they described,
and we compare that move, and any number they said, with what we find here. Both lines are the student's own,
so this gives nothing away.
"""

import re
from dataclasses import dataclass
from fractions import Fraction

from kannakku.parser import numbers_in, read_side
from kannakku.slips import Amount, amount, opens_bracket

SIGNS = {"add": "+", "subtract": "-", "multiply": "*", "divide": "/"}
VAGUE = {"combine"}  # "I worked it out" is true of every step


@dataclass
class _Way:
    """One way to get from the old line to the new one."""
    moves: set[str]
    amounts: dict[str, set[Amount]]  # what they can say they added, took away, multiplied or divided by. Without a minus
    times: Fraction = Fraction(1)


def find_moves(above: dict, line: dict) -> set[str]:
    """The names in sarvam.MOVES that fit this step. Both lines must have the same one solution. Empty if we can't tell."""
    ways = _ways(above, line)
    if not ways:
        return set()
    moves = set().union(*(way.moves for way in ways))
    old, new = ([read_side(equation[side]) for side in ("left", "right")] for equation in (above, line))
    if any(map(opens_bracket, old)) and not any(map(opens_bracket, new)):
        moves.add("expand")
    return moves | VAGUE


def fits(above: dict, line: dict, move: str, heard: str) -> bool:
    """Is this the move they made? If they said numbers, one of them must be the number they really used."""
    if move not in ("add", "subtract", "multiply", "divide", "move"):
        return move in find_moves(above, line)
    said = numbers_in(heard, fractions=True) if move in ("add", "subtract", "move") else set()
    if move in ("multiply", "divide", "move"):
        said |= {(x, number) for x, number in numbers_in(heard, fractions=False) if not x}  # "I divided 2 x by 2"
    ways = _ways(above, line)
    if ways and not ways[0].moves and move in SIGNS:  # they only worked out what was there: 15 - 5 became 10
        there = "".join(above.values())
        return SIGNS[move] in there and (not said or bool({x or number for x, number in said} & set(map(Fraction, re.findall(r"[\d.]+", there)))))
    return any(_way_fits(way, move, said) for way in ways)


def _way_fits(way: _Way, move: str, said: set[Amount]) -> bool:
    if said & way.amounts.get(move, set()):
        return True  # also "I divided by 0.5", which we would call times 2
    if move not in way.moves:
        return False
    times = abs(way.times)
    by_two_steps = 1 not in (times.numerator, times.denominator) and any(  # times 100, and then divided by 15
        below and top / below == times for _, top in said for _, below in said)
    return not said or by_two_steps


def _ways(above: dict, line: dict) -> list[_Way]:
    """The shortest way to do it, or both if the sides were swapped and we can't tell. Empty if we can't tell anything."""
    try:
        left, right, new_left, new_right = (amount(read_side(equation[side])) for equation in (above, line) for side in ("left", "right"))
    except ValueError:
        return []
    straight, swapped = _changes(left, right, new_left, new_right), _changes(right, left, new_left, new_right)
    swapped.moves.add("swap")
    fewest = min(len(straight.moves), len(swapped.moves))  # 5 = x to x = 5 is one swap, and not three other changes
    ways = [way for way in (straight, swapped) if len(way.moves) == fewest]
    for way in ways:
        if way.moves - {"swap"}:
            way.moves.add("move")
            way.amounts["move"] = set().union(*way.amounts.values())
    return ways


def _changes(left: Amount, right: Amount, new_left: Amount, new_right: Amount) -> _Way:
    """What was added to both sides, and then what both sides were multiplied by. The right side fits by itself."""
    times = (new_left[0] - new_right[0]) / (left[0] - right[0])
    way = _Way(set(), {}, times)
    for i, (new, old) in enumerate(zip(new_left, left)):
        part = abs(new / times - old)
        if part:
            name = "add" if new / times > old else "subtract"
            way.moves.add(name)
            for size in (part, part * abs(times)):  # 2x + 6 = 16 to x = 5: take away 6 and halve it, or halve it and take away 3
                way.amounts.setdefault(name, set()).add((size, Fraction(0)) if i == 0 else (Fraction(0), size))
    if times == 1:
        return way
    top, bottom = abs(times).numerator, abs(times).denominator
    if top != 1 or times == -1:
        way.moves.add("multiply")
    if bottom != 1 or times == -1:  # changing every sign is times or by minus 1
        way.moves.add("divide")
    way.amounts["multiply"] = {(Fraction(0), Fraction(n)) for n in (abs(times), top) if n != 1 or times == -1}
    way.amounts["divide"] = {(Fraction(0), Fraction(n)) for n in (1 / abs(times), bottom) if n != 1 or times == -1}
    return way

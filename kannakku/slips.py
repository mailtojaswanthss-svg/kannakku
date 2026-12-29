"""Finds which kind of slip turned one line into the next. Exact maths decides here, never an AI model.

It makes the common slips from the line above, and looks for the one that gives exactly the student's line.
If none fits, or more than one fits, it returns None and we say we can't tell. It never guesses.
It names the kind of slip and the part to look at. It never works out the corrected line.
"""

import re
from decimal import Decimal
from fractions import Fraction
from itertools import product
from math import lcm

from kannakku.parser import read_side

Amount = tuple[Fraction, Fraction]  # (how many x, plain number), so 2x + 5 is (2, 5)


def find_slip(above: dict, line: dict) -> tuple[str, str] | None:
    """Returns (kind, the part to look at), such as ("sign", "5"), or None. Both equations must have one solution."""
    text = "".join([*above.values(), *line.values()])
    if "%" in text:
        return None  # the part to look at would be 3 by 20, and the student said 15 percent
    left, right = (read_side(above[side]) for side in ("left", "right"))
    try:
        new_left, new_right = (amount(read_side(line[side])) for side in ("left", "right"))
        found = {*_moved(left, right, new_left, new_right), *_bracket(left, right, new_left, new_right),
                 *_joined(left, right, new_left, new_right), *_divided(left, right, new_left, new_right)}
        if not found and not _is_half_cleared(left, right, new_left, new_right):
            found = {*_calculated(left, right, new_left, new_right)}
    except ValueError:
        return None
    if len(found) != 1:
        return None
    kind, part = found.pop()
    return kind, re.sub(r"(\d+) by (\d+)", _as_decimal, part) if "." in text else part


def is_unrelated(above: dict, line: dict) -> bool:
    """This line does not come from the one above. It is as long as a question, and the one above was already short, or they hardly share a part.
    One shared number is often chance: x/4 + 1 = 3 is not a step of (x + 2)/6 = 1."""
    try:
        old, new = ({_size(part) for side in ("left", "right") for part in _parts(read_side(row[side]))} for row in (above, line))
        was_long, is_long = _is_long(above), _is_long(line)
        if _is_half_cleared(*(read_side(above[side]) for side in ("left", "right")), *(amount(read_side(line[side])) for side in ("left", "right"))):
            return False
    except ValueError:
        return False
    shared = old & new
    return is_long and not (was_long and (len(shared) > 1 or shared and _partly_scaled(old, new)))


def _is_half_cleared(left, right, new_left: Amount, new_right: Amount) -> bool:
    """x + 1/2 = 3 became x + 1 = 6: they multiplied by 2 to remove the fraction, but not every part.
    Then we can't say that a part is fine. The x looks the same, and it is the x that they forgot."""
    parts, others = _terms(left), _terms(right)
    unders = {*_unders(left), *_unders(right)}
    unders.add(lcm(*unders))  # 1/2 and 1/3 go away together with 6
    if len(parts) + len(others) > 8:
        return False  # too many ways to try, and nobody says a line that long
    for under in unders - {1}:
        for times in product((1, under), repeat=len(parts) + len(others)):
            if len(set(times)) == 2:
                scaled = [_times(term, by) for term, by in zip([*parts, *others], times)]
                if (_total(scaled[:len(parts)]), _total(scaled[len(parts):])) == (new_left, new_right):
                    return True
    return False


def _unders(tree) -> list[int]:
    """The numbers we divide by, as the student said them: 2/4 gives 4, not 2."""
    if not isinstance(tree, tuple):
        return []
    under = tree[2] if tree[0] == "/" else None
    own = [int(under)] if isinstance(under, Fraction) and under.denominator == 1 and under > 1 else []
    return own + [number for part in tree[1:] for number in _unders(part)]


def _partly_scaled(old: set[Amount], new: set[Amount]) -> bool:
    """They multiplied or divided only some parts by a whole number: 4x + 8 = 20, then 2x + 8 = 10."""
    ratios = {after[0] / before[0] for after in new for before in old if after[0] and before[0]}
    return any(all(part in old or (part[0] / ratio, part[1] / ratio) in old for part in new)
               for ratio in ratios if 1 in (ratio.numerator, ratio.denominator))


def _is_long(line: dict) -> bool:
    """2x + 5 = 15 and 5x = 3x + 4 are long. 2x = 10 is short, and no step makes it longer again."""
    sides = [amount(read_side(line[side])) for side in ("left", "right")]
    return any(x and number for x, number in sides) or all(x for x, _ in sides)


def _parts(tree) -> list[Amount]:
    """The terms, and also what stands in a bracket and in front of it. 3(x + 4) gives 3x, 12, 3, x and 4."""
    if isinstance(tree, tuple) and len(tree) == 2:
        return _parts(tree[1])
    if not isinstance(tree, tuple):
        return [amount(tree)]
    x, number = amount(tree)
    inside = [part for branch in tree[1:] for part in _parts(branch)] if _is_sum(tree) or (x and number) else []
    return [part for part in ((x, Fraction(0)), (Fraction(0), number)) if any(part)] + inside


def _size(part: Amount) -> Amount:
    return abs(part[0]), abs(part[1])


# ---------------------------------------------------------------- the slips

def _moved(left, right, new_left: Amount, new_right: Amount):
    """2x + 5 = 15 became 2x = 20 (the sign of the 5 did not change) or 2x = 15 (the 5 is gone)."""
    before = _minus(amount(left), amount(right))
    after = _minus(new_left, new_right)
    for side, other, away in ((left, right, 1), (right, left, -1)):
        for term in _terms(side):
            x, number = term
            if (x and number) or not (amount(other)[0] if x else number and amount(side)[0]):
                continue  # only an x moves to join another x, and only a number moves away from an x
            for kind, times in (("sign", 2), ("lost", 1)):
                if kind == "sign" and amount(other) in (new_left, new_right):
                    continue  # nothing arrived on the other side, so nothing moved across
                wrong = _minus(before, _times(term, away * times))
                if wrong in (after, _times(after, -1)):
                    yield kind, _say(term)


def _bracket(left, right, new_left: Amount, new_right: Amount):
    """2(x + 3) = 16 became 2x + 3 = 16: only the first part in the bracket was multiplied."""
    for old, other, new, new_other in ((left, right, new_left, new_right), (right, left, new_right, new_left)):
        if amount(other) == new_other and new in _wrong_openings(old) and new != amount(old):
            yield "bracket", ""


def opens_bracket(tree) -> bool:
    """Is there a bracket to open, as in 2(x + 3)?"""
    return bool(_wrong_openings(tree))


def _wrong_openings(tree) -> list[Amount]:
    if not isinstance(tree, tuple):
        return []
    sign, *parts = tree
    if len(parts) == 1:
        return [_first_only(parts[0], Fraction(-1))] if _is_sum(parts[0]) else []
    one, two = parts
    if sign in "+-":
        way = 1 if sign == "+" else -1
        found = [_plus(wrong, _times(amount(two), way)) for wrong in _wrong_openings(one)]
        found += [_plus(amount(one), _times(wrong, way)) for wrong in _wrong_openings(two)]
        if sign == "-" and _is_sum(two):
            found.append(_plus(amount(one), _first_only(two, Fraction(-1))))  # 9 - (x + 2) became 9 - x + 2
        return found
    if _is_sum(one) and _is_number(two):
        times = amount(two)[1]
        return [_first_only(one, times if sign == "*" else 1 / times)] if times else []
    if _is_sum(two) and _is_number(one) and sign == "*":
        return [_first_only(two, amount(one)[1])]
    return []


def _first_only(tree, times: Fraction) -> Amount:
    first, *rest = _terms(tree)
    total = _times(first, times)
    for term in rest:
        total = _plus(total, term)
    return total


def _joined(left, right, new_left: Amount, new_right: Amount):
    """2x + 3 = 10 became 5x = 10: a plain number cannot join a number of x."""
    for old, other, new, new_other in ((left, right, new_left, new_right), (right, left, new_right, new_left)):
        x, number = amount(old)
        if x and number and amount(other) == new_other and new == (x + number, 0):
            yield "joined", ""


def _divided(left, right, new_left: Amount, new_right: Amount):
    """2x = 10 became x = 10, x = 20, x = 8 or x = 1/5. Also (x + 1)/2 = 3 became x + 1 = 3."""
    for old, other, new, new_other in ((left, right, new_left, new_right), (right, left, new_right, new_left)):
        times, was, now = _multiplier(old, new), amount(other), new_other
        if times is None or times in (0, 1):
            continue
        part = _say((Fraction(0), 1 / times if times.numerator in (1, -1) else times))
        if now == was:  # the number left this side, and nothing happened to the other side
            yield ("minus", "") if times == -1 else ("one_side", part)
            continue
        if times == -1:
            continue
        if now == _times(was, times):
            yield "opposite", part
        if times.denominator == 1 and now == _minus(was, (Fraction(0), times)):
            yield "took_away", part
        if was[0] == 0 and was[1] and now == (0, times / was[1]):
            yield "upside_down", ""
        if times < 0 and now == _times(was, -1 / times):
            yield "minus", ""


def _multiplier(old, new: Amount) -> Fraction | None:
    """If the student took a multiplying number off this side, what was it? 2x to x is 2, and (x+1)/2 to x+1 is 1/2."""
    x, number = amount(old)
    if not x or not new[0]:
        return None
    times = x / new[0]
    alone = new == (1, 0) or (isinstance(old, tuple) and len(old) == 3 and old[0] in "*/")
    return times if alone and _times(new, times) == (x, number) else None


def _calculated(left, right, new_left: Amount, new_right: Amount):
    """No common slip fits, but one part is still as it should be. Then the other part is wrong."""
    before, after = _minus(amount(left), amount(right)), _minus(new_left, new_right)
    times = _multiplier(left, new_left)
    if after[0] in (before[0], -before[0]) or (times and amount(right)[0] == new_right[0] == 0):
        yield "numbers", ""
    elif amount(left)[0] and amount(right)[0] and after[1] in (before[1], -before[1]):
        yield "x_part", ""


# ---------------------------------------------------------------- amounts

def amount(tree) -> Amount:
    """How many x, and what plain number. Raises ValueError for x times x, or a number divided by x."""
    if tree == "x":
        return Fraction(1), Fraction(0)
    if isinstance(tree, Fraction):
        return Fraction(0), tree
    sign, *parts = tree
    values = [amount(part) for part in parts]
    if len(values) == 1:
        return _times(values[0], -1)
    one, two = values
    if sign in "+-":
        return _plus(one, _times(two, 1 if sign == "+" else -1))
    if sign == "*":
        if one[0] and two[0]:
            raise ValueError("x times x")
        return _times(one, two[1]) if two[0] == 0 else _times(two, one[1])
    if two[0] or not two[1]:
        raise ValueError("divided by x or by 0")
    return _times(one, 1 / two[1])


def _terms(tree) -> list[Amount]:
    """The parts of a sum. 2x + 5 gives [2x, 5], and 2x - 5 gives [2x, -5]."""
    if isinstance(tree, tuple) and len(tree) == 2:
        return [_times(term, -1) for term in _terms(tree[1])]
    if not _is_sum(tree):
        return [amount(tree)]
    sign, one, two = tree
    return [*_terms(one), *(_times(term, 1 if sign == "+" else -1) for term in _terms(two))]


def _is_sum(tree) -> bool:
    return isinstance(tree, tuple) and len(tree) == 3 and tree[0] in "+-"


def _is_number(tree) -> bool:
    return amount(tree)[0] == 0


def _plus(one: Amount, two: Amount) -> Amount:
    return one[0] + two[0], one[1] + two[1]


def _total(terms: list[Amount]) -> Amount:
    return sum((x for x, _ in terms), Fraction(0)), sum((number for _, number in terms), Fraction(0))


def _times(one: Amount, number) -> Amount:
    return one[0] * number, one[1] * number


def _minus(one: Amount, two: Amount) -> Amount:
    return _plus(one, _times(two, -1))


def _as_decimal(match: re.Match) -> str:
    """The student said 2.5, so say that, and not 5 by 2. A third has no short decimal, so it stays."""
    top, bottom = int(match[1]), int(match[2])
    return str(Decimal(top) / bottom) if not 10 ** 6 % bottom else match[0]


def _say(term: Amount) -> str:
    """The part to look at, without its sign: "5", "2 x" or "1 by 2"."""
    x, number = term
    size = abs(x or number)
    words = str(size.numerator) if size.denominator == 1 else f"{size.numerator} by {size.denominator}"
    return words if not x else "x" if size == 1 else f"{words} x"

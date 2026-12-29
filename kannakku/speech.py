"""Turns a stored equation into words, so the student can hear how it is grouped."""

from fractions import Fraction

from kannakku.parser import Percent, read_side
from kannakku.replies import ENGLISH, reply

SIGN_WORDS = {"+": "plus", "-": "minus", "*": "into", "/": "by"}


def say_side(tree) -> str:
    """"(x+1)/2" becomes "the whole of x plus 1, by 2", and "x+1/2" becomes "x, plus 1 by 2"."""
    return _words(tree, alone=True)


def ask_which(options: list[dict], language: str = ENGLISH) -> str:
    """Ask about the side where the two meanings differ, or the whole equation if both sides do."""
    sides = [side for side in ("left", "right") if options[0][side] != options[1][side]]
    first, second = (" equals ".join(say_side(read_side(option[side])) for side in sides) for option in options)
    return reply("which", language, first=first, second=second)


def say_number(value: Fraction) -> str:
    """5, 2.5 or 15 percent. A number in a stored line never has an endless decimal."""
    if isinstance(value, Percent):
        return f"{say_number(value * 100)} percent"
    places = 0
    while value.denominator > 1 and 10 ** places % value.denominator:
        places += 1
    digits = str(value.numerator * 10 ** places // value.denominator).zfill(places + 1)
    return f"{digits[:-places]}.{digits[-places:]}" if places else digits


def say_value(value) -> str:
    """A number that we worked out: 5, "minus 5" or "7 by 2"."""
    words = f"{abs(value.numerator)} by {value.denominator}" if value.denominator > 1 else str(abs(value.numerator))
    return f"minus {words}" if value < 0 else words


def _words(tree, alone: bool = False) -> str:
    """alone means nothing is said after this part, so "the whole of" cannot be misheard."""
    if isinstance(tree, Fraction):
        return say_number(tree)
    if tree == "x":
        return "x"
    sign, *parts = tree
    if len(parts) == 1:
        return f"minus {_part(parts[0], alone)}"
    left, right = parts
    if sign in "+-":
        comma = "," if _has_by_or_into(left) or _has_by_or_into(right) else ""
        return f"{_words(left)}{comma} {SIGN_WORDS[sign]} {_part(right, False)}"
    if _is_number_of_x(tree):
        return f"{say_number(left)} x"
    comma = "," if _is_sum(left) or _has_by_or_into(left) else ""
    spoken_right = _bracket(right) if sign == "/" and _is_long(right) else _part(right, alone)
    word = "of" if sign == "*" and isinstance(left, Percent) else SIGN_WORDS[sign]
    return f"{_part(left, True)}{comma} {word} {spoken_right}"


def _part(tree, can_say_whole: bool) -> str:
    """Say a part of a bigger expression. A sum inside it must be marked as a group."""
    if not _is_sum(tree):
        return _words(tree)
    inside = _words(tree)
    if can_say_whole and "," not in inside and "bracket" not in inside:
        return f"the whole of {inside}"
    return _bracket(tree)


def _bracket(tree) -> str:
    return f"open bracket {_words(tree)} close bracket"


def _is_long(tree) -> bool:
    """More than a number, x, or minus one of those."""
    return _has_two_parts(tree) or (isinstance(tree, tuple) and isinstance(tree[1], tuple))


def _has_two_parts(tree) -> bool:
    return isinstance(tree, tuple) and len(tree) == 3


def _is_sum(tree) -> bool:
    return _has_two_parts(tree) and tree[0] in "+-"


def _is_number_of_x(tree) -> bool:
    return tree[0] == "*" and isinstance(tree[1], Fraction) and not isinstance(tree[1], Percent) and tree[2] == "x"


def _has_by_or_into(tree) -> bool:
    """Is "by" or "into" said in the last part? Then a comma must separate what comes next."""
    if not isinstance(tree, tuple):
        return False
    if len(tree) == 2 or _is_sum(tree):
        return _has_by_or_into(tree[-1])
    return not _is_number_of_x(tree)


def aloud(parts: list[dict]) -> list[tuple[str, str]]:
    """What the page asks the voice for: (language, text). It says a whole equation in one go, because three clips sound like a robot.
    The same rule is in static/sound.js."""
    said, at = [], 0
    while at < len(parts):
        three = parts[at:at + 3]
        if [part.get("side") for part in three] == ["left", "centre", "right"] and three[1]["text"] == "equals":
            said.append((three[0]["language"], f"{three[0]['text']}, equals, {three[2]['text']}"))
            at += 3
        else:
            said.append((parts[at]["language"], parts[at]["text"]))
            at += 1
    return said

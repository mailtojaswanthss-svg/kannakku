"""Reads, says and checks maths past one-letter equations: 8th to 10th standard, and the first steps of 11th.

read()   turns a sentence into statements, such as {"left": "x^2-5x+6", "right": "0"}. Rules only, no AI. An unknown word means we are not sure.
judge()  compares every line with the question. SymPy decides, never an AI model.
say()    turns a stored side back into words, so the student hears how it is grouped.
"""

import re
from fractions import Fraction

from sympy import Add, Integer, Poly, PolynomialError, Rational, S, Symbol, cbrt, cos, count_ops, diff, expand, fraction, limit, pi, real_roots, sin, sqrt, tan, together

from kannakku.parser import MAX_LENGTH, NUMBERS, WORDS, _Unclear, _join_numbers, tidy
from kannakku.speech import say_number, say_value as say_rational

MAX_POWER, MAX_DIGITS, MAX_DEGREE, MAX_DEPTH, MAX_SIZE = 12, 9, 4, 12, 60
UNKNOWN = "?"  # the right side of "expand (x + 2)^2", until the student says it
LETTERS = "abcdfghjkmnpqrstuvwxyzθ"  # e, i, l and o look or sound like something else
SIGNS = {"=": "equals", ">": "is greater than", "<": "is less than", ">=": "is greater than or equal to", "<=": "is less than or equal to"}
TURNED = {">": "<", "<": ">", ">=": "<=", "<=": ">="}
TASKS = ("expand", "factor", "simplify")  # what the student must do with an expression. Its value stays the same
FUNCTIONS = (*TASKS, "sqrt", "cbrt", "sin", "cos", "tan", "diff", "int", "lim", "dist", "slope", "mid", "yint", "xint", "inf")
WHOLE_OR_PART = "Is all of it {what}, or only the last part? Say, whole {how}. Or say, open bracket, and close bracket."
TWO_BRACKETS = "Is that two brackets? Then say, open bracket, and close bracket, around each part."


class Ask(Exception):
    """It has two meanings, so ask. The text is what we say."""


# ---------------------------------------------------------------- from words to signs

_PHRASES = [(re.compile(pattern), sign) for pattern, sign in (
    (r"\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)(x|(?<!eight)y)\b", r"\1 \2"),  # Saaras writes twoX, xsquared, EQUALTO, CLOSEBRACKET and orminus
    (r"\b([xy])(squared?|cubed?)\b", r"\1 \2"), (r"\bequalto\b", "equal to"),
    (r"≥|>\s*=|\b(?:is |are )?(?:greater|more|bigger) than or equal(?: to)?\b", " >= "),
    (r"≤|<\s*=|\b(?:is |are )?(?:less|smaller) than or equal(?: to)?\b", " <= "),
    (r"\b(?:is |are )?(?:greater|more|bigger) than\b", " > "), (r"\b(?:is |are )?(?:less|smaller) than\b", " < "),
    (r"\b(?:is )?equals?(?: to)?\b", " = "), (r"\bis\b(?! the\b)", " = "),
    (r"²", " ^ 2 "), (r"³", " ^ 3 "), (r"√", " sqrt "), (r"∛", " cbrt "), (r"π", " pi "), (r"∞", " inf "), (r"→|->", " to "), (r"∫", " int "),
    (r"°|\bdegrees?\b", " "), (r"±", " plus or minus "),
    (r"\bd\s*(?:/|by|over)\s*d\s*x\b(?: of\b)?|\b(?:the )?derivative(?: of)?\b|\bdifferentiate\b", " diff "),
    (r"\b(?:with respect to|w r t) x\b", " "),
    (r"\b(?:the )?(?:integral|integration)(?: of)?\b|\bintegrate\b", " int "), (r"\bd ?x\b", " "),
    (r"\b(?:the )?limit(?: of)?\b|\blim\b", " lim "), (r"\b(?:tends|tending|goes|approaches)(?: to)?\b", " to "), (r"\binfinity\b", " inf "),
    (r"\bsquare root(?: of)?\b|\broot(?: of)?\b", " sqrt "), (r"\bcube root(?: of)?\b", " cbrt "),
    (r"\b(?:sine|sign)\b(?= *(?:\d|squared?|x|theta|θ|thirty|forty|sixty|ninety|zero))", " sin "), (r"\b(?:cosine|cause)\b|(?<!of )\bcourse\b(?= *(?:\d|x|theta|θ|thirty|forty|sixty|ninety|zero))", " cos "), (r"\btangent\b", " tan "),
    (r"\b(sin|cos|tan)\s*(?=\d|x\b)", r" \1 "), (r"\btheta\b", " θ "), (r"\bpie?\b", " pi "),
    (r"\bfactori[sz]e\b|\bfactors? of\b", " factor "), (r"\bexpand\b|\bexpansion of\b|\bopen the brackets? (?:of|in)\b", " expand "), (r"\bsimplify\b", " simplify "),
    (r"\b(?:the )?(?:slope|gradient)\b", " slope "), (r"\b(?:the )?distance\b", " dist "), (r"\b(?:the )?mid ?-?point\b", " mid "),
    (r"\b(?:the )?([xy])[ -]?intercept\b", r" \1int "),
    (r"\bopen ?brackets?\b", " ( "), (r"\bclose ?brackets?\b", " ) "), (r"\bbrackets? open\b", " ( "), (r"\bbrackets? close\b", " ) "),
    (r"\bto the power(?: of)?\b|\braised to\b|\bpower\b|\*\*", " ^ "),
    (r"\bwhole (?:by )?squared?\b", " whole ^ 2 "), (r"\bwhole (?:by )?cubed?\b", " whole ^ 3 "),  # a pause is sometimes heard as "by"
    (r"\bsquare of\b", " unclear "), (r"\bsquared?\b", " ^word 2 "), (r"\bcubed?\b", " ^word 3 "),
    (r"\b(?:multiplied|multiply) by\b|×", " * "), (r"\bdivided? by\b", " by "), (r"÷", " / "), (r"−|–", " - "),
    (r"\b(factor|expand|simplify|diff|int|lim|slope|dist|mid|sqrt) +,", r"\1 "), (r"\bcomma\b", " , "), (r"\borminus\b", " or minus "), (r"([=<>]) +(?:a |one )?half\b", r"\1 1 / 2 "),  # cos 60 is half
    # "why" is how y is often heard. It is only y next to maths
    (r"\bwhy\b(?= *(?:=|plus|minus|\^|[-+/)]))|(?<=[\d)] )why\b|(?<=\d)why\b|(?<=plus )why\b|(?<=minus )why\b|(?<=[-+=] )why\b", " y "),
)]
_START = re.compile(r"^(?:(?:so|now|okay|ok|and|then|therefore|we get|i get|we have|i have|my answer|the answer|answer|my question|the question|question|solve|"
                    r"please|line \d+|let s)\b[\s,.:]*|=\s+)+")
_FIND = re.compile(r"^(?:what = |what s |what |find |calculate |evaluate |work out |value of |the value of )+")
_PIECE = re.compile(r"\d+\.\d+|\d+|[a-zθ]+|\^word|>=|<=|\S")
_ENGLISH = {word for words in NUMBERS.values() for word in words.split() if word.isascii()} | {word for word in WORDS if word.isascii() and isinstance(WORDS[word], int)}
_WORD_SIGNS = {"plus": "+", "minus": "-", "negative": "-", "into": "*", "times": "*", "cross": "*", "over": "by", "upon": "by"}
_STAYS = {*FUNCTIONS, "whole", "by", "of", "from", "to", "as", "and", "or", "between", "when", "pi", "then", "line", "the", "points", "point", "at", "for"}


def _pieces(text: str) -> list[str]:
    """Signs, numbers, letters and the few words we know. Raises Ask, or _Unclear for a word we don't know."""
    text = tidy(text).replace("'", " ").replace("’", " ")
    for pattern, sign in _PHRASES:
        text = pattern.sub(sign, text)
    text = _START.sub("", " ".join(text.split()))
    if _FIND.match(text) and not re.search(r"[=<>]", _FIND.sub("", text)):
        text = _FIND.sub("", text) + " = ?"
    items: list[str | int] = []
    for piece in _PIECE.findall(text.strip(" .!")):
        if piece in (".", ":", "!") or piece in ("the", "for"):
            continue
        if piece == "?" and items[-1:] != ["="]:
            continue
        if piece[0].isdigit():
            items.append(f"#{piece}")
        elif piece in _STAYS or not piece[0].isalpha():
            items.append(piece)
        elif piece in _WORD_SIGNS:
            items.append(_WORD_SIGNS[piece])
        elif piece in _ENGLISH:
            items.append(WORDS[piece])
        elif piece in ("ex", "eggs"):
            items.append("x")
        elif all(letter in LETTERS for letter in piece) and len(piece) <= 3 and piece not in ("my", "by", "hmm", "try", "why", "dry", "cut", "but"):
            items += piece  # xy is x times y
        else:
            raise _Unclear
    return _without_pauses(_join_numbers(items))


def _without_pauses(items: list[str]) -> list[str]:
    """Saaras writes a comma for a short pause: "x squared, minus 5x, plus 6". In "x = 2, -3" it stands between two answers."""
    kept = []
    for at, item in enumerate(items):
        after = items[at + 1] if at + 1 < len(items) else ""
        is_pause = after in ("+", "*", "/", "by", "^", "^word", "whole", "=", ">", "<", ">=", "<=", "") or after == "-" and "=" not in kept or \
            after == ")" or kept[-1:] == ["("] or after == "(" and kept[-1:] == [")"] and not {"dist", "slope", "mid"} & {*items} or kept[-1:] == ["="]
        if item != "," or not is_pause:
            kept.append(item)
    return kept


def _group(items: list[str]) -> str:
    """Put brackets where "whole" says so. Ask when "by" or "squared" can cover one part or all of it."""
    out: list[str] = []
    starts = [0]  # where the open part of the side begins
    for item in items:
        if item in ("=", ">", "<", ">=", "<=", ",", "or"):
            out.append(item)
            starts[-1] = len(out)
        elif item == "whole":
            out[starts[-1]:] = ["(", *out[starts[-1]:], ")"]
        elif item in ("by", "^word"):
            before = out[starts[-1]:]
            depth, signs = 0, []
            for at, sign in enumerate(before):
                depth += {"(": 1, ")": -1}.get(sign, 0)
                if depth == 0 and at and sign in "+-":
                    signs.append(at)
            sign = "/" if item == "by" else "^"
            if signs and before[-1] != ")" and before[-1:] != ["whole"] and before[-1][0].isdigit() and sign not in before[:signs[-1]]:
                raise Ask(WHOLE_OR_PART.format(what="divided" if sign == "/" else "raised to that power", how="by" if sign == "/" else "squared"))
            out.append(sign)
        else:
            out.append(item)
            if item == "(":
                starts.append(len(out))
            elif item == ")" and len(starts) > 1:
                starts.pop()
            elif item in ("diff", "int", *TASKS) or item == "of":
                starts[-1] = len(out)
    return " ".join(out)


_NUMBER = r"-? ?\d+(?:\.\d+)?"
_END = r"(?= [=<>]|$)"


def _structure(text: str) -> str:
    """Give each function its brackets: "diff x ^ 3 = 3 x ^ 2" becomes "diff(x^3)=3x^2"."""
    for name in ("dist", "slope", "mid"):
        def points(found):
            numbers = [number.replace(" ", "") for number in re.findall(rf"(?:(?<=[(,]) |(?<=\w) |^)({_NUMBER})", found[1].replace("(", "( ").replace(",", ", "))]
            if len(numbers) != 4 or re.sub(r"\b(?:of|from|to|and|between|points?|line)\b|[(),\s.\d-]", "", found[1]):
                raise _Unclear
            return f"{name}({','.join(numbers)})"
        text = re.sub(rf"\b{name}((?: (?:of|from|between|points?|line|\())+ [^=<>]*?\d[^=<>]*?){_END}", points, text)
        text = re.sub(rf"\b{name} ((?:\( )?-? ?\d[^=<>]*?){_END}", points, text)
    text = re.sub(r"\bslope of line\b", "slope", text)
    text = re.sub(rf"^lim (?:as |when )?([a-zθ]) to (-? ?(?:\d+(?:\.\d+)?|inf|pi)) (?:of |, )?(.+?){_END}", r"lim(\1,\2,\3)", text)
    text = re.sub(rf"^lim (.+?) (?:as|when|at) ([a-zθ]) to (-? ?(?:\d+(?:\.\d+)?|inf|pi)){_END}", r"lim(\2,\3,\1)", text)
    text = re.sub(rf"^int from ({_NUMBER}) to ({_NUMBER}) (?:of )?(.+?){_END}", r"int(\1,\2,\3)", text)
    text = re.sub(rf"^int (.+?) from ({_NUMBER}) to ({_NUMBER}){_END}", r"int(\2,\3,\1)", text)
    text = re.sub(rf"^(diff|int|{'|'.join(TASKS)}) (?:of )?(.+?){_END}", r"\1(\2)", text)
    text = re.sub(r"\b(sin|cos|tan) \^ (\d+) (-? ?[\d.]+|[a-zθ]|\( [^()]+ \))", r"(\1 \3)^\2", text)
    return re.sub(r"\bof\b", " ", text)


# "x plus 3 into x plus 4" in a question about brackets. Nobody means x + 3x + 4 there
_TWO_SUMS = re.compile(r"(?:^|[= ])(?<![*^] )[a-zθ] [+-] [^()=*^]*\* (?:[\d.]+ )?[a-zθ] [+-] ")


def read(text: str, question: dict | None = None) -> list[dict]:
    """The statements in a sentence, or []. With an open question, such as "expand (x + 2)^2", an expression alone is their next line.
    Raises Ask when it has two meanings."""
    if not isinstance(text, str) or len(text) > MAX_LENGTH:
        return []
    try:
        line = _group(_pieces(text))
        line = re.sub(r" ([+-]) or - ([\d.]+(?: / \d+)?)$", r" \2 or - \2", line) if line.count("=") == 1 else line  # x = plus or minus 7
        if re.search(rf"\b(?:{'|'.join(TASKS)})\b", f"{line} {question['left'] if question else ''}") and _TWO_SUMS.search(line):
            raise Ask(TWO_BRACKETS)
        parts = re.split(r" (?:,|;|and|then|or) ", line)
        if len(parts) > 1 and all(re.search(r"[=<>]", part) for part in parts):
            return _one_answer_each([made for part in parts for made in [_statement(part, question)]])
        return [_statement(line, question)]
    except (_Unclear, ValueError, ZeroDivisionError, IndexError, PolynomialError, RecursionError):
        return []


def _one_answer_each(made: list[dict]) -> list[dict]:
    """"x = 2 or x = 3" is one line, and "x = 3, y = 2" is two."""
    if len({one["left"] for one in made}) == 1 and made[0]["left"] in LETTERS and all(is_plain(one["right"]) for one in made) and not any("sign" in one for one in made):
        return [{"left": made[0]["left"], "right": "or".join(one["right"] for one in made)}]
    return made


def _statement(text: str, question: dict | None) -> dict:
    text = _structure(text.strip(" ,;"))
    sides = re.split(r"(>=|<=|[=<>])", text)
    if len(sides) == 1:
        asks = re.match(rf"({'|'.join((*TASKS, 'diff', 'int', 'lim', 'dist', 'mid', 'slope'))})\(", text)
        if asks and (not question or asks[1] not in question["left"]):  # a limit is no answer to a sum, so it is a question of its own
            sides = [text, "=", UNKNOWN]
        elif not question:
            raise _Unclear
        else:
            sides = [bare(question["left"]), "=", text]
    if len(sides) != 3:
        raise _Unclear
    left, sign, right = (side.strip().replace(" ", "") for side in sides)
    right = right or UNKNOWN  # "3^2 + 4^2 ="
    left = left or (bare(question["left"]) if question else "")
    if re.fullmatch(r"[a-zθ]", left):
        right = re.sub(r"(?<=[\d)])(?:,|and)(?=[-\d(])", "or", right)  # x = 2, 3
    if left.startswith("mid(") and re.fullmatch(r"-?[\d./]+,-?[\d./]+", right):
        right = f"({right})"
    made = {"left": left, "right": right} | ({"sign": sign} if sign != "=" else {})
    valid(made)
    return made


def bare(left: str) -> str:
    """"expand((x+2)^2)" is "(x+2)^2" in the lines after it."""
    found = re.fullmatch(rf"(?:{'|'.join(TASKS)})\((.*)\)", left)
    return found[1] if found else left


# ---------------------------------------------------------------- a stored side as a tree

_TOKENS = re.compile(rf"{'|'.join(FUNCTIONS)}|pi|or|\d+(?:\.\d+)?|[{LETTERS}]|[-+*/^(),?]")


def tree_of(side: str) -> tuple:
    """Read a stored side, or raise ValueError. A browser can send anything, so sizes are limited here."""
    if not isinstance(side, str) or not 0 < len(side) <= MAX_LENGTH:
        raise ValueError("not a stored side")
    pieces = _TOKENS.findall(side)
    if "".join(pieces) != side or len(pieces) > MAX_SIZE * 2:
        raise ValueError("unexpected character")
    if side == UNKNOWN:
        return (UNKNOWN,)
    values, at = [], 0
    while True:
        value, at = _sum(pieces, at, 0)
        values.append(value)
        if pieces[at:at + 1] != ["or"]:
            break
        at += 1
    if at != len(pieces):
        raise ValueError("unexpected piece")
    return values[0] if len(values) == 1 else ("or", *values)


def _sum(pieces, at, depth):
    if depth > MAX_DEPTH:
        raise ValueError("too deep")
    negative = pieces[at:at + 1] == ["-"]
    value, at = _product(pieces, at + negative, depth)
    if negative:
        value = ("neg", value)
    while pieces[at:at + 1] and pieces[at] in "+-":
        right, end = _product(pieces, at + 1, depth)
        value, at = (pieces[at], value, right), end
    return value, at


def _product(pieces, at, depth):
    value, at = _power(pieces, at, depth)
    while pieces[at:at + 1] and pieces[at] not in ("+", "-", ")", ",", "or", "^", "?"):
        sign = pieces[at] if pieces[at] in "*/" else ""
        if not sign and pieces[at][0].isdigit():
            raise ValueError("two values side by side")
        right, at = _power(pieces, at + bool(sign), depth)
        value = (sign or "side", value, right)
    return value, at


def _power(pieces, at, depth):
    value, at = _value(pieces, at, depth)
    if pieces[at:at + 1] == ["^"]:
        negative = pieces[at + 1:at + 2] == ["-"]
        power, at = _value(pieces, at + 1 + negative, depth)
        value = ("^", value, ("neg", power) if negative else power)
    return value, at


def _value(pieces, at, depth):
    piece = pieces[at] if at < len(pieces) else ""
    if piece[:1].isdigit():
        if len(piece) > MAX_DIGITS:
            raise ValueError("too big")
        return ("number", Fraction(piece)), at + 1
    if piece and piece in LETTERS:
        return ("letter", piece), at + 1
    if piece == "-":  # 3 * -2
        value, at = _value(pieces, at + 1, depth)
        return ("neg", value), at
    if piece in ("pi", "inf", "xint", "yint") or piece == "slope" and pieces[at + 1:at + 2] != ["("]:
        return (piece,), at + 1
    if piece == "(":
        inside, at = _inside(pieces, at, depth)
        if len(inside) > 2:
            raise ValueError("not a point")
        return ("point", *inside) if len(inside) == 2 else ("group", inside[0]), at
    if piece in ("sin", "cos", "tan", "sqrt", "cbrt") and pieces[at + 1:at + 2] != ["("]:
        negative = pieces[at + 1:at + 2] == ["-"]
        value, at = _value(pieces, at + 1 + negative, depth)
        if value[0] == "number" and pieces[at:at + 1] and pieces[at] in LETTERS:  # sin 2x
            letter, at = _value(pieces, at, depth)
            value = ("side", value, letter)
        return (piece, ("neg", value) if negative else value), at
    if piece in FUNCTIONS:
        inside, at = _inside(pieces, at + 1, depth)
        sizes = {"int": (1, 3), "lim": (3,), "dist": (4,), "slope": (4,), "mid": (4,)}.get(piece, (1,))
        if len(inside) not in sizes:
            raise ValueError("wrong number of parts")
        return (piece, *inside), at
    raise ValueError("a value is missing")


def _inside(pieces, at, depth):
    if pieces[at:at + 1] != ["("]:
        raise ValueError("bracket not opened")
    parts = []
    while pieces[at:at + 1] in (["("], [","]):
        value, at = _sum(pieces, at + 1, depth + 1)
        parts.append(value)
    if pieces[at:at + 1] != [")"]:
        raise ValueError("bracket not closed")
    return parts, at + 1


# ---------------------------------------------------------------- what a side is worth

def value_of(tree: tuple):
    """The SymPy value. A point is a tuple. Raises ValueError for anything we don't handle."""
    kind, *parts = tree
    if kind == "number":
        return Rational(parts[0].numerator, parts[0].denominator)
    if kind == "letter":
        return Symbol(parts[0], real=True)
    if kind in ("pi", "inf"):
        return pi if kind == "pi" else S.Infinity
    if kind == "group" or kind in TASKS:
        return value_of(parts[0])
    if kind in ("or", UNKNOWN, "xint", "yint") or kind == "slope" and not parts:
        raise ValueError("it has no value by itself")
    if kind == "int":
        return _area(parts)
    values = [value_of(part) for part in parts]
    if any(isinstance(value, tuple) for value in values):
        raise ValueError("a point is not a number")
    if kind == "point":
        return tuple(values)
    if kind == "neg":
        return -values[0]
    if kind == "+":
        return values[0] + values[1]
    if kind == "-":
        return values[0] - values[1]
    if kind in ("*", "side"):
        return values[0] * values[1]
    if kind == "/":
        if values[1] == 0:
            raise ValueError("cannot divide by zero")
        return values[0] / values[1]
    if kind == "^":
        base, power = values
        if not power.is_Rational or abs(power) > MAX_POWER or (base.free_symbols and not power.is_Integer) or (base == 0 and power <= 0):
            raise ValueError("a power we can't do")
        return _real(base ** power)
    if kind in ("sqrt", "cbrt"):
        if values[0].free_symbols or values[0].is_negative:
            raise ValueError("a root we can't do")
        return sqrt(values[0]) if kind == "sqrt" else cbrt(values[0])
    if kind in ("sin", "cos", "tan"):
        angle = values[0] if values[0].free_symbols or values[0].has(pi) else values[0] * pi / 180  # a plain number is in degrees, as in 10th standard
        return _real({"sin": sin, "cos": cos, "tan": tan}[kind](angle))
    if kind == "diff":
        return diff(values[0], _letter(values[0]))
    if kind == "lim":
        letter, to, inside = values
        if not letter.is_Symbol or inside.free_symbols - {letter} or count_ops(inside) > 15:
            raise ValueError("a limit we can't do")
        return _real(limit(inside, letter, to, "+-" if to.is_finite else "-"))
    x1, y1, x2, y2 = values
    if kind == "dist":
        return sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
    if kind == "mid":
        return (x1 + x2) / 2, (y1 + y2) / 2
    if x1 == x2:
        raise ValueError("a line straight up has no slope")
    return (y2 - y1) / (x2 - x1)


def _real(value):
    if value.is_real is False and value not in (S.Infinity, S.NegativeInfinity) or value.has(S.ComplexInfinity, S.NaN):
        raise ValueError("no real value")
    return value


def _letter(value):
    found = value.free_symbols
    if len(found) > 1:
        raise ValueError("more than one letter")
    return found.pop() if found else Symbol("x", real=True)


def _area(parts):
    """The integral between two numbers. Only polynomials, so SymPy never has to search. Without the two numbers, judge() differentiates."""
    if len(parts) == 1:
        raise ValueError("it has no single value")
    low, high, inside = map(value_of, parts)
    letter = _letter(inside)
    whole = Poly(inside, letter).integrate()
    return whole.eval(high) - whole.eval(low)


def _is_same(one, other) -> bool:
    if isinstance(one, tuple) or isinstance(other, tuple):
        return isinstance(one, tuple) and isinstance(other, tuple) and all(map(_is_same, one, other))
    if one == other:
        return True
    if one.is_infinite or other.is_infinite:
        return False
    rest = expand(one - other)
    if rest == 0:
        return True
    letters = sorted(rest.free_symbols, key=str)  # try a few places: exact enough for a school line, and it can never hang
    places = [{letter: Rational(7 * n + 3 * i + 2, 11) for i, letter in enumerate(letters)} for n in range(5 if letters else 1)]
    values = [rest.subs(place).evalf(40) for place in places]
    return all(value.is_finite and abs(value) < Rational(1, 10 ** 25) for value in values)


# ---------------------------------------------------------------- what kind of statement it is

def names_in(tree) -> set[str]:
    return {tree[0]}.union(*(names_in(part) for part in tree[1:] if isinstance(part, tuple)))


def letters_in(meaning: dict) -> set[str]:
    def found(tree):
        return {tree[1]} if tree[0] == "letter" else set().union(*(found(part) for part in tree[1:] if isinstance(part, tuple)))
    return found(tree_of(meaning["left"])) | found(tree_of(meaning["right"]))


def valid(meaning: dict) -> str:
    """The kind of a statement. Raises ValueError if we can't check it, so it never gets into the notebook."""
    left, right = tree_of(meaning["left"]), tree_of(meaning["right"])
    names, letters, sign = names_in(left) | names_in(right), letters_in(meaning), meaning.get("sign", "=")
    if sign not in SIGNS or names_in(left) & {"or", UNKNOWN}:
        raise ValueError("bad statement")
    if left[0] in ("slope", "xint", "yint") and len(left) == 1:
        value_of(right)
        return "about_line"
    if right == (UNKNOWN,):
        if sign != "=":
            raise ValueError("bad question")
        if left[0] in ("letter", "number"):
            raise ValueError("nothing to work out")  # "what is x"
        if left[0] != "int" or len(left) == 4:
            value_of(left)
        else:
            _letter(value_of(left[1]))
        return "task"
    if right[0] == "or":
        if left[0] != "letter" or letters != {left[1]} or sign != "=":
            raise ValueError("bad answers")
        [value_of(part) for part in right[1:]]
        return "equation"
    if left[0] == "int" and len(left) == 2:
        _letter(value_of(left[1]))
        if isinstance(value_of(right), tuple):
            raise ValueError("a point is not an integral")
        return "same"
    ends = value_of(left), value_of(right)
    if any(isinstance(end, tuple) for end in ends) and not all(isinstance(end, tuple) for end in ends):
        raise ValueError("a point is not a number")
    if sign != "=":
        _boundary(meaning)  # raises for 3 > 2, which has no letter
        return "inequality"
    if left[0] in ("sin", "cos", "tan") and letters and not _is_same(*ends):
        raise ValueError("sin x = 1 has many answers")
    if not letters or names & {"diff", "lim", "sin", "cos", "tan", *TASKS}:
        return "same"
    if len(letters) > 3:
        raise ValueError("too many letters")
    if _is_same(*ends):
        return "same"
    if len(letters) > 1 and _degree(meaning) > 1:
        if any(end.is_Symbol or not end.free_symbols for end in ends):  # a circle or a parabola
            raise ValueError("a curve we can't do")
        if not (ends[0].free_symbols <= ends[1].free_symbols or ends[1].free_symbols <= ends[0].free_symbols):
            raise ValueError("a formula")  # a^2 + b^2 = c^2 is not wrong, but it is not always true either
        return "same"  # (a + b)^2 = a^2 + b^2 says that both sides are always equal
    if len(letters) > 2:
        raise ValueError("too many letters")
    if len(letters) == 2:
        if not _degree(meaning):
            raise ValueError("not a straight line")
        return "two_letters"
    if solutions(meaning) is None:
        raise ValueError("an equation we can't solve")
    return "equation"


def has_more_signs(meaning: dict) -> bool:
    """notebook.py can't even store this one. It can store x * x = 25, but not check it."""
    names = names_in(tree_of(meaning["left"])) | names_in(tree_of(meaning["right"]))
    return bool(meaning.get("sign") or names & {"^", "or", "pi", "point", "slope", "xint", "yint", *FUNCTIONS} or len(letters_in(meaning)) > 1)


def is_higher(meaning: dict) -> bool:
    """More than one-letter equations and plain sums, which notebook.py does."""
    return has_more_signs(meaning) or meaning["right"] != UNKNOWN and _degree(meaning) > 1  # "what is 5 plus 7" stays with notebook.py, which says why it won't answer


def _degree(meaning: dict) -> int:
    difference = expand(value_of(tree_of(meaning["left"])) - value_of(tree_of(meaning["right"])))
    return Poly(difference, *difference.free_symbols).total_degree() if difference.free_symbols and difference.is_polynomial() else 0


def solutions(meaning: dict) -> list | None:
    """Every real number that fits, smallest first. None if we can't tell."""
    left, right = tree_of(meaning["left"]), tree_of(meaning["right"])
    if right[0] == "or":
        found = [value_of(part) for part in right[1:]]
    else:
        top, bottom = fraction(together(value_of(left) - value_of(right)))
        letter = _letter(top)
        try:
            line = Poly(expand(top), letter)
        except PolynomialError:
            return None
        if line.is_zero or line.degree() > MAX_DEGREE:
            return None
        if line.degree() < 1:
            found = []
        elif line.degree() == 1:
            found = [-line.coeff_monomial(1) / line.coeff_monomial(letter)]
        elif all(number.is_Rational for number in line.all_coeffs()):
            found = real_roots(line)
        else:
            return None
        found = [root for root in found if bottom.subs(letter, root) != 0]
    return sorted({*found}, key=lambda root: root.evalf())


def _boundary(meaning: dict) -> tuple:
    """2x + 3 > 7 as ("x", ">", 2)."""
    rest = value_of(tree_of(meaning["left"])) - value_of(tree_of(meaning["right"]))
    letter = _letter(rest)
    line = Poly(expand(rest), letter)
    if line.degree() != 1:
        raise ValueError("an inequality we can't do")
    number, end = line.all_coeffs()
    return str(letter), meaning["sign"] if number > 0 else TURNED[meaning["sign"]], -end / number


def is_plain(side: str) -> bool:
    """A finished number: 5, -5, 1/2 or a root that can't get simpler. Not 10/2."""
    try:
        tree = tree_of(side)
        if tree[0] == "or":
            return all(map(_is_plain_tree, tree[1:]))
        return _is_plain_tree(tree)
    except ValueError:
        return False


def _is_plain_tree(tree) -> bool:
    while tree[0] in ("neg", "group"):
        tree = tree[1]
    if tree[0] == "/" and all(part[0] == "number" for part in tree[1:]):
        top, bottom = tree[1][1], tree[2][1]
        return bottom > 1 and Fraction(top, bottom).denominator == bottom
    names = names_in(tree)
    return tree[0] in ("number", "pi", "inf") or tree[0] == "point" and all(map(_is_plain_tree, tree[1:])) or "sqrt" in names and "letter" not in names and \
        not value_of(tree).is_Rational


# ---------------------------------------------------------------- checking the lines

def judge(meanings: list[dict]) -> dict:
    """The status of every line, and where the student is. Line 1 is the question.

    notes: "part" for a line with some of the answers, "second" for the second equation, "never" for two lines that never meet.
    """
    statuses, notes = [], [None] * len(meanings)
    if not meanings:
        return {"statuses": [], "notes": [], "finished": False, "answers": {}}
    first, kind = meanings[0], valid(meanings[0])
    given = [first] if kind == "two_letters" else []
    point = None
    for at, meaning in enumerate(meanings):
        own = valid(meaning)
        if at == 0:
            statuses.append(_alone(meaning, own) or "start")
        elif own == "about_line":
            statuses.append(_about_line(given, meaning))
        elif own == "same" and not (kind == "task" and meaning["left"] == bare(first["left"])):
            statuses.append(_alone(meaning, own))  # a sum on the side
        elif kind == "task":
            statuses.append("ok" if _does_task(first, meaning) else "check")
        elif kind == "equation" and own == "equation":
            wanted, found = solutions(first), solutions(meaning)
            fits = letters_in(meaning) == letters_in(first) and all(any(_is_same(one, other) for other in wanted) for one in found) and (found or not wanted)
            statuses.append("ok" if fits else "check")
            notes[at] = "part" if fits and len(found) < len(wanted) else None
        elif kind == "inequality" and own == "inequality":
            statuses.append("ok" if _boundary(meaning) == _boundary(first) else "check")
        elif kind == "two_letters" and own in ("two_letters", "equation"):
            if tree_of(meaning["right"])[0] == "or":  # two straight lines meet once, so x has one value
                statuses.append("check" if point else "unverified")
            elif point:
                statuses.append(_fits(point, meaning))
            elif any(_same_line(one, meaning) for one in given):
                statuses.append("ok")
            elif letters_in(meaning) <= letters_in(first) and (met := _meet(first, meaning)) is not None:
                given.append(meaning)
                point, notes[at] = met, "second" if met else "never"
                statuses.append("start" if met else "unverified")
            else:
                statuses.append("unverified")
        else:
            statuses.append("check")
    answers = _answers(meanings, statuses, kind)
    return {"statuses": statuses, "notes": notes, "finished": _finished(meanings, statuses, kind, answers, point), "answers": answers, "given": given}


def _alone(meaning: dict, kind: str) -> str | None:
    """A statement that is right or wrong by itself. None if it depends on the question."""
    left, right = tree_of(meaning["left"]), tree_of(meaning["right"])
    if kind == "same":
        if left[0] == "int" and len(left) == 2:
            return "ok" if _is_integral(left[1], right) else "check"
        return "ok" if _is_same(value_of(left), value_of(right)) else "check"
    return None


def _is_integral(inside: tuple, answer: tuple) -> bool:
    """Differentiate the answer and compare. It needs the constant c."""
    before, after = value_of(inside), value_of(answer)
    letter, c = _letter(before), Symbol("c", real=True)
    return _is_same(diff(after, letter), before) and _is_same(diff(after, c), Integer(1))


def _does_task(first: dict, meaning: dict) -> bool:
    task, answer = tree_of(first["left"]), tree_of(meaning["right"])
    if meaning["left"] not in (bare(first["left"]), first["left"]):
        return False
    if task[0] == "int" and len(task) == 2:
        return _is_integral(task[1], answer)
    return _is_same(value_of(task), value_of(answer))


def _parts_of_line(meaning: dict):
    """a, b and c of ax + by = c, or None if it is not a straight line. Letters in the order of the alphabet, so x before y."""
    rest = expand(value_of(tree_of(meaning["left"])) - value_of(tree_of(meaning["right"])))
    return rest if Poly(rest, *rest.free_symbols).total_degree() <= 1 else None


def _same_line(one: dict, other: dict) -> bool:
    a, b = (expand(value_of(tree_of(m["left"])) - value_of(tree_of(m["right"]))) for m in (one, other))
    if a.free_symbols != b.free_symbols:
        return False
    first, second = (Poly(rest, *sorted(a.free_symbols, key=str)) for rest in (a, b))
    return first.monic() == second.monic()


def _meet(one: dict, other: dict) -> dict | None:
    """Where two straight lines meet. {} if they never do, and None if one is not a straight line."""
    from sympy import linsolve
    a, b = _parts_of_line(one), _parts_of_line(other)
    if a is None or b is None:
        return None
    letters = sorted(a.free_symbols | b.free_symbols, key=str)
    found = [*linsolve([a, b], *letters)]
    return dict(zip(letters, found[0])) if found and not any(value.free_symbols for value in found[0]) else {}


def _fits(point: dict, meaning: dict) -> str:
    if not letters_in(meaning) <= {str(letter) for letter in point}:
        return "check"
    left, right = (value_of(tree_of(meaning[side])).subs(point) for side in ("left", "right"))
    return "ok" if _is_same(left, right) else "check"


def _about_line(given: list[dict], meaning: dict) -> str:
    if not given or (rest := _parts_of_line(given[0])) is None or {str(letter) for letter in rest.free_symbols} != {"x", "y"}:
        return "unverified"
    x, y = Symbol("x", real=True), Symbol("y", real=True)
    a, b, end = rest.coeff(x), rest.coeff(y), rest.subs({x: 0, y: 0})
    wanted = {"slope": -a / b, "yint": -end / b, "xint": -end / a}[meaning["left"]]
    return "ok" if _is_same(wanted, value_of(tree_of(meaning["right"]))) else "check"


def _answers(meanings, statuses, kind) -> dict:
    """The values they found: {"x": [2, 3]}."""
    found: dict = {}
    for meaning, status in zip(meanings, statuses):
        left, right = meaning["left"], meaning["right"]
        if right in LETTERS:
            left, right = right, left
        if status not in ("ok", "start") or meaning.get("sign") or left not in LETTERS or not is_plain(right) or kind not in ("equation", "two_letters"):
            continue
        found.setdefault(left, []).extend(value for value in solutions({"left": left, "right": right}) if value not in found.get(left, []))
    return found


def _finished(meanings, statuses, kind, answers, point) -> bool:
    if any(status not in ("ok", "start") for status in statuses):
        return False
    last = meanings[-1]
    if kind == "equation":
        wanted = solutions(meanings[0])
        return len(meanings) > 1 and bool(wanted) and len(answers.get(next(iter(letters_in(meanings[0]))), [])) == len(wanted)
    if kind == "two_letters":
        return bool(point) and len(answers) == 2
    if kind == "inequality":
        sides = [last["left"], last["right"]]
        return len(meanings) > 1 and valid(last) == "inequality" and any(side in LETTERS for side in sides) and any(map(is_plain, sides))
    if kind == "task":
        return len(meanings) > 1 and last["left"] == bare(meanings[0]["left"]) and _is_done(meanings[0], last["right"])
    return len(meanings) == 1 and kind == "same" and (is_plain(last["right"]) or is_plain(last["left"]) or bool(letters_in(last)))


def _is_done(question: dict, right: str) -> bool:
    """Is it worked out as far as the question asks?"""
    tree, task = tree_of(right), tree_of(question["left"])[0]
    if names_in(tree) & {"diff", "int", "lim", *TASKS}:
        return False
    value = value_of(tree)
    if isinstance(value, tuple) or not value.free_symbols:
        return is_plain(right)
    if task == "factor":
        while tree[0] in ("neg", "group"):
            tree = tree[1]
        return tree[0] in ("side", "*", "^")
    terms = len(Add.make_args(expand(value)))
    return value.has(sin, cos, tan) or "group" not in names_in(tree) and _count_terms(tree) == terms


def _count_terms(tree) -> int:
    return _count_terms(tree[1]) + _count_terms(tree[2]) if tree[0] in ("+", "-") else 1


# ---------------------------------------------------------------- where to look. Never the right line

def hint_for(meanings: list[dict], at: int) -> str:
    """One sentence about a wrong line. It says where to look, never what to write."""
    first, meaning = meanings[0], meanings[at]
    kind, own = valid(first), valid(meaning)
    left, right = tree_of(meaning["left"]), tree_of(meaning["right"])
    if left[0] == "int" and len(left) == 2:
        letters = {str(letter) for letter in value_of(right).free_symbols}
        if "c" not in letters:
            return "Something is missing at the end. An integral like this needs plus c."
        wanted, found = value_of(left[1]), diff(value_of(right), _letter(value_of(left[1])))
        return f"To check an integral, differentiate your answer. {_which_term(wanted, found)}"
    if kind == "inequality" and own == "inequality":
        (_, one, a), (_, other, b) = _boundary(first), _boundary(meaning)
        if a == b:
            return "Look at the sign in the middle. When you multiply or divide by a minus number, it turns around." if one[0] != other[0] else \
                "Look at the sign in the middle. Listen for, or equal to."
        return "The sign in the middle is fine. Work out the number again." if one == other else "Look at the number, and at the sign in the middle."
    if own == "about_line":
        return "First write the line as y equals a number of x, plus a number. The number with x is the slope. The other one is where it crosses the y line."
    if kind == "equation" and own == "equation":
        wanted, found = solutions(first), solutions(meaning)
        if found and all(any(_is_same(-one, other) for other in wanted) for one in found):
            return "Look at the plus and minus signs. The number is fine, but its sign is the other way round."
        if len(found) > len(wanted):
            return "This line has an answer that does not fit the question. Put each answer back in line 1."
        return "Put a number that fits this line back in line 1. The two sides are not equal there. Try going in smaller steps."
    if kind == "two_letters":
        return "Put what you know back in line 1. Look at each plus and minus sign."
    if letters_in(meaning) and own == "same" or kind == "task" and value_of(right) and not isinstance(value_of(right), tuple) and value_of(right).free_symbols:
        source = left if own == "same" else tree_of(first["left"])
        return _which_term(value_of(source), value_of(right))
    if left[0] in ("sin", "cos", "tan") or names_in(left) & {"sin", "cos", "tan"}:
        return "Work out each angle by itself first. Sin and cos of the same angle are easy to mix up."
    return "The two sides are not equal. Work out each side again."


def _which_term(wanted, found) -> str:
    letters = sorted(wanted.free_symbols | found.free_symbols - {Symbol("c", real=True)}, key=str)
    if not letters:
        return "The two sides are not equal. Work out each side again."
    try:
        rest = Poly(expand(wanted - found), *letters)
    except PolynomialError:
        return "The two sides are not equal. Work out each side again."
    places = [monom for monom, _ in rest.terms()]
    if len(places) > 1:
        return "More than one part is different. Work out one part at a time."
    words = [say_power(str(letter), power) for letter, power in zip(letters, places[0]) if power]
    return f"Look at the {' '.join(words)} part. The other parts are fine." if words else "Look at the plain number at the end. The other parts are fine."


# ---------------------------------------------------------------- saying it

def say_power(base: str, power: int) -> str:
    return base if power == 1 else f"{base} {'squared' if power == 2 else 'cubed' if power == 3 else f'to the power of {power}'}"


def say(side: str) -> str:
    return _say(tree_of(side))


def say_value(value) -> str:
    """A number that we worked out: 5, "minus 5", "7 by 2" or "root 2"."""
    if value.is_Rational:
        return say_rational(value)
    return f"about {say_number(Fraction(str(value.evalf(4))))}" if value > 0 else f"about minus {say_number(Fraction(str(abs(value.evalf(4)))))}"


def _say(tree: tuple) -> str:
    kind, *parts = tree
    if kind == "number":
        return say_number(parts[0])
    if kind == "letter":
        return "theta" if parts[0] == "θ" else parts[0]
    if not parts:
        return {"pi": "pi", "inf": "infinity", UNKNOWN: "what", "slope": "the slope", "xint": "the x intercept", "yint": "the y intercept"}[kind]
    if kind == "or":
        return ", or ".join(map(_say, parts))
    if kind == "point":
        return f"{_say(parts[0])} comma {_say(parts[1])}"
    if kind == "group":
        return _say(parts[0]) if parts[0][0] in ("number", "letter") else f"open bracket {_say(parts[0])} close bracket"
    if kind == "neg":
        return f"minus {_say(parts[0])}"
    if kind in ("+", "-"):
        left, right = map(_say, parts)
        comma = "," if any(mark in (parts[0] if parts[0][0] not in "+-" else parts[0][-1])[0] for mark in ("/", "^", "side")) and " " in left and len(left) > 8 else ""
        return f"{left}{comma} {'plus' if kind == '+' else 'minus'} {right}"
    if kind == "side":
        left, right = map(_say, parts)
        return f"{left}{', ' if left.endswith('bracket') or parts[0][0] == '^' or parts[1][0] in ('sin', 'cos', 'tan') else ' '}{right}"
    if kind == "*":
        return f"{_say(parts[0])} into {_say(parts[1])}"
    if kind == "/":
        top = parts[0][1] if parts[0][0] == "group" else parts[0]
        whole = parts[0][0] == "group" and top[0] in ("+", "-")
        return f"the whole of {_say(top)}, by {_say(parts[1])}" if whole else f"{_say(parts[0])} by {_say(parts[1])}"
    if kind == "^":
        base, power = parts
        inside = base[1] if base[0] == "group" else base
        if inside[0] in ("sin", "cos", "tan") and power[0] == "number" and power[1] in (2, 3):
            return f"{inside[0]} {'squared' if power[1] == 2 else 'cubed'} {_say(inside[1])}"
        comma = "," if base[0] == "group" else ""
        if power[0] == "number" and power[1].denominator == 1:
            return say_power(_say(base) + comma, int(power[1])) if power[1] != 1 else f"{_say(base)}{comma} to the power of 1"
        return f"{_say(base)}{comma} to the power of {_say(power)}"
    if kind in ("sqrt", "cbrt"):
        return f"the {'square' if kind == 'sqrt' else 'cube'} root of {_say(parts[0])}"
    if kind in ("sin", "cos", "tan"):
        return f"{kind} {_say(parts[0])}"
    if kind == "diff":
        return f"the derivative of {_say(parts[0])}"
    if kind == "int":
        return f"the integral of {_say(parts[0])}" if len(parts) == 1 else f"the integral from {_say(parts[0])} to {_say(parts[1])}, of {_say(parts[2])}"
    if kind == "lim":
        return f"the limit, as {_say(parts[0])} goes to {_say(parts[1])}, of {_say(parts[2])}"
    if kind in ("dist", "slope", "mid"):
        name = {"dist": "the distance from", "slope": "the slope from", "mid": "the midpoint of"}[kind]
        return f"{name} {_say(parts[0])} comma {_say(parts[1])}, {'and' if kind == 'mid' else 'to'} {_say(parts[2])} comma {_say(parts[3])}"
    return f"{'factorise' if kind == 'factor' else kind} {_say(parts[0])}"

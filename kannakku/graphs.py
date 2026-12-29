"""Hear a graph. The page plays it from left to right, and the tone goes up where the graph goes up (sweep() in static/sound.js).

"Play the graph of x squared", or "play the graph" for the open question. The words around it are fixed, and SymPy works out the numbers.
While their own question is open, we don't say where the graph crosses, because that is the answer. They can hear it.
"""

import math
import re
from itertools import combinations

from sympy import Poly, PolynomialError, Symbol, diff, expand, lambdify, solve

from kannakku import higher, letters
from kannakku.higher_maths import Ask, letters_in, read, say, say_value, solutions, tree_of, valid, value_of
from kannakku.notebook import MAX_TEXT, SMALL_WORDS, _Turn
from kannakku.replies import ENGLISH, reply

LISTEN = "Listen from left to right. The tone is higher where the graph is higher. It shakes below the x line, and you hear a tick at the y line."
CANT = "I can't play that graph. I can play a line or a curve, such as, y equals 2 x plus 1, or x squared minus 4."
WHICH = "Which graph? Say it like this. Play the graph of x squared."
MINUS = "This is the left side of line 1, minus the right side."
CROSSES = "The answer is where it crosses the x line."
MEET = "Now both together. The answer is where the two tones become one."
AGAIN = "To hear it again, say, repeat."
MIDDLE = "It goes through the middle, where x and y are both zero."
SENTENCES = (LISTEN, CANT, WHICH, MINUS, CROSSES, MEET, AGAIN)
QUESTION = "question"  # the graph of the open question, not of a line that they named
POINTS = 121
NARROWEST = 5.0  # show x from minus 5 to 5 at least
WAVES = {"sinx": ("It is a wave. It starts at zero, goes up to 1, and then down to minus 1. One whole wave takes 360 degrees.", math.sin),
         "cosx": ("It is a wave. It starts at 1, goes down to minus 1, and comes up again. One whole wave takes 360 degrees.", math.cos)}
_X = Symbol("x", real=True)
_GRAPH = re.compile(r"\b(?:graphs?|plot|curve|parabola)\b", re.IGNORECASE)
_AROUND = re.compile(r"\b(?:play|playing|hear|show|draw|plot|make|give|listen|to|the|a|an|of|for|me|graphs?|curves?|parabola|how|does|do|did|look|looks|like|sound|sounds|what|is|can|could|would|will|you|i|want|please|again|"
                     r"my|this|that|it|its|question|equation|let|tell|about|see|now|ok|okay|so|in|on|line|and)\b", re.IGNORECASE)
_Y_IS = re.compile(r"^\W*(?:y|why|f of x|f x|f\s*\(\s*x\s*\))\s*(?:=|equals?(?: to)?|is(?: equal to)?)\s*", re.IGNORECASE)


def starts(heard: str, notebook: dict, language: str) -> bool:
    if language != ENGLISH or notebook["pending"] or len(heard) > MAX_TEXT:
        return False
    if notebook.get("graph") and _again(heard, notebook):
        return True
    return bool(_GRAPH.search(heard)) and not higher.meaning_in(heard)


def _again(heard: str, notebook: dict) -> bool:
    turn = _Turn(heard, notebook, None, ENGLISH, [])
    return turn.match_command() == ("repeat", None) or bool(turn.words & {"again", "replay"}) and turn.words <= SMALL_WORDS | {"play", "again", "replay", "hear", "once", "more", "can", "i", "you"}


def load_graph(graph, book: dict) -> str:
    """The graph they heard last, sent back by the page. Raises ValueError."""
    if not isinstance(graph, str) or len(graph) > MAX_TEXT or graph != QUESTION and graph not in WAVES and not _is_function(graph) or graph == QUESTION and not book["lines"]:
        raise ValueError("bad graph")
    return graph


def take_turn(heard: str, notebook: dict) -> dict:
    spoken: list[dict] = []

    def tell(text: str, **more) -> None:
        spoken.append({"text": text, "language": ENGLISH, "side": "centre", **more})

    asked = notebook["graph"] if notebook.get("graph") and _again(heard, notebook) else _asked(heard, notebook)
    curves = _of_question(notebook["lines"]) if asked == QUESTION else [asked] if asked else []
    book = {**notebook, "graph": asked if curves else None}
    if not curves:
        tell(CANT if asked is None or asked == QUESTION and notebook["lines"] else WHICH)
        return {"heard": heard.strip(), "action": "unclear", "notebook": book, "say": spoken, "slip": None, "topic": None}
    tell(LISTEN, hint=True)
    open_question = bool(notebook["lines"]) and not higher.finished([{"meaning": _plain(line["meaning"])} for line in notebook["lines"]])
    for number, curve in enumerate(curves, 1):
        if len(curves) > 1:
            tell(reply("line", ENGLISH, n=number))
        elif asked == QUESTION and _plain(notebook["lines"][0]["meaning"])["right"] not in ("0", "?") and valid(_plain(notebook["lines"][0]["meaning"])) == "equation":
            tell(MINUS)
        else:
            tell(f"The graph of y equals {say(curve)}.")
        tell("", graph=points_of([curve]))
        hides = open_question and (asked == QUESTION or _tells_the_answer(curve, notebook["lines"]))
        for fact in facts(curve, hides):
            tell(fact)
    if asked == QUESTION and open_question:
        kind = valid(_plain(notebook["lines"][0]["meaning"]))
        if kind == "equation":
            tell(CROSSES)
        elif len(curves) > 1:
            tell(MEET)
            tell("", graph=points_of(curves))
    tell(AGAIN, hint=True)
    return {"heard": heard.strip(), "action": "graph", "notebook": book, "say": spoken, "slip": None, "topic": None}


# ---- which graph

def _asked(heard: str, notebook: dict) -> str | None:
    """The right side of "y = ...", QUESTION when they did not name one, or None if we can't play it."""
    before, after = _GRAPH.split(heard, maxsplit=1)
    for text in (after, before):  # "the graph of x squared", "how does y = 2x look on a graph"
        named = " ".join(_AROUND.sub(" ", _Y_IS.sub("", re.sub(r"^\W*(?:of|for)\b", "", text))).split())
        if re.search(r"\w", named):
            return _function(named)
    return QUESTION if notebook["lines"] or not notebook.get("graph") else notebook["graph"]


def _function(text: str) -> str | None:
    text = _Y_IS.sub("", text).strip(" ,.?!")
    wave = re.sub(r"\W|\bof\b", "", text.lower()).replace("sine", "sin").replace("cosine", "cos")
    if wave in WAVES:
        return wave
    try:
        if "=" in text or re.search(r"\bequals?\b", text):
            [made] = read(text)
            return _y_of(made)
        [made] = read(f"{text} = 0")
        curve = made["left"]
        if letter := next(iter(letters_in(made)), None):
            curve = curve.replace(letter, "x")
        return curve if _is_function(curve) else None
    except (Ask, ValueError, PolynomialError):
        return None


def _is_function(curve: str) -> bool:
    """A line or a curve that we can describe: a polynomial in x, up to x cubed."""
    try:
        value = expand(value_of(tree_of(curve)))
        return value.free_symbols <= {_X} and value.is_polynomial() and Poly(value, _X).degree() <= 3 and all(number.is_Rational for number in Poly(value, _X).all_coeffs())
    except (ValueError, TypeError, AttributeError, PolynomialError):
        return False


def _y_of(meaning: dict) -> str | None:
    """x + y = 5 as "5-x". None if it is not a straight line, or has other letters."""
    if letters_in(meaning) != {"x", "y"} or meaning.get("sign"):
        return None
    y = Symbol("y", real=True)
    found = solve(value_of(tree_of(meaning["left"])) - value_of(tree_of(meaning["right"])), y)
    return _written(found[0]) if len(found) == 1 and _is_function(_written(found[0])) else None


def _written(value) -> str:
    return str(expand(value)).replace("**", "^").replace("*", "").replace(" ", "")


def _plain(meaning: dict) -> dict:
    try:
        letter = letters.of_meaning(meaning)
    except ValueError:
        return meaning
    return letters._meaning(meaning, letter, "x") if letter else meaning


def _of_question(lines: list[dict]) -> list[str]:
    """What to play for the student's own question. [] if it has no graph that we know."""
    if not lines:
        return []
    first = _plain(lines[0]["meaning"])
    try:
        kind, tree = valid(first), tree_of(first["left"])
        if kind == "two_letters":
            made = [_y_of(line["meaning"]) for line in lines[:2] if line["status"] == "start"]
            return made if all(made) else []
        if kind == "equation":
            curve = first["left"] if first["right"] == "0" else _written(value_of(tree) - value_of(tree_of(first["right"])))
        elif tree[0] in ("diff", "expand", "factor", "simplify") or tree[0] == "int" and len(tree) == 2:
            curve = _written(value_of(tree[1]))
        else:
            return []
        return [curve] if _is_function(curve) and expand(value_of(tree_of(curve))).free_symbols else []
    except (ValueError, TypeError, IndexError, PolynomialError):
        return []


def _tells_the_answer(curve: str, lines: list[dict]) -> bool:
    """They ask for a graph by its name, but it crosses where their open question has its answer."""
    if curve in WAVES:
        return False
    first = _plain(lines[0]["meaning"])
    try:
        if valid(first) != "equation":
            return valid(first) == "two_letters"
        return bool({*(solutions({"left": curve, "right": "0"}) or ())} & {*(solutions(first) or ())})
    except (ValueError, TypeError, PolynomialError):
        return True


# ---- what it is like

def facts(curve: str, hides: bool = False) -> list[str]:
    """What a sighted student sees at once. hides: no numbers, because they may be the answer."""
    if curve in WAVES:
        return [WAVES[curve][0]]
    value = expand(value_of(tree_of(curve)))
    line = Poly(value, _X)
    degree, top, at_zero = line.degree(), line.LC(), value.subs(_X, 0)
    if degree < 1:
        return [f"It is a flat line. Its height is always {say_value(value)}."]
    crosses = [root for root in solutions({"left": curve, "right": "0"}) or ()]
    if degree == 1:
        said = [f"It is a straight line. It goes {'up' if top > 0 else 'down'} as you move right."]
        numbers = [f"For each step to the right, it goes {'up' if top > 0 else 'down'} by {say_value(abs(top))}."]
    elif degree == 2:
        turn = -line.coeff_monomial(_X) / (2 * top)
        said = [f"It is a curve like the letter U{'' if top > 0 else ', upside down'}."]
        numbers = [f"Its {'lowest' if top > 0 else 'highest'} point is where x is {say_value(turn)}, and y is {say_value(value.subs(_X, turn))}."]
    else:
        turns = [root for root in solutions({"left": _written(diff(value, _X)), "right": "0"}) or ()]
        ways = ("up", "down", "up") if top > 0 else ("down", "up", "down")
        said = [f"It goes {ways[0]}, then {ways[1]}, and then {ways[2]} again." if len(turns) == 2 else f"It goes {ways[0]} all the way."]
        numbers = []
    if degree > 1:
        said.append({0: "It never reaches the x line.", 1: "It meets the x line once."}.get(len(crosses), f"It meets the x line {len(crosses)} times."))
    if hides:
        return said
    if at_zero == 0 and crosses == [0]:
        return [*said, *numbers, MIDDLE]
    where = f", and the x line at {', and '.join(map(say_value, crosses))}" if crosses else ""
    return [*said, *numbers, f"It crosses the y line at {say_value(at_zero)}{where}."]


def points_of(curves: list[str]) -> dict:
    """The heights from left to right, from -1 to 1, for every curve on the same page. zero: where the y line is, from 0 to 1."""
    if curves[0] in WAVES:
        wave = WAVES[curves[0]][1]
        return {"curves": [[round(wave(math.radians(720 * at / (POINTS - 1) - 360)), 3) for at in range(POINTS)]], "zero": 0.5}
    values = [expand(value_of(tree_of(curve))) for curve in curves]
    special = [0.0]  # the page must show where it crosses, where it turns and where two lines meet
    for part in [*values, *(diff(value, _X) for value in values), *(one - other for one, other in combinations(values, 2))]:
        special += [float(root) for root in (solutions({"left": _written(part), "right": "0"}) or () if part.free_symbols else ())]
    wide = max(NARROWEST, *(1.25 * abs(place) for place in special))
    heights = [lambdify(_X, value, "math") for value in values]
    ends = max(abs(height(end)) for height in heights for end in (-wide, wide))
    page = min(2 * wide, ends) if any(value.free_symbols for value in values) else 2 * wide  # a flat line is not at the top of the page
    high = max(page, ends / 10, *(1.1 * abs(height(place)) for height in heights for place in special))  # ends / 10: a very steep line still takes some time
    seen = [place for place in (wide * at / 1000 for at in range(-1000, 1001)) if all(abs(height(place)) <= high for height in heights)]
    first, last = seen[0], seen[-1]
    across = [first + (last - first) * at / (POINTS - 1) for at in range(POINTS)]
    return {"curves": [[round(height(place) / high, 3) for place in across] for height in heights], "zero": round(-first / (last - first), 3)}

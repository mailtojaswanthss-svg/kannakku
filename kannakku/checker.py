"""Checks a step by comparing solutions. Code decides here, never an AI model."""

from fractions import Fraction

from sympy import Expr, Poly, Rational, Symbol

from kannakku.parser import read_side

X = Symbol("x")


def check(previous: dict, current: dict) -> str:
    """Compare two equations. Returns "ok", "check" or "unverified"."""
    before, after = _solution(previous), _solution(current)
    if before is None or after is None:
        return "unverified"
    return "ok" if before == after else "check"


def has_x(meaning: dict) -> bool:
    return "x" in meaning["left"] + meaning["right"]


def is_equal(meaning: dict) -> bool | None:
    """A line without x, such as 1/2 + 1/3 = 5/6: are both sides the same number? None if it has x, or divides by zero."""
    if has_x(meaning):
        return None
    try:
        return _to_sympy(read_side(meaning["left"])) == _to_sympy(read_side(meaning["right"]))
    except ValueError:
        return None


def side_at_answer(meaning: dict) -> tuple[Rational, Rational] | None:
    """The answer, and what both sides are worth when it is put back. None if there is not exactly one answer."""
    if (answer := _solution(meaning)) is None:
        return None
    return answer, Rational(_to_sympy(read_side(meaning["left"])).subs(X, answer))


def _solution(meaning: dict) -> Rational | None:
    """The one value of x that fits, or None if we cannot be sure there is exactly one."""
    try:
        difference = _to_sympy(read_side(meaning["left"])) - _to_sympy(read_side(meaning["right"]))
    except (KeyError, TypeError, ValueError):
        return None
    line = Poly(difference, X)
    if line.degree() != 1:
        return None  # like 3 = 3 (always true) or x = x + 1 (never true)
    slope, constant = line.all_coeffs()
    return -constant / slope


def _to_sympy(tree) -> Expr:
    """Turn our tree into SymPy maths. Raises ValueError for anything that is not simple and linear."""
    if tree == "x":
        return X
    if isinstance(tree, Fraction):
        return Rational(tree.numerator, tree.denominator)
    sign, *parts = tree
    values = [_to_sympy(part) for part in parts]
    if len(values) == 1:
        return -values[0]
    left, right = values
    if sign == "+":
        return left + right
    if sign == "-":
        return left - right
    if sign == "*":
        if left.has(X) and right.has(X):
            raise ValueError("x times x is a power")
        return (left * right).expand()
    if right.has(X) or right == 0:
        raise ValueError("cannot divide by x or by zero")
    return (left / right).expand()

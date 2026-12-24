from fractions import Fraction

import pytest

from kannakku.checker import check


def meaning(equation):
    left, right = equation.split("=")
    return {"left": left, "right": right}


def equation(p, q, r, t):
    """px + q = rx + t, for example 5x+3=2x+24."""
    return f"{p}x+({q})={r}x+({t})"


# Each question is px + q = rx + t.
QUESTIONS = [(2, 5, 0, 15), (3, -4, 0, 11), (5, 3, 2, 24), (4, 7, 1, -2), (6, -5, 2, 7),
             (7, 2, 3, 30), (9, -1, 4, 9), (3, 10, 1, 4), (8, 6, 5, 21), (10, -3, 7, 6)]


def right_steps(p, q, r, t):
    return [
        (p - r, q, 0, t),               # x moved to one side
        (p, 0, r, t - q),               # number moved to the other side
        (p - r, 0, 0, t - q),           # both moved
        (2 * p, 2 * q, 2 * r, 2 * t),   # both sides doubled
        (p, q + 3, r, t + 3),           # 3 added to both sides
    ]


def wrong_steps(p, q, r, t):
    return [
        (p - r, 0, 0, t + q),           # sign error on the number
        (p + r + 1, q, 0, t),           # wrong x total
        (p - r, 0, 0, t - q + 1),       # arithmetic slip
        (p, q + 3, r, t),               # only one side changed
        (p, q, 2 * r, 2 * t),           # only one side multiplied
    ]


RIGHT = [(question, step) for question in QUESTIONS for step in right_steps(*question)]
WRONG = [(question, step) for question in QUESTIONS for step in wrong_steps(*question)]


def fits(step, x):
    """Put x into the equation with plain arithmetic, without using our checker."""
    p, q, r, t = step
    return p * x + q == r * x + t


def solution(question):
    p, q, r, t = question
    return Fraction(t - q, p - r)


def test_the_100_steps_really_are_right_and_wrong():
    assert len(RIGHT) == len(WRONG) == 50
    assert all(fits(step, solution(question)) for question, step in RIGHT)
    assert not any(fits(step, solution(question)) for question, step in WRONG)


@pytest.mark.parametrize("question, step", RIGHT)
def test_right_steps_are_ok(question, step):
    assert check(meaning(equation(*question)), meaning(equation(*step))) == "ok"


@pytest.mark.parametrize("question, step", WRONG)
def test_wrong_steps_are_never_ok(question, step):
    assert check(meaning(equation(*question)), meaning(equation(*step))) == "check"


@pytest.mark.parametrize("previous, current, expected", [
    ("(x+1)/2=3", "x+1=6", "ok"),
    ("(x+1)/2=3", "x+1=5", "check"),
    ("(x+1)/2=3", "x+1/2=3", "check"),        # the two meanings are not the same
    ("2(x+3)=10", "2x+6=10", "ok"),
    ("2(x+3)=10", "2x+3=10", "check"),        # forgot to multiply the 3
    ("x/4=-3", "x=-12", "ok"),
    ("-2x=8", "x=-4", "ok"),
    ("-2x=8", "x=4", "check"),
    ("3x=1", "x=1/3", "ok"),
    ("2x+5=15", "x=5", "ok"),                 # jumping steps is fine
    ("5x+3=2x+24", "21=3x", "ok"),            # sides swapped
])
def test_other_steps(previous, current, expected):
    assert check(meaning(previous), meaning(current)) == expected


@pytest.mark.parametrize("odd", [
    "3=3", "x=x", "0x=5", "x+1=x+2", "3=4",   # every x works, or none does
    "x*x=4", "x*x-x*x+x=5",                   # powers
    "x=y", "y=5", "x+y=5",                    # another unknown
    "10/x=2", "x/x+x=1", "x/0=5", "5/(x-x)=1",
    "", "=", "x^2=4", "x=5;1",
])
def test_unsure_is_always_unverified(odd):
    left, _, right = odd.partition("=")
    strange, normal = {"left": left, "right": right}, meaning("x=5")
    assert check(normal, strange) == "unverified"
    assert check(strange, normal) == "unverified"
    assert check(strange, strange) == "unverified"

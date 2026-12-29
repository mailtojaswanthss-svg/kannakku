"""A wrong hint is worse than no hint. So we make thousands of slips, and check that each is named right or not at all."""

import random
from collections import Counter

import pytest

from kannakku.checker import check
from kannakku.practice import FOR_SLIP
from kannakku.replies import REPLIES
from kannakku.slips import find_slip, is_unrelated


def slip(above, line):
    return find_slip(*(dict(zip(("left", "right"), text.split("="))) for text in (above, line)))


@pytest.mark.parametrize("above,line,expected", [
    ("2x+5=15", "2x=20", ("sign", "5")),
    ("5x+3=2x+24", "3x=27", ("sign", "3")),
    ("5x+3=2x+24", "7x+3=24", ("sign", "2 x")),
    ("15=2x+5", "20=2x", ("sign", "5")),
    ("2x+5=15", "2x=15", ("lost", "5")),
    ("2x+5=15", "7x=15", ("joined", "")),
    ("2(x+3)=16", "2x+3=16", ("bracket", "")),
    ("(x+1)/2=3", "x/2+1=3", ("bracket", "")),
    ("9-(x+2)=4", "9-x+2=4", ("bracket", "")),
    ("2x=10", "x=10", ("one_side", "2")),
    ("(x+1)/2=3", "x+1=3", ("one_side", "2")),
    ("2x=10", "x=20", ("opposite", "2")),
    ("x/2=5", "x=5/2", ("opposite", "2")),
    ("2x=10", "x=8", ("took_away", "2")),
    ("2x=10", "x=2/10", ("upside_down", "")),
    ("-2x=10", "x=5", ("minus", "")),
    ("2x+5=15", "2x=11", ("numbers", "")),
    ("5x+3=2x+24", "4x=21", ("x_part", "")),
])
def test_names_the_slip(above, line, expected):
    assert slip(above, line) == expected


@pytest.mark.parametrize("above,line", [
    ("2x+5=15", "x=10"),  # the sign of the 5, or no division? Both give 10
    ("2x=-2", "x=-4"),  # took away 2, or multiplied by 2?
    ("2x+5=15", "3x=40"),
    ("5x+3=2x+24", "x=1"),
    ("x+1/2=3", "x+1=6"),  # the plain numbers were multiplied by 2, but not the x. So the x part is not "fine"
    ("x-1/3=2", "x-1=6"),
    ("3=x+1/2", "6=x+1"),
    ("2x+3/4=5", "2x+3=20"),
    ("x+2/4=1", "x+2=4"),
    ("x+1/2=5/3", "x+3=10"),
])
def test_says_nothing_when_it_cannot_tell(above, line):
    assert slip(above, line) is None


@pytest.mark.parametrize("above,line,expected", [
    ("x+1/2=3", "x=5/3", ("numbers", "")),  # no part was multiplied, so only the sum can be wrong
    ("x+1/2=3", "x=7/2", ("sign", "1 by 2")),
])
def test_a_fraction_does_not_hide_another_slip(above, line, expected):
    assert slip(above, line) == expected


def test_a_half_cleared_fraction_is_never_blamed_on_the_wrong_part():
    for under in range(2, 6):
        for top in range(1, 8):
            for right in range(1, 8):
                for sign in "+-":
                    if top % under:
                        found = slip(f"x{sign}{top}/{under}={right}", f"x{sign}{top}={right * under}")
                        assert found is None or found[0] not in ("numbers", "x_part")


def test_a_half_cleared_fraction_is_still_a_step_and_not_a_new_question():
    above, line = {"left": "x+1/2", "right": "3"}, {"left": "x+1", "right": "6"}
    assert not is_unrelated(above, line)


def signed(number):
    return f"+{number}" if number >= 0 else str(number)


def made_up_slips():
    """(above, wrong line, what the student did wrong), written here without any code from slips.py."""
    for _ in range(3000):
        x, a, b = random.randint(-9, 12), random.randint(2, 9), random.choice([-1, 1]) * random.randint(1, 15)
        more = a + random.randint(1, 5)
        c = a * x + b
        size = abs(b)
        yield f"{a}x{signed(b)}={c}", f"{a}x={c + b}", ("sign", str(size))
        yield f"{a}x{signed(b)}={c}", f"{a}x={c}", ("lost", str(size))
        yield f"{a}x{signed(b)}={c}", f"{a}x={c - b + random.choice([-10, -1, 1, 10])}", ("numbers", "")
        yield f"{a}x={a * x}", f"x={a * x}", ("one_side", str(a))
        yield f"{a}x={a * x}", f"x={a * a * x}", ("opposite", str(a))
        yield f"{a}x={a * x}", f"x={a * x - a}", ("took_away", str(a))
        yield f"{a}(x{signed(b)})={a * (x + b)}", f"{a}x{signed(b)}={a * (x + b)}", ("bracket", "")
        yield f"{more}x{signed(b)}={a}x+{more * x + b - a * x}".replace("+-", "-"), \
            f"{more + a}x{signed(b)}={more * x + b - a * x}", ("sign", f"{a} x")


def test_thousands_of_made_up_slips():
    random.seed(7)
    named, wrong = Counter(), []
    for above, line, truth in made_up_slips():
        if check(*(dict(zip(("left", "right"), text.split("="))) for text in (above, line))) != "check":
            continue  # by luck, this line is right
        found = slip(above, line)
        named[found is not None] += 1
        if found not in (truth, None):
            wrong.append((above, line, truth, found))
    # Two slips can give the same line: from 2x + 5 = 6, "2x = 11" is the sign of the 5, or 10 too many.
    # Then the common slip is named. So a sum that is 10 too big may be called something else, but nothing else may.
    assert not [case for case in wrong if case[2][0] != "numbers"], wrong[:10]
    assert len(wrong) < 0.01 * named.total(), wrong[:10]
    assert named[True] > 0.9 * named.total()


def test_every_slip_has_words_and_practice():
    kinds = {name.removeprefix("slip_") for name in REPLIES if name.startswith("slip_")} - {"unknown"}
    assert kinds == set(FOR_SLIP)

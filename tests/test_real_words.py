"""Words real people use: "um", "cross", "one third", "line one". 11 strangers in a public voice set showed us that we lost their lines."""

import random
from fractions import Fraction

import pytest

from kannakku.parser import FILLERS, PARTS, parse, read_side
from kannakku.slips import amount
from tests.test_notebook import Session

NOT_CLEAR = "I didn't get that. Please say it again, or say, help."


def value(side):
    return amount(read_side(side))


@pytest.mark.parametrize("words, left, right", [
    ("uh 2x plus 5 equals 15", "2x+5", "15"), ("Ah, 9x minus 2 equals 25.", "9x-2", "25"), ("1.25 times uh 1.5 equals 1.875", "1.25*1.5", "1.875"),
    ("X equals ER 5.", "x", "5"), ("अं, 2x plus 5 equals 15", "2x+5", "15"), ("ஆ, 2x equals 10", "2x", "10"), ("well, 2x equals 10", "2x", "10"),
    ("3 cross 4 equals 12", "3*4", "12"), ("Linear equation: five x minus three equals seventeen.", "5x-3", "17"), ("My equation is 2x equals 10", "2x", "10"),
    ("One third times three equals one.", "(1/3)*3", "1"), ("two thirds plus one third equals one", "2/3+1/3", "1"), ("half plus half equals one", "1/2+1/2", "1"),
    ("a third plus a quarter equals 7 by 12", "1/3+1/4", "7/12"), ("9 tenths divided by 0.3 equals 3.", "(9/10)/0.3", "3"), ("6 divided by one half equals 12", "6/(1/2)", "12"),
    ("x plus one third equals 2", "x+1/3", "2"), ("x equals minus three quarters", "x", "-3/4"), ("half of x equals 4", "(1/2)*x", "4"), ("one half x equals 4", "(1/2)x", "4"),
    ("half of 10 equals 5", "(1/2)*10", "5"), ("two and a half plus one equals three and a half", "2.5+1", "3.5"), ("x equals twenty two and half", "x", "22.5"),
    ("twice x equals 10", "2x", "10"), ("thrice x plus 1 equals 7", "3x+1", "7"),
])
def test_what_people_say(words, left, right):
    assert parse(words) == [{"left": left, "right": right}]


@pytest.mark.parametrize("words", [
    "third equals 3", "x third equals 3", "2 one half equals 1", "twenty one thirds equals 7", "one third one third equals 3", "x one half equals 3", "x and a half equals 3",
    "2.5 and a half equals 3", "0.5 thirds equals 1", "half percent of 200 equals 1", "two point oh five equals 2", "um equals um", "x equals um", "5 um 3 equals 53", "2 uh x plus equals 5",
])
def test_we_still_never_guess(words):
    assert parse(words) == []


def test_half_of_a_sum_has_two_meanings():
    assert [meaning["left"] for meaning in parse("half of x plus 2 equals 4")] == ["(1/2)*(x+2)", "(1/2)*x+2"]


def test_thinking_sounds_never_change_a_line():
    pick = random.Random(5)
    for _ in range(1500):
        words = pick.choice(["{} x plus {} equals {}", "{} into {} equals {}", "x by {} minus {} equals {}", "{}x என்ன {} சமம் {}", "{} percent of {} equals {}",
                             "one third x plus {} by {} equals {}", "{} x kooda {} koottina {}"]).format(*(pick.randint(2, 99) for _ in range(3))).split()
        plain = parse(" ".join(words))
        for _ in range(pick.randint(1, 3)):
            words.insert(pick.randint(0, len(words)), pick.choice(sorted(FILLERS)) + pick.choice(["", ",", "..."]))
        assert parse(" ".join(words)) == plain, words


def test_spoken_fractions_keep_their_value():
    """1,500 made-up lines. What we write down is always worth what they said, or it is not taken."""
    pick, taken = random.Random(6), 0
    tops = {"one": 1, "two": 2, "three": 3, "five": 5, "7": 7, "11": 11, "a": 1}
    signs = {"plus": lambda a, b: a + b, "minus": lambda a, b: a - b, "times": lambda a, b: a * b, "cross": lambda a, b: a * b, "divided by": lambda a, b: a / b}
    for _ in range(1500):
        parts = []
        for _ in range(2):
            top, (name, bottom) = pick.choice(list(tops)), pick.choice(list(PARTS.items()))
            number = pick.randint(2, 40)
            parts.append(pick.choice([(f"{top} {name}", Fraction(tops[top], bottom)), (str(number), Fraction(number)), (f"{number} and a half", number + Fraction(1, 2)), ("half", Fraction(1, 2))]))
        sign = pick.choice(list(signs))
        (one, first), (two, second) = parts
        meanings = parse(f"{one} {sign} {two} equals x")
        assert len(meanings) == 1 and value(meanings[0]["left"]) == (0, signs[sign](first, second)), (one, sign, two, meanings)
        taken += 1
    assert taken == 1500


@pytest.mark.parametrize("first, second", [
    ("line one 2x plus 5 equals 15", "Line two, 2x equals 10"), ("my first line is 2x + 5 = 15", "the next line is 2x = 10"), ("um, line 1: 2x + 5 = 15", "second line 2x = 10"),
    ("என் முதல் லைன் 2x + 5 = 15", "ரெண்டாவது லைன் 2x = 10"), ("पहली लाइन 2x + 5 = 15", "लाइन 2, 2x = 10"),
])
def test_naming_the_line_first(first, second):
    assert Session(first, second).lines == ["2x+5=15", "2x=10"]


@pytest.mark.parametrize("words", ["line 1, 2x = 12", "line 2, 2x = 12", "line 4, x = 5", "line 3 x = 5", "line three x = 5", "line 32x = 9", "line 3.5x = 9", "line 3 = 5", "last line x = 5"])
def test_a_named_line_never_replaces_or_guesses(words):
    s = Session("2x + 5 = 15", "2x = 10")
    assert s.hear(words) == NOT_CLEAR and s.lines == ["2x+5=15", "2x=10"]


def test_edit_works_as_before():
    s = Session("2x + 5 = 15", "2x = 20", "edit line 2, 2x = 10")
    assert s.lines == ["2x+5=15", "2x=10"]
    s.hear("edit line 2")
    assert s.hear("line 2 is 2x = 15 minus 5").startswith("Line 2.") and s.lines == ["2x+5=15", "2x=15-5"]


def test_thinking_sounds_in_commands():
    s = Session("2x + 5 = 15", "2x = 10")
    assert s.hear("um read line 1") == "Line 1. 2 x plus 5 equals 15." and s.hear("uh, what is the answer").startswith("I can't give the answer")
    s.hear("um", read_command=lambda *_: pytest.fail("this costs money"))
    assert s.reply["say"][0]["text"].startswith("I didn't hear anything") and s.lines == ["2x+5=15", "2x=10"]
    assert s.hear("uh undo") == "Undone. Removed line 2."

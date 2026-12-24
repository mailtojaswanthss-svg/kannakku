import json
from pathlib import Path

import pytest

from kannakku.parser import NUMBERS, SIGNS, TENS_BEFORE_A_UNIT, UNKNOWN, parse, read_side


def equations(text):
    return [f"{m['left']}={m['right']}" for m in parse(text)]


THE_TEN_LINES = [
    ("Two x plus five equals fifteen", ["2x+5=15"]),
    ("Three x minus four equals eleven", ["3x-4=11"]),
    ("Five x plus three equals two x plus twenty-four", ["5x+3=2x+24"]),
    ("Minus two x equals eight", ["-2x=8"]),
    ("x by four equals minus three", ["x/4=-3"]),
    ("x plus one, whole by two, equals three", ["(x+1)/2=3"]),
    ("x plus one by two equals three", ["(x+1)/2=3", "x+1/2=3"]),
    ("Two into x plus three equals ten", ["2(x+3)=10", "2x+3=10"]),
    ("Rendu x kooda anju koottina pathinanju", ["2x+5=15"]),
    ("Moonu x-la irundhu naalu kazhicha pathinonnu", ["3x-4=11"]),
]

DIGITS_AND_SYMBOLS = [
    ("2x + 5 = 15", ["2x+5=15"]),
    ("2x plus 5 equals 15.", ["2x+5=15"]),
    ("3X − 4 = 11", ["3x-4=11"]),
    ("5x + 3 = 2x + 24", ["5x+3=2x+24"]),
    ("-2x = 8", ["-2x=8"]),
    ("x/4 = -3", ["x/4=-3"]),
    ("(x + 1)/2 = 3", ["(x+1)/2=3"]),
    ("x + 1/2 = 3", ["(x+1)/2=3", "x+1/2=3"]),
    ("2 × x + 3 = 10", ["2(x+3)=10", "2x+3=10"]),
    ("2(x+3) = 10", ["2(x+3)=10"]),
    ("x ÷ 4 = 3", ["x/4=3"]),
]

TAMIL_SCRIPT = [
    ("ரெண்டு எக்ஸ் கூட அஞ்சு கூட்டினா பதினஞ்சு", ["2x+5=15"]),
    ("மூணு எக்ஸ்ல இருந்து நாலு கழிச்சா பதினொன்னு", ["3x-4=11"]),
    ("மூணு எக்ஸ்லிருந்து நாலு கழிச்சா பதினொன்னு", ["3x-4=11"]),
    ("மூன்று x-ல இருந்து நான்கு கழித்தால் பதினொன்று", ["3x-4=11"]),
    ("2x கூட 5 கூட்டினா 15.", ["2x+5=15"]),
    ("ரெண்டு எக்ஸ் பிளஸ் அஞ்சு ஈக்வல்ஸ் பதினஞ்சு", ["2x+5=15"]),
    ("எக்ஸ் பிளஸ் ஒன்னு ஹோல் பை ரெண்டு ஈக்வல்ஸ் மூணு", ["(x+1)/2=3"]),
    ("எக்ஸ் பிளஸ் ஒன்னு பை ரெண்டு ஈக்வல்ஸ் மூணு", ["(x+1)/2=3", "x+1/2=3"]),
]

MIXED = [
    ("Two eggs plus five equals fifteen", ["2x+5=15"]),
    ("Three ex minus four equals eleven", ["3x-4=11"]),
    ("rendu x plus anju equals pathinanju", ["2x+5=15"]),
    ("2 x kooda 5 koottina equals 15", ["2x+5=15"]),
    ("anju x is equal to irubathi anju", ["5x=25"]),
    ("x equals one hundred and five", ["x=105"]),
    ("x plus minus three equals two", ["x+(-3)=2"]),
    ("x plus one whole divided by two plus three equals five", ["(x+1)/2+3=5"]),
    ("two into open bracket x plus three close bracket equals ten", ["2(x+3)=10"]),
    ("three equals three", ["3=3"]),
    ("x into x equals four", ["x*x=4"]),
    ("ten by x equals two", ["10/x=2"]),
]


@pytest.mark.parametrize("text, expected", THE_TEN_LINES + DIGITS_AND_SYMBOLS + TAMIL_SCRIPT + MIXED)
def test_equations(text, expected):
    assert equations(text) == expected


@pytest.mark.parametrize("text", [
    "", "   ", "?", "hello", "first line enna", "what is the answer", "undo", "no", "read line two",
    "I bought two eggs", "two eggs", "x plus five", "two x", "equals", "x equals", "equals five",
    "edit line 2. Three x equals twenty-one",       # a command, handled before the parser
    "x equals two equals three",
    "x plus plus two equals three", "x plus equals three", "whole by two equals three",
    "x squared equals four", "x² = 4", "x^2 = 4", "x plus y equals five", "2.5x = 5", "x = 1,000",
    "two five x equals ten", "x two equals ten",    # numbers side by side: we cannot be sure
    "(x + 1 = 3", "x + 1) = 3", "() = 3",
    "x kooda anju equals ten",                      # "kooda" without "koottina"
    "moonu x la irundhu x plus two kazhicha ten",   # take away x, or x plus two?
    "two into x plus three by four equals ten",     # more than two meanings
    "x plus one by two equals x plus three by four",
])
def test_not_a_clear_equation(text):
    assert parse(text) == []


# Real Saaras text for the ten lines, but spoken by a computer voice, not by people.
ROBOT_TRANSCRIPTS = json.loads(Path(__file__).with_name("robot_transcripts.json").read_text(encoding="utf-8"))
MISHEARD = ("కూ", "கூட்டியா")  # Telugu script, or a wrong word: we must not guess


@pytest.mark.parametrize("line, text", [(int(n), t) for n, texts in ROBOT_TRANSCRIPTS.items() for t in texts])
def test_real_saaras_text(line, text):
    misheard = any(part in text for part in MISHEARD)
    assert equations(text) == ([] if misheard else THE_TEN_LINES[line - 1][1])


def test_no_spelling_is_listed_twice():
    lists = [UNKNOWN, *SIGNS.values(), *NUMBERS.values(), *TENS_BEFORE_A_UNIT.values()]
    spellings = " ".join(lists).split()
    assert sorted(set(spellings)) == sorted(spellings)


def test_equal_to_and_equals_two_are_not_mixed_up():
    assert equations("எக்ஸ் ஈக்குவல் டூ எக்ஸ்") == []


def test_untrusted_or_silly_input_is_safe():
    assert parse("__import__('os').system('dir') = x") == []
    assert parse("(" * 5000 + "x=1") == []
    assert parse("x plus " * 5000 + "one equals two") == []
    assert parse("x" + "+1/2" * 40 + "=3") == []


def test_every_number_word_up_to_99_is_one_value():
    ones = "one two three four five six seven eight nine".split()
    tens = "twenty thirty forty fifty sixty seventy eighty ninety".split()
    for t, ten in enumerate(tens, start=2):
        for o, one in enumerate(ones, start=1):
            assert equations(f"x equals {ten} {one}") == [f"x={t * 10 + o}"]


@pytest.mark.parametrize("word, value", [
    ("இருபத்தி நாலு", 24), ("இருபத்திநாலு", 24), ("இருபத்தஞ்சு", 25), ("இருபத்தொன்னு", 21),
    ("முப்பத்தாறு", 36), ("நாற்பத்தெட்டு", 48), ("தொண்ணூத்தேழு", 97), ("இருபது", 20), ("நூறு", 100),
    ("irubathi naalu", 24), ("iruvadhu", 20), ("muppathi anju", 35),
])
def test_tamil_numbers(word, value):
    assert equations(f"x equals {word}") == [f"x={value}"]


def test_a_stored_meaning_has_exactly_one_reading():
    x_plus_half = read_side("x+1/2")
    assert x_plus_half == ("+", "x", ("/", 1, 2))
    assert read_side("(x+1)/2") == ("/", ("+", "x", 1), 2)
    assert read_side("3/4x") == ("*", ("/", 3, 4), "x")


@pytest.mark.parametrize("text", [
    "", "x+", "2x+5=15", "x;1", "y", "x^2", "2 3", "(x", "x)", "()", "+x", "1.5", "x" * 5000, "(" * 5000, None, 5,
])
def test_a_broken_stored_meaning_is_refused(text):
    with pytest.raises(ValueError):
        read_side(text)

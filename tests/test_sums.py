"""Sums without x, such as 1/2 + 1/3 = 5/6. A line is right or wrong by itself, and no wrong line may ever pass."""

import random
import re
from fractions import Fraction

import pytest

from kannakku.checker import check, is_equal
from kannakku.notebook import empty, load, take_turn
from kannakku.parser import parse, read_side
from kannakku.practice import SUMS, choose_kind, example, kind_of, make, one_easier, solution, steps_of
from kannakku.replies import TAMIL
from kannakku.speech import say_side
from tests.test_notebook import Session


def equations(text):
    return [f"{m['left']}={m['right']}" for m in parse(text)]


def really(text):
    """Is this typed line true? Python's own maths decides, so our parser and checker can't fool us."""
    text = re.sub(r"\d+(?:\.\d+)?%?", lambda n: f"(F('{n[0].rstrip('%')}')/{100 if '%' in n[0] else 1})", text.replace("of", "*"))
    left, right = text.split("=")
    return eval(left, {"F": Fraction}) == eval(right, {"F": Fraction})


def number(kind):
    whole = random.randint(1, 60)
    return {"whole": str(whole), "decimal": f"{whole}.{random.choice(('5', '25', '05', '75', '1'))}",
            "fraction": f"{random.randint(1, 9)}/{random.randint(2, 9)}"}[kind]


def show(value):
    return f"{value.numerator}/{value.denominator}" if value.denominator > 1 else str(value.numerator)


def made_up(count):
    """Typed sums: a right one, then two wrong ones that are only a little off."""
    random.seed(7)
    for _ in range(count):
        kind = random.choice(("whole", "decimal", "fraction"))
        one, two = number(kind), number(random.choice((kind, "whole")))
        left = random.choice((f"{one} + {two}", f"{one} - {two}", f"{one} × {random.randint(2, 12)}" if kind != "fraction" else f"{one} + {two}",
                              f"{random.randint(20, 900)} / {random.randint(2, 9)}", f"{random.randint(1, 99)}% of {random.randint(10, 900)}",
                              f"({random.randint(1, 30)} + {random.randint(1, 30)}) / {random.randint(2, 9)}"))
        value = eval(re.sub(r"\d+(?:\.\d+)?%?", lambda n: f"(F('{n[0].rstrip('%')}')/{100 if '%' in n[0] else 1})",
                            left.replace("of", "*").replace("×", "*")), {"F": Fraction})
        for off in (0, random.choice((1, -1, 10)), Fraction(1, random.choice((2, 3, 100, 1000)))):
            total = value + off
            yield f"{left} = {show(total)}" if total >= 0 else f"{left} = -{show(-total)}", off == 0


def test_no_wrong_sum_passes_and_no_right_sum_is_called_wrong():
    lines = list(made_up(800))
    assert len(lines) == 2400
    for text, right in lines:
        assert really(text.replace("×", "*")) == right
        meanings = parse(text)
        assert len(meanings) == 1, text
        assert is_equal(meanings[0]) is right, text
        turn = take_turn(text, empty())
        said = " ".join(part["text"] for part in turn["say"] if not part.get("hint"))
        assert said.endswith("Both sides are equal." if right else "Check line 1."), text
        assert "correct" not in said.lower()


def test_longer_sums_are_checked_with_the_meaning_we_read_back():
    """Any mix of signs and brackets. If there is one meaning, the usual order of maths must agree with it."""
    random.seed(3)

    def side(depth=0):
        if depth == 2 or random.random() < 0.3:
            return random.choice((str(random.randint(1, 20)), f"{random.randint(1, 9)}.{random.randint(1, 9)}", f"{random.randint(1, 50)}% of 20"))
        text = f"{side(depth + 1)} {random.choice('+-*/')} {side(depth + 1)}"
        return f"({text})" if random.random() < 0.4 else text
    tried = 0
    for _ in range(3000):
        text = f"{side()} = {side()}"
        meanings = parse(text)
        for meaning in meanings:  # what we store is what we check
            stored = f"{meaning['left']}={meaning['right']}"
            try:
                truth = really(re.sub(r"(?<=[\d.])\(", "*(", stored))
            except ZeroDivisionError:
                truth = None
            assert is_equal(meaning) is truth, stored
        if len(meanings) == 1 and is_equal(meanings[0]) is not None:
            tried += 1
            assert is_equal(meanings[0]) is really(text), text
    assert tried > 500


# ---------------------------------------------------------------- what a student says

@pytest.mark.parametrize("text, expected", [
    ("1 by 2 plus 1 by 3 equals 5 by 6", ["1/2+1/3=5/6"]),
    ("7 into 40 equals 280", ["7*40=280"]), ("346 minus 280 equals 66", ["346-280=66"]),
    ("seven times eight equals fifty-six", ["7*8=56"]), ("84 divided by 4 equals 21", ["84/4=21"]),
    ("2 into 3 plus 4 equals 10", ["2(3+4)=10", "2*3+4=10"]), ("2 plus 3 into 4 equals 14", ["(2+3)*4=14", "2+3*4=14"]),
    ("அஞ்சு பிளஸ் மூணு சமம் எட்டு", ["5+3=8"]), ("5 கூட 3 கூட்டினா 8", ["5+3=8"]),
    # decimals
    ("2.5 + 1.5 = 4", ["2.5+1.5=4"]), ("2.5x = 5", ["2.5x=5"]), ("x = .5", ["x=0.5"]), ("2.50 plus 1 equals 3.50", ["2.50+1=3.50"]),
    ("two point five plus one point two five equals three point seven five", ["2.5+1.25=3.75"]),
    ("zero point zero five into 2 equals 0.1", ["0.05*2=0.1"]), ("2 point 05 equals 2.05", ["2.05=2.05"]), ("point five x equals 3", ["0.5x=3"]),
    ("two point twenty five equals 2.25", ["2.25=2.25"]), ("ரெண்டு பாயிண்ட் அஞ்சு எக்ஸ் ஈக்வல்ஸ் பத்து", ["2.5x=10"]), ("2 புள்ளி 5 + 1 = 3.5", ["2.5+1=3.5"]),
    # big numbers
    ("1,200 + 800 = 2,000", ["1200+800=2000"]), ("1,00,000 / 10 = 10,000", ["100000/10=10000"]),
    # percent
    ("15 percent of 200 equals 30", ["15%*200=30"]), ("15% of 200 = 30", ["15%*200=30"]), ("x is 20 per cent of 50", ["x=20%*50"]),
    ("12.5% of 80 = 10", ["12.5%*80=10"]), ("200 plus 10 percent of 200 equals 220", ["200+10%*200=220"]),
    ("10 percent of 200 plus 5 equals 25", ["10%*(200+5)=25", "10%*200+5=25"]), ("10% + 5% = 15%", ["10%+5%=15%"]),
    ("20 percent of x equals 10", ["20%*x=10"]), ("3 by 4 equals 75 percent", ["3/4=75%"]),
    ("200-ல 15 சதவீதம் சமம் 30", ["15%*200=30"]), ("200-ஓட 15 பர்சென்ட் ஈக்வல்ஸ் 30", ["15%*200=30"]), ("200 का 15 प्रतिशत बराबर 30", ["15%*200=30"]),
])
def test_ways_to_say_it(text, expected):
    assert equations(text) == expected


@pytest.mark.parametrize("text", [
    "200 + 10% = 220",                 # 10% of 200, or 10/100? We can't tell
    "x plus 10 percent equals 22", "200-ல இருந்து 10% கழிச்சா 180", "(200 + 10%) / 2 = 110", "200 + 10% whole by 2 = 110",
    "10 percent 200 equals 20", "percent of 200 equals 20", "10% of = 2", "1 by 2 of 10 equals 5", "20% x = 5", "5 of 10 = 50", "10%% of 5 = 1",
    "2,5 + 1 = 3.5", "1,00 = 100", "1,0000 = 10000", "1.2.3 = 1", "equals.5 = 3", "2 point = 3", "2 point five hundred = 3", "x point 5 = 3",
    "2.5 point 5 = 3", "2.5 2 = 5", "2x-ல 15% = 3", "7 x 40 = 280", "346 by 7 equals 49 remainder 3",
])
def test_unclear_sums_are_never_guessed(text):
    assert parse(text) == []


@pytest.mark.parametrize("text", ["2.", ".5", "1..2", "2.5.5", "5%%", "%5", "5%x", "5%5", "5%(2)", "x%", "(5)%", "२.५"])
def test_a_broken_stored_number_is_refused(text):
    with pytest.raises(ValueError):
        read_side(text)


@pytest.mark.parametrize("side, words", [
    ("2.5x", "2.5 x"), ("0.05+1", "0.05 plus 1"), ("2.50", "2.5"), ("15%*200", "15 percent of 200"), ("20%*x", "20 percent of x"),
    ("10%*(200+5)", "10 percent of the whole of 200 plus 5"), ("10%*200+5", "10 percent of 200, plus 5"), ("12.5%", "12.5 percent"),
    ("15/100", "15 by 100"), ("7*40", "7 into 40"), ("1/2+1/3", "1 by 2, plus 1 by 3")])
def test_how_it_is_read_back(side, words):
    assert say_side(read_side(side)) == words


# ---------------------------------------------------------------- in the notebook

def statuses(session):
    return [line["status"] for line in session.reply["notebook"]["lines"]]


def test_the_first_line_is_checked_too():
    s = Session()
    assert s.hear("1 by 2 plus 1 by 3 equals 2 by 5") == "1 by 2, plus 1 by 3 equals 2 by 5. Check line 1."
    assert s.hear("why") == "Line 1. The two sides are not equal. Work out each side again."
    assert s.hear("Edit line 1. 1 by 2 plus 1 by 3 equals 5 by 6") == "Line 1. 1 by 2, plus 1 by 3 equals 5 by 6. Both sides are equal."
    assert s.hear("check") == "In every line, both sides are equal."
    assert s.hear("check line 1") == "Line 1. Both sides are equal."


@pytest.mark.parametrize("words, line", [("Edit line 1 .5x equals 3", "0.5x=3"), ("Edit line 1.3x equals 6", "3x=6"), ("Edit line 1. 1.5 plus 2 equals 3.5", "1.5+2=3.5")])
def test_a_point_after_the_line_number(words, line):
    s = Session("2x=10")
    s.hear(words)
    assert s.lines == [line]


def test_a_long_division_by_voice():
    s = Session()
    for text in ("7 into 40 equals 280", "346 minus 280 equals 66", "7 into 9 equals 63", "66 minus 63 equals 3"):
        assert s.hear(text).endswith("Both sides are equal.") and s.reply["action"] == "add"
    assert len(s.lines) == 4


def test_a_side_sum_does_not_disturb_the_algebra():
    s = Session("2x+5=15", "15-5=10", "2x=10", "10/2=4", "x=5")
    assert statuses(s) == ["start", "ok", "ok", "check", "ok"]
    assert s.hear("read line 3").endswith("Matches line 1.") and s.hear("read line 5").endswith("Matches line 3.")
    assert s.hear("why") == "Line 4. The two sides are not equal. Work out each side again."


def test_a_side_sum_between_a_line_and_its_slip():
    s = Session("2x+5=15", "5+15=20", "2x=20")
    assert s.hear("why") == "Line 3. Look at the 5. When something moves across equals, its sign changes."
    assert s.hear("7 by 0 equals 7").endswith("I can't verify that step.")


def test_no_x_fits_so_zero_equals_one_is_not_a_mistake():
    assert statuses(Session("x=x+1", "0=1")) == ["start", "unverified"]
    assert statuses(Session("x=x+1", "0=0")) == ["start", "ok"]


def test_a_finished_question_stays_finished_after_a_side_sum():
    s = Session("2x+5=15", "2x=10", "x=5", "2*5=10")
    assert s.hear("3x + 1 = 7").startswith("New question.") and s.lines == ["3x+1=7"]


def test_algebra_after_sums_is_a_new_question():
    s = Session("2+3=5", "4+4=8")
    assert s.hear("2x + 5 = 15") == "New question. Line 1. 2 x plus 5 equals 15."
    s.hear("undo")
    assert s.lines == ["2+3=5", "4+4=8"]


def test_algebra_after_a_wrong_sum_keeps_the_work():
    s = Session("2+3=5", "4+4=9", "2x+5=15", "2x=10")
    assert statuses(s) == ["ok", "check", "start", "ok"]
    assert s.hear("check line 3") == "There is no step to check yet."


@pytest.mark.parametrize("lines", [["1/2+1/3=2/5"], ["2+3=6"], ["5/0=5"], ["1/2+1/3=5/6"], ["2+3=6", "2x=10"], ["2x+5=15", "2+3=6"], ["3=4", "5=5"]])
@pytest.mark.parametrize("words", ["why", "check", "read all", "repeat", "teach me", "I'm stuck", "too hard", "help", "give me a question", "my progress", "no"])
def test_every_command_works_on_sums(lines, words):
    s = Session(*lines)
    said = s.hear(words)
    assert said and s.reply["action"] != "unclear"
    load(s.reply["notebook"])


def test_the_slip_is_counted():
    assert take_turn("2 + 3 = 6", empty())["slip"] == "other"
    assert take_turn("2 + 3 = 5", empty())["slip"] is None


def test_a_slip_with_decimals_names_the_decimal():
    s = Session("2.5x=10", "x=10")
    assert s.hear("why") == "Line 2. Look at the 2.5. You took it off one side only. Do the same to the other side."
    assert Session("20%*x=10", "x=10").hear("why").startswith("Line 2. I can't tell what kind of slip it is.")


# ---------------------------------------------------------------- practice

@pytest.mark.parametrize("kind", SUMS)
def test_every_step_of_every_example_is_right(kind):
    random.seed(1)
    for _ in range(300):
        steps = [step for _, step in steps_of(example(kind))]
        assert kind_of(steps[0]) == kind and make(kind)["left"] == "x"
        assert len(steps) >= 3 and all(check(steps[0], step) == "ok" for step in steps[1:]), steps
        assert re.fullmatch(r"\d+(/\d+)?", steps[-1]["right"]) and Fraction(steps[-1]["right"]) == solution(steps[0])
        assert len({step["right"] for step in steps}) == len(steps)


def test_an_example_never_has_the_students_answer():
    random.seed(4)
    student = {"left": "1/2+1/3", "right": "2/5"}
    assert all(solution(example("add_fractions", student)) not in (Fraction(5, 6), Fraction(2, 5)) for _ in range(2000))


def test_teach_me_never_solves_the_sum_they_must_fix():
    s = Session("2+3=5", "1/2+1/3=2/5", "4+4=8")
    assert not any("x equals 5 by 6. Now try" in s.hear("teach me fractions") for _ in range(600))


@pytest.mark.parametrize("question", ["85/4", "80/4", "8/4", "1/2+1/2", "2/4+1/3", "1/0+1/2", "1/3-1/2", "1/2+1/3+1/4", "3/2+1/3"])
def test_only_our_own_sums_can_be_an_open_example(question):
    with pytest.raises(ValueError):
        steps_of({"left": "x", "right": question})


def test_which_kind_comes_next():
    sums = {"left": "346-280", "right": "66"}
    assert choose_kind(sums, None, False) == "long_division" and choose_kind(sums, None, True) == "add_fractions"
    assert choose_kind({"left": "1/2+1/3", "right": "2/5"}, "numbers", False) == "add_fractions"
    assert one_easier({"left": "x", "right": "1/2+1/3"}) == "long_division"
    assert choose_kind({"left": "(x+1)/2", "right": "3"}, None, False) == "fraction"


@pytest.mark.parametrize("words, sign", [
    ("give me a fraction question", "[+-]"), ("fraction practice", "[+-]"), ("practice fractions", "[+-]"), ("new fraction question", "[+-]"),
    ("give me a division question", "^[^+-]+$"), ("division practice", "^[^+-]+$"), ("ஒரு பின்னம் கணக்கு குடுங்க", "[+-]"), ("வகுத்தல் கணக்கு குடுங்க", "^[^+-]+$"),
])
def test_asking_for_a_kind_of_sum(words, sign):
    s = Session("2x+5=15")
    s.hear(words, language=TAMIL)
    assert s.reply["action"] == "practice", words
    assert re.search(sign, s.lines[0].removeprefix("x=")) and "/" in s.lines[0]


def test_teach_me_fractions(monkeypatch):
    monkeypatch.setattr("kannakku.practice.make", lambda kind: {"left": "x", "right": "1/2+1/3"})
    assert Session().hear("teach me fractions") == (
        "Here is an example. It is not your question. x equals 1 by 2, plus 1 by 3. "
        "Give both fractions the same number under the line. x equals 3 by 6, plus 2 by 6. "
        "Now work with the numbers on top. The number under the line stays. x equals 5 by 6. Now try one like it. Say, give me a question.")


def test_a_practice_sum_from_start_to_finish(monkeypatch):
    monkeypatch.setattr("kannakku.practice.make", lambda kind: {"left": "x", "right": "84/4"})
    s = Session()
    s.hear("give me a division question")
    assert s.lines == ["x=84/4"]
    assert s.hear("80 by 4 equals 20").endswith("Both sides are equal.")
    assert s.hear("x equals 24").endswith("Check line 3.")
    assert s.hear("why") == "Line 3. The x part is fine. Work out the plain number again."
    assert "Well done!" in s.hear("Edit line 3. x equals 21")
    assert "Well done!" not in s.hear("4 into 21 equals 84")

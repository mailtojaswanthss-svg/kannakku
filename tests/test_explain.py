""""Let me explain": the student says what they did. The AI only hears which move. Our maths knows the real one."""

import json
import random
from fractions import Fraction
from pathlib import Path

import pytest

from kannakku.checker import check
from kannakku.languages import MORE
from kannakku.moves import find_moves
from kannakku.notebook import load
from kannakku.replies import REPLIES, reply
from kannakku.sarvam import MOVES
from tests.test_notebook import Session

ASK = "What did you do to get your last line? Say it in your own words."
NONE = "There is no step to explain yet. When a line matches, say, let me explain."
NOT = "That does not fit your step. Listen to both lines, then tell me again."
LINES = ["2x+5=15", "2x=10"]


def says(move):
    return lambda heard: move


def moves(above, line):
    sides = [dict(zip(("left", "right"), text.replace(" ", "").split("="))) for text in (above, line)]
    assert check(*sides) == "ok"
    return find_moves(*sides)


@pytest.mark.parametrize("above, line, fits", [
    ("2x+5=15", "2x=10", "subtract"), ("2x+5=15", "2x=15-5", "subtract"), ("2x+5=15", "10=2x", "subtract swap"),
    ("x-3=4", "x=7", "add"), ("2x=10", "x=5", "divide"), ("-2x=10", "x=-5", "divide"), ("x/3=4", "x=12", "multiply"),
    ("2x/3=4", "x=6", "multiply divide"), ("-x=5", "x=-5", "multiply divide"), ("5=x", "x=5", "swap"),
    ("2x+5=15", "x=5", "subtract divide"), ("5x-4=3x+10", "2x=14", "subtract add"), ("5x+3=2x+24", "3x=21", "subtract"),
    ("2(x+3)=16", "2x+6=16", "expand"), ("2(x+3)=16", "x+3=8", "divide expand"), ("2(x+3)=16", "2x=10", "expand subtract"),
    ("3x=15-5", "3x=10", ""), ("2x+3x=10", "5x=10", ""), ("x=x/2+3", "2x=x+6", "multiply"), ("15%*x=30", "x=200", "multiply divide"),
])
def test_what_they_really_did(above, line, fits):
    want = {*fits.split(), "combine"}
    assert moves(above, line) - {"move"} == want
    assert ("move" in moves(above, line)) == bool(want & {"add", "subtract", "multiply", "divide"})


def test_every_simple_step_is_named():
    pick = random.Random(7)
    side = lambda x, number: f"{x.numerator}/{x.denominator}*x+{number.numerator}/{number.denominator}".replace("+-", "-")
    for _ in range(2000):
        a, c = pick.sample([n for n in range(-9, 10)], 2)
        old = [(Fraction(a), Fraction(pick.randint(-20, 20))), (Fraction(c), Fraction(pick.randint(-20, 20)))]
        name, number = pick.choice(["add", "subtract", "multiply", "divide"]), pick.randint(2, 9)
        if name in ("add", "subtract"):
            by = number if name == "add" else -number
            new = [(x + by, n) for x, n in old] if pick.random() < 0.5 else [(x, n + by) for x, n in old]
        else:
            times = Fraction(number) if name == "multiply" else Fraction(1, number)
            new = [(x * times, n * times) for x, n in old]
        above, line = ({"left": side(*one), "right": side(*two)} for one, two in (old, new))
        assert find_moves(above, line) - {"swap"} == {name, "move", "combine"}, (above, line)


def test_when_the_words_fit_the_step():
    s = Session(*LINES)
    assert s.hear("let me explain") == ASK and s.notebook["explain"] and s.reply["action"] == "explain"
    assert s.hear("I took away five", read_move=says("subtract")) == "I heard, subtract. That fits your step."
    assert s.lines == LINES and not s.notebook["explain"] and s.reply["slip"] is None


def test_when_they_do_not_fit_it_reads_both_lines_and_never_says_what_they_did():
    s = Session(*LINES, "let me explain")
    assert s.hear("I divided", read_move=says("divide")) == \
        f"I heard, divide. {NOT} Line 1. 2 x plus 5 equals 15. Line 2. 2 x equals 10."
    assert s.notebook["explain"]  # they can try again
    assert s.hear("minus 5 both sides", read_move=says("subtract")).endswith("That fits your step.")


@pytest.mark.parametrize("lines", [[], LINES[:1], ["2x+5=15", "2x=20"], ["2+3=5"]])
def test_nothing_to_explain(lines):
    s = Session(*lines)
    assert s.hear("let me explain") == NONE and not s.notebook["explain"]


@pytest.mark.parametrize("words", ["no", "no please", "வேண்டாம்", "undo", "cancel"])
def test_leaving_it_never_removes_a_line(words):
    s = Session(*LINES, "let me explain")
    assert s.hear(words) == "Cancelled. Nothing changed." and s.lines == LINES and not s.notebook["explain"]


def test_everything_else_still_works_while_it_waits():
    s = Session(*LINES, "let me explain")
    assert s.hear("banana", read_move=says(None)) == f"I didn't get that. Please say it again, or say, help. {ASK}"
    assert s.hear("what is the answer", read_move=says(None)).startswith("I can't give the answer")
    assert s.hear("I changed its sign", read_move=says("move")) == "I heard, move to the other side. That fits your step."
    s.hear("let me explain")
    assert s.hear("read line 1") == "Line 1. 2 x plus 5 equals 15." and s.notebook["explain"]
    assert s.hear("x = 5").startswith("Line 3. x equals 5.") and not s.notebook["explain"]


def test_the_ai_is_only_asked_while_it_waits():
    s = Session(*LINES)
    s.hear("I took away five", read_move=lambda heard: pytest.fail("nobody asked"))
    assert load({**s.notebook, "explain": "yes"})["explain"] is False  # only our own true counts


def test_a_step_without_an_equation_is_not_a_line():
    for lines, name in ((LINES, "help_open"), ([], "help_start")):
        s = Session(*lines)
        assert s.hear("minus 5 on both sides", read_command=lambda *_: {"action": "step", "line": None}) == REPLIES[name][0]
        assert s.lines == lines


@pytest.mark.parametrize("language", MORE)
def test_the_words_in_our_own_sentence_work(language):
    words = reply("explain_none", language).split("“")[1].split("”")[0]
    s = Session(*LINES)
    s.hear(words, language=language)
    assert s.reply["action"] == "explain"


def test_every_move_has_a_sentence():
    assert {f"move_{name}" for name in MOVES if name != "none"} == {name for name in REPLIES if name.startswith("move_")}
    wants = {row[1] for row in json.loads((Path(__file__).parent / "step_sentences.json").read_text(encoding="utf-8"))}
    assert wants == MOVES.keys()

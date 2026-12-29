"""Teach me: an example with other numbers. It never helps with the student's own line, and never changes the notebook."""

import random

import pytest

from kannakku.checker import check
from kannakku.notebook import load
from kannakku.practice import LADDER, example, kind_of, make, solution, steps_of
from kannakku.replies import REPLIES, TAMIL
from tests.test_notebook import Session


@pytest.mark.parametrize("kind", LADDER)
def test_every_step_of_every_example_is_right(kind):
    random.seed(1)
    for _ in range(300):
        steps = [step for _, step in steps_of(example(kind, None))]
        assert kind_of(steps[0]) == kind
        assert all(check(steps[0], step) == "ok" for step in steps[1:]), steps
        assert steps[-1]["left"] == "x" and steps[-1]["right"].isdecimal(), steps
        assert len({tuple(step.items()) for step in steps}) == len(steps), steps  # no line is said twice


@pytest.mark.parametrize("kind", LADDER)
def test_an_example_never_has_the_students_question_or_answer(kind):
    random.seed(2)
    for _ in range(300):
        question = make(random.choice(LADDER))
        steps = [step for _, step in steps_of(example(kind, question))]
        assert question not in steps
        assert solution(steps[0]) != solution(question)


@pytest.mark.parametrize("question", ["x=x", "3=3", "x*x=4", "2x+5=15", "7x=1"])
def test_any_question_can_be_open(question):
    s = Session(question)
    s.hear("teach me")
    assert s.reply["action"] == ("example" if question == "x*x=4" else "teach") and s.lines == [question]  # higher.py waits for "next"


def test_what_is_said(monkeypatch):
    monkeypatch.setattr("kannakku.practice.make", lambda kind: {"left": "3x+4", "right": "22"})
    s = Session("2x+5=15", "2x=20")
    before = load(s.reply["notebook"])
    assert s.hear("teach me") == (
        "Here is an example. It is not your question. 3 x plus 4 equals 22. Move the plain number across equals. "
        "Its sign changes. 3 x equals 18. Divide both sides by the number in front of x. x equals 6. "
        "Now try one like it. Say, give me a question.")
    assert load(s.reply["notebook"]) == before
    assert [part["side"] for part in s.reply["say"][:5]] == ["centre", "left", "centre", "right", "centre"]
    # the page draws each step of the example while we read it
    assert [part["maths"] for part in s.reply["say"] if part["side"] != "centre"] == ["3x+4", "22", "3x", "18", "x", "6"]


@pytest.mark.parametrize("wrong,kind", [("2x=20", "move"), ("x=15", None)])
def test_the_last_slip_decides_the_kind(monkeypatch, wrong, kind):
    kinds = []
    monkeypatch.setattr("kannakku.practice.make", lambda name: kinds.append(name) or {"left": "3x+4", "right": "22"})
    Session("2x+5=15", wrong).hear("teach me")
    assert kinds == [kind or "move"]


def test_the_sentences_have_no_numbers_and_no_line_words():
    for name, pair in REPLIES.items():
        if name.startswith("teach_"):
            for text in pair:
                assert not any(c.isdigit() or c == "{" for c in text) and "லைன்" not in text


@pytest.mark.parametrize("words", [
    "teach me", "Teach me.", "show me an example", "give me an example", "another example", "one more example please",
    "can you teach me", "teach me this question", "example", "solli kudunga", "udharanam sollunga",
    "உதாரணம் சொல்லுங்க", "உதாரணம்", "ஒரு உதாரணம் குடுங்க", "இன்னொரு உதாரணம்", "சொல்லிக் குடுங்க", "சொல்லி குடுங்க",
    "சொல்லிக்குடுங்க", "எனக்கு சொல்லிக் குடுங்க", "கணக்கு சொல்லி குடுங்க", "கத்துக்குடுங்க"])
def test_ways_to_ask(words):
    for lines in ([], ["2x+5=15", "2x=20"]):
        s = Session(*lines)
        s.hear(words, language=TAMIL)
        assert s.reply["action"] == "teach" and s.lines == lines, words


@pytest.mark.parametrize("words", [
    "next step", "give me the answer", "teach me the next step", "teach me the answer", "solve", "teach me how to solve this",
    "show me the next step", "அடுத்த ஸ்டெப் சொல்லிக் குடுங்க", "அடுத்து சொல்லிக் குடுங்க", "விடை சொல்லிக் குடுங்க"])
def test_the_answer_and_the_next_step_are_still_refused(words):
    s = Session("2x+5=15")
    s.hear(words)
    assert s.reply["action"] == "refuse" and s.lines == ["2x+5=15"], words


@pytest.mark.parametrize("words,action", [
    ("give me a question", "practice"), ("read line 1", "read_line"), ("திரும்ப சொல்லுங்க", "repeat"), ("கணக்கு குடுங்க", "practice")])
def test_other_commands_still_work(words, action):
    s = Session("2x+5=15")
    s.hear(words)
    assert s.reply["action"] == action


def test_a_question_about_two_meanings_stays_open():
    s = Session()
    s.hear("x plus one by two equals three")
    s.hear("teach me")
    assert s.reply["action"] == "unclear" and s.reply["notebook"]["pending"]

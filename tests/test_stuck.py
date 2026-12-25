"""Help for a student who is stuck. An example has other numbers, waits after each step, and never touches the student's lines."""

import json
import random
import re
from pathlib import Path

import pytest

from kannakku import practice, sarvam
from kannakku.checker import check
from kannakku.languages import MORE
from kannakku.notebook import AI_ACTIONS, load
from kannakku.replies import ENGLISH, TAMIL, reply
from tests.test_notebook import Session

OPEN = ["2x+5=15", "2x=10"]
WRONG = ["2x+5=15", "2x=20"]
DONE = [*OPEN, "x=5"]
# We wrote these before the code. ("my mind has gone blank" is left to Prism)
SENTENCES = json.loads((Path(__file__).parent / "stuck_sentences.json").read_text(encoding="utf-8"))
ACTION = {"help": "help", "stuck": "example", "easier": "practice", "slower": "slower"}


@pytest.fixture(autouse=True)
def same_example(monkeypatch):
    monkeypatch.setattr("kannakku.practice.make", lambda kind: {"left": "3x+4", "right": "22"})


@pytest.mark.parametrize("language, want, heard", [row for row in SENTENCES if "blank" not in row[2]])
def test_sentences_of_a_stuck_student(language, want, heard):
    s = Session(*WRONG)
    s.hear(heard, language=language)
    assert s.reply["action"] == ACTION[want]


def test_one_step_at_a_time():
    s = Session(*OPEN)
    assert s.hear("I'm stuck") == "Here is an example. It is not your question. 3 x plus 4 equals 22. When you are ready, say, next."
    assert s.hear("next") == \
        "Move the plain number across equals. Its sign changes. 3 x equals 18. When you are ready, say, next."
    assert s.hear("repeat").endswith("3 x equals 18. When you are ready, say, next.")
    assert s.hear("read line 1") == "Line 1. 2 x plus 5 equals 15."  # they can look at their own lines, and go on
    assert s.hear("okay, next step") == ("Divide both sides by the number in front of x. x equals 6. "
                                         "That is the end of the example. Now try your own line. To hear your lines, say, read all.")
    assert s.lines == OPEN and s.notebook["example"] is None and s.reply["slip"] is None
    assert s.hear("next step").startswith("I can't give the answer")


@pytest.mark.parametrize("words", ["3x = 18", "3x = 22 - 4", "18 = 3x"])
def test_doing_the_step_of_the_example_is_not_a_line_of_their_own(words):
    s = Session(*OPEN, "I'm stuck")
    assert "3 x equals 18" in s.hear(words) and s.lines == OPEN


@pytest.mark.parametrize("words", ["no", "undo", "cancel", "வேண்டாம்", "वापस लीजिए", "వెనక్కి తీసుకోండి"])
def test_leaving_the_example_never_removes_a_line(words):
    s = Session(*OPEN, "I'm stuck")
    s.hear(words)
    assert s.reply["action"] == "cancel" and s.lines == OPEN and s.notebook["example"] is None


@pytest.mark.parametrize("words, lines", [("x = 5", DONE), ("edit line 2, 2x = 20", WRONG), ("give me a question", ["3x+4=22"])])
def test_their_own_work_closes_the_example(words, lines):
    s = Session(*OPEN, "I'm stuck", words)
    assert s.lines == lines and s.notebook["example"] is None


@pytest.mark.parametrize("words", ["what should I do next", "அடுத்து என்ன பண்ணணும்?", "I'm stuck, give me the answer", "help me with the next step"])
def test_asking_for_their_own_next_step_is_still_refused(words):
    s = Session(*OPEN, words)
    assert s.reply["action"] == "refuse" and not s.notebook["example"]


def test_the_answer_is_still_refused_in_an_example():
    s = Session(*OPEN, "I'm stuck", "what is the answer")
    assert s.reply["action"] == "refuse" and s.notebook["example"]


def test_an_example_never_has_their_step_or_answer(monkeypatch):
    monkeypatch.undo()
    random.seed(4)
    for _ in range(300):
        question = practice.make(random.choice(practice.LADDER))
        s = Session(f"{question['left']}={question['right']}")
        s.hear("I'm stuck")
        while s.notebook["example"]:
            made = s.notebook["example"]["question"]
            for _, step in practice.steps_of(made):
                assert check(question, step) == "check", (question, step)
            s.hear("next")
        assert len(s.lines) == 1


def test_the_example_is_about_the_move_they_are_at(monkeypatch):
    kinds = []
    monkeypatch.setattr("kannakku.practice.make", lambda kind: kinds.append(kind) or {"left": "4x", "right": "24"})
    Session("2(x+3)=16", "2x+6=16", "stuck")  # the bracket is open already
    Session("2x+5=15", "2x=10", "stuck")
    Session("2x+5=15", "2x=20", "stuck")  # a slip in moving
    assert kinds == ["move", "divide", "move"]


@pytest.mark.parametrize("lines, name", [([], "help_start"), (["2x+5=15"], "help_open"), (WRONG, "help_check"), (DONE, "help_done"),
                                         ([*OPEN, "stuck"], "help_example")])
def test_help_depends_on_where_they_are(lines, name):
    s = Session(*lines)
    assert s.hear("help") == reply(name, ENGLISH)


@pytest.mark.parametrize("lines, name", [([], "help_start"), (DONE, "help_done")])
def test_stuck_with_nothing_open_gives_help(lines, name):
    assert Session(*lines).hear("I'm stuck") == reply(name, ENGLISH)


@pytest.mark.parametrize("words", ["help", "I'm stuck", "too hard"])
def test_help_asks_an_open_question_again(words):
    s = Session("x plus one by two equals three")
    assert s.hear(words).startswith("Did you mean") and s.notebook["pending"]


def test_too_hard_gives_an_easier_question(monkeypatch):
    kinds = []
    monkeypatch.setattr("kannakku.practice.make", lambda kind: kinds.append(kind) or {"left": "4x", "right": "24"})
    s = Session("5x+3=2x+24", "3x=27")
    said = s.hear("this is too hard")
    assert said.startswith("Here is an easier question. Line 1. 4 x equals 24.") and said.endswith("Say undo to get your old lines back.")
    Session("too hard")
    Session("4x=20", "easier")
    assert kinds == ["move", "divide", "divide"]


@pytest.mark.parametrize("words, action", [("slower", "slower"), ("too fast", "slower"), ("too slow", "faster"), ("faster", "faster")])
def test_speed(words, action):
    s = Session(*OPEN)
    s.hear(words)
    assert s.reply["action"] == action and s.lines == OPEN


@pytest.mark.parametrize("words", [
    "I understand", "this is not hard", "it is easy", "give me a hard question", "I can understand", "it is not too hard",
    "समझ आ गया", "यह आसान है", "मुश्किल नहीं है", "मुश्किल सवाल दीजिए", "கஷ்டமா இல்ல", "புரியுது", "கஷ்டமான கணக்கு குடுங்க", "కష్టం లేదు",
    "I lost track, what are my steps", "too fast, once more", "puriyala, thirumba sollunga"])
def test_the_opposite_is_not_taken_for_it(words):
    s = Session(*OPEN)
    s.hear(words)
    assert s.reply["action"] in ("unclear", "practice" if words == "give me a hard question" else "unclear"), s.reply["action"]
    assert s.reply["action"] == "practice" or s.lines == OPEN


# ---- the sentences we ask them to say

@pytest.mark.parametrize("language", MORE)
def test_every_word_we_suggest_works(language):
    for name, lines in {"help_start": [], "help_open": OPEN, "help_check": WRONG, "help_done": DONE, "help_example": [*OPEN, "stuck"],
                        "say_next": [*OPEN, "stuck"], "example_over": OPEN, "unclear": OPEN}.items():
        quoted = re.findall("“(.+?)”", reply(name, language))
        assert quoted, name
        for words in quoted:
            s = Session(*lines)
            s.hear(words, language=language)
            assert s.reply["action"] not in ("unclear", "refuse"), (name, words)
            if name in ("help_example", "say_next"):
                assert s.reply["action"] in ("example", "cancel"), (name, words)


@pytest.mark.parametrize("words, action", [("உதவி", "help"), ("புரியல", "example"), ("எல்லாம் படிங்க", "read_all"), ("ஏன்", "why"),
                                           ("இன்னொரு கணக்கு", "practice"), ("என் முன்னேற்றம்", "progress"), ("மெதுவா பேசுங்க", "slower")])
def test_the_tamil_words_we_suggest_work(words, action):
    s = Session(*OPEN)
    s.hear(words, language=TAMIL)
    assert s.reply["action"] == action


# ---- what comes back from the browser

@pytest.mark.parametrize("example", [
    5, {}, {"question": {"left": "3x+4", "right": "22"}}, {"question": {"left": "3x+4", "right": "22"}, "step": 3},
    {"question": {"left": "3x+4", "right": "22"}, "step": -1}, {"question": {"left": "3x+4", "right": "22"}, "step": True},
    {"question": {"left": "3x+4", "right": "23"}, "step": 0}, {"question": {"left": "x*x", "right": "4"}, "step": 0},
    {"question": {"left": "2(x+3)", "right": "2x+6"}, "step": 0}, {"question": {"left": "3", "right": "3"}, "step": 0}])
def test_a_broken_example_is_refused(example):
    with pytest.raises(ValueError):
        load({"lines": [], "pending": None, "history": [], "example": example})


def test_a_notebook_saved_before_examples_still_opens():
    assert load({"lines": [], "pending": None, "history": []})["example"] is None


# ---- Prism

@pytest.mark.parametrize("want, action", [("stuck", "example"), ("help", "help"), ("slower", "slower")])
def test_prism_can_choose_them(monkeypatch, want, action):
    monkeypatch.setattr(sarvam, "_choose", lambda *_: (want, 0.9))
    s = Session(*OPEN)
    s.hear("my mind has gone blank", read_command=sarvam.read_command)
    assert want in AI_ACTIONS and s.reply["action"] == action and s.lines == OPEN


def test_an_unsure_prism_offers_help_and_does_not_guess(monkeypatch):
    monkeypatch.setattr(sarvam, "_choose", lambda *_: ("stuck", 0.4))
    s = Session(*OPEN)
    assert s.hear("my mind has gone blank", read_command=sarvam.read_command) == "I didn't get that. Please say it again, or say, help."

"""What a new student really says. Every sentence must get a useful answer, and none may change a line."""

import pytest

from kannakku.conversation import LESSONS
from kannakku.languages import MORE
from kannakku.notebook import WHAT_IS_X
from kannakku.replies import reply
from tests.test_notebook import Session

EMPTY, QUESTION, OPEN = (), ("2x+5=15",), ("2x+5=15", "2x=10")
WRONG, DONE = ("5x+3=2x+24", "3x=27"), ("2x+5=15", "2x=10", "x=5")


def ask(words, lines, **more):
    """Say it, and check that no line changed."""
    s = Session(*lines)
    before, undos = s.notebook["lines"], len(s.notebook["history"])
    said = s.hear(words, **more)
    assert s.notebook["lines"] == before and len(s.notebook["history"]) == undos
    return s.reply["action"], said


@pytest.mark.parametrize("words", ["what is my question", "What's my question?", "read my question", "read the question", "repeat the question",
                                   "what was the question?", "what is the question again", "en kelvi enna", "என் கேள்வி என்ன?", "मेरा सवाल क्या है"])
def test_the_question_is_read(words):
    assert ask(words, DONE) == ("read_line", "Line 1. 2 x plus 5 equals 15.")
    assert ask(words, EMPTY)[1] == reply("help_start", "en-IN")


@pytest.mark.parametrize("words", ["give me a question", "another question", "innoru kanakku sollunga", "ஒரு கணக்கு குடுங்க", "say question 1"])
def test_asking_for_a_new_question_does_not_read_the_old_one(words):
    s = Session(*OPEN)
    s.hear(words)
    assert s.reply["action"] != "read_line"


@pytest.mark.parametrize("words", ["teach me algebra", "teach me maths", "start", "let's start", "ok start", "what do I do now", "what do I do?", "I don't have a question",
                                   "i have no question", "enna pannanum", "ipo enna pannanum", "இப்போ என்ன பண்றது", "ஆரம்பிக்கலாம்", "now what", "next"])
def test_a_new_student_gets_the_first_help(words):
    assert ask(words, EMPTY) == ("help", reply("help_start", "en-IN"))
    assert "I'm stuck" in ask(words, OPEN)[1]


def test_start_again_is_still_a_new_question():
    for words in ("start again", "start a new question", "start over"):
        assert ask(words, EMPTY)[0] == "new"


def test_next_after_an_example_ended():
    s = Session("2x+5=15", "I'm stuck")
    while s.notebook["example"]:
        s.hear("next")
    assert "I'm stuck" in s.hear("next") and s.lines == ["2x+5=15"]


@pytest.mark.parametrize("words", ["did I finish", "did I finish?", "is it over", "is it over?", "mudinjidha", "முடிஞ்சுதா", "முடிஞ்சிடுச்சா?"])
def test_am_i_done(words):
    for lines in (EMPTY, OPEN, WRONG, DONE):
        assert ask(words, lines) == ask("am I done?", lines)
    assert "finished" in ask(words, DONE)[1]


@pytest.mark.parametrize("words", ["next step please", "what is the next step", "what is the answer", "solve it", "அடுத்த ஸ்டெப் என்ன"])
@pytest.mark.parametrize("lines", [EMPTY, QUESTION, OPEN, WRONG])
def test_a_refusal_offers_help_and_never_a_number(words, lines):
    action, said = ask(words, lines)
    assert action == "refuse" and said.startswith("I can't give the answer or the next step. I can check yours.")
    assert not any(c.isdigit() for c in said.replace(reply("help_start", "en-IN"), ""))  # the example in it is always the same
    assert said.count(".") <= 4 or not lines  # it was 6 sentences, and people found that tiring
    assert ("I'm stuck" in said) == (lines in (QUESTION, OPEN))  # after a wrong line, the tip is to ask why


@pytest.mark.parametrize("words", ["why did the sign change?", "why do we change the sign?", "why does the sign change", "why change the sign",
                                   "sign yen maaruthu?", "sign yen maarudhu", "சைன் ஏன் மாறுது?", "சைன் ஏன் மாறும்"])
def test_why_did_the_sign_change(words):
    assert ask(words, WRONG) == ask("why?", WRONG)
    for lines in (EMPTY, OPEN):
        assert ask(words, lines) == ("why", LESSONS["inverse"]["en-IN"])
    assert ask(words, OPEN, language="ta-IN")[1] == LESSONS["inverse"]["ta-IN"]


def test_change_is_still_an_edit():
    assert ask("change line 2", OPEN) == ("ask", "Say the new line 2.")
    assert ask("change it", OPEN)[1] == ask("change the sign", OPEN)[1] == "Say edit line, then the line number."


@pytest.mark.parametrize("words", ["give me a hint", "hint", "hint please", "ஹிண்ட் குடுங்க", "हिंट"])
def test_a_hint_on_a_line_that_is_right(words):
    assert ask(words, QUESTION) == ("why", "Line 1. " + LESSONS["hint"]["en-IN"])
    assert ask(words, OPEN) == ("why", "Line 2. " + LESSONS["hint"]["en-IN"])
    assert ask(words, WRONG) == ask("why?", WRONG)
    assert ask(words, DONE)[1] == "Every line matches."
    assert ask(words, ("346-280=66",))[1] == "In every line, both sides are equal."


@pytest.mark.parametrize("words", ["what is x", "What is x?", "what's x?", "what does x mean?", "x na enna?", "எக்ஸ்னா என்ன", "x என்றால் என்ன?", "எக்ஸ் என்றால் என்ன?"])
def test_what_is_x(words):
    for language in ("en-IN", "ta-IN", *MORE):
        s = Session(*OPEN)
        assert s.hear(words, language=language) == WHAT_IS_X and s.reply["say"][0]["language"] == "en-IN" and s.lines == list(OPEN)
    assert ask(words, EMPTY)[1] == WHAT_IS_X


@pytest.mark.parametrize("words", ["what is x equal to?", "what is the value of x?", "what does x equal", "find x", "find the value of x", "x evlo"])
def test_the_value_of_x_is_refused(words):
    assert ask(words, OPEN)[0] == "refuse"


def test_a_line_that_was_cut_off_is_not_refused():
    assert ask("x equals", OPEN)[0] == "unclear"

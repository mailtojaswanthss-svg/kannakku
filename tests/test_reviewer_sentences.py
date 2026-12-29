"""What someone who has never seen the app may say. On 28 December we typed the first 12 of these kinds into the live site, and it understood none."""
import pytest

from tests.test_notebook import Session

QUESTION, WRONG, RIGHT, DONE = "5x+3=2x+24", "3x=27", "3x=21", "x=7"
ASKED = "Line 1. 5 x plus 3 equals 2 x plus 24."
NOT_CLEAR = "I didn't get that"


@pytest.mark.parametrize("words", ["if 5x + 3 = 2x + 24 find x", "If 5x + 3 = 2x + 24, find x.", "if 5x + 3 = 2x + 24 then what is x?", "given 5x + 3 = 2x + 24, find the value of x",
                                   "if five x plus three equals two x plus twenty four, then find x"])
def test_a_question_the_way_a_textbook_says_it(words):
    s = Session()
    assert s.hear(words).startswith(ASKED) and s.lines == [QUESTION]


def test_a_textbook_question_with_another_letter():
    s = Session()
    assert s.hear("if 3y + 2 = 11, find y").startswith("Line 1. 3 y plus 2 equals 11.")
    assert s.hear("the value of y is 3") == "Line 2. y equals 3. Matches line 1. Put it back in the question. When y is 3, both sides are 11. Well done! This question is finished. For another one, say, next question."


def test_a_textbook_question_never_puts_away_open_work():
    s = Session(QUESTION, WRONG)
    s.hear("if 4x = 20, find x")
    assert s.reply["action"] == "ask" and s.lines == [QUESTION, WRONG]


@pytest.mark.parametrize("words", ["is 3x = 21 correct?", "is 3x = 21 right", "check 3x = 21", "check if 3x = 21", "it will be 3x = 21", "it will become 3x = 21", "implies 3x = 21", "step 2 3x = 21", "if I subtract 3 it is 3x = 21",
                                   "apo 3x = 21", "3x = 21 nu varudhu", "அப்போ 3x = 21", "agla step 3x = 21", "3x = 21 aayega", "अगला स्टेप 3x = 21"])
def test_a_step_said_in_a_normal_way(words):
    s = Session(QUESTION)
    assert s.hear(words) == "Line 2. 3 x equals 21. Matches line 1." and s.lines == [QUESTION, RIGHT]


def test_a_wrong_step_said_as_a_question_is_still_marked():
    assert Session(QUESTION).hear("is 3x = 27 correct?") == "3 x equals 27. Check line 2."


@pytest.mark.parametrize("words", ["the value of x is 7", "value of x is 7", "x value is 7", "so the value of x = 7"])
def test_the_value_of_x_is_a_line(words):
    assert Session(QUESTION).hear(words) == "Line 2. x equals 7. Matches line 1. Put it back in the question. When x is 7, both sides are 38. Well done! This question is finished. For another one, say, next question."


def test_step_2_x_may_be_2x_so_it_is_not_added_as_x():
    s = Session("2x+4=8")
    s.hear("step 2 x = 4")
    assert "x=4" not in s.lines


@pytest.mark.parametrize("words", ["what's wrong?", "whats wrong", "what is wrong with it", "what did I do wrong", "where did I go wrong?", "explain the mistake", "am I wrong", "is it wrong?"])
def test_they_ask_about_the_mistake(words):
    s = Session(QUESTION, WRONG)
    assert s.hear(words) == Session(QUESTION, WRONG).hear("why") and s.lines == [QUESTION, WRONG]


@pytest.mark.parametrize("words", ["is it wrong?", "am I wrong", "verify my answer", "idhu correct ah", "क्या यह सही है"])
def test_right_work_is_never_called_wrong(words):
    assert Session(QUESTION, RIGHT, DONE).hear(words) == "Every line matches."


@pytest.mark.parametrize("words", ["fix it", "can you fix it", "what should it be"])
def test_it_still_never_mends_a_line(words):
    s = Session(QUESTION, WRONG)
    assert s.hear(words).startswith("I can't give the answer") and s.lines == [QUESTION, WRONG]


@pytest.mark.parametrize("words", ["pardon?", "what did you say", "come again", "once more"])
def test_they_did_not_hear(words):
    assert Session(QUESTION, WRONG).hear(words) == "Line 2. 3 x equals 27. Check line 2."


@pytest.mark.parametrize("lines", [[], [QUESTION], [QUESTION, WRONG], [QUESTION, RIGHT, DONE]])
@pytest.mark.parametrize("words", ["I am ready", "good morning", "test", "okay thank you", "what do you mean", "what should I do now", "how", "nice", "is it done"])
def test_small_talk_gets_help_and_changes_nothing(words, lines):
    s = Session(*lines)
    assert NOT_CLEAR not in s.hear(words) and s.lines == lines


@pytest.mark.parametrize("words", ["good morning", "what's wrong", "pardon", "fix it", "verify", "what do you mean"])
def test_an_open_question_stays_open(words):
    s = Session()
    s.hear("x plus one by two equals three")
    s.hear(words)
    assert s.lines == [] and s.reply["notebook"]["pending"]


def test_reset_asks_first_and_can_be_undone():
    s = Session(QUESTION, WRONG)
    s.hear("reset")
    assert s.reply["action"] == "ask" and s.lines == [QUESTION, WRONG]
    s.hear("yes")
    assert s.lines == []
    s.hear("undo")
    assert s.lines == [QUESTION, WRONG]

"""Hearing one side, "what changed?", and practice that comes back to an earlier mistake."""

import json
from copy import deepcopy

import pytest

from app import app
from kannakku.notebook import empty, take_turn
from kannakku.practice import FOR_SLIP, kind_of
from kannakku.progress import slip_to_practise


def book(*lines):
    notebook = empty()
    for line in lines:
        notebook = take_turn(line, notebook)["notebook"]
    return notebook


def heard(text, notebook, **more):
    turn = take_turn(text, deepcopy(notebook), **more)  # a turn changes the notebook it gets
    return " ".join(part["text"] for part in turn["say"]), turn


MOVED = ("5x + 3 = 2x + 24", "3x = 21")
WRONG = ("5x + 3 = 2x + 24", "3x = 27")


# ---- one side

@pytest.mark.parametrize("text, words, side", [
    ("read the left side", "Line 2, left side. 3 x.", "left"),
    ("Read the right side.", "Line 2, right side. 21.", "right"),
    ("read the left side of line 1", "Line 1, left side. 5 x plus 3.", "left"),
    ("read the right-hand side of the first line", "Line 1, right side. 2 x plus 24.", "right"),
    ("what is on the left?", "Line 2, left side. 3 x.", "left"),
    ("what's on the right of line one", "Line 1, right side. 2 x plus 24.", "right"),
    ("line 1 left side", "Line 1, left side. 5 x plus 3.", "left"),
    ("read the LHS", "Line 2, left side. 3 x.", "left"),
])
def test_only_that_side_is_read_and_in_its_own_ear(text, words, side):
    notebook = book(*MOVED)
    said, turn = heard(text, notebook)
    assert said == words
    assert [part["side"] for part in turn["say"]] == ["centre", side]
    assert turn["notebook"]["lines"] == notebook["lines"]


@pytest.mark.parametrize("text", [
    "take 3 to the right side", "move 5 to the left side", "I moved 3 to the right side", "bring 2x to the left side", "take it to the right side",
    "subtract 3 on the left side", "what should I do on the left side", "is the left side right", "what is left", "what is right", "read the right line",
    "divide the left side by 3", "say minus 3 on the left side"])
def test_a_step_or_another_question_is_not_a_side_to_read(text):
    assert ", left side." not in heard(text, book(*MOVED))[0] and ", right side." not in heard(text, book(*MOVED))[0]


def test_a_described_step_still_goes_to_the_explanation():
    notebook = take_turn("let me explain", book(*MOVED))["notebook"]
    asked = []
    take_turn("I took 3 to the right side", notebook, read_move=lambda text: asked.append(text))
    assert asked == ["I took 3 to the right side"]


def test_a_side_of_no_line():
    assert heard("read the left side", empty())[0] == "Your notebook is empty."
    assert "left side" not in heard("read the left side of line 9", book(*MOVED))[0]


def test_a_side_keeps_the_open_question():
    notebook = take_turn("x plus 1 by 2 equals 3", book(*MOVED))["notebook"]
    assert notebook["pending"]
    said, turn = heard("read the left side", notebook)
    assert said.startswith("Line 2, left side. 3 x. ") and turn["notebook"]["pending"] == notebook["pending"]


# ---- what changed

@pytest.mark.parametrize("text", ["what changed", "What has changed?", "what is different from line 1", "what's different", "what did I do", "what did i change",
                                  "what changed from line 1 to line 2", "what is the difference between line one and line two"])
def test_what_changed_reads_each_side_before_and_after(text):
    for lines, last in ((MOVED, "21"), (WRONG, "27")):  # the same words when the step is wrong
        notebook = book(*lines)
        said, turn = heard(text, notebook)
        assert said == f"From line 1 to line 2. Left side: 5 x plus 3, then 3 x. Right side: 2 x plus 24, then {last}."
        assert [part["side"] for part in turn["say"]] == ["centre", "left", "right"]
        assert turn["notebook"]["lines"] == notebook["lines"]


def test_a_side_that_did_not_change():
    assert heard("what changed", book("2x + 3x = 10", "5x = 10"))[0] == "From line 1 to line 2. Left side: 2 x plus 3 x, then 5 x. Right side did not change."


def test_what_changed_needs_two_lines():
    assert heard("what changed", book("2x = 10"))[0] == "There is no step to check yet."
    assert heard("what changed", empty())[0] == "Your notebook is empty."


@pytest.mark.parametrize("text", ["what did I do wrong", "what should I change", "what do I do", "why did the sign change", "give me a different question", "change line 2"])
def test_other_questions_are_not_what_changed(text):
    assert "From line" not in heard(text, book(*WRONG))[0]


# ---- the mistake comes back

@pytest.mark.parametrize("progress, slip", [
    ([], None), ([["sign"]], "sign"), ([["sign", "bracket"]], "bracket"), ([["sign"], []], "sign"), ([["sign"], [], []], None),
    ([["bracket"], ["sign"], []], "sign"), ([["sign"], [], ["other"], []], "sign"), ([["other"]], None)])
def test_a_slip_comes_back_until_two_clean_questions(progress, slip):
    assert slip_to_practise(progress) == slip


@pytest.mark.parametrize("text", ["practise my mistakes", "practice my mistakes", "my mistakes", "Practise my mistakes again, please.", "practice", "quiz me", "give me a question"])
def test_an_empty_notebook_practises_the_saved_slip(text):
    said, turn = heard(text, empty(), progress=[["bracket"], []])
    assert said.startswith("Here is a question to practise that slip.") and turn["action"] == "practice"
    assert kind_of(turn["notebook"]["lines"][0]["meaning"]) == FOR_SLIP["bracket"]


def test_they_can_name_the_mistake():
    for text, kind in (("I keep making sign mistakes", "move"), ("I always make bracket mistakes", "bracket")):
        turn = heard(text, empty())[1]
        assert turn["action"] == "practice" and kind_of(turn["notebook"]["lines"][0]["meaning"]) == kind


def test_mistakes_in_the_middle_of_a_question_can_be_undone():
    notebook = book("2x = 10", "x = 6")
    said, turn = heard("practise my mistakes", notebook, progress=[["bracket"]])
    assert "Say undo to get your old lines back." in said and turn["notebook"]["history"][-1] == notebook["lines"]
    assert take_turn("undo", turn["notebook"])["notebook"]["lines"] == notebook["lines"]


def test_without_a_slip_it_is_an_ordinary_question():
    said, turn = heard("practise my mistakes", empty())
    assert said.startswith("Here is a question. ") and turn["action"] == "practice"


def test_another_one_like_this_is_the_same_kind():
    for question, last in (("3(x + 2) = 15", "x = 3"), ("2x = 10", "x = 5"), ("2x = 10", "x = 6")):
        turn = heard("give me another one like this", book(question, last), progress=[["fraction"]])[1]
        assert turn["action"] == "practice"
        assert kind_of(turn["notebook"]["lines"][0]["meaning"]) == kind_of(book(question)["lines"][0]["meaning"])


@pytest.mark.parametrize("text", ["what is my mistake", "did I make mistakes", "tell me my mistakes", "no mistakes", "I don't like this", "why is it like this"])
def test_other_words_do_not_start_a_question(text):
    assert heard(text, book(*WRONG))[1]["action"] != "practice"


def test_hello_names_the_earlier_slip_once_there_is_one():
    tip = "To work on it, say, practise my mistakes."
    assert heard("hello", empty(), progress=[["sign"]])[0].startswith(f"Earlier I marked a sign mistake. {tip} Say an equation, like")
    assert heard("start", empty(), progress=[["numbers"]])[0].startswith(f"Earlier I marked a mistake. {tip}")
    for text, notebook, progress in (("hello", empty(), []), ("help", empty(), [["sign"]]), ("hello", empty(), [["sign"], [], []]), ("hello", book(*MOVED), [["sign"]])):
        assert tip not in heard(text, notebook, progress=progress)[0]


@pytest.mark.parametrize("saved, status", [('[["sign"], ["a name from an old page"]]', 200), ("[]", 200), ('[["sign"], [5]]', 400), ('{"sign": 1}', 400), ("not json", 400)])
def test_old_or_broken_saved_slips(saved, status):
    answer = app.test_client().post("/api/turn", data={"language": "en-IN", "notebook": json.dumps(empty()), "progress": saved, "text": "practise my mistakes"})
    assert answer.status_code == status

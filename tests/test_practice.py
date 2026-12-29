import random

import pytest

from kannakku.checker import check
from kannakku.practice import FOR_SLIP, LADDER, choose_kind, kind_of, make
from kannakku.replies import ENGLISH, TAMIL
from tests.test_notebook import Session


def answer(question):
    """The whole number that fits, found by trying them, or None."""
    return next((x for x in range(1, 100) if check({"left": "x", "right": str(x)}, question) == "ok"), None)


@pytest.mark.parametrize("kind", LADDER)
def test_each_question_has_one_whole_number_answer(kind):
    random.seed(1)
    for question in {tuple(make(kind).items()) for _ in range(40)}:
        question = dict(question)
        assert kind_of(question) == kind
        assert 2 <= answer(question) <= 9, question


def test_the_next_question_depends_on_how_the_last_one_went():
    move = {"left": "2x+5", "right": "15"}
    assert choose_kind(None, None, False) == "move"  # the first one
    assert choose_kind(move, None, True) == "both"  # finished with no slip: a step up
    assert choose_kind(move, None, False) == "move"  # not finished: the same kind again
    assert choose_kind(move, "one_side", True) == "divide"  # a slip in dividing: practise that
    assert choose_kind({"left": "(x+1)/2", "right": "3"}, None, True) == "fraction"  # already the hardest
    assert set(FOR_SLIP.values()) <= set(LADDER)


@pytest.mark.parametrize("words", [
    "give me a question", "another question", "next question", "Practice.", "I want a sum", "one more question please",
    "கணக்கு குடுங்க", "ஒரு கணக்கு குடு", "இன்னொரு கணக்கு", "அடுத்த கணக்கு", "பயிற்சி", "oru kanakku kudunga"])
def test_ways_to_ask_for_a_question(words):
    s = Session()
    s.hear(words)
    assert s.reply["action"] == "practice" and len(s.lines) == 1


@pytest.mark.parametrize("words", ["next step", "give me the answer", "solve the question", "அடுத்த ஸ்டெப் சொல்லு"])
def test_asking_for_the_answer_is_still_refused(words):
    s = Session("2x+5=15")
    s.hear(words)
    assert s.reply["action"] == "refuse" and s.lines == ["2x+5=15"]


def test_a_whole_practice_round(monkeypatch):
    made = iter([{"left": "3x+4", "right": "19"}, {"left": "5x+2", "right": "17"}])
    kinds = []
    monkeypatch.setattr("kannakku.practice.make", lambda kind: kinds.append(kind) or next(made))
    s = Session()
    assert s.hear("give me a question") == \
        "Here is a question. Line 1. 3 x plus 4 equals 19."
    s.hear("3x = 23")
    assert "sign" in s.hear("why")
    s.hear("edit line 2. 3x = 15")
    assert s.hear("x = 5").endswith("When x is 5, both sides are 19. Well done! This question is finished. For another one, say, next question.")
    # The slip was mended, but we remember it, and practise that kind again
    assert s.hear("another question").startswith("Here is a question to practise that slip. Line 1. 5 x plus 2")
    assert kinds == ["move", "move"]


def test_an_unfinished_question_comes_back_with_undo():
    s = Session("2x+5=15", "2x=20")
    assert s.hear("give me a question").endswith("Say undo to get your old lines back.")
    s.hear("undo")
    assert s.lines == ["2x+5=15", "2x=20"]


@pytest.mark.parametrize("last,finished", [("x=5", True), ("5=x", True), ("x=10/2", False), ("2x=10", False), ("x=4", False)])
def test_finished_means_x_alone_with_a_worked_out_number(monkeypatch, last, finished):
    monkeypatch.setattr("kannakku.practice.make", lambda kind: {"left": "2x+5", "right": "15"})
    s = Session("give me a question")
    assert ("finished" in s.hear(last)) == finished


# ---- why

def test_why_names_the_slip_and_not_the_right_line():
    s = Session("2x+5=15", "2x=20")
    assert s.hear("why") == "Line 2. Look at the 5. When something moves across equals, its sign changes."
    assert s.hear("ஏன்", language=TAMIL).startswith("லைன் 2. 5-ஐ பாருங்க.")
    assert s.lines == ["2x+5=15", "2x=20"]


@pytest.mark.parametrize("words", ["why", "Why?", "Y.", "why is line 2 wrong", "why check", "give me a hint", "what is my mistake",
                                   "ஏன்", "ஏன் தப்பு", "என்ன தப்பு", "லைன் 2 ஏன் தப்பு", "yen", "enna thappu"])
def test_ways_to_ask_why(words):
    s = Session("2x+5=15", "2x=20")
    s.hear(words)
    assert s.reply["action"] == "why", words


def test_why_when_the_line_above_is_the_wrong_one():
    s = Session("2x+5=15", "2x=20", "x=10")
    assert s.hear("why line 3") == "Line 3. It follows from line 2. Look at line 2 first."
    assert s.hear("why").startswith("Line 2. Look at the 5.")


def test_why_with_nothing_wrong_or_nothing_known():
    assert "sign" not in Session("2x+5=15", "2x=10").hear("why")
    assert Session("2x+5=15", "3x=40").hear("why").startswith("Line 2. I can't tell what kind of slip it is.")
    assert Session().hear("why")


def test_no_hint_gives_the_answer_or_the_next_line():
    """Try each made question with every wrong next line near the right one. The hint may only name parts of the line above."""
    random.seed(3)
    for kind in LADDER:
        for _ in range(6):
            question = make(kind)
            above = f"{question['left']}={question['right']}"
            for wrong in range(-12, 13):
                s = Session(above, f"x={wrong}")
                said = s.hear("why", language=ENGLISH)
                numbers = {word.strip(".,") for word in said.split("Line 2.")[-1].split() if word.strip(".,").isdigit()}
                assert numbers <= set("".join(c if c.isdigit() else " " for c in above).split()), (above, wrong, said)


# ---- questions from a photo

PHOTO = ["2x + 5 = 15", "x + 1/2 = 6"]


def test_choose_a_question_from_a_photo():
    s = Session()
    assert s.hear("question 1", choices=PHOTO) == "Line 1. 2 x plus 5 equals 15."
    s.hear("2x = 20", choices=PHOTO)
    assert s.hear("question 2", choices=PHOTO).startswith("Did you mean the whole of x plus 1, by 2?")
    s.hear("first", choices=PHOTO)
    assert s.lines == ["(x+1)/2=6"]
    s.hear("undo", choices=PHOTO)
    assert s.lines == ["2x+5=15", "2x=20"]
    assert s.hear("question 9", choices=PHOTO) == "There is no question 9." and s.lines == ["2x+5=15", "2x=20"]


@pytest.mark.parametrize("words,action", [("2", "add"), ("second one", "add"), ("கணக்கு 2", "add"), ("next question", "practice")])
def test_question_words(words, action):
    s = Session()
    s.hear(words, choices=["2x=4", "3x=9"])
    assert s.reply["action"] == action
    assert action == "practice" or s.lines == ["3x=9"]


def test_a_line_is_not_a_question():
    s = Session("2x+5=15", "2x=10")
    for words in ("line 2", "read line 2", "2", "check"):
        s.hear(words, choices=PHOTO)
        assert s.lines == ["2x+5=15", "2x=10"], words


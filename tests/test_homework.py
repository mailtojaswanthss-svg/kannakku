"""The homework page: finished questions are kept in the browser, read out, and sent to a teacher."""

import json

import pytest

from app import app
from kannakku.homework import HAND_IN, NOTHING_YET, ON_THE_PAGE, asks
from kannakku.notebook import NEXT_ONE, empty


def turn(text, notebook=None, homework=(), language="en-IN"):
    return app.test_client().post("/api/turn", data={
        "text": text, "language": language, "notebook": json.dumps(notebook or empty()), "homework": json.dumps(list(homework))}).get_json()


def words(answer):
    return " ".join(part["text"] for part in answer["say"])


def finish(*lines):
    book = None
    for line in lines:
        answer = turn(line, book)
        book = answer["notebook"]
    return answer


@pytest.mark.parametrize("lines", [["3y + 2 = 11", "y = 3"], ["x^2 = 49", "x = 7 or x = -7"]])
def test_a_finished_question_goes_on_the_page(lines):
    assert finish(lines[0])["finished"] is False
    done = finish(*lines)
    assert done["finished"] is True and done["say"][-1]["text"] == NEXT_ONE and ON_THE_PAGE not in words(done)
    helped = turn("help", done["notebook"])["say"][-1]
    assert helped["text"] == ON_THE_PAGE and helped["hint"]
    assert turn("read all", done["notebook"])["finished"] is False


def test_it_is_read_out_in_order_and_the_open_question_stays():
    pages = [finish("3y + 2 = 11", "y = 3")["notebook"]["lines"], finish("x^2 = 49", "x = 7 or x = -7")["notebook"]["lines"]]
    book = turn("2x + 5 = 15")["notebook"]
    answer = turn("read my homework", book, pages)
    assert words(answer) == ("You finished 2 questions today. Question 1. 3 y plus 2 equals 11. y equals 3. "
                             f"Question 2. x squared equals 49. x equals 7, or minus 7. {HAND_IN}")
    assert answer["notebook"]["lines"] == book["lines"]


def test_an_empty_or_damaged_page_never_stops_a_turn():
    assert words(turn("read my homework")) == NOTHING_YET
    assert turn("2x + 5 = 15", homework=[5, [{"heard": "x"}], None])["action"] == "add"


@pytest.mark.parametrize("said,yes", [("read my homework", True), ("What did I finish today?", True), ("open my homework page", True), ("read my finished work", True),
                                      ("I have homework to do", False), ("did I finish", False), ("read all", False), ("is this finished", False)])
def test_what_asks_for_it(said, yes):
    assert asks(said) is yes

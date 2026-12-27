"""Any one letter can be the unknown. Textbooks also use y, p, m and t."""

import json

import pytest

from kannakku.letters import USABLE, letter_in
from kannakku.notebook import empty, load, take_turn
from kannakku.photo import questions_in
from kannakku.replies import reply
from kannakku.working import has_steps, take_steps, typed_lines
from tests.test_notebook import Session

CANT = reply("only_x", "en-IN")


@pytest.mark.parametrize("letter", ["a", *USABLE])
def test_a_whole_question_with_another_letter(letter):
    s = Session()
    said = " ".join(s.hear(line.format(letter)) for line in ("3{} + 2 = 11", "3{} = 9", "{} = 3"))
    assert s.lines == [f"3{letter}+2=11", f"3{letter}=9", f"{letter}=3"] and s.statuses == ["start", "ok", "ok"]
    assert f"{letter} equals 3." in said and " x " not in said


def test_a_wrong_step_is_still_found_and_explained():
    s = Session("3y + 2 = 11", "3y = 13")
    assert s.statuses == ["start", "check"]
    assert "x" not in s.hear("why?").split() and s.hear("3y = 9") and s.statuses == ["start", "ok"]


def test_the_page_sends_back_the_same_letters():
    book = take_turn("new question, 5m = 15", take_turn("3y = 9", empty())["notebook"])["notebook"]
    again = load(json.loads(json.dumps(book)))
    assert again["lines"] == book["lines"] and again["history"][-1][0]["meaning"]["left"] == "3y"
    assert book["history"][-1][0]["meaning"]["left"] == "3y" and book["lines"][0]["meaning"]["left"] == "5m"


def test_another_letter_is_never_a_step_of_this_question():
    s = Session("2x + 5 = 15")
    s.hear("3y = 9")
    assert s.reply["action"] == "ask" and s.lines == ["2x+5=15"]
    s.hear("no")
    assert s.lines == ["2x+5=15"] and s.notebook["pending"] is None
    s.hear("3y = 9"), s.hear("yes")
    assert s.lines == ["3y=9"]
    s.hear("undo")
    assert s.lines == ["2x+5=15"]


def test_a_line_can_not_change_its_letter():
    s = Session("3y + 2 = 11", "3y = 10")
    assert s.hear("edit line 2, 3x = 9").startswith(CANT) and s.lines == ["3y+2=11", "3y=10"]


def test_two_meanings_keep_the_letter():
    s = Session()
    assert "the whole of y plus 1" in s.hear("y plus one by two equals three")
    s.hear("first")
    assert s.lines == ["(y+1)/2=3"]


def test_a_is_a_letter_and_also_a_word():
    s = Session("a plus 5 equals 9")
    assert s.lines == ["a+5=9"]
    s.hear("give me a hint")
    assert s.reply["action"] == "why" and s.lines == ["a+5=9"]
    assert s.hear("what is a").startswith("a is a number")


def test_our_own_question_has_x_again():
    s = Session("3t = 9")
    s.hear("give me a question")
    assert "x" in s.lines[0] and "t" not in s.lines[0]


def test_steps_in_one_go():
    text = "2p + 5 = 15, 2p = 10, p = 5"
    assert has_steps(text, empty())
    book = take_steps(text, typed_lines(text), empty(), "en-IN")["notebook"]
    assert [line["meaning"]["left"] for line in book["lines"]] == ["2p+5", "2p", "p"]


@pytest.mark.parametrize("words", ["give me a question", "x + y = 5", "2e = 4", "why", "y", "that's = 5", "2 + 3 = 5", "y > 3"])
def test_words_and_two_letters_are_not_an_equation_with_one(words):
    assert letter_in(words) is None


@pytest.mark.parametrize("side", ["3y+x", "3e", "3é", "yy", "3y;"])
def test_a_bad_letter_from_the_browser_is_refused(side):
    book = take_turn("3y = 9", empty())["notebook"]
    book["lines"][0]["meaning"]["left"] = side
    with pytest.raises(ValueError):
        load(book)


def test_a_textbook_page_with_other_letters():
    page = "Solve:\n(a) 3y + 2 = 11\n(b) 4p - 3 = 13\n(c) 5 m = 500 cm\n(d) 2y + 5x = 15\n(e) m/3 = 2"
    assert questions_in(page) == ["3y + 2 = 11", "4p - 3 = 13", "m/3 = 2"]
    turn = take_turn("question 2", empty(), choices=questions_in(page))
    assert turn["notebook"]["lines"][0]["meaning"] == {"left": "4p-3", "right": "13"}

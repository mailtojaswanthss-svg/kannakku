"""Things that a visitor said on 26 December, and that ended in "I didn't get that" or in a refusal."""
import pytest

from kannakku.notebook import empty, take_turn
from kannakku.parser import parse, read_side
from kannakku.speech import say_side

TWO_MEANINGS = "x plus 1 by 2 equals 7"


def talk(*texts, language="en-IN"):
    book = empty()
    for text in texts:
        turn = take_turn(text, book, language=language)
        book = turn["notebook"]
    return turn


def lines(turn):
    return [f"{line['meaning']['left']}={line['meaning']['right']}" for line in turn["notebook"]["lines"]]


@pytest.mark.parametrize("reply", ["the whole thing", "whole of x plus 1", "the whole of x plus 1 by 2", "x plus 1 whole by 2", "X plus one, the whole by two", "the entire thing", "முழுசா", "पूरा"])
def test_the_whole_thing_is_the_first_meaning(reply):
    assert lines(talk(TWO_MEANINGS, reply)) == ["(x+1)/2=7"]


@pytest.mark.parametrize("reply", ["x plus 1 by 2", "only the 1", "whole of x plus 3", "yes", "x plus whole of 1 by 2", "both"])
def test_other_replies_are_never_guessed(reply):
    turn = talk(TWO_MEANINGS, reply)
    assert not lines(turn) and turn["notebook"]["pending"]


@pytest.mark.parametrize("text", ["can you solve 2x + 5 = 15", "can you please solve this equation 2x + 5 = 15", "please solve 2x + 5 = 15",
                                  "solve for x: 2x + 5 = 15", "could you help me solve 2x + 5 = 15"])
def test_can_you_solve_starts_their_question(text):
    turn = talk(text)
    assert lines(turn) == ["2x+5=15"] and not any("10" in part["text"] for part in turn["say"])
    assert talk("2x + 5 = 15", "2x = 10", "can you solve x = 5")["action"] == "refuse"  # not in the middle of their own work


def test_why_prioritises_the_first_error_unless_a_line_is_named():
    assert talk("2x + 5 = 15", "2x = 20", "2x = 25", "why")["say"][0]["text"] == "Line 2."
    assert talk("2x + 5 = 15", "2x = 20", "2x = 20 + 5", "why")["say"][1]["text"] != ""
    assert talk("2x + 5 = 15", "2x = 20", "x = 10", "why")["say"][0]["text"] == "Line 2."  # x = 10 does come from line 2
    assert talk("2x + 5 = 15", "2x = 20", "2x = 25", "why is line 2 wrong")["say"][0]["text"] == "Line 2."


def test_a_second_wrong_try_is_compared_with_the_last_right_line():
    turn = talk("3x + 4 = 2x + 9", "x = 6", "x = 13")
    assert turn["slip"] == "sign"


@pytest.mark.parametrize("text,action", [("skip this one", "practice"), ("harder question", "practice"), ("easy please", "practice"), ("how do i fix it", "help"),
                                         ("i made a mistake", "help"), ("i give up", "example"), ("bye", "stop")])
def test_no_dead_ends(text, action):
    assert talk("2x + 5 = 15", "2x = 20", text)["action"] == action


def test_harder_goes_up_and_hard_goes_down():
    assert "x" in talk("give me a question", "harder question")["notebook"]["lines"][0]["meaning"]["right"]
    assert talk("give me a question", "this question is hard")["say"][0]["text"] == "Here is an easier question."


@pytest.mark.parametrize("text,action", [("kyun galat hai", "why"), ("2x barabar 10", "edit"), ("sahi hai kya", "check"), ("ek aur sawal", "practice"),
                                         ("samajh nahi aaya", "example"), ("madad karo", "help"), ("jawab batao", "refuse")])
def test_hindi_typed_in_english_letters(text, action):
    assert talk("2x plus 5 equals 15", "2x equals 20", text, language="hi-IN")["action"] == action


@pytest.mark.parametrize("text,left", [
    ("the whole of x plus 1, by 2 equals 7", "(x+1)/2"), ("x plus 1, the whole by 2 equals 7", "(x+1)/2"), ("x plus 1 the whole thing divided by 2 equals 7", "(x+1)/2"),
    ("3 into the whole of x plus 4 equals 19", "3(x+4)"), ("the whole of 2 x minus 3, by 5 equals 1", "(2x-3)/5"), ("the whole of x plus 1, by 2, plus 3 equals 7", "(x+1)/2+3"),
])
def test_they_can_say_the_whole_as_we_do(text, left):
    assert [meaning["left"] for meaning in parse(text)] == [left]


@pytest.mark.parametrize("text", ["2 into the whole of x plus 4 plus 3 equals 19", "x plus the whole of 1 by 2 equals 7", "the whole of x by 2 equals 7", "the whole equals 7"])
def test_no_guess_where_the_whole_ends(text):
    assert parse(text) == []


def test_what_we_read_out_never_comes_back_as_something_else():
    sides = [f"{a}{b}{c}" for a in ("x", "2x", "-x", "3(x+4)", "(x+1)/2", "(2x-3)/5", "x/3", "2(x-1)/3", "3/4x") for b in "+-" for c in ("1", "2x", "1/2", "(x+1)/2", "2(x-3)")]
    back = {side: parse(f"{say_side(read_side(side))} equals 7") for side in sides}
    wrong = {side: got for side, got in back.items() if got and read_side(side) not in [read_side(meaning["left"]) for meaning in got]}
    assert not wrong

"""Things that a visitor said on 26 December, and that ended in "I didn't get that" or in a refusal."""
import pytest

from kannakku.notebook import empty, take_turn

TWO_MEANINGS = "x plus 1 by 2 equals 7"


def talk(*texts, language="en-IN"):
    book = empty()
    for text in texts:
        turn = take_turn(text, book, language=language)
        book = turn["notebook"]
    return turn


def lines(turn):
    return [f"{line['meaning']['left']}={line['meaning']['right']}" for line in turn["notebook"]["lines"]]


@pytest.mark.parametrize("reply", ["the whole thing", "whole of x plus 1", "the whole of x plus 1 by 2", "x plus 1 whole by 2", "the entire thing", "முழுசா", "पूरा"])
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


def test_why_is_about_the_line_they_just_said():
    assert talk("2x + 5 = 15", "2x = 20", "2x = 25", "why")["say"][0]["text"] == "Line 3."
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

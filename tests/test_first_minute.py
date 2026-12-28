"""What a new person hears: a clear first step, tips that the page can drop later, and nothing said twice."""
import pytest

from kannakku.notebook import ASK_WHY, FIRST_STEP, empty, load, take_turn
from kannakku.replies import LANGUAGES, reply
from kannakku.working import take_steps


def talk(*lines, language="en-IN"):
    book = empty()
    for line in lines:
        turn = take_turn(line, load(book), language=language)
        book = turn["notebook"]
    return turn


def tips(turn):
    return [part["text"] for part in turn["say"] if part.get("hint")]


def test_the_first_line_says_what_to_do_next():
    assert tips(talk("2x + 5 = 15")) == [FIRST_STEP]
    assert tips(talk("give me a question")) == [FIRST_STEP]
    assert tips(talk("2x + 5 = 15", "2x = 10")) == []
    assert tips(talk("1/2 + 1/3 = 5/6")) == []  # nothing is left to solve


def test_a_check_says_how_to_find_the_mistake():
    turn = talk("2x + 5 = 15", "2x = 20")
    assert tips(turn) == [ASK_WHY]
    assert " ".join(part["text"] for part in turn["say"]) == f"2 x equals 20. Check line 2. {ASK_WHY}"


@pytest.mark.parametrize("language", LANGUAGES)
def test_no_line_number_is_said_twice(language):
    say = [part["text"] for part in talk("2x + 5 = 15", "2x = 20", language=language)["say"]]
    assert reply("line", language, n=2) not in say and reply("check", language, n=2) in say
    assert reply("line", language, n=2) in [part["text"] for part in talk("2x + 5 = 15", "2x = 10", language=language)["say"]]


@pytest.mark.parametrize("language", [name for name in LANGUAGES if name != "en-IN"])
def test_the_new_tips_are_in_english_only(language):
    """No speaker has checked them in another language yet."""
    for lines in (["2x + 5 = 15"], ["2x + 5 = 15", "2x = 20"], ["blah"]):
        assert all(part["side"] != "centre" or part["language"] == language or part["text"] == "equals" for part in talk(*lines, language=language)["say"])


def test_what_can_be_dropped_is_only_a_tip():
    """The page leaves out a tip that was heard before. What the student asked for must never go with it."""
    for lines in (["help"], ["2x + 5 = 15", "help"], ["2x + 5 = 15", "2x = 20", "why"], ["2x + 5 = 15", "2x = 20", "solve it"], ["solve it"],
                  ["2x + 5 = 15", "2x = 20", "2x = 10"], ["2x + 5 = 15", "I'm stuck"], ["2x + 5 = 15", "2x = 20", "undo"]):
        turn = talk(*lines)
        assert [part for part in turn["say"] if not part.get("hint")], lines
    assert tips(talk("help")) == []


def test_all_the_steps_at_once_get_one_tip_at_the_end():
    answer = take_steps("2x + 5 = 15, 2x = 20, x = 10", "2x + 5 = 15\n2x = 20\nx = 10", empty(), "en-IN")
    assert tips(answer) == [ASK_WHY] and answer["say"][-1].get("hint")
    words = [part["text"] for part in answer["say"]]
    assert [text for text in words if text.startswith("Line")] == ["Line 1.", "Line 2.", "Line 3."]


def test_noise_at_the_start_gets_an_example_of_what_to_say():
    turn = talk("blah")
    assert turn["action"] == "unclear" and "like, 2 x plus 5 equals 15" in turn["say"][0]["text"]

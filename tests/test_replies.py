import re

import pytest

from kannakku.notebook import empty, load, take_turn
from kannakku.replies import ENGLISH, REPLIES, TAMIL, service_error

TAMIL_LETTER = re.compile("[\u0B80-\u0BFF]")


@pytest.mark.parametrize("name", REPLIES)
def test_both_languages_fill_in_the_same_parts(name):
    english, tamil = REPLIES[name]
    parts = lambda text: sorted(set(re.findall(r"{(\w+)}", text)))
    assert parts(english) == parts(tamil)
    assert TAMIL_LETTER.search(tamil) and not TAMIL_LETTER.search(english)


def talk(language, *lines):
    """Say each line, and return everything we replied to the last one."""
    book = empty()
    for line in lines:
        turn = take_turn(line, load(book), language=language)
        book = turn["notebook"]
    return turn


def test_a_tamil_student_hears_tamil_with_english_maths():
    say = talk(TAMIL, "2x + 5 = 15", "2x = 20")["say"]
    assert [(part["text"], part["language"], part["side"]) for part in say] == [
        ("லைன் 2.", TAMIL, "centre"), ("2 x", ENGLISH, "left"), ("equals", ENGLISH, "centre"),
        ("20.", ENGLISH, "right"), ("லைன் 2 செக் பண்ணுங்க.", TAMIL, "centre")]


@pytest.mark.parametrize("lines", [
    ["2x + 5 = 15", "2x = 10"], ["2x + 5 = 15", "2x = 20", "check"], ["2x = 6", "undo"], ["undo"], ["no"],
    ["2x = 6", "check"], ["2x = 6", "check line 1"], ["2x = 6", "read line 9"], ["2x = 6", "edit line 1"],
    ["2x = 6", "edit"], ["x plus 1 by 2 equals 3"], ["x plus 1 by 2 equals 3", "vendam"], ["banana"], [""],
    ["what is the answer"], ["2x = 6", "read all"], ["2x = 6", "no"],
])
def test_only_the_wording_changes_with_the_language(lines):
    english, tamil = talk(ENGLISH, *lines), talk(TAMIL, *lines)
    assert english["action"] == tamil["action"] and english["notebook"] == tamil["notebook"]
    assert len(english["say"]) == len(tamil["say"])
    for in_english, in_tamil in zip(english["say"], tamil["say"]):
        assert in_english["side"] == in_tamil["side"]
        assert in_tamil["language"] == (TAMIL if TAMIL_LETTER.search(in_tamil["text"]) else ENGLISH)


@pytest.mark.parametrize("answer, meaning", [("முதல்", "(x+1)/2"), ("ரெண்டாவது", "x+1/2")])
def test_the_words_the_tamil_question_asks_for_work(answer, meaning):
    turn = talk(TAMIL, "x plus 1 by 2 equals 3", answer)
    assert turn["notebook"]["lines"][0]["meaning"]["left"] == meaning
    assert talk(TAMIL, "x plus 1 by 2 equals 3", "வேண்டாம்")["action"] == "cancel"


def test_the_words_the_tamil_edit_help_asks_for_work():
    assert talk(TAMIL, "2x = 6", "எடிட் லைன் 1")["action"] == "ask"


def test_service_errors_are_translated_when_we_can():
    heard_nothing = "I didn't hear anything. Please say it again."
    assert service_error(heard_nothing, ENGLISH) == heard_nothing
    assert service_error(heard_nothing, TAMIL) == REPLIES["heard_nothing"][1]
    assert service_error("Something new.", TAMIL) == REPLIES["service_problem"][1]

"""After "Check line 2", students just say the line again. The right one must take the wrong one's place, or they can never finish."""

import pytest

from kannakku.notebook import empty
from kannakku.working import take_steps
from tests.test_notebook import Session

UNDO = " Say undo to get your old lines back."
WRONG = ["5x+3=2x+24", "3x=27"]


def test_they_mend_a_line_and_finish():
    s = Session(*WRONG)
    assert s.hear("3x = 21") == "Line 2. 3 x equals 21. Matches line 1." + UNDO and s.reply["action"] == "edit" and not s.reply["slip"]
    assert s.lines == ["5x+3=2x+24", "3x=21"]
    assert s.hear("x = 7") == "Line 3. x equals 7. Matches line 2. Put it back in the question. When x is 7, both sides are 38. Well done! This question is finished. For another one, say, next question."
    assert "finished" in s.hear("am I done?") and s.hear("is my answer right?") == "Every line matches."


@pytest.mark.parametrize("words", ["undo", "no"])
@pytest.mark.parametrize("wrong", [["3x=27"], ["3x=27", "x=9"], ["3x=27", "x=9", "x=8"]])
def test_all_the_wrong_lines_go_and_one_word_brings_them_back(words, wrong):
    s = Session("5x+3=2x+24", *wrong)
    s.hear("3x = 21")
    assert s.lines == ["5x+3=2x+24", "3x=21"]
    s.hear(words)
    assert s.lines == ["5x+3=2x+24", *wrong]


def test_no_still_removes_one_line_at_a_time():
    s = Session("2x+5=15", "2x=10", "x=5")
    s.hear("no")
    s.hear("no")
    assert s.lines == ["2x+5=15"]


def test_a_line_that_does_not_fit_is_added_as_before():
    s = Session(*WRONG)
    assert s.hear("3x = 20") == "3 x equals 20. Check line 3." and s.lines == [*WRONG, "3x=20"]
    assert s.hear("x = 9").endswith("Check line 4.")  # it follows from 3x = 27, and not from the question


def test_a_right_line_above_the_wrong_one_stays():
    s = Session("2x+5=15", "2x=10", "x=6")
    assert s.hear("x = 5").startswith("Line 3. x equals 5. Matches line 2.") and s.lines == ["2x+5=15", "2x=10", "x=5"]


def test_two_meanings_are_still_asked_first():
    s = Session("x+1=6", "x=7", "x plus 1 by 2 equals 3")
    assert s.reply["action"] == "ask" and s.lines == ["x+1=6", "x=7"]
    s.hear("first")
    assert s.lines == ["x+1=6", "(x+1)/2=3"]


def test_a_sum_without_x():
    s = Session("346-280=56")
    assert s.hear("346 - 280 = 66").startswith("Line 1. 346 minus 280 equals 66. Both sides are equal.") and s.lines == ["346-280=66"]
    s = Session("2x+5=15", "15-5=11")
    s.hear("2x = 10")
    assert s.lines == ["2x+5=15", "15-5=11", "2x=10"]  # it mends nothing, so nothing goes
    s = Session("15-5=11")
    s.hear("2 + 2 = 4")
    assert s.lines == ["15-5=11", "2+2=4"]


def test_a_working_said_in_one_go_keeps_its_wrong_step():
    say = "5x + 3 = 2x + 24, 3x = 27, x = 7"
    answer = take_steps(say, say.replace(", ", "\n"), empty(), "en-IN")
    assert [line["status"] for line in answer["notebook"]["lines"]] == ["start", "check", "ok"]
    after = take_steps("3x = 21, x = 7", "3x = 21\nx = 7", Session(*WRONG).notebook, "en-IN")
    assert [line["status"] for line in after["notebook"]["lines"]] == ["start", "ok", "ok"]

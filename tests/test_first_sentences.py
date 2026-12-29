"""How a new person starts to talk. On 28 December we typed these into the live site, and it did not understand them."""
import pytest

from kannakku.working import has_steps, take_steps, typed_lines
from kannakku.notebook import empty
from tests.test_notebook import Session

QUESTION, STEP = "5x+3=2x+24", "3x+3=24"
STARTS = ["okay so the question is", "hi", "Hello,", "hey, my question is", "I want to solve", "I need to solve", "let's solve", "lets do", "can we do", "okay so I want to solve", "hi can we do", "can you solve"]
WORK = [QUESTION, "3x+3=30"]  # the last line is wrong, so the work is not finished


@pytest.mark.parametrize("words", STARTS)
@pytest.mark.parametrize("end", ["", " please"])
def test_a_first_sentence_starts_the_question(words, end):
    s = Session()
    assert s.hear(f"{words} five x plus three equals two x plus twenty four{end}").startswith("Line 1. 5 x plus 3 equals 2 x plus 24.")
    assert s.lines == [QUESTION]


@pytest.mark.parametrize("words", ["next step 3x + 3 = 24", "my next line 3x + 3 = 24", "now 3x + 3 = 24 is my next line", "so 3x + 3 = 24 is the next step", "toh 3x + 3 barabar 24", "phir 3x + 3 = 24",
                                   "3x + 3 equal to 24 varum", "3x + 3 = 24 வரும்", "hi, so 3x + 3 = 24"])
def test_a_step_with_words_around_it_is_added(words):
    s = Session(QUESTION)
    assert s.hear(words) == "Line 2. 3 x plus 3 equals 24. Matches line 1." and s.lines == [QUESTION, STEP]


@pytest.mark.parametrize("words", ["so the answer is x = 7", "okay so my answer is x equals 7", "the answer is x = 7"])
def test_the_answer_is_a_line(words):
    s = Session(QUESTION)
    assert s.hear(words) == "Line 2. x equals 7. Matches line 1. Put it back in the question. When x is 7, both sides are 38. Well done! This question is finished. For another one, say, next question."


@pytest.mark.parametrize("words", ["okay so the question is 4x = 20", "hi, the question is 4x = 20"])
def test_open_work_is_never_put_away_without_asking(words):
    s = Session(*WORK)
    s.hear(words)
    assert s.reply["action"] == "ask" and s.lines == WORK


@pytest.mark.parametrize("words", ["I want to solve 4x = 20", "can we do 4x = 20", "hi can you solve 4x = 20", "3x + 3 = 24 varuma", "so the answer is 7", "hi", "what is the answer"])
def test_these_still_change_nothing(words):
    s = Session(*WORK)
    s.hear(words)
    assert s.lines == WORK


@pytest.mark.parametrize("words", ["okay so the question is", "I want to solve", "hi, let's do"])
def test_a_whole_working_after_a_first_sentence(words):
    said = f"{words} 5x + 3 = 2x + 24, then 3x = 21, then x = 7"
    assert has_steps(said, empty())
    turn = take_steps(said, typed_lines(said), empty(), "en-IN")
    assert [line["status"] for line in turn["notebook"]["lines"]] == ["start", "ok", "ok"]

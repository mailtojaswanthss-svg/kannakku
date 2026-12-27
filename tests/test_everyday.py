"""Everyday talk around the maths. We typed these like a new user would, and all of them failed before."""
import pytest

from kannakku.everyday import CHECKS_SUMS, DO_THE_STEP, NEEDS_EQUALS, VOLUME, equation_in
from kannakku.notebook import empty, take_turn
from kannakku.parser import parse
from kannakku.replies import reply
from tests.test_notebook import Session

OPEN = ["5x+3=2x+24", "3x=21"]
LEADS = ["add", "add this line", "please add", "can you add", "let me add", "write down", "put", "type", "next step is", "my next step is", "that gives me",
         "which gives", "this becomes", "it is", "it's", "i think", "um i think it is", "maybe", "the line is", "i said", "sorry,", "ok so add",
         "my final answer is", "FinalAnswer", "this means", "we are left with", "that leaves", "I'm getting", "step two,"]
CORRECTS = ["no,", "No.", "no i said", "no sorry", "i meant", "I mean", "no, I meant", "change it to", "change that to", "it should be", "that should be", "make it", "replace it with", "illa", "இல்ல"]
EQUATIONS = ["-3x = -21", ".5x = 3", "- 2x + 4 = 10", "x = 7", "3 x equals 21", "(x + 1)/2 = 4", "7 = x", "2(x - 3) = 8", "minus 3 x equals minus 21", "x plus one by two equals three"]


@pytest.mark.parametrize("words", LEADS + CORRECTS)
def test_the_words_before_an_equation_never_change_it(words):
    for equation in EQUATIONS:
        left, corrects = equation_in(f"{words} {equation}")
        assert parse(left) == parse(equation) != [], (words, equation)
        assert corrects == (words in CORRECTS), words


@pytest.mark.parametrize("words", LEADS)
def test_a_line_after_everyday_words_is_added(words):
    s = Session(OPEN[0])
    assert s.hear(f"{words} 3x = 21") == "Line 2. 3 x equals 21. Matches line 1." and s.lines == OPEN


@pytest.mark.parametrize("words", CORRECTS)
def test_a_correction_changes_the_last_line_and_undo_brings_it_back(words):
    s = Session(OPEN[0], "3x=27")
    assert s.hear(f"{words} 3x = 21").startswith("Line 2.") and s.lines == OPEN
    s.hear("undo")
    assert s.lines == [OPEN[0], "3x=27"]


@pytest.mark.parametrize("words", [
    "subtracting 3 from both sides we get 3x = 21", "after subtracting 2x and 3 I get 3x = 21", "minus 3 on both sides gives 3x = 21", "subtract 3, 3x = 21", "take away 3 so 3x = 21",
    "if I take away 3 then 3x = 21", "3x = 21, right?", "3x = 21 is that correct", "3x = 21 please", "3x = 21, that's it", "3x = 21 done", "3x = 21 final answer", "no wait, 3x = 21, add that"])
def test_only_the_equation_becomes_the_line(words):
    s = Session(OPEN[0], "3x+3=24")
    s.hear(words)
    assert s.lines[-1] == "3x=21" and s.statuses[-1] == "ok"


@pytest.mark.parametrize("words", ["take 3 3x = 21", "add 3x + 2 = 21, 3x = 19", "why subtract 3, 3x = 21", "is x = 7 the right answer", "is 3x = 21 correct"])
def test_an_equation_with_an_unclear_start_is_not_added(words):
    s = Session(OPEN[0])
    s.hear(words)
    assert s.lines == OPEN[:1]


@pytest.mark.parametrize("words,action", [("wait", "stop"), ("never mind", "cancel"), ("another one", "practice"), ("did you save it", "repeat"), ("read my work", "read_all"), ("was that right", "check")])
def test_short_requests(words, action):
    s = Session(OPEN[0])
    s.hear(words)
    assert s.reply["action"] == action


@pytest.mark.parametrize("words", [
    "3x = 21 add pannunga", "add pannu 3x = 21", "3x = 21 podunga", "adutha step 3x = 21", "adhu 3x = 21", "3x = 21 correct ah", "3x = 21 sariya", "3x = 21 சரியா",
    "rendu pakkamum 3 kazhicha 3x = 21", "2 பக்கமும் 3 கழிச்சா, 3x equals 21.", "ரெண்டு பக்கமும் 3 கழிச்சா 3x = 21", "அடுத்த ஸ்டெப் 3x = 21", "add பண்ணுங்க 3x = 21", "3x = 21 add பண்ணுங்க"])
def test_a_line_in_everyday_tamil(words):
    s = Session(OPEN[0])
    s.hear(words, language="ta-IN")
    assert s.lines == OPEN and s.statuses == ["start", "ok"]


def test_corrections_and_steps_in_tamil():
    s = Session(OPEN[0], "3x=27")
    s.hear("3x = 21 nu maathunga", language="ta-IN")
    assert s.lines == OPEN
    s.hear("தப்பா கேட்டுட்டீங்க", language="ta-IN")
    assert s.lines == [OPEN[0], "3x=27"]  # an edit goes back
    assert s.hear("rendu pakkamum 3 kazhikanum", language="ta-IN") == reply("help_open", "ta-IN")
    assert parse("3x-ல இருந்து 4 கழிச்சா 11") == [{"left": "3x-4", "right": "11"}] and equation_in("3x-ல இருந்து 4 கழிச்சா 11") == ("3x-ல இருந்து 4 கழிச்சா 11", False)


def test_a_correction_never_replaces_a_question_we_gave():
    s = Session("give me a question")
    question = s.lines
    s.hear("no, x = 900")
    assert s.lines == [*question, "x=900"]
    s = Session()
    s.hear("question 1", choices=["2x+5=15"])
    s.hear("no, 2x = 10", choices=["2x+5=15"])
    assert s.lines == ["2x+5=15", "2x=10"]


def test_a_correction_while_we_wait_for_an_answer():
    s = Session("x plus one by two equals three")
    s.hear("no, I meant 2x = 6")
    assert s.lines == ["2x=6"]
    s = Session("x plus one by two equals three")
    assert s.hear("that's wrong") == "Cancelled. Nothing was added."


@pytest.mark.parametrize("words", ["subtract 2x from both sides", "now divide both sides by 3", "I will move 3 to the other side", "take 3 away from both sides", "minus 5 on both sides"])
def test_a_step_in_words_asks_for_the_line(words):
    s = Session(OPEN[0])
    assert s.hear(words) == DO_THE_STEP and s.lines == OPEN[:1]


@pytest.mark.parametrize("words", ["7", "seven", "it's 7", "i got 7", "the answer is 7", "x 7", "3x plus 5", "minus 7"])
def test_half_a_line_asks_for_the_equals(words):
    s = Session(*OPEN)
    assert s.hear(words) == NEEDS_EQUALS and s.lines == OPEN


@pytest.mark.parametrize("words", ["why subtract 3", "should I subtract 3", "take question 3", "x equals", "add", "first", "what is 7"])
def test_other_words_are_not_a_step_or_half_a_line(words):
    s = Session(*OPEN)
    assert s.hear(words) not in (DO_THE_STEP, NEEDS_EQUALS) and s.lines == OPEN


def test_that_is_wrong_takes_the_line_back_but_not_in_an_example():
    s = Session(*OPEN)
    assert s.hear("That's wrong.") == "Removed line 2." and s.lines == OPEN[:1]
    s = Session(*OPEN)
    s.hear("I'm stuck")
    s.hear("thats wrong")
    assert s.lines == OPEN


def test_clearing_the_notebook_asks_first():
    s = Session(*OPEN)
    s.hear("delete everything")
    assert s.reply["action"] == "ask" and s.lines == OPEN


@pytest.mark.parametrize("words", ["hi there", "who are you", "how does this work", "can you hear me?", "ok", "I want to solve a sum", "I have a question",
                                   "How do I start?", "where do I start", "I am blind", "I'm blind"])
def test_a_first_hello_says_what_to_do(words):
    assert Session().hear(words).startswith("Say your question.")


def test_hearing_and_reading():
    s = Session(*OPEN)
    assert s.hear("I can't hear you") == s.hear("louder") == VOLUME
    assert s.hear("what did I say?") == "Line 2. 3 x equals 21. Matches line 1."
    assert s.hear("how many lines do I have") == "Line 1. 5 x plus 3 equals 2 x plus 24. Line 2. 3 x equals 21. Matches line 1."


@pytest.mark.parametrize("start", ["add", "ok so", "okay, so", "please add", ""])
def test_all_steps_in_one_go_after_everyday_words(start):
    from kannakku.working import has_steps, take_steps, typed_lines
    from kannakku.notebook import empty
    text = f"{start} 2x + 5 = 15, then 2x = 10, then x = 5".strip()
    assert has_steps(text, empty())
    book = take_steps(text, typed_lines(text), empty(), "en-IN")["notebook"]
    assert [line["status"] for line in book["lines"]] == ["start", "ok", "ok"]


@pytest.mark.parametrize("words", ["what is 5 plus 7", "What's 15 minus 5?", "how much is 12 times 3", "calculate 15 percent of 200", "so what is 2 times 5 equal to",
                                   "15 minus 5 enna", "5 plus 7 evlo?", "5 plus 7 என்ன"])
def test_we_do_not_work_out_a_sum_but_we_check_it(words):
    for s in (Session(), Session(*OPEN)):
        before = s.lines
        assert s.hear(words) == CHECKS_SUMS and s.lines == before
    assert take_turn("5 plus 7 என்ன", empty(), language="ta-IN")["say"][0]["text"] == reply("no_answers", "ta-IN")
    assert Session().hear("2 plus 3 equals 5").endswith("Both sides are equal.")  # what the reply tells them to say


@pytest.mark.parametrize("words", ["what is x", "what is x plus 7", "what is 5", "what is line 2", "what is my question", "5 plus 7", "what is the answer", "what is 2x"])
def test_other_questions_are_not_a_sum(words):
    assert Session(*OPEN).hear(words) != CHECKS_SUMS

"""Starting the next question by voice. It must never lose lines by surprise, and never count as a slip."""

import pytest

from experiments.page_voice import more_words
from kannakku.languages import MORE
from kannakku.notebook import load
from kannakku.replies import TAMIL, reply
from tests.test_notebook import Session

OPEN = ["2x+5=15", "2x=20"]
DONE = ["2x+5=15", "2x=10", "x=5"]
SAY_IT = "Say your new question."
KEPT = " Say undo to get your old lines back."
SURE = "Put these lines away and start a new question? Say yes or no."

WAYS = ["new question", "New question.", "a new question", "start a new question", "I want to start a new question",
        "let's start the next question", "start over", "new sum please", "புது கேள்வி", "ஒரு புது கணக்கு", "புது கணக்கு ஆரம்பிக்கலாம்",
        "start again", "let's start again please", "மறுபடி ஆரம்பி", "திரும்ப ஆரம்பிக்கலாம்", "फिर से शुरू करो", "మళ్ళీ మొదలుపెట్టండి", "మళ్ళీ మొదలు పెట్టండి.",
        "വീണ്ടും തുടങ്ങൂ", "ಮತ್ತೆ ಶುರು ಮಾಡಿ", "আবার শুরু করুন", "पुन्हा सुरू करा", "ફરીથી શરૂ કરો", "ਦੁਬਾਰਾ ਸ਼ੁਰੂ ਕਰੋ", "ପୁଣି ଆରମ୍ଭ କରନ୍ତୁ",
        "புதுசா ஆரம்பி", "வேற கணக்கு", "நியூ கொஸ்டின்", "pudhu kanakku"]


@pytest.mark.parametrize("words", WAYS)
def test_it_asks_once_and_undo_brings_the_lines_back(words):
    s = Session(*OPEN)
    assert s.hear(words) == SURE and s.reply["action"] == "ask" and s.lines == OPEN
    assert s.hear("yes") == SAY_IT + KEPT and s.reply["action"] == "new" and s.lines == []
    assert s.reply["slip"] is None
    assert s.hear("3x = 12") == "Line 1. 3 x equals 12." and s.reply["slip"] is None
    s.hear("undo")
    s.hear("undo")
    assert s.lines == OPEN


@pytest.mark.parametrize("lines", [[], ["2x+5=15"], DONE])
def test_it_does_not_ask_when_no_work_is_open(lines):
    s = Session(*lines)
    assert s.hear("new question") == SAY_IT and s.lines == []
    s.hear("undo")
    assert s.lines == lines


@pytest.mark.parametrize("words", ["no", "வேண்டாம்", "undo", "cancel"])
def test_no_keeps_the_lines(words):
    s = Session(*OPEN, "new question")
    assert s.hear(words) == "Cancelled. Nothing changed." and s.lines == OPEN and s.notebook["pending"] is None


@pytest.mark.parametrize("words", ["yes", "Yes please.", "ok", "ஆமா", "சரி", "new question"])
def test_ways_to_say_yes(words):
    s = Session(*OPEN, "new question")
    s.hear(words)
    assert s.reply["action"] == "new" and s.lines == [], words


def test_anything_else_asks_again():
    s = Session(*OPEN, "new question")
    assert s.hear("banana") == "I didn't get that. " + SURE and s.lines == OPEN


@pytest.mark.parametrize("words, line", [
    ("New question. 5x - 4 = 3x + 10", "5x-4=3x+10"), ("new question is x over 2 = 5", "x/2=5"), ("next question 3x = 12", "3x=12"),
    ("புது கணக்கு 3x = 12", "3x=12"), ("नया सवाल 3x = 12", "3x=12"),
    ("another question. 2x plus 3 equals 5", "2x+3=5"), ("Stop. Another question. 2x plus 3 equals 10.", "2x+3=10"),
    ("give me one more question, 3x = 12", "3x=12"), ("இன்னொரு கேள்வி 3x = 12", "3x=12"), ("एक और सवाल 3x = 12", "3x=12")])
def test_in_one_breath(words, line):
    s = Session(*DONE)
    assert s.hear(words).startswith("Line 1.") and s.lines == [line]
    s = Session(*OPEN)  # they said it clearly, so it does not ask: a next step in place of "yes" would take the question's place
    assert s.hear(words).endswith(KEPT) and s.lines == [line] and s.reply["slip"] is None
    s.hear("undo")
    assert s.lines == OPEN


def test_the_next_step_after_a_new_question_is_a_step():
    s = Session(*OPEN, "another question. 2x + 3 = 5")
    assert s.hear("2x = 2") == "Line 2. 2 x equals 2. Matches line 1." and s.lines == ["2x+3=5", "2x=2"]


def test_with_two_meanings_it_still_asks_before_it_puts_lines_away():
    s = Session(*OPEN)
    assert s.hear("new question, x plus one by two equals three") == SURE and s.lines == OPEN
    s.hear("no")
    assert s.lines == OPEN


def test_my_question_is_may_only_repeat_this_one_so_it_asks():
    s = Session(*OPEN)
    assert s.hear("my question is 2x + 5 = 15") == SURE and s.lines == OPEN
    assert s.hear("yes").endswith(KEPT) and s.lines == ["2x+5=15"]


@pytest.mark.parametrize("language", MORE)
def test_another_question_with_an_equation_in_every_language(language):
    commands = MORE[language].COMMANDS
    for word in commands["question"].split():
        for more in commands["more"].split():
            s = Session("7x+5=20")
            s.hear(f"{more} {word}, 2x + 3 = 5")
            assert s.lines == ["2x+3=5"], (more, word)


def test_another_question_alone_is_practice_and_unclear_maths_changes_nothing():
    s = Session("7x+5=20")
    for words in ("not another question 2x = 4", "is 2x = 4 another question", "एक और सवाल, 2x और 3 = 5"):  # और could be a plus here
        s.hear(words)
        assert s.lines == ["7x+5=20"] and s.reply["action"] == "unclear", words
    s.hear("another question")
    assert s.reply["action"] == "practice"


def test_in_one_breath_with_two_meanings():
    s = Session(*DONE)
    assert s.hear("new question, x plus one by two equals three").startswith("Did you mean")
    s.hear("first")
    assert s.lines == ["(x+1)/2=3"]


def test_the_new_question_can_answer_are_you_sure():
    s = Session(*OPEN, "new question")
    s.hear("3x = 12")
    assert s.lines == ["3x=12"]


@pytest.mark.parametrize("before", ["x plus one by two equals three", "edit line 2"])
def test_it_works_while_another_question_is_open(before):
    s = Session(*OPEN, before)
    assert s.hear("new question") == SURE
    s.hear("no")
    assert s.lines == OPEN and s.notebook["pending"] is None


@pytest.mark.parametrize("words", ["give me a new question", "I want a new question", "another question", "next question",
                                   "புது கணக்கு குடுங்க", "வேற கணக்கு குடுங்க", "नया सवाल दीजिए", "start a practice question"])
def test_asking_us_for_a_question_is_still_practice(words):
    s = Session()
    s.hear(words)
    assert s.reply["action"] == "practice", words


@pytest.mark.parametrize("words", ["new", "start", "over", "everything clear?", "is the question clear", "clear everything", "new line",
                                   "question", "again", "start this line again", "start line 2 again", "read from the start again", "say it again",
                                   "शुरू से फिर बताइए", "புது", "எல்லாத்தையும் அழிச்சிடு", "start x over 2 = 5"])
def test_other_words_never_put_lines_away(words):
    s = Session(*OPEN)
    s.hear(words)
    assert s.lines == OPEN and s.reply["action"] != "ask", words


# ---- the next equation after a finished question

def test_after_a_finished_question_another_equation_is_the_next_question():
    s = Session(*DONE)
    assert s.hear("3x + 1 = 13") == "New question. Line 1. 3 x plus 1 equals 13."
    assert s.lines == ["3x+1=13"] and s.reply["slip"] is None
    s.hear("undo")
    assert s.lines == DONE


@pytest.mark.parametrize("line", ["x = 6", "2x = 10", "x = 10/2"])
def test_a_line_of_the_same_question_stays_in_it(line):
    s = Session(*DONE)
    s.hear(line)
    assert len(s.lines) == 4


def test_before_the_end_a_wrong_line_is_not_a_new_question():
    s = Session("2x+5=15", "2x=10")
    assert s.hear("3x = 13").endswith("Check line 3.") and s.reply["slip"]


# ---- a teacher's list

LIST = ["2x + 5 = 15", "3x = 12"]


@pytest.mark.parametrize("words", ["next question", "the next question please", "start the next question", "அடுத்த கணக்கு", "अगला सवाल"])
def test_next_question_follows_the_teachers_list(words):
    s = Session()
    s.hear("question 1", choices=LIST)
    s.hear("2x = 10", choices=LIST)
    s.hear("x = 5", choices=LIST)
    assert s.hear(words, choices=LIST) == "Line 1. 3 x equals 12."
    assert s.hear(words, choices=LIST) == "There is no question 3." and s.lines == ["3x=12"]


def test_asking_for_practice_with_a_list_still_works():
    s = Session()
    s.hear("question 1", choices=LIST)
    s.hear("give me a question", choices=LIST)
    assert s.reply["action"] == "practice"


# ---- every language

@pytest.mark.parametrize("language", [TAMIL, *MORE])
def test_the_words_on_the_buttons_work(language):
    words = {"newQuestion": "புது கேள்வி", "yes": "ஆமா", "no": "வேண்டாம்"} if language == TAMIL else more_words()[language]
    assert words["yes"] in reply("sure_new", language) and words["no"][:2] in reply("sure_new", language)
    s = Session(*OPEN)
    s.hear(words["newQuestion"], language=language)
    assert s.reply["action"] == "ask" and s.lines == OPEN
    s.hear(words["no"], language=language)
    assert s.reply["action"] == "cancel" and s.lines == OPEN
    s.hear(words["newQuestion"], language=language)
    s.hear(words["yes"], language=language)
    assert s.reply["action"] == "new" and s.lines == []


def test_a_notebook_that_waits_for_yes_can_be_loaded():
    assert load(Session(*OPEN, "new question").notebook)["pending"] == {"heard": "", "options": [], "replace_id": None}


# ---- a new question in the middle of another one, without the words "new question"

@pytest.mark.parametrize("open_lines", [["2x+5=15"], ["2x+5=19", "2x=24"], ["2x+5=15", "2x=10"]])
@pytest.mark.parametrize("new, spoken", [("3x + 1 = 10", "3 x plus 1 equals 10."), ("7x - 4 = 3x + 8", "7 x minus 4 equals 3 x plus 8."),
                                         ("4(x + 3) = 36", "4 into the whole of x plus 3 equals 36.")])
def test_an_equation_from_nowhere_asks_if_it_is_new(open_lines, new, spoken):
    s = Session(*open_lines)
    assert s.hear(new) == f"{spoken} {SURE}" and s.reply["action"] == "ask" and s.reply["slip"] is None and s.lines == open_lines
    assert s.hear("banana") == f"I didn't get that. {spoken} {SURE}"
    assert s.hear("yes").endswith(KEPT) and s.lines == [new.replace(" ", "")] and s.statuses == ["start"]
    s.hear("undo")
    assert s.lines == open_lines and s.notebook["pending"] is None


def test_no_makes_it_a_line_and_does_not_ask_twice():
    s = Session("2x+5=15", "3x + 1 = 10")
    assert s.hear("no") == "3 x plus 1 equals 10. Check line 2." and s.lines == ["2x+5=15", "3x+1=10"]
    assert s.hear("3x = 9").endswith("Please correct line 2 first. This step follows from that line.") and s.notebook["pending"] is None


def test_first_which_meaning_and_then_if_it_is_new():
    s = Session("2x+5=17", "x plus one by two equals three")
    assert s.hear("first").endswith(SURE) and s.lines == ["2x+5=17"]
    s.hear("yes")
    assert s.lines == ["(x+1)/2=3"] and s.notebook["pending"] is None


@pytest.mark.parametrize("words", ["undo", "cancel"])
def test_cancel_drops_it(words):
    s = Session("2x+5=15", "3x + 1 = 10")
    assert s.hear(words) == "Cancelled. Nothing was added." and s.lines == ["2x+5=15"] and s.notebook["pending"] is None


def test_new_question_also_means_yes_there():
    s = Session("2x+5=15", "3x + 1 = 10", "new question")
    assert s.lines == ["3x+1=10"]


@pytest.mark.parametrize("question, step", [
    ("2x+5=15", "2x=20"), ("2x+5=15", "2x+3=11"), ("2x+5=15", "7x=15"), ("2x+5=15", "3x=12"), ("2x+5=15", "x=4"), ("2x+5=15", "3x+5=20"),
    ("2(x+3)=16", "2x+3=16"), ("3(x+4)=21", "4x+12=21"), ("3(x+4)=21", "3x+7=20"), ("5x+3=2x+24", "7x+3=24"), ("5x-4=3x+10", "5x+3x=10-4"),
    ("4x+8=20", "2x+8=10"), ("4x+8=20", "x+2=20"), ("x/2+3=7", "x+3=14"), ("2x+5=15", "2+3=6")])
def test_a_mistake_is_never_taken_for_a_new_question(question, step):
    s = Session(question)
    s.hear(step)
    assert s.reply["action"] == "add" and len(s.lines) == 2, step


def test_a_line_with_its_number_is_a_line():
    s = Session("2x+5=15", "line 2, 3x + 1 = 10")
    assert s.lines == ["2x+5=15", "3x+1=10"] and s.statuses[1] == "check"


@pytest.mark.parametrize("change", [{"line": {"left": "x", "right": "import os"}}, {"replace_id": 1}, {"line": 5}])
def test_a_made_up_waiting_line_is_refused(change):
    s = Session("2x+5=15", "3x + 1 = 10")
    s.notebook["pending"].update(change)
    with pytest.raises(ValueError):
        load(s.notebook)


@pytest.mark.parametrize("first, own", [("(x + 2)/6 = 1", "x/4 + 1 = 3"), ("9x + 3 = 24", "3(x + 10) = 54"), ("x/3 + 5 = 12", "9x - 12 = 11")])
def test_one_shared_number_does_not_make_their_own_question_a_wrong_step(first, own):
    s = Session(first)
    s.hear(own)
    assert s.reply["action"] == "ask" and s.lines == [first.replace(" ", "")]
    s.hear("yes")
    assert s.lines == [own.replace(" ", "")]


@pytest.mark.parametrize("first, slip", [("5x + 3 = 2x + 24", "7x + 3 = 24"), ("7(x + 3) = 22", "7x + 22 = 22"), ("9x + 11 = 18", "9x + 10 = 18")])
def test_a_wrong_step_is_still_a_wrong_step(first, slip):
    s = Session(first)
    assert s.hear(slip).endswith("Check line 2.") and s.reply["action"] == "add"


@pytest.mark.parametrize("words", ["just tell me x", "tell me x", "give me x please"])
def test_asking_for_x_is_refused(words):
    s = Session("2x + 5 = 15")
    s.hear(words)
    assert s.reply["action"] == "refuse"


@pytest.mark.parametrize("words", ["exit", "quit"])
def test_exit_stops(words):
    s = Session("2x + 5 = 15")
    s.hear(words)
    assert s.reply["action"] == "stop"


def test_what_our_first_outside_tester_said_works_now():
    s = Session("7x plus 5 equals 20")
    s.hear("2x plus 3 equals 5")
    s.hear("yes")
    s.hear("2x equals 2")
    assert s.lines == ["2x+3=5", "2x=2"] and s.statuses == ["start", "ok"]

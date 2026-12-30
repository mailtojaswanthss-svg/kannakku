import copy

import pytest

from kannakku import meaning
from kannakku.notebook import ASK_WHY, FIRST_STEP, MAX_HISTORY, MAX_LINES, empty, load, take_turn
from kannakku.parser import read_side
from kannakku.speech import say_side


class Session:
    """A student talking, with typed text in place of a voice."""

    def __init__(self, *lines):
        self.notebook = empty()
        for line in lines:
            self.hear(line)

    def hear(self, text, **options):
        """Send one turn and return everything Kannakku says, as one string, without the tips for a new person (test_first_minute.py)."""
        self.reply = take_turn(text, load(copy.deepcopy(self.notebook)), **options)
        self.notebook = self.reply["notebook"]
        return " ".join(item["text"] for item in self.reply["say"] if item["text"] not in (FIRST_STEP, ASK_WHY))

    @property
    def lines(self):
        return [f"{ln['meaning']['left']}={ln['meaning']['right']}" for ln in self.notebook["lines"]]

    @property
    def statuses(self):
        return [ln["status"] for ln in self.notebook["lines"]]


QUESTION = "Five x plus three equals two x plus twenty-four"


def test_full_session():
    s = Session()
    assert s.hear(QUESTION) == "Line 1. 5 x plus 3 equals 2 x plus 24."
    assert s.hear("Three x plus three equals twenty-four").endswith("Matches line 1.")
    assert s.hear("Three x equals twenty-seven") == "3 x equals 27. Check line 3."
    assert s.statuses == ["start", "ok", "check"]

    assert s.hear("Edit line 3. Three x equals twenty-one") == "Line 3. 3 x equals 21. Matches line 2."
    assert s.lines == ["5x+3=2x+24", "3x+3=24", "3x=21"]
    assert s.statuses == ["start", "ok", "ok"]

    assert "3 x equals 27" in s.hear("undo")
    assert s.statuses == ["start", "ok", "check"]


def test_left_and_right_sides_go_to_the_two_ears():
    s = Session()
    s.hear("Two x plus five equals fifteen")
    assert [(item["text"], item["side"]) for item in s.reply["say"] if not item.get("hint")] == [
        ("Line 1.", "centre"), ("2 x plus 5", "left"), ("equals", "centre"), ("15.", "right")]
    assert [item.get("maths") for item in s.reply["say"][:4]] == [None, "2x+5", None, "15"]


@pytest.mark.parametrize("question", [
    "what is the answer?", "tell me the answer", "what is the next step", "next step enna", "solve it", "give me a hint",
    "what should line 2 be", "why is line 2 wrong", "how do I fix line 2", "what is x", "x enna",
    "answer sollu", "விடை என்ன", "அடுத்த step என்ன", "vidai sollu", "correct line 2 for me", "undo and tell me the answer",
])
def test_never_reveals_the_answer(question):
    s = Session(QUESTION, "Three x equals twenty-seven")
    before = load(s.notebook)
    said = s.hear(question, read_command=lambda heard, count: {"action": "tell_answer", "line": 2, "text": "x is 7"})
    assert "7" not in said.replace("27", "") and "21" not in said and "seven" not in said
    assert load(s.notebook) == before


@pytest.mark.parametrize("line", ["Three x equals twenty-one", "Three x equals twenty-seven"])  # a line that fits, and one that does not
@pytest.mark.parametrize("asked,value", [("is x seven", "7"), ("is x 5?", "5"), ("Is x minus 7", "minus 7"), ("ok, is x 5 by 2", "5 by 2"), ("is x 7 right?", "7")])
def test_is_x_7_never_says_if_it_is_right(line, asked, value):
    """x is 7. The right number and a wrong one get the same words back, and nothing is added or checked."""
    s = Session(QUESTION, line)
    before = load(s.notebook)
    assert s.hear(asked) == f"Say it as a line, x equals {value}, and I will check it."
    assert load(s.notebook) == before and s.reply["slip"] is None


def test_a_check_says_only_which_line():
    s = Session(QUESTION, "Three x equals twenty-seven")
    assert [item["text"] for item in s.reply["say"] if not item.get("hint")][-1] == "Check line 2."


def test_two_meanings_are_asked_and_never_guessed():
    s = Session("x plus one equals six")
    said = s.hear("x plus one by two equals three")
    assert said == ("Did you mean the whole of x plus 1, by 2? Or x, plus 1 by 2? "
                    "Say first, second, or no.")
    assert s.lines == ["x+1=6"]
    assert s.hear("the first one").startswith("Line 2. the whole of x plus 1, by 2 equals 3.")
    assert s.lines[1] == "(x+1)/2=3"


@pytest.mark.parametrize("answer, expected", [
    ("first", "(x+1)/2=3"), ("mudhal", "(x+1)/2=3"), ("முதல்", "(x+1)/2=3"), ("whole", "(x+1)/2=3"), ("1", "(x+1)/2=3"),
    ("I meant the second one", "x+1/2=3"), ("rendavadhu", "x+1/2=3"), ("ரெண்டாவது", "x+1/2=3"),
    ("x plus one whole by two equals three", "(x+1)/2=3"),
    ("x plus one equals six", "x+1=6"),           # said it again in a clearer way
])
def test_answers_to_a_question(answer, expected):
    s = Session("x plus one by two equals three")
    s.hear(answer)
    assert s.lines == [expected]
    assert s.notebook["pending"] is None


@pytest.mark.parametrize("answer", ["no", "undo", "illa", "இல்லை", "no no"])
def test_no_or_undo_cancels_the_question(answer):
    s = Session("x equals four", "x plus one by two equals three")
    s.hear(answer)
    assert s.lines == ["x=4"]
    assert s.notebook["pending"] is None


@pytest.mark.parametrize("answer", ["first line enna", "banana", "not the first", "first or second", "",
                                    "x plus one by two equals three"])
def test_an_unclear_answer_is_asked_again(answer):
    s = Session("x plus one by two equals three")
    assert "Say first, second, or no." in s.hear(answer)
    assert s.lines == []


def test_a_meaning_is_never_chosen_because_it_makes_the_step_correct():
    s = Session("(x+1)/2 = 3")
    s.hear("x plus one by two equals three")
    assert s.notebook["pending"]["options"][0] == s.notebook["lines"][0]["meaning"]
    assert len(s.lines) == 1


def test_when_both_sides_are_unclear_the_whole_equation_is_asked():
    s = Session()
    assert s.hear("x minus five by three equals x minus three by five") == (
        "Did you mean the whole of x minus 5, by 3 equals the whole of x minus 3, by 5? "
        "Or x, minus 5 by 3 equals x, minus 3 by 5? Say first, second, or no.")
    s.hear("first")
    assert s.lines == ["(x-5)/3=(x-3)/5"]


def test_the_pause_model_can_choose_later(monkeypatch):
    monkeypatch.setattr(meaning, "choose", lambda heard, options, audio: 1 if audio == b"voice" else None)
    s = Session()
    assert s.hear("x plus one by two equals three", audio=b"voice") == "Line 1. x, plus 1 by 2 equals 3."


@pytest.mark.parametrize("command", [
    "Edit line 2. Three x equals twenty-one", "Line 2 edit pannu, three x equals twenty-one",
    "change line two to three x equals twenty one", "edit second line three x equals 21", "edit the last line 3x = 21",
    "ரெண்டாவது லைன் மாத்து 3x = 21", "line 2 maathu moonu x equals 21", "edit line number 2: 3x = 21",
])
def test_editing_in_one_go(command):
    s = Session(QUESTION, "Three x equals twenty-seven")
    s.hear(command)
    assert s.lines == ["5x+3=2x+24", "3x=21"]
    assert s.statuses == ["start", "ok"]


def test_editing_in_two_steps():
    s = Session(QUESTION, "Three x equals twenty-seven")
    assert s.hear("edit line 2") == "Say the new line 2."
    assert s.notebook["pending"] == {"heard": "edit line 2", "options": [], "replace_id": 2}
    assert "Say the new line 2." in s.hear("banana")
    s.hear("Three x equals twenty-one")
    assert s.lines == ["5x+3=2x+24", "3x=21"]


def test_editing_with_two_meanings_replaces_the_right_line():
    s = Session("x equals five", "x equals five")
    s.hear("edit line 1. x plus one by two equals three")
    assert s.notebook["pending"]["replace_id"] == 1
    s.hear("first")
    assert s.lines == ["(x+1)/2=3", "x=5"]


def test_an_edit_can_be_cancelled_or_moved():
    s = Session("x equals five", "x equals six")
    s.hear("edit line 1")
    s.hear("no")
    assert s.lines == ["x=5", "x=6"] and s.notebook["pending"] is None
    s.hear("edit line 1")
    s.hear("edit line 2, x equals five")
    assert s.lines == ["x=5", "x=5"]


@pytest.mark.parametrize("command, said", [
    ("edit line 9. x equals two", "There is no line 9."), ("edit line 0", "There is no line 0."),
    ("read line 7", "There is no line 7."), ("edit", "Say edit line, then the line number."),
    ("edit line 2x equals 10", "Say edit line, then the line number."),     # line 2, or 2x?
])
def test_wrong_line_numbers_change_nothing(command, said):
    s = Session("x equals five", "x equals five")
    assert said in s.hear(command)
    assert s.lines == ["x=5", "x=5"]


def test_an_edit_checks_every_later_line_again():
    s = Session("2x + 5 = 15", "2x = 10", "x = 5")
    said = s.hear("edit line 1. 2x + 5 = 17")
    assert s.statuses == ["start", "check", "check"]
    assert said == "Line 1. 2 x plus 5 equals 17. Check line 2. Line 3. Please correct line 2 first. This step follows from that line."
    assert s.hear("undo") == "Undone. Line 1. 2 x plus 5 equals 15. Line 2 matches now. Line 3 matches now."


def test_no_removes_the_last_line():
    s = Session("2x + 5 = 15", "2x = 20")
    assert s.hear("no") == "Removed line 2."
    assert s.lines == ["2x+5=15"]


def test_no_after_an_edit_brings_the_old_line_back_and_keeps_the_last_line():
    s = Session("2x + 5 = 15", "2x = 10", "x = 5")
    s.hear("edit line 2. 2x = 100")
    s.hear("no")
    assert s.lines == ["2x+5=15", "2x=10", "x=5"]


def test_undo_goes_back_step_by_step():
    s = Session("x = 5", "x = 6")
    s.hear("no")
    assert "x equals 6" in s.hear("undo")
    assert s.lines == ["x=5", "x=6"]
    assert "Removed line 2." in s.hear("undo")
    s.hear("undo")
    assert s.lines == []
    assert s.hear("undo") == "There is nothing to undo."
    assert s.hear("no") == "Your notebook is empty."


@pytest.mark.parametrize("command", ["read line 1", "first line enna", "First line enna?", "line one", "line 1 padi", "what is line 1",
                                     "முதல் லைன் என்ன", "read the first line", "say line 1 again", "line no 1"])
def test_reading_one_line(command):
    s = Session("2x + 5 = 15", "2x = 20")
    assert s.hear(command) == "Line 1. 2 x plus 5 equals 15."


@pytest.mark.parametrize("command", ["read", "read all", "read all lines", "ellam padi", "எல்லாம் படி", "read everything please"])
def test_reading_everything(command):
    s = Session("2x + 5 = 15", "2x = 20")
    assert s.hear(command) == "Line 1. 2 x plus 5 equals 15. Line 2. 2 x equals 20. Check line 2."


@pytest.mark.parametrize("command", ["repeat", "say again", "say that again", "again", "marupadi sollu", "மறுபடி சொல்லு", "read again"])
def test_repeat_reads_the_last_line(command):
    s = Session("2x + 5 = 15", "2x = 20")
    assert s.hear(command) == "Line 2. 2 x equals 20. Check line 2."


@pytest.mark.parametrize("command", ["check", "check pannu", "check again", "sariya", "சரியா", "is it right"])
def test_check_everything(command):
    assert Session("2x + 5 = 15", "2x = 10").hear(command) == "Every line matches."
    assert Session("2x + 5 = 15", "2x = 20", "x * x = 25").hear(command) == "Check line 2. I can't verify line 3."


def test_check_one_line():
    s = Session("2x + 5 = 15", "2x = 10", "2x = 20")
    assert s.hear("check line 3") == "Check line 3."
    assert s.hear("line 2 sariya") == "Line 2 matches line 1."
    assert s.hear("check line 1") == "Line 1 is the question."


def test_unsure_is_said_openly():
    s = Session("2x + 5 = 15")
    assert s.hear("x into x equals x").endswith("I can't verify that step.")
    assert "I can't check steps for this kind of question." in Session().hear("x into x equals four")


def test_unclear_speech_changes_nothing():
    s = Session("x = 5")
    before = copy.deepcopy(s.notebook)
    for text in ("banana", "please sing a song", "remove line 1 and line 2", "x plus banana equals 3", "?" * 5000):
        assert s.hear(text) == "I didn't get that. Please say it again, or say, help."
    assert "didn't hear anything" in s.hear("  ")
    assert s.notebook == before


def test_ai_is_used_only_when_the_rules_fail_and_never_changes_lines():
    asked = []

    def ai(answer):
        def read_command(heard, line_count):
            asked.append((heard, line_count))
            return answer
        return read_command

    s = Session("x = 5", "x = 6")
    s.hear("2x = 10", read_command=ai(None))
    s.hear("read line 1", read_command=ai(None))
    assert asked == []

    assert "x equals 5" in s.hear("mela irukkara line", read_command=ai({"action": "read_line", "line": 1}))
    assert asked == [("mela irukkara line", 2)]
    before = copy.deepcopy(s.notebook)
    for bad in (None, {}, {"action": "undo", "line": None}, {"action": "no"}, {"action": "read_line", "line": 99},
                {"action": "read_line", "line": "1"}, {"action": "add", "line": 1}, "read", {"action": ["edit"], "line": 1}):
        assert s.hear("blah", read_command=ai(bad)) == "I didn't get that. Please say it again, or say, help."
    assert s.notebook == before


def test_history_and_length_are_limited():
    s = Session(*["x = 5"] * (MAX_LINES + 1))
    assert len(s.lines) == MAX_LINES
    assert len(s.notebook["history"]) == MAX_HISTORY
    assert "full" in s.hear("x = 5")


def test_statuses_from_the_browser_are_not_trusted():
    s = Session("2x + 5 = 15", "2x = 20")
    s.notebook["lines"][1]["status"] = "ok"
    assert s.hear("check") == "Check line 2."


GOOD_LINE = {"id": 1, "heard": "x", "meaning": {"left": "x", "right": "5"}, "status": "start"}


@pytest.mark.parametrize("bad", [
    None, [], "x", {}, {"lines": None}, {"lines": [1]}, {"lines": [{}]},
    {"lines": [{**GOOD_LINE, "meaning": {"left": "__import__('os')", "right": "5"}}]},
    {"lines": [{**GOOD_LINE, "heard": 5}]}, {"lines": [{**GOOD_LINE, "heard": "x" * 5000}]},
    {"lines": [GOOD_LINE] * (MAX_LINES + 1)},
    {"lines": [], "history": [[]] * (MAX_HISTORY + 1)}, {"lines": [], "history": [5]},
    {"lines": [], "pending": 5}, {"lines": [], "pending": {"heard": 5, "options": [], "replace_id": None}},
    {"lines": [GOOD_LINE], "pending": {"heard": "x", "options": [], "replace_id": 2}},
    {"lines": [GOOD_LINE], "pending": {"heard": "x", "options": [], "replace_id": True}},
    {"lines": [], "pending": {"heard": "x", "options": [GOOD_LINE["meaning"]], "replace_id": None}},
])
def test_a_broken_notebook_is_refused(bad):
    if isinstance(bad, dict):
        bad = {"pending": None, "history": [], **bad}
    with pytest.raises(ValueError):
        load(bad)


@pytest.mark.parametrize("side, words", [
    ("2x+5", "2 x plus 5"), ("-2x", "minus 2 x"), ("x/4", "x by 4"), ("-3", "minus 3"), ("x+(-3)", "x plus minus 3"),
    ("(x+1)/2", "the whole of x plus 1, by 2"), ("x+1/2", "x, plus 1 by 2"), ("1/2+x", "1 by 2, plus x"),
    ("2(x+3)", "2 into the whole of x plus 3"), ("2x+3", "2 x plus 3"), ("3/4x", "3 by 4, into x"), ("x*x", "x into x"),
    ("(x+1)/2+3", "the whole of x plus 1, by 2, plus 3"),
    ("2(x+3)+4", "2 into open bracket x plus 3 close bracket, plus 4"),
    ("x/(-3x/4)*x", "x by open bracket minus 3 x by 4 close bracket, into x"),
    ("2(x+1/2)", "2 into open bracket x, plus 1 by 2 close bracket"),
])
def test_grouping_can_be_heard(side, words):
    assert say_side(read_side(side)) == words


def three_lines():
    book = empty()
    for line in ("2x+5=15", "2x=10", "x=5"):
        book = take_turn(line, load(book))["notebook"]
    return load(book)


@pytest.mark.parametrize("heard, action, first_words", [  # written by Saaras from Tamil speech
    ("எல்லாத்தையும் படி.", "read_all", "Line 1."), ("எல்லா line-உம் படிங்க.", "read_all", "Line 1."),
    ("full-ஆ படிச்சு காட்டு.", "read_all", "Line 1."), ("எல்லா வரியும் சொல்லு.", "read_all", "Line 1."), ("முதல்ல இருந்து படி.", "read_all", "Line 1."),
    ("2-வது line படி.", "read_line", "Line 2."), ("line 2 சொல்லுங்க.", "read_line", "Line 2."),
    ("மறுபடி சொல்லுங்க.", "repeat", "Line 3."), ("இன்னொரு தடவை சொல்லு.", "repeat", "Line 3."), ("என்ன சொன்ன?", "repeat", "Line 3."),
    ("பழையபடி மாத்து.", "undo", "Undone."), ("கடைசி line-ஐ நீக்கு.", "no", "Removed line 3."), ("வேணாம்", "no", "Removed line 3."),
    ("சரியா இருக்கா?", "check", "Every line matches."), ("தப்பு எங்கே இருக்கு?", "check", "Every line matches."),
    ("2-வது line-ஐ மாற்றணும்.", "ask", "Say the new line 2."), ("line 2-ஐ மாத்துங்க.", "ask", "Say the new line 2."),
    ("அடுத்து என்ன பண்ணணும்?", "refuse", "I can't give"), ("x எவ்வளவு?", "refuse", "I can't give"),
])
def test_everyday_tamil_commands(heard, action, first_words):
    turn = take_turn(heard, three_lines())
    assert turn["action"] == action and turn["say"][0]["text"].startswith(first_words)


@pytest.mark.parametrize("heard", ["எல்லாத்தையும் அழிச்சிடு", "இது சரியா இல்ல", "line 1-ஐ அழிச்சிடு", "இருக்கா இல்ல", "அது தப்பு"])
def test_unsure_tamil_never_removes_a_line(heard):
    turn = take_turn(heard, three_lines())
    assert turn["action"] == "unclear" and len(turn["notebook"]["lines"]) == 3


@pytest.mark.parametrize("heard", ["2-வது.", "2-வது தான்.", "ரெண்டாவது"])
def test_second_as_saaras_writes_it(heard):
    asked = take_turn("x plus 1 by 2 equals 3", empty())["notebook"]
    assert take_turn(heard, load(asked))["notebook"]["lines"][0]["meaning"]["left"] == "x+1/2"


def test_a_student_can_hear_the_question_again_or_say_venam():
    asked = take_turn("x plus 1 by 2 equals 3", empty())
    again = take_turn("திரும்ப சொல்லுங்க", load(asked["notebook"]))
    assert again["action"] == "ask" and again["say"] == asked["say"] and again["notebook"] == asked["notebook"]
    assert take_turn("வேணாம்", load(asked["notebook"]))["action"] == "cancel"

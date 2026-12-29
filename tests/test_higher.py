"""Maths of 8th to 11th standard: read, checked, explained, and brought to an end."""

import json
import random
import time

import pytest

from app import app
from kannakku import higher
from kannakku.conversation import LESSONS
from kannakku.higher import LESSON_OVER, OTHER_KIND, meaning_in, steps_of, topic_in
from kannakku.higher_bank import BANK, WORDS
from kannakku.higher_maths import Ask, judge, read, say
from kannakku.notebook import empty, load, take_turn
from kannakku.replies import TAMIL
from kannakku.tamil_words import SENTENCES
from tests.test_notebook import Session

END = "Well done! This question is finished. For another one, say, next question."


@pytest.mark.parametrize("said,line", [
    ("x squared minus 5 x plus 6 equals 0", "x^2-5x+6=0"), ("x square equals forty nine", "x^2=49"), ("x² = 49", "x^2=49"),
    ("open bracket x minus 2 close bracket, open bracket x minus 3 close bracket equals 0", "(x-2)(x-3)=0"), ("x equals 2 or x equals 3", "x=2or3"),
    ("x squared, minus 5 x, plus 6, equals 0.", "x^2-5x+6=0"), ("x = 2, -3", "x=2or-3"), ("solve x squared = 9", "x^2=9"),
    ("x equals plus or minus 7", "x=7or-7"), ("X IS EQUAL TO nine orminus nine", "x=9or-9"),
    ("Open BRACKET x minus two, CLOSEBRACKET, Open BRACKET x minus three, CLOSEBRACKET, Equals Zero", "(x-2)(x-3)=0"), ("D BY DX Of X Squared equals twoX", "diff(x^2)=2x"),
    ("Factorize, xsquared plus five x plus six.", "factor(x^2+5x+6)=?"),
    ("Root eighty one is nine.", "sqrt81=9"), ("Course sixty is half.", "cos60=1/2"), ("X square IS EQUALTO eighty one", "x^2=81"), ("Expand, Open Bracket, x plus 2, Close Bracket, Whole Squared", "expand(((x+2))^2)=?"), ("2 to the power of 5 equals 32", "2^5=32"), ("square root of 49 equals 7", "sqrt49=7"),
    ("x plus y equals 5", "x+y=5"), ("why equals 2 x plus 1", "y=2x+1"), ("expand x plus 2 whole squared", "expand((x+2)^2)=?"),
    ("factorise x squared plus 5 x plus 6", "factor(x^2+5x+6)=?"), ("2x plus 3 is greater than 7", "2x+3>7"), ("x is less than or equal to 4", "x<=4"),
    ("sin squared theta plus cos squared theta equals 1", "(sinθ)^2+(cosθ)^2=1"), ("distance from 1 comma 2 to 4 comma 6 equals 5", "dist(1,2,4,6)=5"),
    ("midpoint of 1 comma 2 and 3 comma 4 equals 2 comma 3", "mid(1,2,3,4)=(2,3)"), ("d by d x of x squared equals 2 x", "diff(x^2)=2x"),
    ("integral of 2 x equals x squared plus c", "int(2x)=x^2+c"), ("limit as x tends to 2 of x squared equals 4", "lim(x,2,x^2)=4")])
def test_it_reads_what_a_student_says(said, line):
    [made] = read(said)
    assert f"{made['left']}{made.get('sign', '=')}{made['right']}" == line and say(made["left"]) and say(made["right"])


def test_two_equations_in_one_go():
    assert Session("x + y = 5 and x - y = 1").lines == ["x+y=5", "x-y=1"]


@pytest.mark.parametrize("said", ["banana squared = 9", "x^x = 4", "2^99999 = 1", "x^12 = 4", "tan 90 = 1", "1/0 = x^2", "i = home", "sin x = 1", "what is x", "x^2 + y^2 = 25", "", "((((((((((((((((x))))))))))))))))^2 = 4"])
def test_it_never_guesses(said):
    assert read(said) == []


def test_it_asks_when_squared_can_mean_two_things():
    with pytest.raises(Ask):
        read("expand x plus 2 squared")
    s = Session()
    assert s.hear("expand x plus 2 squared").startswith("Is all of it raised to that power") and not s.lines


def test_it_asks_about_two_brackets_and_not_about_a_working_step():
    s = Session("factorise x squared plus 7 x plus 12")
    assert s.hear("x plus 3 into x plus 4").startswith("Is that two brackets?") and len(s.lines) == 1
    for line in ("x squared plus 2 into 2 x plus 4", "x into x plus 2 into 2 x plus 4"):  # x^2 + 2(2x) + 4 is a good step
        s = Session("expand x plus 2 whole squared")
        assert "Matches line 1" in s.hear(line)


def test_line_1_can_become_a_plain_sum():  # the line after it stopped the whole turn
    s = Session("2x + 3 > 7", "edit line 1", "5 + 7 =")
    assert s.lines == ["5+7=?"] and s.hear("derivative of x^2") and "Well done!" in s.hear("12")


@pytest.mark.parametrize("heard,line", [("expand x plus 2 whole by square", "expand x plus 2 whole squared"), ("x plus 3 whole by squared equals 25", "x plus 3 whole squared equals 25"),
                                        ("expand x minus 1 whole by cube", "expand x minus 1 whole cubed")])
def test_whole_by_square_is_a_misheard_whole_square(heard, line):
    assert Session(heard).lines == Session(line).lines != []


def test_whole_by_still_divides():
    assert Session("x plus 3 whole by 2 equals 5").lines == ["(x+3)/2=5"]


def test_two_numbers_are_no_answer_to_an_integral():  # this one stopped the whole turn
    s = Session("integral of 2x")
    assert "didn't get that" in s.hear("(3, 7)") and len(s.lines) == 1


@pytest.mark.parametrize("line,status", [
    ("3^2 + 4^2 = 25", "ok"), ("3^2 + 4^2 = 49", "check"), ("sin 30 = 1/2", "ok"), ("sin 60 = 1/2", "check"), ("(a + b)^2 = a^2 + 2ab + b^2", "ok"),
    ("(a + b)^2 = a^2 + b^2", "check"), ("sin squared x + cos squared x = 1", "ok"), ("derivative of x^3 = 3x^2", "ok"), ("derivative of x^3 = 3x", "check"),
    ("integral of 2x = x^2 + c", "ok"), ("integral of 2x = x^2", "check"), ("integral from 0 to 2 of x = 2", "ok"), ("slope (1,2) (3,8) = 3", "ok"),
    ("limit of (x^2-4)/(x-2) as x approaches 2 = 4", "ok"), ("limit x to 0 of sin x / x = 1", "ok"), ("limit x to infinity of 1/x = 0", "ok")])
def test_a_line_that_is_right_or_wrong_by_itself(line, status):
    assert judge(read(line))["statuses"] == [status]


@pytest.mark.parametrize("lines,where", [
    (["x^2 - 5x + 6 = 0", "(x + 2)(x + 3) = 0"], "plus and minus signs"), (["10 - 3x >= 1", "x >= 3"], "it turns around"),
    (["expand (x + 2)^2", "x^2 + 4"], "Look at the x part"), (["integral 2x", "x^2"], "needs plus c"), (["y = 2x + 1", "slope = 3"], "The number with x is the slope")])
def test_why_says_where_to_look(lines, where):
    s = Session(*lines)
    assert s.statuses[-1] == "check" and where in s.hear("why") and s.statuses[-1] == "check"


@pytest.mark.parametrize("lines,proof", [
    (["x^2 - 5x + 6 = 0", "(x - 2)(x - 3) = 0", "x = 2 or x = 3"], "When x is 2, both sides are 0. When x is 3, both sides are 0."),
    (["x + y = 5", "x - y = 1", "2x = 6", "x = 3", "y = 2"], "When x is 3 and y is 2, both sides of equation 1 are 5, and both sides of equation 2 are 1."),
    (["2x + 3 > 7", "2x > 4", "x > 2"], "So every number that is greater than 2 fits."), (["derivative x^3", "3x^2"], ""), (["3^2 + 4^2 =", "9 + 16", "25"], "")])
def test_every_kind_has_an_ending_and_a_next_question(lines, proof):
    s = Session(*lines[:-1])
    last = s.hear(lines[-1])
    assert proof in last and last.endswith(END)
    assert s.hear("next").startswith("Here is a question.") and s.reply["action"] == "practice" and s.lines[0] != lines[0].replace(" ", "")


def test_the_simple_questions_have_the_same_ending():
    s = Session("5x + 3 = 2x + 24", "3x = 21")
    assert s.hear("x = 7").endswith(f"Put it back in the question. When x is 7, both sides are 38. {END}")
    s.hear("next")
    assert s.reply["action"] == "practice" and len(s.lines) == 1


def test_half_of_the_answers_is_not_the_end():
    s = Session("x^2 = 49")
    assert "There is another one." in s.hear("x = 7") and "finished" in s.hear("x = -7")


def test_a_wrong_second_answer_is_not_the_end():
    assert "finished" not in Session("x^2 = 49", "x = 7").hear("x = 8")


def test_it_never_gives_the_answer():
    s = Session("x^2 - 5x + 6 = 0")
    for asked in ("what is the answer", "solve it for me", "I'm stuck", "why", "next step"):
        said = s.hear(asked)
        assert "x equals 2" not in said and "x equals 3" not in said and s.lines == ["x^2-5x+6=0"], asked


def test_another_kind_in_the_middle_loses_nothing():
    s = Session("x^2 = 9")
    assert s.hear("x + y = 5") == OTHER_KIND and s.lines == ["x^2=9"]
    s = Session("2x + 5 = 15", "2x = 10")
    assert s.hear("x^2 = 9") == OTHER_KIND and s.lines == ["2x+5=15", "2x=10"]


def test_a_new_kind_right_after_a_finished_question():
    s = Session("derivative x^3", "3x^2", "integral of 2x")
    assert s.lines == ["int(2x)=?"]
    assert Session("derivative x^3", "integral of 2x").lines == ["diff(x^3)=?"]


def test_the_commands_work():
    s = Session("x^2 = 49", "x^2 = 7")
    assert s.hear("read line 1").startswith("Line 1. x squared equals 49.")
    s.hear("edit line 2. x = 7")
    assert s.lines == ["x^2=49", "x=7"]
    s.hear("undo")
    assert s.lines == ["x^2=49", "x^2=7"]
    s.hear("no")
    assert s.lines == ["x^2=49"]
    assert s.hear("teach me").startswith("Write it as two brackets")
    s.hear("new question")
    s.hear("2x + 5 = 15")
    assert s.lines == ["2x+5=15"]


@pytest.mark.parametrize("words,topic", [("teach me calculus", "differentiation"), ("give me a quadratic question", "quadratic"), ("trigonometry", "trigonometry"),
                                         ("I want to learn limits", "limits"), ("two equations question", "two_equations"), ("my sister likes geometry", None), ("give me a question", None)])
def test_topics_by_name(words, topic):
    assert topic_in(words) == topic


@pytest.mark.parametrize("topic", BANK)
def test_our_own_questions_and_examples_are_right(topic):
    steps = []
    for why, text in BANK[topic]["example"]:
        steps += read(text, steps[0] if steps else None)
        assert why or len(steps) < 3, text  # every step after the question has its reason
    now = judge(steps)
    assert now["finished"] and "check" not in now["statuses"] and "unverified" not in now["statuses"]
    for text in BANK[topic]["questions"]:
        made = read(text)
        assert made and made[0] != steps[0] and not judge(made)["finished"] and all(status == "start" for status in judge(made)["statuses"]), text


def test_an_example_is_said_one_step_at_a_time():
    s = Session("x^2 - 5x + 6 = 0")
    first = s.hear("I'm stuck")
    assert "x squared, minus 9 x, plus 20" in first and "They are 4 and 5" not in first and first.endswith("say, next.")
    assert s.hear("next").startswith("Find two numbers that multiply to 20")
    assert s.hear("repeat").startswith("Find two numbers that multiply to 20") and s.hear("why").startswith("Write it as two brackets")
    assert "adding" not in s.hear("what is a derivative") and s.hear("help").startswith("For the next step")
    assert "Now try your own line" in s.hear("ok, next") and s.hear("next").startswith("Not finished yet")
    assert s.lines == ["x^2-5x+6=0"]


def test_an_example_on_an_empty_notebook_ends_with_a_question_of_its_kind():
    s = Session("teach me trigonometry", "next")
    s.hear("slower")
    assert s.hear("next").endswith(LESSON_OVER) and "sin 30 plus cos 60" in s.hear("next") and s.lines == ["sin30+cos60=?"]
    s = Session("teach me factorising")
    assert s.hear("(x + 3)(x + 5)").endswith(LESSON_OVER) and not s.lines  # they did the step themselves
    assert s.hear("no") == "Cancelled. Nothing changed." and not s.notebook["example"]
    assert Session("teach me limits", "2x + 5 = 15").lines == ["2x+5=15"]


@pytest.mark.parametrize("example", [{"topic": "magic", "step": 0}, {"topic": "limits", "step": 9}, {"topic": "limits", "step": "0"}, {"topic": "limits"}, {"topic": ["limits"], "step": 0}])
def test_a_damaged_example_is_refused(example):
    with pytest.raises(ValueError):
        load({**empty(), "example": example})


@pytest.mark.parametrize("said,start", [("what is a quadratic", "A quadratic equation"), ("what does factorise mean", "Factors are"), ("What is sin?", "In a triangle"), ("what is the meaning of slope", "The slope says"),
                                        ("why are there two answers", "A number and its minus"), ("why does the sign turn around", "5 is greater"), ("what is a derivative", "A derivative says")])
def test_it_explains_a_maths_word_and_changes_nothing(said, start):
    for lines in ([], ["x^2 = 9"], ["2x + 5 = 15"]):
        s = Session(*lines)
        before = s.lines
        assert s.hear(said).startswith(start) and s.lines == before


def test_a_word_in_a_sum_is_not_a_question_about_the_word():
    assert not any(map(meaning_in, ("what is sin 30", "why is line 2 wrong", "x squared equals 9", "what is the square root of 49", "why")))
    assert all(meaning.endswith(".") for _, meaning in WORDS) and all(steps_of(topic) for topic in BANK)


def test_why_did_the_sign_change():
    assert Session("x^2 - 9 = 0").hear("why does the sign change?") == LESSONS["inverse"]["en-IN"]
    assert "the sign in the middle turns around" in Session("-2x > 6").hear("why does the sign change?")


def test_wrong_harder_lines_count_for_my_progress():
    s = Session("x^2 = 49")
    assert take_turn("x = 8", s.notebook)["slip"] == "other" and take_turn("x = 7", s.notebook)["slip"] is None
    said = take_turn("my progress", s.notebook, None, None, "en-IN", [], [["other"], ["other"], []])
    assert said["action"] == "progress" and "2" in said["say"][0]["text"]


@pytest.mark.parametrize("bad", [{"left": "__import__('os')", "right": "1"}, {"left": "x^999", "right": "1"}, {"left": "9^9^9^9", "right": "x"}, {"left": "x" * 5000, "right": "1"},
                                 {"left": "x^2", "right": "1", "sign": "!="}, {"left": "(" * 200 + "x^2" + ")" * 200, "right": "1"}, {"left": 5, "right": "x^2"}])
def test_a_browser_can_send_anything(bad):
    line = {"id": 1, "heard": "x", "meaning": bad, "status": "ok"}
    began = time.perf_counter()
    with pytest.raises(ValueError):
        load({**empty(), "lines": [line]})
    assert time.perf_counter() - began < 2


def test_a_status_from_the_browser_is_never_trusted():
    book = Session("x^2 = 49", "x = 8").notebook
    book["lines"][1]["status"] = "ok"
    assert load(json.loads(json.dumps(book)))["lines"][1]["status"] == "check"


def test_other_languages_stay_as_they_were():
    assert take_turn("x squared = 9", empty(), language="hi-IN")["notebook"]["lines"] == []


# ---- found by random use on 29 Dec: each of these stopped the server, or said something wrong

@pytest.mark.parametrize("lines, last", [
    (["integral 3x^2", "integral 3x^2"], "Line 1. the integral of 3 x squared equals what?"),  # they say the question again
    (["10^2 - 6^2 =", "integral 3x^2"], higher.OTHER_KIND),
    (["10^2 - 6^2 =", "limit x to 2 of x^2"], higher.OTHER_KIND),  # not an answer to a sum
    (["derivative of x^2", "derivative of 5x"], higher.OTHER_KIND),
    (["x + y = 5", "edit line 1", "2x = 10", "integral 3x^2"], higher.OTHER_KIND),  # line 1 became a simple one
    (["2x + y = 11", "x = 2 or x = 3"], "I can't verify that step."),
    (["10 - 3x >= 1", "3 > 2"], None),
    (["a^2 + b^2 = c^2"], None),  # true for right triangles, so never "check line 1"
    (["cos 60 is half"], higher.WELL_DONE),
    (["x^2 - 5x + 6 = 0", "x = 2", "3"], higher.WELL_DONE),  # "there is another one." "3."
    (["x^2 + 1 = 0", "x^2 = -1", "am I done"], higher.NO_NUMBER),
])
def test_random_use(lines, last):
    book = empty()
    for said in lines:
        turn = take_turn(said, load(json.loads(json.dumps(book))))
        book = turn["notebook"]
    words = " ".join(part["text"] for part in turn["say"])
    assert last in words if last else "Check line" not in words and turn["action"] == "unclear"


def test_right_lines_match_and_wrong_ones_never_do():
    pick = random.Random(29)
    for _ in range(40):
        p, q = pick.sample([number for number in range(-9, 10) if number], 2)
        question = {"left": f"x^2+({-p - q})x+({p * q})", "right": "0"}
        steps = [{"left": f"(x-({p}))(x-({q}))", "right": "0"}, {"left": "x", "right": str(p)}, {"left": "x", "right": f"{p}or{q}"}]
        wrong = [{"left": f"(x+({p}))(x-({q}))", "right": "0"} if p != -q else {"left": "x", "right": str(p + 20)}, {"left": "x", "right": str(p + 20)}]
        assert judge([question, *steps])["statuses"] == ["start", "ok", "ok", "ok"] and judge([question, *steps])["finished"], (p, q)
        assert all(judge([question, line])["statuses"][1] == "check" for line in wrong), (p, q)

        a, b = pick.randint(1, 9), pick.randint(1, 9)
        system = [{"left": f"{a}x+y", "right": str(a * p + q)}, {"left": f"x-{b}y", "right": str(p - b * q)}]
        found = judge([*system, {"left": "x", "right": str(p)}, {"left": "y", "right": str(q)}])
        assert found["statuses"][2:] == ["ok", "ok"] and found["finished"], (a, b, p, q)
        assert judge([*system, {"left": "x", "right": str(p + 1)}])["statuses"][2] == "check"

        slope = {"left": f"diff({a}x^3+({p})x)", "right": "?"}
        assert judge([slope, {"left": slope["left"], "right": f"{3 * a}x^2+({p})"}])["statuses"][1] == "ok"
        assert judge([slope, {"left": slope["left"], "right": f"{3 * a}x^2"}])["statuses"][1] == "check"
        sign, turned = pick.choice([(">", "<"), ("<", ">"), (">=", "<="), ("<=", ">=")])
        less = {"left": f"-{a}x", "right": str(-a * p), "sign": sign}
        assert judge([less, {"left": "x", "right": str(p), "sign": turned}])["statuses"][1] == "ok"
        assert judge([less, {"left": "x", "right": str(p), "sign": sign}])["statuses"][1] == "check"


@pytest.mark.parametrize("said", ["what maths can you do", "What maths can you do?", "which topics do you know", "what kind of maths can you teach me"])
def test_it_says_which_maths_it_knows(said):
    for lines in ([], ["2x + 5 = 15"], ["x^2 = 49"]):
        talk = Session(*lines)
        before = talk.lines
        assert talk.hear(said) == higher.MENU and talk.lines == before


def test_a_new_visitor_can_find_the_harder_maths():
    def says(text, language="en-IN"):
        return app.test_client().post("/api/turn", data={"text": text, "language": language, "notebook": json.dumps(empty())}).get_json()["say"]
    assert says("help")[-1] == {"text": higher.MORE_MATHS, "language": "en-IN", "side": "centre", "hint": True}
    assert says("help", TAMIL)[-1]["text"] == SENTENCES[higher.MORE_MATHS]
    assert higher.MORE_MATHS not in str(says("help", "hi-IN")) + str(says("what maths can you do"))
    assert Session().hear("do you know calculus").startswith("Here is a question.")


@pytest.mark.parametrize("question,answer", [("derivative of x^2", "2x"), ("sin 30 =", "1/2"), ("limit x to 0 of sin x / x", "1")])
def test_the_same_question_again_after_the_answer(question, answer):
    s = Session(question, answer)
    assert "equals what?" in s.hear(question) and len(s.lines) == 1

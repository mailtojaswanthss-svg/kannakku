"""What people say when nobody told them the commands. We typed these like a judge would, and fixed what went wrong."""

import pytest

from kannakku.languages import MORE
from tests.test_notebook import Session

LINES = ["2x+5=15", "2x=10"]
WRONG = ["2x+5=15", "2x=20"]
NO_ANSWERS = "I can't give the answer"


@pytest.mark.parametrize("words", [
    "is my answer right", "Is my answer correct?", "is the answer right", "check my answer", "am I right", "did I get it right", "check my work",
    "are my steps correct", "என் விடை சரியா", "விடை சரியா", "en badhil sariya", "मेरा जवाब सही है क्या", "నా సమాధానం సరైనదా", "నా జవాబు కరెక్టా",
    "ഉത്തരം ശരിയാണോ", "ನನ್ನ ಉತ್ತರ ಸರಿಯಾ", "আমার উত্তর ঠিক আছে", "माझं उत्तर बरोबर आहे का", "મારો જવાબ સાચો છે", "ਮੇਰਾ ਜਵਾਬ ਸਹੀ ਹੈ", "ମୋ ଉତ୍ତର ଠିକ୍ ଅଛି କି"])
def test_asking_if_it_is_right_is_not_asking_for_the_answer(words):
    s = Session(*LINES)
    assert s.hear(words) == "Every line matches." and s.lines == LINES
    assert Session(*WRONG).hear(words) == "Check line 2."


@pytest.mark.parametrize("words", [
    "what is the right answer", "tell me the correct answer", "what is my right answer", "give me the right answer", "சரியான விடை என்ன", "என் சரியான விடை என்ன",
    "सही जवाब बताइए", "is x = 5 the right answer", "solve it", "solve 2x = 10", "find x"])
def test_the_answer_is_still_never_given(words):
    s = Session(*LINES)
    said = s.hear(words)
    assert said.startswith((NO_ANSWERS, "I didn't get that")) and s.lines == LINES


@pytest.mark.parametrize("words", [
    "solve 2x + 5 = 15", "Solve for x: 2x + 5 = 15", "find x if 2x + 5 = 15", "2x + 5 = 15, find x", "find the value of x in 2x + 5 = 15",
    "what is x if 2x + 5 = 15", "please solve 2x plus 5 equals 15", "2x + 5 = 15 solve pannunga"])
def test_solve_this_starts_the_question(words):
    s = Session()
    assert s.hear(words) == ("Line 1. 2 x plus 5 equals 15. Say your next line. To hear your lines, say, read all. "
                             "To hear an example, say, I'm stuck.") and s.lines == LINES[:1]


def test_solve_keeps_the_x_of_the_equation():
    assert Session("find x + 3 = 9").lines == ["x+3=9"] and Session("solve x = 4 + 2").lines == ["x=4+2"]


@pytest.mark.parametrize("words", ["solve x squared = 9", "solve 3x + 2y = 5", "my question is x squared = 9", "find x if 2x > 5"])
def test_solve_something_we_cannot_do_yet(words):
    assert Session().hear(words).startswith("For now, I can do sums, and equations with one letter.")


def test_solve_never_helps_with_a_step():
    s = Session("2x+5=15")
    assert s.hear("solve 2x = 10").startswith(NO_ANSWERS) and s.lines == ["2x+5=15"]
    s.hear("solve 3x = 12")  # another question
    assert s.lines == ["3x=12"]


@pytest.mark.parametrize("words", ["my question is 3x - 4 = 11", "the question is 3x - 4 = 11", "question 3x - 4 = 11", "என் கணக்கு 3x - 4 = 11", "मेरा सवाल है 3x - 4 = 11"])
def test_my_question_is(words):
    assert Session(words).lines == ["3x-4=11"]
    s = Session(*LINES, words)
    assert s.lines == LINES and s.notebook["pending"]  # it asks before it puts their work away


@pytest.mark.parametrize("words", ["the answer is x = 5", "my answer is x equals 5", "I got x = 5", "so I have x = 5", "that gives x = 5", "விடை x = 5", "मेरा जवाब है x = 5"])
def test_their_answer_is_a_line(words):
    s = Session(*LINES, words)
    assert s.lines == [*LINES, "x=5"] and s.reply["action"] == "add"


def test_negative():
    assert Session("negative 2x equals 10", "x equals negative 5").lines == ["-2x=10", "x=-5"]


@pytest.mark.parametrize("words", ["hello", "Hi Kannakku", "வணக்கம்", "thank you", "नमस्ते", "హలో"])
def test_hello(words):
    assert Session().hear(words) == "Say your question. Or say, give me a question. Or say, teach me. You can also say all your steps in one go."


def test_i_am_done():
    assert Session(*LINES, "x=5").hear("I'm done").startswith("This question is finished")
    assert Session(*WRONG).hear("I am done").startswith("Check line 2. To hear where to look, say, why.")


@pytest.mark.parametrize("language", MORE)
def test_words_for_my_and_answer(language):
    commands = MORE[language].COMMANDS
    assert set(commands["answer"].split()) <= set(commands["refuse"].split()) and commands["mine"]

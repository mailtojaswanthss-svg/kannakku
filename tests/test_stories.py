"""Word problems: read by our own rules, turned into an equation by the student, and checked against the story."""

import json
import random

import pytest

from app import app
from kannakku.higher_bank import STORIES
from kannakku.notebook import NEXT_ONE, empty, load, take_turn
from kannakku.stories import QUESTIONS, looks_like_one, read
from kannakku.story_talk import AGAIN, ANSWER_FITS, CANT, FITS, HELP, NOT_THE_ANSWER, NOT_THIS, ONE_OF_THEM, OTHER_ONE, fits
from tests.test_notebook import Session


@pytest.mark.parametrize("story,values", [
    ("five more than twice a number is 15", [(5,)]), ("If 5 is added to twice a number, the result is 15.", [(5,)]), ("seven less than a number is thirteen", [(20,)]),
    ("When 4 is subtracted from a number the result is 9. Find the number.", [(13,)]), ("Thirty five is five times a number", [(7,)]), ("One third of a number is 9", [(27,)]),
    ("twice the sum of a number and 5 is 16", [(3,)]), ("Twice a number is 9 more than the number", [(9,)]), ("Think of a number, triple it, then add 2. The answer is 20.", [(6,)]),
    ("the sum of two numbers is 20 and their difference is 4", [(12, 8)]), ("Ravi is 5 years older than Meena and together they are 25", [(15, 10)]),
    ("Sita has 3 fewer mangoes than Gita. Together they have 21 mangoes. How many does each have?", [(9, 12)]), ("Arun's age is twice Bala's age and the sum of their ages is 36", [(24, 12)]),
    ("A father is 3 times as old as his son. The sum of their ages is 48.", [(36, 12)]), ("the sum of three consecutive numbers is 33", [(10, 11, 12)]),
    ("5 pens cost 60 rupees. How much does one pen cost?", [(12,)]), ("the perimeter of a square is 36 cm. find its side", [(9,)])])
def test_it_reads_a_story(story, values):
    assert list(read(story)) == values


@pytest.mark.parametrize("story", ["Ravi is 5 years older than Meena. After 3 years together they are 25", "Ravi has 5 apples and gives 2 to Meena. How many are left?", "a train goes 60 kilometers in 2 hours",
                                   "The sum of two numbers is 20", "2x + 5 = 15", "what is a number", "", "a number is 5 more than", "Ravi is 5 years older than Meena, 3 years older than Tom, and together they are 25"])
def test_it_never_guesses_a_story(story):
    assert not read(story)


@pytest.mark.parametrize("story", QUESTIONS)
def test_our_own_stories_have_one_meaning(story):
    [values] = read(story)
    assert all(value > 0 and value.denominator == 1 for value in values)


def test_only_the_first_story_is_read_again_and_the_advice_comes_once():
    """The page leaves out a hint that it has said. All stories share one, and what is left must still end the question."""
    def end(*lines):
        say = Session(*lines).reply["say"]
        return {AGAIN if part["hint"] == AGAIN else part["text"] for part in say if part.get("hint")}, " ".join(part["text"] for part in say if not part.get("hint"))
    one, two = end("five more than twice a number is 15", "2x + 5 = 15", "x = 5"), end("three times a number is 27", "3x = 27", "x = 9")
    assert one[0] == two[0] == {AGAIN, NEXT_ONE} and "number is" not in one[1] + two[1]
    assert one[1].endswith("When x is 5, both sides are 15. Well done! This question is finished.")


def test_the_example_is_not_one_of_our_questions():
    for lesson in STORIES.values():
        assert not any(read(lesson["example"][0][0]) == read(story) for story in QUESTIONS)
        assert fits(lesson["example"][0][0], [{"left": left, "right": right} for left, right in [lesson["example"][-1][1].replace(" ", "").split("=")]])


def test_a_story_from_start_to_end():
    s = Session()
    assert s.hear("five more than twice a number is 15").startswith("Five more than twice a number is 15. Call the number x.")
    assert NOT_THIS in s.hear("2x - 5 = 15") and not s.lines
    assert FITS in s.hear("2x + 5 = 15") and s.lines == ["2x+5=15"]
    s.hear("2x = 10")
    said = s.hear("x = 5")
    assert AGAIN in said and "Five more than twice" in said and "This question is finished" in said
    assert "Here is a question. " + QUESTIONS[0] in s.hear("next question") and not s.lines
    assert FITS in Session("7 less than a number is 13").hear("n - 7 = 13")


def test_a_story_about_two():
    s = Session("Ravi is 5 years older than Meena and together they are 25", "x + x + 5 = 25", "2x = 20")
    assert s.hear("x = 10").endswith(OTHER_ONE)
    assert s.hear("10") == ONE_OF_THEM and s.hear("15 and 10").startswith(ANSWER_FITS)
    assert s.hear("Ravi is 10 and Meena is 15") == NOT_THE_ANSWER and s.hear("Ravi is 15 and Meena is 10").startswith(ANSWER_FITS)
    s = Session("the sum of two numbers is 20 and their difference is 4", "x + y = 20")
    assert NOT_THIS in s.hear("x - y = 5") and s.lines == ["x+y=20"]
    assert FITS in s.hear("x - y = 4") and s.lines == ["x+y=20", "x-y=4"]


@pytest.mark.parametrize("said,fits_it", [("Sita has 9 and Gita has 12", True), ("Sita has 12 and Gita has 9", False), ("9 is Sita and 12 is Gita", True), ("12 is Sita and 9 is Gita", False), ("Sita and Geeta have 9 and 12", True),
                                          ("Geeta is 9 and Sita is 12", False), ("9 and 12", True), ("the answers are 12 and 9", True), ("9 and 13", False)])
def test_whose_number_is_it(said, fits_it):
    s = Session("Sita has three fewer mangoes than Geeta. Together they have 21 mangoes")  # one voice heard "Geeta" and then "Gita"
    assert s.hear(said).startswith(ANSWER_FITS if fits_it else NOT_THE_ANSWER)


def test_it_never_says_the_equation_or_the_answer():
    s = Session("five more than twice a number is 15")
    for asked in ("what is the answer", "what is the equation", "solve it for me", "I'm stuck", "next", "why", "help", "repeat"):
        said = s.hear(asked)
        assert "2 x plus 5" not in said and "x equals 5" not in said and not s.lines, asked


def test_next_alone_keeps_their_story():
    s = Session("five more than twice a number is 15", "I'm stuck", "next", "next", "next")
    assert s.hear("next").startswith("Five more than twice a number is 15.") and HELP in s.hear("check")
    assert QUESTIONS[0] in s.hear("next question")


def test_leaving_a_story():
    s = Session("five more than twice a number is 15")
    s.hear("no")
    assert not s.notebook["story"] and Session("five more than twice a number is 15", "new question, 3x = 9").lines == ["3x=9"]
    s = Session("2x + 5 = 15", "five more than twice a number is 15")
    assert s.lines == ["2x+5=15"] and not s.notebook.get("story")  # their open question stays
    assert "story" not in Session("give me a word problem", "new question", "x^2 = 9").notebook["lines"]


def test_a_story_we_cannot_read_says_so():
    assert Session().hear("Ravi has 5 apples and gives 2 to Meena. How many are left?") == CANT
    assert not looks_like_one("what is 5 times 3") and not looks_like_one("the answer is 5")


@pytest.mark.parametrize("story", ["hello", 5, ["a"], "2x = 5", "a number is 5 more than twice a number" * 9])
def test_a_damaged_story_is_refused(story):
    with pytest.raises(ValueError):
        load({**empty(), "story": story})


def test_no_order_of_words_can_break_it():
    random.seed(4)
    said = ["five more than twice a number is 15", QUESTIONS[5], "Ravi is 5 years older than Meena and together they are 25", "2x + 5 = 15", "x + y = 20", "x - y = 4", "x = 5", "5", "10 and 15", "next", "no", "undo", "repeat", "why",
            "help", "I'm stuck", "give me a word problem", "next question", "new question", "read all", "read the question", "edit line 1", "edit line 1, 3x = 9", "x^2 = 9", "what is x", "yes", "teach me calculus", "2x = 10", "my progress"]
    for _ in range(60):
        book = empty()
        for text in random.choices(said, k=14):
            turn = take_turn(text, load(book))
            assert turn["say"] or turn["action"] == "stop", text
            book = turn["notebook"]


def test_the_page_can_send_a_story_back():
    book = Session("five more than twice a number is 15").notebook
    answer = app.test_client().post("/api/turn", data={"text": "2x + 5 = 15", "notebook": json.dumps(book), "language": "en-IN"}).get_json()
    assert answer["action"] == "add" and answer["notebook"]["story"] == "Five more than twice a number is 15." and FITS in [part["text"] for part in answer["say"]]

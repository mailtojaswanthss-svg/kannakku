"""The harder maths, word problems, graphs and the homework page in Tamil."""

import json
import random
import re
import time

import pytest

from app import app
from experiments.page_voice import ENGLISH_ONLY
from kannakku import tamil_stories
from kannakku.higher_bank import BANK
from kannakku.notebook import empty, load, take_turn
from kannakku.replies import ENGLISH, TAMIL
from kannakku.stories import QUESTIONS, read
from kannakku.tamil_maths import in_english, in_tamil

CONNECTS = {"equals", "is greater than", "is less than", "is greater than or equal to", "is less than or equal to", ""}
WELL_DONE = "நல்லா பண்ணீங்க!"
FIRST_STEP = "இப்போ உங்க முதல் ஸ்டெப்பை சொல்லுங்க."


class Talk:
    def __init__(self, *said):
        self.book, self.lines = empty(), []
        for text in said:
            self.hear(text)

    def hear(self, text):
        self.turn = take_turn(text, load(json.loads(json.dumps(self.book))), language=TAMIL)
        self.book = self.turn["notebook"]
        self.lines = [f"{line['meaning']['left']}{line['meaning'].get('sign', '=')}{line['meaning']['right']}" for line in self.book["lines"]]
        assert self.turn["heard"] == text.strip()
        english = [part["text"] for part in self.turn["say"] if part["side"] == "centre" and part["language"] != TAMIL and part["text"] not in CONNECTS]
        assert not english, f"{text}: {english}"
        return " ".join(part["text"] for part in self.turn["say"])


# What Saaras wrote on 29 December, when a Tamil voice said these
@pytest.mark.parametrize("heard,line", [
    ("x² - 5x + 6 = 0.", "x^2-5x+6=0"), ("x square equals 49.", "x^2=49"), ("3 square plus 4 square எவ்வளவு?", "3^2+4^2=?"), ("49-ஓட வர்க்கமூலம்.", "sqrt49=?"),
    ("2x plus 3, 7-ஐ விட பெரியது.", "2x+3>7"), ("x, 4-ஐ விடச் சின்னது.", "x<4"), ("x, 5-ஐ விடச் சின்னது அல்லது சமம்.", "x<=5"), ("minus 2x, 6-ஐ விட பெரியது.", "-2x>6"),
    ("x square plus 7x plus 12 factorize பண்ணுங்க.", "factor(x^2+7x+12)=?"), ("x square minus 9-ஐ factorize பண்ணுங்க.", "factor(x^2-9)=?"),
    ("x plus 3 whole square-ஐ expand பண்ணுங்க.", "expand((x+3)^2)=?"), ("x plus 2 whole by square expand பண்ணுங்க.", "expand((x+2)^2)=?"),
    ("sin 30 plus cos 60 எவ்வளவு?", "sin30+cos60=?"), ("x cube differentiate பண்ணுங்க.", "diff(x^3)=?"), ("x cube-ஓட derivative.", "diff(x^3)=?"), ("x square plus 3x-ஓட derivative.", "diff(x^2+3x)=?"),
    ("2x-ஐ integrate பண்ணுங்க.", "int(2x)=?"), ("Limit x tends to 2 of x square.", "lim(x,2,x^2)=?"), ("1,2,4,6. இதுக்கு நடுவுல தூரம் என்ன?", "dist(1,2,4,6)=?"),
    ("x plus y equals 5.", "x+y=5"), ("புது கேள்வி x square equals 49.", "x^2=49"),
    ("எக்ஸ் ஸ்கொயர் மைனஸ் அஞ்சு எக்ஸ் பிளஸ் ஆறு ஈக்குவல்ஸ் பூஜ்ஜியம்", "x^2-5x+6=0"), ("எக்ஸ் ஸ்கொயர் ஈக்குவல்ஸ் நாப்பத்தி ஒன்பது", "x^2=49")])
def test_it_reads_harder_maths_in_tamil(heard, line):
    assert Talk(heard).lines == [line]


@pytest.mark.parametrize("heard,english", [
    ("எனக்கு ஒரு quadratic கணக்கு கொடுங்க.", "give me a quadratic question"), ("Calculus சொல்லிக் கொடுங்க.", "teach me Calculus"), ("Quadratic-னா என்ன?", "what is Quadratic"),
    ("ஏன் 2 விடை வருது?", "why 2 answers"), ("ஏன் குறி மாறுது?", "why sign change"), ("ஏன் குறி திரும்புது?", "why sign turns"), ("பை-னா என்ன?", "what is pi"), ("உங்களுக்கு என்ன maths தெரியும்?", "what maths can you do"), ("ஒரு கதை கணக்கு கொடுங்க.", "give me a word problem"),
    ("என் homework-ஐ படிங்க.", "read my homework"), ("line 2-ஏ x equals 4-ன்னு மாத்துங்க.", "edit line 2, x equals 4"), ("கதையை திரும்ப சொல்லுங்க.", "repeat the story"), ("சொல்லிக் குடுங்க", "teach me"),
    ("ஏன்", "ஏன்"), ("என்ன தப்பு", "என்ன தப்பு"), ("எல்லாம் படிங்க", "எல்லாம் படிங்க"), ("வேண்டாம்", "வேண்டாம்"), ("வாழைப்பழம் squared equals 9", "வாழைப்பழம் squared equals 9"), ("2x + 5 = 15", "2x + 5 = 15")])
def test_what_they_ask_in_tamil(heard, english):
    assert in_english(heard) == english


@pytest.mark.parametrize("story,values", [
    ("ஒரு எண்ணோட 3 மடங்கிலிருந்து 4 கழிச்சா 11 வருது.", (5,)), ("நான் ஒரு எண் நினைச்சேன், அதை 2-ஆல் பெருக்கி 7 கூட்டினேன், 19 வந்துச்சு.", (6,)), ("2 எண்களோட கூட்டுத்தொகை 20, வித்தியாசம் 4.", (12, 8)),
    ("ரவி, மீனாவை விட 5 வயசு பெரியவர். ரெண்டு பேர் வயசையும் சேர்த்தா 25.", (15, 10)), ("குமார்கிட்ட இருக்கிறத விட ஆஷா கிட்ட 2 மடங்கு பேனா இருக்கு. மொத்தம் 18 பேனா.", (12, 6)),
    ("மீனாவை விட ரவி 3 வயசு சின்னவர். மொத்தம் 21", (9, 12)), ("ஒரு எண்ணை 4-ஆல வகுத்தா ஆறு வருது", (24,))])
def test_it_works_out_a_tamil_story(story, values):
    assert read(story) == frozenset({values})


def test_our_tamil_stories_are_the_same_as_the_english_ones():
    assert [read(tamil) for tamil in tamil_stories.QUESTIONS] == [read(english) for english in QUESTIONS]


@pytest.mark.parametrize("story", ["கார் 5 மணி நேரத்துல 100 கிலோமீட்டர் போகுது. மொத்தம் எவ்வளவு", "ரெண்டு எண்களோட கூட்டுத்தொகை 20. பெருக்கல் 96", "ஒரு எண்ணோட 2 மடங்கு வாழைப்பழம் கூட்டினா 15", "ஒரு எண்ணோட 0 மடங்கு 5", "ஒரு எண்", "",
                                   "ரவி மீனாவை விட 5 வயசு பெரியவர் இல்ல. மொத்தம் 25", "ரவி மீனாவை விட 5 வயசு பெரியவர். சேர்த்தா 25 வருஷம் முன்னாடி", "ஒரு எண்ணை 10-ல இருந்து கழிச்சா 4 வருது", "20-ஐ ஒரு எண்ணால வகுத்தா 4"])
def test_a_tamil_story_it_cannot_read_is_not_guessed(story):
    assert read(story) == frozenset()


def test_a_whole_question_in_tamil():
    talk = Talk("x² - 5x + 6 = 0.")
    assert talk.hear("x equals 2 அல்லது 4").count("லைன் 2 செக் பண்ணுங்க") == 1 and "லைன் 1-ல போட்டு" in talk.hear("ஏன்")
    assert WELL_DONE in talk.hear("x equals 2 அல்லது 3.") and talk.lines[-1] == "x=2or3"
    assert FIRST_STEP in talk.hear("அடுத்த கணக்கு.")


def test_why_the_sign_changes_in_tamil():
    assert "அது திரும்பும்" not in Talk("x square = 49").hear("ஏன் குறி மாறுது?") and "குறி திரும்பும்" in Talk("-2x > 6").hear("ஏன் குறி மாறுது?")


def test_a_story_in_tamil_from_the_start_to_the_other_number():
    talk = Talk("ரவி மீனாவை விட 5 வயசு பெரியவர். 2 பேர் வயசையும் சேர்த்தா 25.")
    assert "பொருந்தல" in talk.hear("2x = 9") and not talk.lines
    assert "அது கதையோட பொருந்துது." in talk.hear("x + x + 5 = 25")
    talk.hear("2x = 20")
    assert "இன்னொண்ணையும் கண்டுபிடிங்க" in talk.hear("x = 10") and "பொருந்தல" in talk.hear("ரவிக்கு 10, மீனாவுக்கு 15")
    assert WELL_DONE in talk.hear("ரவிக்கு 15, மீனாவுக்கு 10")


@pytest.mark.parametrize("text,fits", [("விடை 9", True), ("அந்த எண் 9", True), ("9", True), ("ஒன்பது", True), ("விடை 8", False), ("எடிட் லைன் 1", None), ("எனக்கு 9 நிமிஷம் குடுங்க", None)])
def test_only_an_answer_counts_as_the_answer(text, fits):
    said = Talk("ஒரு எண்ணோட 3 மடங்கு 27. அந்த எண் என்ன?").hear(text)
    assert ("ஆமா, அது கதையோட பொருந்துது." in said, "பொருந்தல" in said) == (fits is True, fits is False)


def test_our_stories_come_in_tamil_one_after_the_other():
    talk = Talk()
    for at, story in enumerate(tamil_stories.QUESTIONS):
        assert story in talk.hear("ஒரு கதை கணக்கு கொடுங்க." if not at else "அடுத்த கணக்கு") and talk.book["story"] == story


@pytest.mark.parametrize("topic", [*BANK, "word problem"])
def test_every_lesson_in_tamil(topic):
    talk = Talk(f"{topic.replace('_', ' ')} சொல்லிக் குடுங்க")
    steps = [talk.turn["action"]]
    while steps[-1] == "example" and len(steps) < 9:
        talk.hear("அடுத்து")
        steps.append(talk.turn["action"])
    assert len(steps) > 2 and steps[-1] == "practice"


@pytest.mark.parametrize("curve", ["x^2", "x^2 - 4", "-x^2 + 1", "2x + 1", "-3x", "5", "x^3 - 3x", "-x^3", "x^3", "sin x", "cos x", "x^2 + x + 1", "x/2"])
def test_a_graph_in_tamil(curve):
    said = Talk().hear(f"{curve} graph போடுங்க")
    assert "இதோட கிராஃப்." in said and "திரும்ப சொல்லுங்க" in said


def test_every_fixed_sentence_has_tamil():
    not_ours = ENGLISH_ONLY[ENGLISH_ONLY.index("3 x plus 1, equals, 2 x plus 6."):]
    for text in ENGLISH_ONLY:
        [part] = in_tamil([{"text": text, "language": ENGLISH, "side": "centre"}])
        assert text in not_ours or text in QUESTIONS or part["language"] == TAMIL and "சரியான" not in part["text"], text


def test_every_hint_is_in_tamil():
    """Wrong answers to our own questions. Talk.hear() fails on a sentence that is still in English."""
    pick = random.Random(7)
    answers = ["x = 3", "x = -3", "x = 2 அல்லது 5", "x > 3", "x < -3", "x <= 3", "5", "-5", "1/2", "x^2", "x^2 + c", "3x^2 + c", "2x", "x^2 + 5x + 6", "x^2 - 25", "(x + 2)(x + 3)", "(x - 2)(x - 3)", "(3, 7)", "(4, 6)", "y = 2", "x = 7"]
    for topic in BANK.values():
        for question in topic["questions"]:
            talk = Talk(question)
            for answer in pick.sample(answers, 6):
                talk.hear(answer)
                talk.hear("ஏன்")


def test_two_hints_together_are_in_tamil():
    [part] = in_tamil([{"text": "To check an integral, differentiate your answer. More than one part is different. Work out one part at a time.", "language": ENGLISH, "side": "centre"}])
    assert part["language"] == TAMIL


@pytest.mark.parametrize("text", ["அ" * 200, "அ " * 100, "1,2," * 50, "ஒரு எண்ணோட 2 மடங்கு " * 9, "ரவி மீனாவை விட " * 13, "x, 4-ஐ விட " * 18, "அந்த " * 40, "x-ஓட " * 40, "கிட்ட இருக்க " * 15])
def test_strange_text_is_never_slow(text):
    began = time.perf_counter()
    Talk(text)
    read(text * 2)
    assert time.perf_counter() - began < 2


def test_random_talk_never_breaks():
    pick = random.Random(11)
    said = [*tamil_stories.QUESTIONS, *(question for topic in BANK.values() for question in topic["questions"]), "x = 5", "5", "10, 15", "ரவிக்கு 15, மீனாவுக்கு 10", "x + y = 20", "x - y = 4", "x = 2 அல்லது 3", "x, 3-ஐ விட பெரியது", "2x + 5 = 15",
            "graph போடுங்க", "x square-ஓட graph-ஐ play பண்ணுங்க", "திரும்ப சொல்லுங்க", "அடுத்து", "அடுத்த கணக்கு", "வேண்டாம்", "பழையபடி", "ஆமா", "ஏன்", "உதவி", "புரியல", "சொல்லிக் குடுங்க", "கதை கணக்கு குடுங்க", "எல்லாம் படிங்க", "லைன் 1 படிங்க",
            "லைன் 2-ஐ x = 4-ன்னு மாத்துங்க", "எடிட் லைன் 1", "விடை என்ன", "slope-னா என்ன?", "ஏன் ரெண்டு விடை வருது", "வாழைப்பழம்", "", "=", "புது கேள்வி, 3x = 9"]
    for _ in range(60):
        talk = Talk()
        for text in pick.choices(said, k=12):
            assert talk.hear(text) or talk.turn["action"] == "stop"


def test_the_homework_page_in_tamil():
    def says(text, book, work=()):
        sent = {"text": text, "language": TAMIL, "notebook": json.dumps(book), "homework": json.dumps(list(work))}
        return app.test_client().post("/api/turn", data=sent).get_json()
    book = says("x square equals 49", empty())["notebook"]
    done = says("x equals 7 அல்லது minus 7", book)
    helped = says("help", done["notebook"])
    assert helped["say"][-1]["language"] == TAMIL and "ஹோம்வொர்க்" in helped["say"][-1]["text"]
    page = says("என் homework-ஐ படிங்க.", empty())
    assert page["action"] == "homework" and all(part["language"] == TAMIL for part in page["say"])


def test_normal_tamil_is_still_the_normal_tamil():
    talk = Talk("2x plus 5 equals 15")
    assert talk.lines == ["2x+5=15"] and not re.search("[A-Za-z]{4}", " ".join(part["text"] for part in talk.turn["say"] if part["language"] == TAMIL))

""""Let me explain": the student says what they did. The AI only hears which move. Our maths knows the real one."""

import json
import random
from fractions import Fraction
from pathlib import Path

import pytest

from kannakku import everyday
from kannakku.checker import check
from kannakku.languages import MORE
from kannakku.moves import find_moves, fits
from kannakku.notebook import load
from kannakku.parser import numbers_in
from kannakku.replies import REPLIES, reply
from kannakku.sarvam import MOVES
from tests.test_notebook import Session

ASK = "What did you do to get your last line? Say it in your own words."
NONE = "There is no step to explain yet. When a line matches, say, let me explain."
NOT = "That does not fit your step. Listen to both lines, then tell me again."
LINES = ["2x+5=15", "2x=10"]


def says(move):
    return lambda heard: move


def step(above, line):
    sides = [dict(zip(("left", "right"), text.replace(" ", "").split("="))) for text in (above, line)]
    assert check(*sides) == "ok"
    return sides


def moves(above, line):
    return find_moves(*step(above, line))


@pytest.mark.parametrize("above, line, fits", [
    ("2x+5=15", "2x=10", "subtract"), ("2x+5=15", "2x=15-5", "subtract"), ("2x+5=15", "10=2x", "subtract swap"),
    ("x-3=4", "x=7", "add"), ("2x=10", "x=5", "divide"), ("-2x=10", "x=-5", "divide"), ("x/3=4", "x=12", "multiply"),
    ("2x/3=4", "x=6", "multiply divide"), ("-x=5", "x=-5", "multiply divide"), ("5=x", "x=5", "swap"),
    ("2x+5=15", "x=5", "subtract divide"), ("5x-4=3x+10", "2x=14", "subtract add"), ("5x+3=2x+24", "3x=21", "subtract"),
    ("2(x+3)=16", "2x+6=16", "expand"), ("2(x+3)=16", "x+3=8", "divide expand"), ("2(x+3)=16", "2x=10", "expand subtract"),
    ("3x=15-5", "3x=10", ""), ("2x+3x=10", "5x=10", ""), ("x=x/2+3", "2x=x+6", "multiply"), ("15%*x=30", "x=200", "multiply divide"),
])
def test_what_they_really_did(above, line, fits):
    want = {*fits.split(), "combine"}
    assert moves(above, line) - {"move"} == want
    assert ("move" in moves(above, line)) == bool(want & {"add", "subtract", "multiply", "divide"})


def test_every_simple_step_is_named():
    pick = random.Random(7)
    side = lambda x, number: f"{x.numerator}/{x.denominator}*x+{number.numerator}/{number.denominator}".replace("+-", "-")
    for _ in range(2000):
        a, c = pick.sample([n for n in range(-9, 10)], 2)
        old = [(Fraction(a), Fraction(pick.randint(-20, 20))), (Fraction(c), Fraction(pick.randint(-20, 20)))]
        name, number = pick.choice(["add", "subtract", "multiply", "divide"]), pick.randint(2, 9)
        if name in ("add", "subtract"):
            by = number if name == "add" else -number
            new = [(x + by, n) for x, n in old] if pick.random() < 0.5 else [(x, n + by) for x, n in old]
        else:
            times = Fraction(number) if name == "multiply" else Fraction(1, number)
            new = [(x * times, n * times) for x, n in old]
        above, line = ({"left": side(*one), "right": side(*two)} for one, two in (old, new))
        assert find_moves(above, line) - {"swap"} == {name, "move", "combine"}, (above, line)
        an_x = "x" if name in ("add", "subtract") and new[0][0] != old[0][0] else ""
        for said, right in ((number, True), (number + pick.randint(1, 9), False)):
            assert fits(above, line, name, f"I used {said}{an_x} on both sides") == right, (above, line, said)
        if an_x:
            assert not fits(above, line, name, f"I used {number}")  # 2 is not 2 x


@pytest.mark.parametrize("above, line, move, right, wrong", [
    ("2x+5=15", "2x=10", "subtract", "I subtracted 5 from both sides; I took 5 from 15 and got 10; I subtracted; I took away five; minus 5; "
     "ரெண்டு பக்கமும் அஞ்சு கழிச்சேன்; 2 பக்கமும் 5 கழிச்சா; ரெண்டு பக்கமும் கழிச்சேன்; அஞ்சை கழிச்சேன்; rendu pakkamum anju kazhichen; I took it from 15; "
     "I subtracted and got 10; கழிச்சேன், 10 வந்துச்சு; I subtracted this one; in line 1 I subtracted; from the 1st line I subtracted; I took 5.0",
     "I took away 10; I took away ten; I subtracted 5x; I took 10 from 15 and got 5 x; minus 15; I took away one; I took 0.5; I took twenty five; I took 50; "
     "ரெண்டு பக்கமும் பத்து கழிச்சேன்; 2 பக்கமும் 10 கழிச்சேன்; பத்தை கழிச்சேன்; ரெண்டு பக்கமும் 2 கழிச்சேன்; rendu pakkamum pathu kazhichen"),
    ("2x+5=15", "2x=10", "move", "I moved the 5 to the other side; I moved it; அஞ்சை அந்த பக்கம் கொண்டு போனேன்", "I moved the 10; I moved the 2x across; பத்தை அந்த பக்கம் கொண்டு போனேன்"),
    ("5x+3=2x+24", "3x+3=24", "subtract", "I took 2x from both sides; I took two x from both sides; I took away x", "I took 3x from both sides; I took 2 from both sides; I took 24"),
    ("5x+3=2x+24", "3x=21", "subtract", "I took 2x; I took 3; I took 2x and 3", "I took 5x; I took 21"),
    ("3x=21", "x=7", "divide", "I divided by 3; I divided 21 by 3 and got 7; I divided 3x by 3; மூணால வகுத்தேன்; 3-ஆல வகுத்தேன்; I divided",
     "I divided by 7; I divided 21 by 7; divided by 1; ஏழால வகுத்தேன்; ரெண்டு பக்கமும் 7 ஆல வகுத்தேன்"),
    ("2x=10", "x=5", "divide", "இரண்டு பக்கமும் 2 ஆல் வகுத்தேன்; both sides by 2", "ரெண்டு பக்கமும் 5 ஆல வகுத்தேன்; divided both 2 sides by 10; I divided 10 by 5"),
    ("x/3=4", "x=12", "multiply", "I multiplied by 3", "I multiplied by 4; I multiplied by 12"),
    ("2x/3=4", "x=6", "multiply", "I multiplied by 3; I multiplied by 3 by 2; times 3 and divided by 2; by 1.5", "I multiplied by 4; I multiplied by 5"),
    ("15%*x=30", "x=200", "divide", "divided by 15 percent; times 100, then divided by 15; divided by 0.15", "I divided by 30; I divided by 20 percent"),
    ("0.5x=4", "x=8", "divide", "I divided by 0.5; divided by point five", "I divided by 8"),
    ("x+1/2=3", "x=5/2", "subtract", "I took 1 by 2; I took 0.5; I took 1/2", "I took 1 by 3; I took 3 by 2; I took 2"),
    ("2x+6=16", "x=5", "subtract", "I took 6 and divided by 2; I divided by 2 and took 3", "I took 16"),
    ("3x=15-5", "3x=10", "subtract", "I subtracted 5 from 15; 15 minus 5; I subtracted", "I took away 10; minus 7"),
    ("2x+3x=10", "5x=10", "add", "I added 2x and 3x", "I added 4x"), ("3x=15-5", "3x=10", "add", "", "I added 5; I added"),
    ("-2x=10", "x=-5", "divide", "I divided by minus 2; I divided by 2", "I divided by 5"), ("-x=5", "x=-5", "multiply", "times minus 1; I changed the signs", "times 5"),
])
def test_the_number_must_fit_too(above, line, move, right, wrong):
    sides = step(above, line)
    assert [words for words in right.split("; ") if words and not fits(*sides, move, words)] == []
    assert [words for words in wrong.split("; ") if fits(*sides, move, words)] == []


TWO_SIDES = {  # "I took away 5 from both sides", "I divided both sides by 2", with the 2 of "2 sides"
    "en-IN": ("I took {} from the 2 sides", "I divided the two sides by {}"), "ta-IN": ("ரெண்டு பக்கமும் {} கழிச்சேன்", "2 பக்கத்தையும் {}-ஆல வகுத்தேன்"),
    "hi-IN": ("दो तरफ़ से {} घटाया", "2 साइड को {} से भाग दिया"), "te-IN": ("రెండు వైపులా {} తీసేశాను", "2 వైపులా {}-తో భాగించాను"),
    "ml-IN": ("രണ്ട് വശത്തുനിന്നും {} കുറച്ചു", "2 വശവും {} കൊണ്ട് ഹരിച്ചു"), "kn-IN": ("ಎರಡು ಕಡೆ {} ಕಳೆದೆ", "2 ಕಡೆ {}-ರಿಂದ ಭಾಗಿಸಿದೆ"),
    "bn-IN": ("দুই দিক থেকে {} বিয়োগ করেছি", "2 দিকেই {} দিয়ে ভাগ করেছি"), "mr-IN": ("दोन बाजूंमधून {} वजा केले", "2 बाजूंना {}-ने भागलं"),
    "gu-IN": ("બે બાજુથી {} બાદ કર્યા", "2 બાજુ {} વડે ભાગ્યા"), "pa-IN": ("ਦੋ ਪਾਸਿਆਂ ਤੋਂ {} ਘਟਾਏ", "2 ਪਾਸੇ {} ਨਾਲ ਭਾਗ ਕੀਤਾ"),
    "od-IN": ("ଦୁଇ ପଟରୁ {} ଫେଡ଼ିଲି", "2 ପଟକୁ {} ରେ ଭାଗ କଲି"),
}


@pytest.mark.parametrize("language", TWO_SIDES)
def test_two_sides_is_not_a_number_they_used(language):
    took, divided = TWO_SIDES[language]
    words = MORE[language].NUMBERS if language in MORE else {5: "five", 10: "ten"} if language == "en-IN" else {5: "அஞ்சு", 10: "பத்து"}
    five, ten = words[5].split()[0], words[10].split()[0]
    for right, wrong in ((5, 10), (five, ten)):
        assert fits(*step("2x+5=15", "2x=10"), "subtract", took.format(right)) and not fits(*step("2x+5=15", "2x=10"), "subtract", took.format(wrong))
        assert fits(*step("5x=10", "x=2"), "divide", divided.format(right)) and not fits(*step("5x=10", "x=2"), "divide", divided.format(wrong))
    assert fits(*step("2x+5=15", "2x=10"), "subtract", took.format("")) and not fits(*step("2x+5=15", "2x=10"), "subtract", took.format(2))


def test_numbers_in_a_sentence():
    plain = lambda text, fractions=True: sorted(float(n) for x, n in numbers_in(text, fractions) if not x)
    assert plain("twenty four, then two point five and 1,000") == [2.5, 24, 1000]
    assert plain("one hundred 5 2") == [2, 5, 100] and plain("৫ আর २") == [2, 5]
    assert plain("1 by 2") == [0.5] and plain("1 by 2", False) == [1, 2] and plain("1 by 0") == [0, 1]
    assert plain("banana") == plain("") == plain("point") == plain("- / % .") == []
    assert numbers_in("15 percent of x and 2 x", True) == {(Fraction(3, 20), 0), (2, 0)}


def test_when_the_words_fit_the_step():
    s = Session(*LINES)
    assert s.hear("let me explain") == ASK and s.notebook["explain"] and s.reply["action"] == "explain"
    assert s.hear("I took away five", read_move=says("subtract")) == "I heard, subtract. That fits your step."
    assert s.lines == LINES and not s.notebook["explain"] and s.reply["slip"] is None


def test_when_they_do_not_fit_it_reads_both_lines_and_never_says_what_they_did():
    s = Session(*LINES, "let me explain")
    assert s.hear("I divided", read_move=says("divide")) == \
        f"I heard, divide. {NOT} Line 1. 2 x plus 5 equals 15. Line 2. 2 x equals 10."
    assert s.notebook["explain"]  # they can try again
    assert s.hear("minus 5 both sides", read_move=says("subtract")).endswith("That fits your step.")


@pytest.mark.parametrize("lines", [[], LINES[:1], ["2x+5=15", "2x=20"], ["2+3=5"]])
def test_nothing_to_explain(lines):
    s = Session(*lines)
    assert s.hear("let me explain") == NONE and not s.notebook["explain"]


@pytest.mark.parametrize("words", ["no", "no please", "வேண்டாம்", "undo", "cancel"])
def test_leaving_it_never_removes_a_line(words):
    s = Session(*LINES, "let me explain")
    assert s.hear(words) == "Cancelled. Nothing changed." and s.lines == LINES and not s.notebook["explain"]


def test_a_wrong_number_does_not_fit_and_the_right_one_is_never_said():
    s = Session(*LINES, "let me explain")
    assert s.hear("I took away 10", read_move=says("subtract")) == \
        f"I heard, subtract. {NOT} Line 1. 2 x plus 5 equals 15. Line 2. 2 x equals 10."
    assert s.notebook["explain"] and s.hear("I took away 5", read_move=says("subtract")) == "I heard, subtract. That fits your step."


def test_everything_else_still_works_while_it_waits():
    s = Session(*LINES, "let me explain")
    assert s.hear("banana", read_move=says(None)) == f"I didn't get that. Please say it again, or say, help. {ASK}"
    assert s.hear("what is the answer", read_move=says(None)).startswith("I can't give the answer")
    assert s.hear("I changed its sign", read_move=says("move")) == "I heard, move to the other side. That fits your step."
    s.hear("let me explain")
    assert s.hear("read line 1") == "Line 1. 2 x plus 5 equals 15." and s.notebook["explain"]
    assert s.hear("x = 5").startswith("Line 3. x equals 5.") and not s.notebook["explain"]


def test_the_ai_is_only_asked_while_it_waits():
    s = Session(*LINES)
    s.hear("I took away five", read_move=lambda heard: pytest.fail("nobody asked"))
    assert load({**s.notebook, "explain": "yes"})["explain"] is False  # only our own true counts


def test_a_step_without_an_equation_is_not_a_line():
    for lines, said in ((LINES, everyday.DO_THE_STEP), ([], REPLIES["help_start"][0])):
        s = Session(*lines)
        assert s.hear("minus 5 on both sides", read_command=lambda *_: {"action": "step", "line": None}) == said
        assert s.lines == lines


@pytest.mark.parametrize("language", MORE)
def test_the_words_in_our_own_sentence_work(language):
    words = reply("explain_none", language).split("“")[1].split("”")[0]
    s = Session(*LINES)
    s.hear(words, language=language)
    assert s.reply["action"] == "explain"


def test_every_move_has_a_sentence():
    assert {f"move_{name}" for name in MOVES if name != "none"} == {name for name in REPLIES if name.startswith("move_")}
    wants = {row[1] for row in json.loads((Path(__file__).parent / "step_sentences.json").read_text(encoding="utf-8"))}
    assert wants == MOVES.keys()

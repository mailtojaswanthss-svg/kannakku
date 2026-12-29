"""Maths that doesn't fit the open question, or that Kannakku can't do. It says so, and changes nothing. higher.py does squares and two letters, in English."""

import pytest

from kannakku.higher import OTHER_KIND
from kannakku.languages import MORE
from kannakku.parser import WORDS, beyond, parse, tidy
from kannakku.replies import TAMIL, reply
from tests.test_notebook import Session

CANT = reply("only_x", "en-IN")
OUTSIDE = ["x squared = 9", "x square equals nine", "x² + 5 = 30", "x^2 = 9", "x to the power of two = 9", "x cubed = 8", "square root of x = 3",
           "5 squared = 25", "2y + x = 10", "x + y = 5", "2e = 10", "2xy = 10", "x is more than 5", "x² + y² = 25", "x > 5", "2x + 1 ≤ 7", "x is greater than 5",
           "2x plus 3 is less than or equal to 9", "x is not equal to 5",
           "x ஸ்கொயர் = 9", "2 ஒய் = 10", "x 5 ஐ விட பெருசு", "x கிரேட்டர் தான் 5"]
IN_OTHER_LANGUAGES = {
    "hi-IN": ["x का वर्ग = 9", "2 वाई = 10", "x 5 से बड़ा है"], "te-IN": ["x స్క్వేర్ = 9", "2 వై = 10", "x 5 కంటే పెద్దది"],
    "ml-IN": ["x സ്ക്വയർ = 9", "2 വൈ = 10", "x 5-നേക്കാൾ വലുത്"], "kn-IN": ["x ಸ್ಕ್ವೇರ್ = 9", "2 ವೈ = 10", "x 5 ಕ್ಕಿಂತ ದೊಡ್ಡದು"],
    "bn-IN": ["x স্কোয়ার = 9", "2 ওয়াই = 10", "x 5-এর চেয়ে বড়"], "mr-IN": ["x चा वर्ग = 9", "2 वाय = 10", "x 5 पेक्षा मोठा"],
    "gu-IN": ["x નો વર્ગ = 9", "2 વાય = 10", "x 5 કરતાં મોટો"], "pa-IN": ["x ਦਾ ਵਰਗ = 9", "2 ਵਾਈ = 10", "x 5 ਤੋਂ ਵੱਡਾ"],
    "od-IN": ["x ସ୍କୋୟାର = 9", "2 ୱାଇ = 10", "x 5 ଠାରୁ ବଡ଼"]}

# What Sarvam wrote down when its own voice said these. No person has said them yet
HEARD = ["x squared equals nine.", "x square plus five equals thirty.", "x plus y equals five.", "X is greater than five.",
         "2x is less than 10.", "x square equals 9.", "x 5-ஐ விட பெருசு.", "x>5.", "x का वर्ग बराबर 9।", "x 5 से बड़ा है।",
         "x 5 కంటే పెద్దది.", "x 5-നേക്കാൾ വലുത്.", "x 5ಕ್ಕಿಂತ ದೊಡ್ಡದು.", "x 5-এর চেয়ে বড়।", "x चा वर्ग बरोबर 9.", "x 5 पेक्षा मोठा.",
         "x-નો વર્ગ બરાબર 9.", "x 5 કરતાં મોટો.", "x ਦਾ ਵਰਗ ਬਰਾਬਰ 9.", "x 5 ਤੋਂ ਵੱਡਾ।", "x 5 ଠାରୁ ବଡ଼।"]


@pytest.mark.parametrize("words", OUTSIDE + HEARD + [words for said in IN_OTHER_LANGUAGES.values() for words in said])
def test_it_says_what_it_cannot_do_and_changes_nothing(words):
    s = Session("2x+5=15")
    assert s.hear(words) in (CANT, OTHER_KIND) and s.lines == ["2x+5=15"] and s.reply["action"] == "unclear", words


def test_it_never_costs_a_question_to_the_ai():
    Session().hear("x squared = 9", read_command=lambda *_: pytest.fail("not needed"))


@pytest.mark.parametrize("words", ["square", "y", "read a", "why", "a", "banana squared = 9", "x is much greater than 5", "5 less than x is 12",
                                   "5 more than x equals 12", "x plus", "is it greater than", "i = home", "", "a 2x = 10"])
def test_anything_else_is_not_called_outside(words):
    assert not beyond(words), words


@pytest.mark.parametrize("words", ["2x + 5 = 15", "x into x = 9", "3/4 + 1/4 = 1", "15% of 200 = 30"])
def test_what_it_can_read_is_never_outside(words):
    assert parse(words) and not beyond(words)


def test_it_still_asks_its_own_question():
    s = Session("2x+5=15", "2x=20", "edit line 2")
    assert s.hear("x + y = 10") == f"{CANT} Say the new line 2."
    assert s.hear("edit line 2. x squared = 9") == f"{CANT} Say the new line 2." and s.lines == ["2x+5=15", "2x=20"]
    s = Session("2x+5=15", "new question")
    s.hear("2e = 10")
    assert s.lines == [] and s.reply["say"][0]["text"] == CANT


def test_a_new_question_takes_the_place_of_the_open_one_and_undo_brings_it_back():
    s = Session("2x+5=15", "2x=10")
    assert "Say undo to get your old lines back." in s.hear("new question, x + y = 5") and s.lines == ["x+y=5"]
    s.hear("undo")
    assert s.lines == ["2x+5=15", "2x=10"]


@pytest.mark.parametrize("language", [TAMIL, *MORE])
def test_every_language_says_it(language):
    s = Session()
    s.hear("x^2 + y^2 = 25" if language == TAMIL else "x squared = 9", language=language)  # Tamil knows squares
    assert s.reply["say"] == [{"text": reply("only_x", language), "language": language, "side": "centre"}]


@pytest.mark.parametrize("language", MORE)
def test_the_words_of_each_language_are_new(language):
    for phrases in MORE[language].OUTSIDE.values():
        for phrase in phrases.split(";"):
            assert any(word not in WORDS for word in tidy(phrase).split()), phrase

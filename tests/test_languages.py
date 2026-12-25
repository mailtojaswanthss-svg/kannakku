"""The languages after English and Tamil: every sentence is there, and spoken maths and commands are understood."""

import json
import re
from pathlib import Path

import pytest

from experiments.page_voice import more_words
from kannakku.languages import MORE
from kannakku.notebook import SMALL_WORDS, empty, load, take_turn
from kannakku.parser import WORDS, parse, tidy
from kannakku.replies import ENGLISH, MISTAKES, NAMES, REPLIES, mistake, reply, service_error

LETTERS = {"hi-IN": "\u0900-\u097F", "te-IN": "\u0C00-\u0C7F", "ml-IN": "\u0D00-\u0D7F", "kn-IN": "\u0C80-\u0CFF",
           "bn-IN": "\u0980-\u09FF", "mr-IN": "\u0900-\u097F", "gu-IN": "\u0A80-\u0AFF", "pa-IN": "\u0A00-\u0A7F", "od-IN": "\u0B00-\u0B7F"}
INDIAN = "\u0900-\u0D7F"
# What Saaras wrote for two Bulbul voices in each language. Computer voices, not people
HEARD = json.loads((Path(__file__).parent / "heard_in_more_languages.json").read_text(encoding="utf-8"))
line = lambda number, left, right: {"id": number, "heard": "", "meaning": {"left": left, "right": right}}
BOOK = {"lines": [line(1, "2x+5", "15"), line(2, "2x", "20")], "pending": None, "history": [[]]}
TWO_MEANINGS = "x plus 1 by 2 equals 3"


def talk(language, *lines):
    book = empty()
    for text in lines:
        turn = take_turn(text, load(book), language=language)
        book = turn["notebook"]
    return turn


@pytest.mark.parametrize("language", MORE)
def test_every_sentence_is_there_with_the_same_parts(language):
    assert MORE[language].REPLIES.keys() == REPLIES.keys() and MORE[language].MISTAKES.keys() == MISTAKES.keys()
    for name, (english, _) in REPLIES.items():
        text = MORE[language].REPLIES[name]
        parts = lambda sentence: sorted(set(re.findall(r"{(\w+)}", sentence)))
        assert parts(text) == parts(english), name
        others = re.sub(f"[{LETTERS[language]}।]", "", text)
        assert text != others and not re.search(f"[{INDIAN}]", others), name  # no letters of another language


@pytest.mark.parametrize("language", MORE)
def test_teaching_never_names_a_line_of_the_student(language):
    assert not any(re.search(r"\d", text) for name, text in MORE[language].REPLIES.items() if name.startswith("teach_"))


@pytest.mark.parametrize("language, kind, want, heard", [(name, *row) for name, rows in HEARD.items() for row in rows])
def test_real_saaras_text(language, kind, want, heard):
    if kind == "equation":
        assert [f"{m['left']}={m['right']}" for m in parse(heard)] == want
    elif want in ("first", "second", "cancel"):
        turn = talk(language, TWO_MEANINGS, heard)
        lines = [saved["meaning"]["left"] for saved in turn["notebook"]["lines"]]
        assert lines == {"first": ["(x+1)/2"], "second": ["x+1/2"], "cancel": []}[want]
    else:
        assert take_turn(heard, load(BOOK), language=language)["action"] == want


@pytest.mark.parametrize("language", MORE)
def test_the_app_understands_every_command_in_the_help(language):
    english = ["Read line 2", "Read all", "Repeat", "Check", "Why?", "Edit line 2", "Undo", "Teach me", "Give me a question", "My progress",
               "New question", "Help", "I'm stuck", "Slower", "Give me a fraction question"]
    for command, same in zip(more_words()[language]["help"], english, strict=True):
        assert take_turn(command, load(BOOK), language=language)["action"] == take_turn(same, load(BOOK))["action"], command


@pytest.mark.parametrize("language", MORE)
def test_the_words_we_ask_students_to_say_work(language):
    words = more_words()[language]
    for name, action in (("old_lines_kept", "undo"), ("finished", "practice"), ("teach_end", "practice")):
        said = re.search("“(.+?)”", MORE[language].REPLIES[name])[1]
        assert take_turn(said, load(BOOK), language=language)["action"] == action, said
    for button, meaning in ((words["first"], ["(x+1)/2"]), (words["second"], ["x+1/2"]), (words["no"], [])):
        assert [saved["meaning"]["left"] for saved in talk(language, TWO_MEANINGS, button)["notebook"]["lines"]] == meaning
        assert button in MORE[language].REPLIES["which"] or button.startswith(MORE[language].REPLIES["which"].split()[-3][:3])


@pytest.mark.parametrize("language", MORE)
def test_no_word_has_two_meanings(language):
    module = MORE[language]
    spellings = [word for words in ({"x": module.UNKNOWN} | module.SIGNS | module.NUMBERS).values() for word in tidy(words).split()]
    assert len(spellings) == len(set(spellings))
    assert not set(tidy(module.ENDINGS).split()) & set(spellings)


def test_hindi_and_marathi_words_never_clash():
    """They share letters, so one list of words serves both. का is a small word in Hindi, and also "why" in Marathi."""
    def meanings(module):
        found = {}
        for name, words in ({"x": module.UNKNOWN} | module.SIGNS | module.NUMBERS | module.COMMANDS).items():
            for word in tidy(words).split():
                found.setdefault(word, set()).add(name)
        return found
    hindi, marathi = meanings(MORE["hi-IN"]), meanings(MORE["mr-IN"])
    assert [word for word in hindi.keys() & marathi.keys() if hindi[word] != marathi[word]] == ["का"]


@pytest.mark.parametrize("heard, action", [
    ("का?", "why"), ("ओळ 2 का चुकली?", "why"), ("ओळ 2 बरोबर आहे का?", "check"), ("लाइन 2 का", "why"), ("ओळ 2 वाचा", "read_line"),
])
def test_marathi_why_and_the_question_mark_word(heard, action):
    assert take_turn(heard, load(BOOK), language="mr-IN")["action"] == action


def test_no_small_word_is_part_of_an_equation():
    """edit() leaves small words out. If one were a number, "edit line 2, x equals two" would lose it."""
    assert not [word for word in SMALL_WORDS if isinstance(WORDS.get(word), int) or WORDS.get(word) == "x"]


@pytest.mark.parametrize("heard", [
    "x बराबर 10 है या नहीं", "2x में 5 जोड़ने पर", "3x में से 4 11", "x को 2 से 5", "x के बराबर 5 और", "x 5 है",
    "2x-కి 5 కలిపితే", "3x నుంచి 4 11", "x-ని 2 5", "2x-നോട് 5 15", "x-നെ 2 കൊണ്ട് 5", "2x-ಗೆ 5 15", "x ಅನ್ನು 2ರಿಂದ 5",
    "2x में 5 घटाने पर 15", "x @added 5 = 3",
    "இருந்து 5 கழிச்சா 10", "में से 5 घटाने पर 10", "నుంచి 5 తీసేస్తే 10", "ൽ നിന്ന് 5 കുറച്ചാൽ 10", "ಇಂದ 5 ಕಳೆದರೆ 10", "5 = से 5 घटाने पर",
    "2x-এর সাথে 5 15", "থেকে 5 বাদ দিলে 10", "x-কে 2 5", "2x मध्ये 5 15", "मधून 5 वजा केल्यास 10", "x ला 2 ने 5",
    "2x માં 5 15", "માંથી 5 બાદ કરીએ તો 10", "x ને 2 વડે 5", "2x ਵਿੱਚ 5 15", "ਵਿੱਚੋਂ 5 ਘਟਾਉਣ 'ਤੇ 10", "x ਨੂੰ 2 ਨਾਲ 5",
    "2x ରେ 5 15", "ରୁ 5 ଫେଡ଼ିଲେ 10", "x କୁ 2 ରେ 5", "x ରେ 2 ଭାଗ କଲେ 5", "x 5 ਦੇ ਬਰਾਬਰ ਹੈ",
])
def test_unclear_lines_are_never_guessed(heard):
    turn = take_turn(heard, load(BOOK))
    assert parse(heard) == [] and turn["notebook"]["lines"][:2] == load(BOOK)["lines"], turn["action"]


@pytest.mark.parametrize("heard, expected", [
    ("एक्स प्लस पाँच बराबर दो", "x+5=2"), ("2x जमा 5 बराबर 15 है।", "2x+5=15"), ("x बटा 4 बराबर 3", "x/4=3"),
    ("२x + ५ = १५", "2x+5=15"), ("x को 3 से गुणा करें तो 12", "3x=12"), ("ఎక్స్‌కి ఐదు కలిపితే పది", "x+5=10"),
    ("എക്സിനോട് അഞ്ച് കൂട്ടിയാൽ പത്ത്", "x+5=10"), ("ಎಕ್ಸ್‌ಗೆ ಐದು ಕೂಡಿಸಿದರೆ ಹತ್ತು", "x+5=10"), ("x-3 = 5", "x-3=5"),
    ("এক্স প্লাস পাঁচ সমান দশ", "x+5=10"), ("২x + ৫ = ১৫", "2x+5=15"), ("এক্সকে তিন দিয়ে গুণ করলে বারো হয়", "3x=12"),
    ("एक्समध्ये पाच मिळवल्यास दहा", "x+5=10"), ("२x + ५ बरोबर १५ आहे", "2x+5=15"), ("x भागिले 4 बरोबर 3", "x/4=3"),
    ("એક્સમાં પાંચ ઉમેરીએ તો દસ થાય", "x+5=10"), ("૨x + ૫ = ૧૫", "2x+5=15"), ("x ને 3 વડે ગુણીએ તો 12", "3x=12"),
    ("ਐਕਸ ਵਿੱਚ ਪੰਜ ਜੋੜਨ 'ਤੇ ਦਸ", "x+5=10"), ("੨x + ੫ = ੧੫", "2x+5=15"), ("x ਨੂੰ 3 ਨਾਲ ਗੁਣਾ ਕਰਨ ’ਤੇ 12", "3x=12"),
    ("ଏକ୍ସରେ ପାଞ୍ଚ ମିଶାଇଲେ ଦଶ ହେବ", "x+5=10"), ("୨x + ୫ = ୧୫", "2x+5=15"), ("x କୁ 3 ରେ ଗୁଣନ କଲେ 12", "3x=12"),
])
def test_other_ways_to_say_and_write_it(heard, expected):
    readings = [f"{m['left']}={m['right']}" for m in parse(heard)]
    assert readings == [expected] or readings == [expected.replace("3x", "x*3")]


@pytest.mark.parametrize("language", MORE)
@pytest.mark.parametrize("lines", [
    ["2x + 5 = 15", "2x = 10"], ["2x + 5 = 15", "2x = 20", "check"], ["2x + 5 = 15", "2x = 20", "why"], ["2x = 6", "undo"],
    ["undo"], ["no"], ["2x = 6", "read line 9"], ["2x = 6", "edit"], [TWO_MEANINGS], ["banana"], [""], ["what is the answer"],
    ["2x = 6", "read all"], ["teach me"], ["my progress"],
])
def test_only_the_wording_changes_with_the_language(language, lines):
    english, other = talk(ENGLISH, *lines), talk(language, *lines)
    assert english["action"] == other["action"] and english["notebook"] == other["notebook"]
    assert [part["side"] for part in english["say"]] == [part["side"] for part in other["say"]]
    for part in other["say"]:  # maths stays in English. The rest is in the student's language
        assert part["language"] == (language if re.search(f"[{LETTERS[language]}]", part["text"]) else ENGLISH)


@pytest.mark.parametrize("language", MORE)
def test_errors_and_mistakes_are_in_the_language(language):
    assert service_error("I didn't hear anything. Please say it again.", language) == reply("heard_nothing", language)
    assert service_error("Something new.", language) == reply("service_problem", language)
    assert NAMES[REPLIES["unclear"][0]] == "unclear"
    assert mistake("sign", language) == MORE[language].MISTAKES["sign"]

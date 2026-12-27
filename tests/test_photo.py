"""Questions from a photo. Sarvam Vision is made up here, with the text it really returned for our test pages."""

import io

import pytest

from app import app
from kannakku import sarvam
from kannakku.photo import MAX_QUESTIONS, instruction_in, language_of, questions_in, say_question

client = app.test_client()


@pytest.mark.parametrize("page,expected", [
    ("(1) 2x + 5 = 15", ["2x + 5 = 15"]),
    ("1. (1) 3(x − 4) = 18", ["3(x - 4) = 18"]),
    ("(1) 2x = 4 (2) 3x = 9", ["2x = 4", "3x = 9"]),
    ("Solve: -2x = 8", ["-2x = 8"]),
    ("If 2x + 5 = 15, find x", ["2x + 5 = 15"]),
    ("தீர்க்க 2x + 5 = 15", ["2x + 5 = 15"]),
    ("5 ·4(x + 2) = 28", ["4(x + 2) = 28"]),
    ("2.x/3+2=5", ["x/3+2=5"]),
    ("3.\n$$\\frac{x - 5}{4} = 2$$", ["(x - 5)/4 = 2"]),
    ("(3) x + 1/2 = 6", ["x + 1/2 = 6"]),  # two meanings. The notebook asks which one
    ("Q1. 2x + 5 = 15\nQuestion 2: 2x = 8", ["2x + 5 = 15", "2x = 8"]),
    ("2x + 5 = 15 (2 marks)\n3) 2x = 8 [3]", ["2x + 5 = 15", "2x = 8"]),
])
def test_finds_the_questions(page, expected):
    assert questions_in(page) == expected


@pytest.mark.parametrize("line", [
    "2y + 5x = 15", "2.5x = 5", "2x = 1,000", "x² + 5 = 30", "x^2 + 5x = 6", "2x + 5 = 15y", "√x + 5 = 9", "sin x + 5 = 9",
    "2x + 5 = 15 = y", "2x + 5 < 15", "|x| + 5 = 9", "2x + 5 = 15%", "xy - 2x = 8", "3 + 2 = 5",
    "- 2x + 5 = 15",  # a list mark, or a minus?
    "1/2x = 4",  # 1/(2x) on paper?
    "12/x + 2 = 4",  # 12/(x+2) on paper?
    "$x = 2\\frac{1}{2}$",  # a mixed number, not 21/2
    "2x + 5 = 15 (2)",  # 2 marks, or 15 times 2?
    "5[2]x = 20",
])
def test_leaves_out_a_line_it_could_read_wrong(line):
    """Half of a longer equation is a wrong question, and a blind student could not see that."""
    assert questions_in(line) == []


def test_never_more_questions_than_we_can_read_out():
    assert len(questions_in("\n".join(f"{n}x = {n}0" for n in range(2, 60)))) == MAX_QUESTIONS


def test_says_the_printed_signs():
    assert say_question("3(x - 4) = 18") == "3 open bracket x minus 4 close bracket equals 18"


def send(photo=b"\xff\xd8\xff", **more):
    return client.post("/api/photo", data={"language": "en-IN", "photo": (io.BytesIO(photo), "page.jpg"), **more})


def test_the_photo_page(monkeypatch):
    monkeypatch.setattr(sarvam, "read_page", lambda photo, language: "(1) 2x + 5 = 15\n(2) x + 1/2 = 6\n(3) 7y + x = 14")
    answer = send().json
    assert answer["questions"] == ["2x + 5 = 15", "x + 1/2 = 6"] and answer["error"] is None
    assert answer["say"][0]["text"] == "I found 2 questions I can use. Say a question number."

    turn = client.post("/api/turn", data={
        "language": "en-IN", "text": "question 2", "choices": '["2x + 5 = 15", "x + 1/2 = 6"]',
        "notebook": '{"lines": [], "pending": null, "history": []}'}).json
    assert turn["action"] == "ask"


def test_a_photo_with_no_question(monkeypatch):
    monkeypatch.setattr(sarvam, "read_page", lambda photo, language: "A cat")
    answer = send(language="ta-IN").json
    assert answer["questions"] == [] and "இல்ல" in answer["say"][0]["text"]


def test_a_photo_that_fails(monkeypatch):
    def fail(photo, language):
        raise sarvam.SarvamError("I couldn't read that photo. Please try again.")
    monkeypatch.setattr(sarvam, "read_page", fail)
    assert send(language="ta-IN").status_code == 502
    assert "போட்டோ" in send(language="ta-IN").json["say"][0]["text"]
    assert client.post("/api/photo", data={"language": "en-IN"}).status_code == 400


@pytest.mark.parametrize("choices", ['"x"', "[1]", '["' + "x" * 201 + '"]', "[" + ",".join(['"x=1"'] * 9) + "]", "{"])
def test_bad_choices_are_refused(choices):
    answer = client.post("/api/turn", data={"language": "en-IN", "text": "question 1", "choices": choices,
                                            "notebook": '{"lines": [], "pending": null, "history": []}'})
    assert answer.status_code == 400


@pytest.mark.parametrize("page,expected", [
    ("# Exercise 2.1\nSolve for x and check your answer.\n(1) 2x + 5 = 15", "Exercise 2.1 Solve for x and check your answer."),
    ("Solve the following equations\nand check your\nanswers.\n\n1. 2x = 4\n2. 3x = 9", "Solve the following equations and check your answers."),
    ("(1) Solve for x: 2x + 5 = 15", "Solve for x:"),
    ("Solve these.\n(1) 2y = 4\n(2) 2x = 8", "Solve these."),  # we can't use question 1
    ("Add the numbers.\n2 + 3 = 5\nFind the value of x.\n2x = 8", "Find the value of x."),
    ("பின்வரும் சமன்பாடுகளைத் தீர்க்க.\n2x = 8", "பின்வரும் சமன்பாடுகளைத் தீர்க்க."),
    ("Chapter one. " + "Many words here. " * 30 + "\nFind the value of x.\n2x = 8", "Find the value of x."),
    ("(1) 2x + 5 = 15\nCheck all of your answers.", ""),
    ("If 2x + 5 = 15, find x", ""),
    ("Algebra\n2x = 8", ""),
    ("Take away 2x + 5 from this.\n2x = 8", ""),  # maths is never translated
    ("Multiply by $\\frac{1}{2}$ first.\n2x = 8", ""),
])
def test_finds_the_words_above_the_questions(page, expected):
    assert instruction_in(page) == expected


@pytest.mark.parametrize("text,language", [
    ("Solve for x", "en-IN"), ("x-க்கு தீர்வு காண்க", "ta-IN"), ("हल कीजिए", "hi-IN"), ("সমাধান করো", "bn-IN"), ("ਹੱਲ ਕਰੋ", "pa-IN"),
    ("ઉકેલો", "gu-IN"), ("ସମାଧାନ କର", "od-IN"), ("సాధించండి", "te-IN"), ("ಬಿಡಿಸಿ", "kn-IN"), ("പരിഹരിക്കുക", "ml-IN"),
])
def test_knows_the_language_of_a_page(text, language):
    assert language_of(text) == language


ENGLISH_PAGE = "Solve any 3 for x.\n(1) 2x + 5 = 15\n(2) 3x = 9"


@pytest.fixture
def translated(monkeypatch):
    """What the made-up Translate returns, and what it was asked."""
    answer, asked = {"translated_text": "ஏதேனும் 3 கணக்குகள்"}, []
    monkeypatch.setattr(sarvam, "read_page", lambda photo, language: ENGLISH_PAGE)
    monkeypatch.setattr(sarvam, "_post", lambda path, **body: asked.append((path, body["json"])) or answer)
    return answer, asked


def test_reads_the_printed_words_in_the_students_language(translated):
    say = send(language="ta-IN").json["say"]
    assert say[1] == {"text": "ஏதேனும் 3 கணக்குகள்", "language": "ta-IN", "side": "centre"}  # after "I found 2 questions"
    assert translated[1] == [("/translate", {"input": "Solve any 3 for x.", "source_language_code": "en-IN",
                                             "target_language_code": "ta-IN", "model": "sarvam-translate:v1"})]
    assert "equals 15" in say[3]["text"]


def test_a_page_in_the_students_language_is_not_translated(translated, monkeypatch):
    assert send().json["say"][1]["text"] == "Solve any 3 for x."
    monkeypatch.setattr(sarvam, "read_page", lambda photo, language: "x का मान ज्ञात कीजिए\n2x = 8")
    assert send(language="hi-IN").json["say"][1]["language"] == "hi-IN"
    assert send(language="mr-IN").json["say"][1]["language"] == "mr-IN"  # the same script
    assert translated[1] == []


@pytest.mark.parametrize("answer", [{"translated_text": "ஏதேனும் 1 கணக்கு"}, {"translated_text": " "}, {}])
def test_a_bad_translation_is_never_read_out(translated, answer):
    translated[0].clear()
    translated[0].update(answer)
    say = send(language="ta-IN").json["say"]
    assert say[1] == {"text": "Solve any 3 for x.", "language": "en-IN", "side": "centre"} and len(say) == 6


def test_translation_counts_in_the_use_limit(translated, monkeypatch):
    spent = []
    monkeypatch.setattr("app._spend", lambda rupees: spent.append(rupees) or ("hour" if len(spent) > 1 else None))
    assert send(language="ta-IN").json["say"][1]["language"] == "en-IN"
    assert spent == [0.5, pytest.approx(0.036)] and translated[1] == []

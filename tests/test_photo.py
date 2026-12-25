"""Questions from a photo. Sarvam Vision is made up here, with the text it really returned for our test pages."""

import io

import pytest

from app import app
from kannakku import sarvam
from kannakku.photo import MAX_QUESTIONS, questions_in, say_question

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
    monkeypatch.setattr(sarvam, "read_page", lambda photo, language: "(1) 2x + 5 = 15\n(2) x + 1/2 = 6\n(3) 7y = 14")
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

"""Several steps in one clip. Saaras and Dictate are made up here, with the text they really returned for a computer voice."""

import io
import json

import pytest

import app as web
from kannakku import sarvam
from kannakku.notebook import empty, take_turn
from kannakku.parser import parse
from kannakku.working import has_steps, split, take_steps


def lines_of(answer):
    return ["=".join(line["meaning"].values()).replace(" ", "") for line in answer["notebook"]["lines"]]


@pytest.mark.parametrize("heard,dictated,lines", [
    ("2X + 5 = 15, Then 2X = 10, Then X = 5", "2X + 5 = 15,\nThen 2X = 10,\nThen X = 5", ["2x+5=15", "2x=10", "x=5"]),
    ("Five X equals two X plus twelve, so three X equals twelve, so X equals four.", "5x = 2x + 12,\nso 3x = 12,\nso x = 4.",
     ["5x=2x+12", "3x=12", "x=4"]),
    ("4X + 7 = 31, Next 4X = 38", "4X + 7 = 31,\nNext 4X = 38,", ["4x+7=31", "4x=38"]),  # a mistake stays a mistake
    ("2x+5=15, அப்புறம் 2x=10", "2x+5=15,\nஅப்புறம் 2x=10", ["2x+5=15", "2x=10"]),
    ("Open Bracket X Plus One Close Bracket By 2 Equals 3, XEquals 5", "(X + 1) / 2 = 3,\nX = 5", ["(x+1)/2=3", "x=5"]),
    ("2x கூட 5 கூட்டினா 15. 3x-ல இருந்து 4 கழிச்சா 11.", "2x + 5 = 15\n3x - 4 = 11", ["2x+5=15", "3x-4=11"]),
    ("x plus 1 whole by 2 equals 3. x equals 5", "(x + 1)/2 = 3\nx = 5", ["(x+1)/2=3", "x=5"]),
    ("My question is 3x - 4 = 11. So, 3x = 15. So, x = 5.", "My question is 3x - 4 = 11.\nSo, 3x = 15.\nSo, x = 5.", ["3x-4=11", "3x=15", "x=5"]),
    ("The question is 2x + 5 = 15, then 2x = 10", "2x + 5 = 15\n2x = 10", ["2x+5=15", "2x=10"]),  # Dictate left the words out
    ("Solve 3x - 4 = 11, 3x = 7", "Solve: 3x - 4 = 11\n3x = 7", ["3x-4=11", "3x=7"]),  # a mistake stays a mistake
    ("First, 2x + 5 = 15. Next, 2x = 10. Finally, x = 5.", "First, 2x + 5 = 15.\nNext, 2x = 10.\nFinally, x = 5.", ["2x+5=15", "2x=10", "x=5"]),
    ("10 equals 2 open bracket x plus 1 close bracket, x equals 4", "10 = 2(x + 1)\nx = 4", ["10=2(x+1)", "x=4"]),
])
def test_each_step_is_its_own_line(heard, dictated, lines):
    assert lines_of(take_steps(heard, dictated, empty(), "en-IN")) == lines


@pytest.mark.parametrize("heard,dictated", [
    ("2x + 5 = 15, 2x = 20, x = 10", "2x + 5 = 15\n2x = 10\nx = 5"),  # Dictate mended the mistake
    ("2x + 5 = 15, x = 5", "2x + 5 = 15\n2x = 10\nx = 5"),  # it added a step
    ("2x + 5 = 15, 2x = 10, x = 5", "2x + 5 = 15\nx = 5"),  # it left one out
    ("2x + 5 = 15, 2x = 10, x = 5", "2x + 5 = 15\n2x = 10"),
    ("2x + 5 = 15, x = 5", "2x - 5 = 15\nx = 5"),  # it changed a sign
    ("2x = 10, x = 5", "2x = 10, x = 5"),  # it did not split them
    ("x equals twenty five x equals ten", "x = 20\n5x = 10"),  # 25, or 20 and 5x?
    ("x plus 1 by 2 equals 7, x equals 13", "(x+1)/2 = 7\nx = 13"),  # two meanings, so ask about that line alone
    ("2x = 10, blah x = 5", "2x = 10\nblah x = 5"),
    ("2x = 10, x = 5", ""),
    ("My question is 2x + 5 = 15, 2x = 20", "My question is 2x + 5 = 15\n2x = 10"),
    ("Solve x plus 1 by 2 equals 7, x equals 13", "Solve (x+1)/2 = 7\nx = 13"),  # two meanings
])
def test_when_anything_is_unclear_no_line_is_added(heard, dictated):
    before = take_turn("2x + 5 = 15", empty())["notebook"]
    copy = json.loads(json.dumps(before))
    answer = take_steps(heard, dictated, before, "en-IN")
    assert answer["action"] == "unclear" and answer["notebook"] == before == copy


@pytest.mark.parametrize("opening", ["My question is", "Solve"])
def test_an_opening_starts_a_new_question(opening):
    book = take_turn("2x + 5 = 15", empty())["notebook"]
    said = f"{opening} 3x = 9, x = 3", f"{opening} 3x = 9\nx = 3"
    assert lines_of(take_steps(*said, book, "en-IN")) == ["3x=9", "x=3"]  # only a question was there, so nothing is lost
    book = take_turn("2x = 10", book)["notebook"]
    answer = take_steps(*said, book, "en-IN")
    assert answer["action"] == "unclear" and answer["notebook"] == book  # their work stays


def test_a_wrong_step_after_an_opening_is_still_marked():
    answer = take_steps("My question is 2x + 5 = 15, 2x = 20, x = 10", "My question is 2x + 5 = 15\n2x = 20\nx = 10", empty(), "en-IN")
    assert [line["status"] for line in answer["notebook"]["lines"]] == ["start", "check", "check"]


def test_a_step_never_gets_words_that_were_not_heard():
    heard = "so 2 x plus 5 equals 15, then 2 x equals 10"
    assert " ".join(split(heard, "2x + 5 = 15\n2x = 10")) == heard


@pytest.mark.parametrize("heard,more", [
    ("2x = 10, x = 5", True), ("2x plus 5 is 15, then 2x is 10", True), ("2x plus 5 is equal to 15", False),
    ("3 + 4 = 7, 2 + 2 = 4", False), ("is line 2 right or is it wrong", False), ("read line 2", False),
    ("my question is 2x = 10", False), ("2x கூட 5 கூட்டினா 15", False), ("x plus 1 by 2 equals 7", False),
])
def test_only_two_equations_need_dictate(heard, more):
    assert has_steps(heard, empty()) is more
    assert not has_steps(heard, {**empty(), "explain": True})


@pytest.mark.parametrize("text,lines", [
    ("2x plus 5 equals 15, then 2x equals 10, then x equals 5", ["2x+5=15", "2x=10", "x=5"]),  # from our README
    ("2x + 5 = 15, 2x = 20, x = 10", ["2x+5=15", "2x=20", "x=10"]),
    ("My question is 3x - 4 = 11. So, 3x = 15. So, x = 5.", ["3x-4=11", "3x=15", "x=5"]),
    ("2.5x = 5, x = 2", ["2.5x=5", "x=2"]),
    ("x plus 1 by 2 equals 7, x equals 13", []),  # two meanings
    ("2x = 10, blah x = 5", []), ("2x = 10 x = 5", []), ("2x + 5 = 15,2x = 10", []),  # 15,2 could be one number
])
def test_typed_steps_need_no_dictate(monkeypatch, text, lines):
    monkeypatch.setattr(sarvam, "_post", lambda *_, **__: pytest.fail("typed steps are free"))
    monkeypatch.setattr(web, "_read_command", lambda *_: None)
    monkeypatch.setattr(web, "_ask_question", lambda *_, **__: None)
    answer = web.app.test_client().post("/api/turn", data={"language": "en-IN", "text": text, "notebook": json.dumps(empty())}).json
    assert lines_of(answer) == lines and answer["error"] is None
    if "2x = 20" in text:
        assert [line["status"] for line in answer["notebook"]["lines"]] == ["start", "check", "check"]


@pytest.fixture
def say(monkeypatch):
    """Say one clip. dictated is what the made-up Dictate returns."""
    def send(heard, dictated, notebook=None):
        calls = []

        def post(path, **body):
            calls.append((path, body))
            return {"transcript": heard} if path == "/speech-to-text" else dictated
        monkeypatch.setattr(sarvam, "_post", post)
        monkeypatch.setattr(sarvam, "read_command", lambda *_: None)
        monkeypatch.setattr(sarvam, "asks_about_maths", lambda _: False)
        answer = web.app.test_client().post("/api/turn", data={
            "language": "en-IN", "audio": (io.BytesIO(b"clip"), "a.webm"), "notebook": json.dumps(notebook or empty())}).json
        return answer, calls
    return send


def test_a_student_says_all_the_steps(say):
    answer, calls = say("2x + 5 = 15, 2x = 20, x = 10", {"text": "2x + 5 = 15\n2x = 20\nx = 10", "degraded": None})
    assert lines_of(answer) == ["2x+5=15", "2x=20", "x=10"] and answer["slip"] == "sign"
    words = " ".join(part["text"] for part in answer["say"])
    assert "Line 1. 2 x plus 5 equals 15." in words and "Check line 2." in words and "Line 3. x equals 10." in words
    path, body = calls[1]
    assert path == "/v2/dictate" and "Never solve" in json.loads(body["data"]["style"])["rules"]


def test_one_line_never_goes_to_dictate(say):
    answer, calls = say("2x + 5 = 15", None)
    assert lines_of(answer) == ["2x+5=15"] and [path for path, _ in calls] == ["/speech-to-text"]


@pytest.mark.parametrize("language,code", [("od-IN", "or-IN"), ("ta-IN", "ta-IN")])
def test_dictate_has_another_name_for_odia(monkeypatch, language, code):
    sent = []
    monkeypatch.setattr(sarvam, "_post", lambda path, **body: sent.append(body["data"]["language_code"]) or {"text": "x = 5"})
    assert sarvam.dictate_steps(b"clip", language) == "x = 5" and sent == [code]


@pytest.mark.parametrize("dictated", [{}, {"text": "2x = 10\nx = 5", "degraded": "llm_timeout"}, {"text": "", "degraded": None}])
def test_if_dictate_fails_we_ask_again(say, dictated):
    answer, _ = say("2x = 10, x = 5", dictated)
    assert answer["action"] == "unclear" and answer["notebook"]["lines"] == []


def test_dictate_counts_in_the_use_limit(say, monkeypatch):
    spent = []
    monkeypatch.setattr(web, "_spend", lambda rupees: spent.append(rupees) or ("hour" if len(spent) > 1 else None))
    answer, calls = say("2x = 10, x = 5", None)
    assert answer["action"] == "unclear" and len(calls) == 1 and spent[:2] == [0.25, 0.25]


@pytest.mark.parametrize("heard", ["Next 4X = 38", "finally 4x equals 38", "அப்புறம் 4x = 38"])
def test_next_before_a_line_is_not_a_question(heard):
    """ "Next 4x = 38" was told that we can't give the next step."""
    assert parse(heard) == [{"left": "4x", "right": "38"}] and take_turn(heard, empty())["action"] == "add"

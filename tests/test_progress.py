import json

import pytest

from app import app
from kannakku.progress import KINDS, load_progress, summary
from kannakku.practice import FOR_SLIP
from kannakku.replies import ENGLISH, TAMIL
from tests.test_notebook import Session

client = app.test_client()


@pytest.mark.parametrize("progress,said", [
    ([], ["Do a few questions first. Then I can tell you how it is going."]),
    ([["sign"], []], ["Do a few questions first. Then I can tell you how it is going."]),
    ([[], [], []], ["I found no mistakes in your last 3 questions."]),
    ([["sign"], ["sign", "bracket"], []], ["Sign mistakes: 2 in your last 3 questions.", "Bracket mistakes: 1 in your last 3 questions."]),
    ([["sign"], ["sign", "minus"], [], [], [], [], []], ["Sign mistakes: 0 in your last 5 questions, and 3 in the 2 before that."]),
])
def test_what_it_says(progress, said):
    assert summary(progress, ENGLISH) == said
    assert len(summary(progress, TAMIL)) == len(said) and "{" not in "".join(summary(progress, TAMIL))


def test_every_slip_has_a_name():
    assert set(FOR_SLIP) <= set(KINDS)


@pytest.mark.parametrize("lines,slip", [
    (["2x+5=15"], None), (["2x+5=15", "2x=10"], None), (["2x+5=15", "2x=20"], "sign"), (["2x+5=15", "3x=40"], "other"),
    (["2x+5=15", "2x=20", "x=10"], None),  # it follows from line 2, so it is not a second mistake
    (["2x+5=15", "2x=10", "edit line 2. 2x=20"], "sign"), (["2x+5=15", "2x=20", "edit line 2. 2x=20"], None),
    (["2x+5=15", "2x=20", "edit line 2. 2x=10"], None), (["2x+5=15", "2x=20", "read all"], None), (["2x+5=15", "x*x=4"], None)])
def test_a_slip_is_counted_once(lines, slip):
    assert Session(*lines).reply["slip"] == slip


@pytest.mark.parametrize("words", ["my progress", "How am I doing?", "show my progress", "என் முன்னேற்றம்", "முன்னேற்றம் சொல்லுங்க",
                                   "நான் எப்படி பண்றேன்"])
def test_ways_to_ask(words):
    s = Session("2x+5=15")
    s.hear(words)
    assert s.reply["action"] == "progress" and s.lines == ["2x+5=15"]


@pytest.mark.parametrize("words", ["stop", "Stop.", "ok stop", "Stop listening", "That's enough.", "நிறுத்துங்க", "நிப்பாட்டுங்க", "சரி போதும்", "ஸ்டாப்"])
def test_stop(words):
    s = Session("2x+5=15")
    s.hear(words)
    assert s.reply["action"] == "stop" and s.lines == ["2x+5=15"]
    s.hear("x plus one by two equals three")
    s.hear(words)
    assert s.reply["action"] == "stop" and s.reply["notebook"]["pending"]  # the question stays open


@pytest.mark.parametrize("bad", ["{}", "[1]", "[[1]]", '[[["sign"]]]', json.dumps([[]] * 51), json.dumps([["sign"] * 51]), "["])
def test_bad_progress_is_refused(bad):
    empty = '{"lines": [], "pending": null, "history": []}'
    form = {"language": "en-IN", "text": "my progress", "notebook": empty}
    assert client.post("/api/turn", data={**form, "progress": bad}).status_code == 400
    good = client.post("/api/turn", data={**form, "progress": '[["sign"], [], []]'}).json
    assert good["say"][0]["text"] == "Sign mistakes: 1 in your last 3 questions."


def test_a_name_we_do_not_know_never_blocks_the_notebook():
    """A page that was open before we renamed a slip may still send the old name."""
    assert load_progress([["sign", "old_name"], []]) == [["sign", "other"], []]


# ---- a teacher's questions

def test_a_teachers_lines():
    answer = client.post("/api/questions", json={"text": "2x + 5 = 15\nhello\n3(x − 4) = 18\n7y = 14"})
    assert answer.json["questions"] == ["2x + 5 = 15", "3(x - 4) = 18", "7y = 14"]


@pytest.mark.parametrize("body", [{}, {"text": 1}, {"text": "x" * 2001}, []])
def test_a_bad_request_from_the_form(body):
    assert client.post("/api/questions", json=body).status_code == 400

"""The /api/turn route, with a fake Sarvam so it uses no credits."""

import io
import json
from types import SimpleNamespace

import pytest

import app as web


class SarvamError(Exception):
    pass


def post(**form):
    form.setdefault("notebook", json.dumps({"lines": [], "pending": None, "history": []}))
    form.setdefault("language", "ta-IN")
    return web.app.test_client().post("/api/turn", data=form, content_type="multipart/form-data")  # like a browser


def clip(data=b"voice"):
    return io.BytesIO(data), "turn.webm"


def test_typed_text_adds_a_line():
    reply = post(text="2x + 5 = 15")
    body = reply.get_json()
    assert reply.status_code == 200
    assert set(body) == {"heard", "action", "notebook", "say", "slip", "error"}
    assert body["heard"] == "2x + 5 = 15" and body["action"] == "add" and body["error"] is None
    assert body["notebook"]["lines"][0]["meaning"] == {"left": "2x+5", "right": "15"}


def test_voice_goes_through_saaras(monkeypatch):
    calls = []

    def transcribe(audio, filename, language, mode):
        calls.append((audio, filename, language, mode))
        return "2x கூட 5 கூட்டினா 15."

    monkeypatch.setattr(web, "sarvam", SimpleNamespace(transcribe=transcribe, read_command=None, SarvamError=SarvamError))
    body = post(audio=clip()).get_json()
    assert calls == [(b"voice", "turn.webm", "ta-IN", "codemix")]
    assert body["action"] == "confirm" and not body["notebook"]["lines"]
    body = post(text="ஆம்", dialogue=body["dialogue"]).get_json()
    assert body["notebook"]["lines"][0]["meaning"] == {"left": "2x+5", "right": "15"}


def test_a_sarvam_problem_is_spoken_and_sends_no_notebook(monkeypatch):
    def broken(*_):
        raise SarvamError("Sarvam is busy. Please try again.")

    monkeypatch.setattr(web, "sarvam", SimpleNamespace(transcribe=broken, read_command=broken, SarvamError=SarvamError))
    assert "இப்போ சர்வீஸ் வேலை செய்யல" in post(audio=clip(), language="ta-IN").get_json()["error"]
    reply = post(audio=clip(), language="en-IN")
    body = reply.get_json()
    assert reply.status_code == 502
    assert body["error"] == body["say"][0]["text"] == "Sarvam is busy. Please try again."
    assert "notebook" not in body  # so the browser keeps the one it has
    assert post(text="banana").get_json()["action"] == "unclear"  # the AI command reader is only a bonus


def test_a_silent_clip_is_no_problem_and_an_open_question_stays_open(monkeypatch):
    def silent(*_):
        raise SarvamError("I didn't hear anything. Please say it again.")

    monkeypatch.setattr(web, "sarvam", SimpleNamespace(transcribe=silent, read_command=None, SarvamError=SarvamError))
    asked = post(text="x plus one by two equals three").get_json()["notebook"]
    reply = post(audio=clip(), notebook=json.dumps(asked))
    assert reply.status_code == 200 and reply.get_json()["action"] == "unclear"
    assert asked["pending"] and reply.get_json()["notebook"] == asked


@pytest.mark.parametrize("form", [
    {}, {"text": "x = 5", "notebook": "not json"}, {"text": "x = 5", "notebook": "[" * 100000},
    {"text": "x = 5", "notebook": "{}"}, {"text": "x = 5", "language": "fr-FR"},
])
def test_bad_requests_get_a_short_message(form):
    reply = post(**form)
    assert reply.status_code == 400
    assert 0 < len(reply.get_json()["error"]) < 100


def test_a_huge_notebook_is_refused():
    assert post(text="x = 5", notebook="x" * 2_000_000).status_code == 413

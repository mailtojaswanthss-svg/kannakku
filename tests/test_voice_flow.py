"""Check student turns against the real Flask interfaces without saving audio."""
import io
import json
import os
import wave

import pytest

from app import app
from kannakku.notebook import empty


def turn(client, book, language, **fields):
    response = client.post("/api/turn", data=dict(language=language, notebook=json.dumps(book), **fields))
    assert response.status_code == 200
    return response.get_json()


@pytest.mark.parametrize("lang,question", [
    ("en-IN", "two x plus five equals fifteen"),
    ("ta-IN", "ரெண்டு எக்ஸ் கூட அஞ்சு கூட்டினா பதினஞ்சு"),
    ("ta-IN", "rendu x kooda anju koottina pathinanju"),
])
def test_workflow(lang, question, monkeypatch):
    client = app.test_client()
    monkeypatch.setattr("app._read_command", lambda *_: pytest.fail("Unexpected AI fallback"))
    book = empty()

    def say(text):
        nonlocal book
        result = turn(client, book, lang, text=text)
        book = result["notebook"]
        return result

    say(question)
    assert book["lines"][0]["meaning"] == {"left": "2x+5", "right": "15"}
    say("2x = 20")
    assert book["lines"][-1]["status"] == "check"
    assert say("edit line 2. 2x = 10")["action"] == "ask"
    assert book["lines"][-1]["status"] == "check"
    say("ஆமா" if lang == "ta-IN" else "yes")
    assert book["lines"][-1]["status"] == "ok"
    say("undo")
    assert book["lines"][-1]["status"] == "check"
    assert any("15" in p["text"] for p in say("read line 1")["say"])
    assert say("x plus one by two equals three")["action"] == "ask"
    assert len(book["pending"]["options"]) == 2 and len(book["lines"]) == 2
    say("முதல்" if lang == "ta-IN" else "first")
    assert book["pending"]["confirm"] == "edit"
    say("ஆமா" if lang == "ta-IN" else "yes")
    assert book["lines"][-1]["meaning"]["left"] == "(x+1)/2"


def spoken(client, text, language):
    response = client.post("/api/speak", json={"text": text, "language": language})
    assert response.status_code == 200 and response.mimetype == "audio/wav"
    with wave.open(io.BytesIO(response.data)) as f:
        assert f.getnframes() > 0
    return response.data


@pytest.mark.skipif(os.getenv("KANNAKKU_LIVE_SARVAM") != "1" or not os.getenv("SARVAM_API_KEY"),
                    reason="Opt-in paid Sarvam audio round trip")
@pytest.mark.parametrize("language,text", [
    ("en-IN", "Two x plus five equals fifteen."),
    ("ta-IN", "ரெண்டு எக்ஸ் கூட அஞ்சு கூட்டினா பதினஞ்சு."),
    ("ta-IN", "Two x கூட five கூட்டினா fifteen."),
], ids=["English", "Tamil", "Tanglish"])
def test_live_round_trip(language, text):
    client = app.test_client()
    audio = spoken(client, text, language)
    result = turn(client, empty(), language, audio=(io.BytesIO(audio), "test.wav"))
    assert result["action"] == "add"
    assert result["notebook"]["lines"][0]["meaning"] == {"left": "2x+5", "right": "15"}
    assert result["say"]
    for part in result["say"]:
        spoken(client, part["text"], part["language"])

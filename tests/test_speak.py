"""The /api/speak route, with a fake Sarvam so it uses no credits."""

import pytest

import app as web
from kannakku import sarvam


@pytest.fixture
def spoken(monkeypatch):
    """Everything that was sent to be spoken."""
    calls = []
    monkeypatch.setattr(sarvam, "speak", lambda *said: calls.append(said) or b"RIFF sound")
    return calls


def post(body):
    return web.app.test_client().post("/api/speak", json=body)


def test_returns_wav_sound(spoken):
    reply = post({"text": "Check line 3.", "language": "en-IN"})
    assert reply.status_code == 200
    assert reply.mimetype == "audio/wav"
    assert reply.data == b"RIFF sound"
    assert spoken == [("Check line 3.", "en-IN", 1.0)]


@pytest.mark.parametrize("slow, pace", [(True, web.SLOW), (False, 1.0), ("yes", 1.0), (0.1, 1.0)])
def test_only_true_makes_it_slower(spoken, slow, pace):
    post({"text": "Check line 3.", "language": "en-IN", "slow": slow})
    assert spoken == [("Check line 3.", "en-IN", pace)]


def test_on_a_tamil_page_the_tamil_voice_reads_the_english_maths(spoken):
    post({"text": "2 x, equals, 10.", "language": "en-IN", "reader": "ta-IN"})
    post({"text": "2 x, equals, 10.", "language": "en-IN", "reader": "somebody else"})  # only our own two voices
    assert spoken == [("2 x, equals, 10.", "en-IN", 1.0, sarvam.VOICES["ta-IN"]), ("2 x, equals, 10.", "en-IN", 1.0)]


@pytest.mark.parametrize("body", [
    None, [], "x", {}, {"text": "hello"}, {"text": "hello", "language": "fr-FR"}, {"text": "hello", "language": ["en-IN"]},
    {"text": "", "language": "en-IN"}, {"text": "  ", "language": "en-IN"}, {"text": 5, "language": "en-IN"},
    {"text": "x" * (web.MAX_SPOKEN_TEXT + 1), "language": "en-IN"},
])
def test_bad_requests_cost_nothing(spoken, body):
    reply = post(body)
    assert reply.status_code == 400
    assert 0 < len(reply.get_json()["error"]) < 100
    assert spoken == []


def test_broken_json_gets_a_short_message(spoken):
    reply = web.app.test_client().post("/api/speak", data="{", content_type="application/json")
    assert reply.status_code == 400 and reply.get_json()["error"]


def test_a_sarvam_problem_gets_a_short_message(monkeypatch):
    def broken(*_):
        raise sarvam.SarvamError("The service took too long. Please try again.")

    monkeypatch.setattr(sarvam, "speak", broken)
    reply = post({"text": "Check line 3.", "language": "en-IN"})
    assert reply.status_code == 502
    assert reply.get_json()["error"] == "The service took too long. Please try again."

import io
import json
from concurrent.futures import ThreadPoolExecutor

import pytest

import app as web
from kannakku import sarvam
from kannakku.limits import DAY, HOUR, Budget


def test_one_visitor_is_stopped_but_others_are_not():
    budget = Budget(visitor_per_hour=1, everyone_per_day=100, clock=lambda: 0)
    assert [budget.spend("a", 0.5) for _ in range(3)] == [None, None, "hour"]
    assert budget.spend("b", 0.5) is None


def test_everyone_together_is_stopped():
    budget = Budget(visitor_per_hour=100, everyone_per_day=1, clock=lambda: 0)
    assert [budget.spend(name, 0.5) for name in "abc"] == [None, None, "day"]


def test_the_limits_open_again():
    now = [0]
    budget = Budget(visitor_per_hour=1, everyone_per_day=2, clock=lambda: now[0])
    assert budget.spend("a", 1) is None and budget.spend("a", 1) == "hour"
    now[0] = HOUR
    assert budget.spend("a", 1) is None and budget.spend("b", 1) == "day"
    now[0] = DAY
    assert budget.spend("b", 1) is None


def test_a_refused_call_is_not_counted():
    budget = Budget(visitor_per_hour=1, everyone_per_day=100, clock=lambda: 0)
    assert budget.spend("a", 5) == "hour"
    assert budget.spend("a", 1) is None


def test_many_calls_at_once_cannot_slip_past():
    budget = Budget(visitor_per_hour=50, everyone_per_day=1000, clock=lambda: 0)
    with ThreadPoolExecutor(16) as pool:
        results = list(pool.map(lambda _: budget.spend("a", 1), range(400)))
    assert results.count(None) == 50


@pytest.fixture
def calls(monkeypatch):
    """A fake Sarvam, and a budget with room for two clips."""
    made = []
    monkeypatch.setattr(sarvam, "transcribe", lambda *a: made.append("hear") or "banana")
    monkeypatch.setattr(sarvam, "speak", lambda *a: made.append("speak") or b"RIFF")
    monkeypatch.setattr(sarvam, "read_command", lambda *a: made.append("command"))
    monkeypatch.setattr(web, "budget", Budget(visitor_per_hour=0.5, everyone_per_day=100))
    return made


def turn(language="en-IN", **form):
    book = json.dumps({"lines": [], "pending": None, "history": []})
    return web.app.test_client().post("/api/turn", data={"notebook": book, "language": language, **form},
                                      content_type="multipart/form-data")


def clip():
    return io.BytesIO(b"voice"), "a.webm"


def test_the_app_stops_calling_sarvam_at_the_limit(calls):
    assert turn(audio=clip()).status_code == 200
    replies = [turn(audio=clip()) for _ in range(5)]
    assert replies[-1].status_code == 429
    assert "wait" in replies[-1].get_json()["error"]
    assert calls.count("hear") <= 2


def test_speaking_is_limited_by_length(calls):
    say = lambda text: web.app.test_client().post("/api/speak", json={"text": text, "language": "en-IN"}).status_code
    assert say("x" * 240) == 200
    assert say("x" * 240) == 429
    assert say("Line 2.") == 200
    assert calls == ["speak", "speak"]


def test_typed_lines_still_work_after_the_limit(calls, monkeypatch):
    monkeypatch.setattr(web, "budget", Budget(visitor_per_hour=0, everyone_per_day=0))
    assert turn(text="2x + 5 = 15").get_json()["action"] == "add"
    assert turn(text="banana").get_json()["action"] == "unclear"
    assert calls == []


def test_a_bad_request_is_not_counted(calls):
    for _ in range(50):
        assert web.app.test_client().post("/api/speak", json={"text": ""}).status_code == 400
    assert turn(audio=clip()).status_code == 200


def test_the_limit_is_told_in_tamil(calls, monkeypatch):
    monkeypatch.setattr(web, "budget", Budget(visitor_per_hour=100, everyone_per_day=0))
    reply = turn("ta-IN", audio=clip())
    assert reply.status_code == 429 and "நாளைக்கு" in reply.get_json()["say"][0]["text"]


def test_a_visitor_cannot_fake_a_new_address(calls):
    """Without TRUSTED_PROXIES we ignore this header, because anyone can write it."""
    say = lambda n: web.app.test_client().post("/api/speak", json={"text": "x" * 200, "language": "en-IN"},
                                               headers={"X-Forwarded-For": f"10.0.0.{n}"}).status_code
    assert [say(n) for n in range(3)] == [200, 429, 429]

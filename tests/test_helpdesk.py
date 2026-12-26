"""The voice help desk for teachers and parents. Every answer of Sarvam is made up."""
from types import SimpleNamespace

import pytest
import requests

import app as web
from kannakku import helpdesk
from kannakku.limits import RUPEES_PER_CALL, Budget
from production import protect

SIGNED = f"wss://{helpdesk.HOST}/call?token=abc"


@pytest.fixture
def sarvam_says(monkeypatch):
    """Returns the requests we sent, and a function that changes the answer."""
    sent, answer = [], {"status": 200, "body": {"url": SIGNED, "reference_id": "r"}}

    def get(url, **options):
        sent.append((url, options))
        if answer["status"] is None:
            raise requests.ConnectionError
        return SimpleNamespace(status_code=answer["status"], json=lambda: answer["body"])

    monkeypatch.setenv("VOICE_AGENTS_API_KEY", "key-one")
    monkeypatch.setenv("HELPDESK_AGENT", "org-1/work_2/app.3")
    monkeypatch.setattr(helpdesk.requests, "get", get)
    monkeypatch.setattr(web, "calls", Budget(2 * RUPEES_PER_CALL, 5 * RUPEES_PER_CALL))
    return sent, answer


def call(visitor="1.1.1.1"):
    return web.app.test_client().post("/api/helpdesk", json={}, environ_overrides={"REMOTE_ADDR": visitor})


def test_the_browser_gets_an_address_and_never_the_key(sarvam_says):
    reply = call()
    assert reply.status_code == 200 and reply.json["address"].startswith(SIGNED + "&user_identifier=")
    assert "key-one" not in reply.text
    url, options = sarvam_says[0][0]
    assert url == f"https://{helpdesk.HOST}/api/app-runtime/orgs/org-1/workspaces/work_2/apps/app.3/url"
    assert options["headers"] == {"X-API-Key": "key-one"}


def test_two_calls_an_hour_for_one_visitor_and_five_a_day_for_all(sarvam_says):
    assert [call("1").status_code for _ in range(3)] == [200, 200, 429]
    assert [call(str(n)).status_code for n in range(2, 6)] == [200, 200, 200, 429]
    assert "tomorrow" in call("9").json["error"] and len(sarvam_says[0]) == 5


@pytest.mark.parametrize("status,body", [(401, {}), (404, {}), (None, None), (200, {}), (200, None), (200, {"url": 7}),
                                         (200, {"url": "wss://example.com/x"}), (200, {"url": f"https://{helpdesk.HOST}/x"})])
def test_a_failed_start_is_not_counted_and_says_nothing_private(sarvam_says, status, body):
    good = dict(sarvam_says[1])
    sarvam_says[1].update(status=status, body=body)
    for _ in range(6):
        reply = call()
        assert reply.status_code == 502 and reply.json["error"] == helpdesk.UNAVAILABLE
    sarvam_says[1].update(good)
    assert call().status_code == 200


@pytest.mark.parametrize("value", ["", "org/app", "org/work/../app", "org/work/app?x=1"])
def test_without_an_agent_there_is_no_help_desk(sarvam_says, monkeypatch, value):
    monkeypatch.setenv("HELPDESK_AGENT", value)
    assert web.app.test_client().get("/api/helpdesk").json == {"ready": False}
    assert call().status_code == 404 and not sarvam_says[0]


def test_without_its_own_key_there_is_no_help_desk(sarvam_says, monkeypatch):
    assert web.app.test_client().get("/api/helpdesk").json == {"ready": True}
    monkeypatch.setenv("VOICE_AGENTS_API_KEY", " ")
    assert web.app.test_client().get("/api/helpdesk").json == {"ready": False}
    assert call().status_code == 404 and not sarvam_says[0]


def test_another_site_cannot_start_a_call(sarvam_says):
    from flask import Flask
    app = Flask(__name__)
    app.add_url_rule("/api/helpdesk", view_func=web.call_help_desk, methods=["POST"])
    client = protect(app).test_client()
    base = "https://example.test"
    ours = {"Origin": base, "Sec-Fetch-Site": "same-origin"}
    assert client.post("/api/helpdesk", base_url=base, json={}).status_code == 403
    assert client.post("/api/helpdesk", base_url=base, json={}, headers={**ours, "Origin": "https://other.test"}).status_code == 403
    good = client.post("/api/helpdesk", base_url=base, json={}, headers=ours)
    assert good.status_code == 200 and f"connect-src 'self' wss://{helpdesk.HOST};" in good.headers["Content-Security-Policy"]

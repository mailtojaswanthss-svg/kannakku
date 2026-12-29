"""Exercise the production guard with a local HTTPS test client and no provider."""
import json
import re
from pathlib import Path

import pytest
import requests
from flask import Flask, jsonify, request

from app import app as real_app
from kannakku.replies import LANGUAGES, reply
from production import NOTES, TURNS, keep_awake, page_words, protect, real_visitor

BASE = "https://example.test"
HEADERS = {"Origin": BASE, "Sec-Fetch-Site": "same-origin"}
PART = {"text": "Line one.", "language": "en-IN"}


@pytest.fixture
def site():
    calls, now = [], [0]
    app = Flask(__name__)

    @app.post("/api/turn")
    def turn():
        calls.append("turn")
        return jsonify(say=[PART, PART])

    @app.post("/api/photo")
    def photo():
        calls.append("photo")
        return jsonify(say=[PART])

    @app.post("/api/speak")
    def speak():
        calls.append("speak")
        return b"test"

    return protect(app, lambda: now[0]).test_client(), calls, now


def send(client, path="turn", body=PART, headers=HEADERS):
    return client.post("/api/" + path, base_url=BASE, headers=headers, json=body)


@pytest.mark.parametrize("headers", [{}, {**HEADERS, "Origin": "https://other.test"},
                                     {**HEADERS, "Sec-Fetch-Site": "cross-site"}])
def test_cross_origin_blocked(site, headers):
    client, calls, _ = site
    assert send(client, headers=headers).status_code == 403
    assert not calls


def test_the_words_of_our_own_page_need_no_reply_first(site):
    client, calls, _ = site
    for text in ["Welcome to Kannakku. Say Start to begin.", "Kannakku", "Give me a question", "On", "12.", "தமிழ்",
                 "கணக்குக்கு வரவேற்கிறோம். தொடங்கு என்று சொல்லுங்கள்.",
                 "Kannakku கணக்கு", "Open notebook", "Reduce motion"]:
        assert send(client, "speak", dict(PART, text=text)).status_code == 200, text
    for text in ["Welcome to my shop.", "x equals 5", "", "100."]:
        assert send(client, "speak", dict(PART, text=text)).status_code == 403, text
    assert not page_words() & {"", " "}


def test_a_whole_equation_can_be_said_in_one_go():
    app = Flask(__name__)
    equation = [{"text": text, "language": "en-IN", "side": side} for text, side in (("2 x", "left"), ("equals", "centre"), ("10.", "right"))]
    app.add_url_rule("/api/turn", "turn", lambda: jsonify(say=[dict(PART, side="centre"), *equation]), methods=["POST"])
    app.add_url_rule("/api/speak", "speak", lambda: b"test", methods=["POST"])
    client = protect(app).test_client()
    send(client)
    whole = dict(PART, text="2 x, equals, 10.")
    assert send(client, "speak", dict(whole, text="2 x, equals, 11.")).status_code == 403
    assert send(client, "speak", whole).status_code == 200
    assert send(client, "speak", whole).status_code == 403  # once for each time it is in the reply


def test_speech_is_bound_to_reply_and_count(site):
    client, calls, _ = site
    assert send(client, "speak").status_code == 403
    reply = send(client)
    cookie = reply.headers["Set-Cookie"]
    assert all(flag in cookie for flag in ["Secure", "HttpOnly", "SameSite=Strict", "Path=/"])
    assert reply.headers["Cache-Control"] == "no-store"
    assert send(client, "speak", dict(PART, text="different")).status_code == 403
    assert send(client, "speak", dict(PART, language="ta-IN")).status_code == 403
    for _ in range(2):
        assert send(client, "speak").status_code == 200
    assert send(client, "speak").status_code == 403
    assert calls == ["turn", "speak", "speak"]


def test_the_tamil_demo_can_play_online(site):
    page = Path(__file__).parents[1]
    answer = real_app.test_client().get("/static/demo-tamil.mp3", headers={"Range": "bytes=0-99"})
    assert answer.status_code == 206 and answer.mimetype == "audio/mpeg" and len(answer.data) == 100
    rules = site[0].get("/", base_url=BASE).headers["Content-Security-Policy"]
    assert "media-src 'self' blob:" in rules
    assert "!static/*.mp3" in (page / ".dockerignore").read_text().split()  # or the online copy has no sound
    assert "The demo in Tamil. Dubbed by Sarvam." in page_words()


def test_a_shared_link_has_a_picture():
    root = Path(__file__).parents[1]
    tags = dict(re.findall(r'<meta (?:property|name)="((?:og|twitter):[^"]+)" content="([^"]+)">', (root / "static/index.html").read_text(encoding="utf-8")))
    assert tags["twitter:card"] == "summary_large_image" and tags["og:title"] and tags["og:description"] and tags["og:image:alt"]
    assert tags["og:url"].startswith("https://") and tags["og:image"] == tags["og:url"] + "static/share.jpg"
    picture = real_app.test_client().get("/static/share.jpg")
    assert picture.status_code == 200 and picture.mimetype == "image/jpeg" and len(picture.data) < 300_000  # or WhatsApp may leave it out
    assert "!static/share.jpg" in (root / ".dockerignore").read_text().split()  # or the online copy has no picture
    assert "!static/assets/*" in (root / ".dockerignore").read_text().split()  # or the first screen has no pictures


def test_each_visitor_has_their_own_limit_on_render(monkeypatch):
    app = Flask(__name__)
    app.add_url_rule("/who", view_func=lambda: request.remote_addr)
    app.wsgi_app = real_visitor(app.wsgi_app)
    client = app.test_client()
    assert client.get("/who", headers={"CF-Connecting-IP": "203.0.113.7"}).text == "203.0.113.7"
    assert client.get("/who").text == "127.0.0.1"


def test_expiry_and_limit(site):
    client, calls, now = site
    for _ in range(24):
        assert send(client).status_code == 200
    assert send(client).status_code == 429
    now[0] = 300
    assert send(client, "speak").status_code == 403
    assert send(client).status_code == 200
    assert calls == ["turn"] * 25


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_busy_minute_is_said_and_has_a_recording(site, language):
    """Without say, the page told students that the service is broken. It has recordings only for sentences in recorded.js."""
    client, _, _ = site
    replies = [client.post("/api/turn", base_url=BASE, data={"language": language}, headers=HEADERS) for _ in range(25)]
    assert replies[-1].status_code == 429 and replies[-1].get_json()["say"] == [{"text": reply("limit_hour", language), "language": language, "side": "centre"}]
    recorded = (Path(__file__).parents[1] / "static/recorded.js").read_text(encoding="utf-8")
    assert json.dumps(reply("limit_hour", language), ensure_ascii=False) in recorded


def test_every_route_that_takes_data_is_protected():
    assert {rule.rule for rule in real_app.url_map.iter_rules() if "POST" in rule.methods} == {*TURNS, *NOTES, "/api/speak"}
    assert not set(NOTES) & set(TURNS)  # a turn replaces what Kannakku may say next, and looking for a voice note must not


def test_keep_awake_visits_in_time_and_survives_a_failure(monkeypatch):
    visits, waits = [], []

    def get(url, timeout):
        visits.append(url)
        raise requests.ConnectionError

    def wait(seconds):
        waits.append(seconds)
        if len(waits) == 3:
            raise StopIteration

    monkeypatch.setattr(requests, "get", get)
    with pytest.raises(StopIteration):
        keep_awake(BASE, wait)
    assert visits == [BASE + "/health"] * 2
    assert max(waits) < 15 * 60


def test_the_page_may_open_the_microphone_and_the_camera(site):
    policy = send(site[0]).headers["Permissions-Policy"]
    assert "microphone=(self)" in policy and "camera=(self)" in policy


def test_a_photo_is_protected_and_its_reply_can_be_spoken(site):
    client, calls, _ = site
    assert send(client, "photo", headers={}).status_code == 403
    assert send(client, "photo").status_code == 200
    assert send(client, "speak").status_code == 200
    assert send(client, "speak").status_code == 403
    assert calls == ["photo", "speak"]

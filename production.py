"""Production-only controls for the single-worker Render service."""
import hashlib
import json
import os
import re
import secrets
from collections import Counter, OrderedDict
from html.parser import HTMLParser
from pathlib import Path
from threading import Lock, Thread
from time import monotonic, sleep

import requests
from flask import jsonify, request

from kannakku import helpdesk
from kannakku.replies import ENGLISH, LANGUAGES, reply
from kannakku.speech import aloud

COOKIE = "__Host-kannakku"
TURNS = ("/api/turn", "/api/photo", "/api/questions", "/api/draft", "/api/helpdesk")  # these make a reply, and /api/speak may only say that reply
NOTES = ("/api/voice-note", "/api/voice-note/look")  # these make no reply for Kannakku to say, so they must not end the student's
LIFETIME = 300
MAX_SESSIONS = 256
AWAKE_EVERY = 600  # seconds. Render stops a free app after 15 minutes without visitors


def fingerprint(text, language):
    return hashlib.sha256(json.dumps([text, language]).encode()).digest()


def page_words():
    """Every fixed text of our own page. Voice navigation reads these out, and no reply has them."""
    static = Path(__file__).parent / "static"
    found = []

    class PageText(HTMLParser):
        def handle_starttag(self, tag, attrs):
            # Server-owned markup only: never trust labels sent by the browser.
            found.extend(value for name, value in attrs if name == "aria-label" and value)

        def handle_data(self, text):
            found.append(text)

    PageText().feed((static / "index.html").read_text(encoding="utf-8"))
    for name in ("words.js", "more-words.js", "navigation.js", "teacher.js"):
        found += map(json.loads, re.findall(r'"(?:[^"\\\n]|\\.)*"', (static / name).read_text(encoding="utf-8")))
    return {" ".join(text.split()) for text in found if text.strip()} | {f"{number}." for number in range(1, 100)}


def protect(app, clock=monotonic):
    fixed = page_words()
    lock = Lock()
    grants = OrderedDict()
    counts = Counter()
    window = -1

    def denied(message, status):
        return jsonify(error=message), status

    def too_many():
        """Say it as the app says its own limits. Without say, the page tells the student that the service is broken."""
        asked = request.form.get("language")
        language = asked if asked in LANGUAGES else ENGLISH
        text = reply("limit_hour", language)
        return jsonify(error=text, say=[{"text": text, "language": language, "side": "centre"}]), 429

    @app.before_request
    def check_request():
        nonlocal window
        if request.method != "POST" or request.path not in (*TURNS, *NOTES, "/api/speak"):
            return
        # Browser signals deter cross-site calls. They are not caller authentication.
        if request.headers.get("Sec-Fetch-Site") != "same-origin":
            return denied("Use the notebook on this site.", 403)
        if request.headers.get("Origin") != "https://" + request.host:
            return denied("Use a secure connection to this notebook.", 403)
        if request.content_length is None:
            return denied("Request size required.", 411)
        if request.content_length > (32768 if request.path == "/api/speak" else 5 * 1024 * 1024):
            return denied("Please send a shorter request.", 413)
        now = clock()
        visitor = request.remote_addr or "unknown"
        speaking = request.path == "/api/speak"
        with lock:
            if window != int(now // 60):
                counts.clear()
                window = int(now // 60)
            busy = counts[speaking] >= (360 if speaking else 90) or counts[visitor, speaking] >= (180 if speaking else 24)
            if not busy:
                counts[speaking] += 1
                counts[visitor, speaking] += 1
        if busy:
            return too_many()  # it reads the request, which can be slow, so not while others wait for the lock
        if not speaking:
            return
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or not all(isinstance(data.get(k), str) for k in ("text", "language")):
            return denied("Invalid speech request.", 400)
        if data["text"] in fixed:
            return
        key = fingerprint(data["text"], data["language"])
        session = request.cookies.get(COOKIE)
        with lock:
            grant = grants.get(session)
            if not grant or now >= grant[0] or grant[1][key] <= 0:
                return denied("Speech expired. Please ask to repeat the line.", 403)
            grant[1][key] -= 1
        # Consume before dispatch so parallel requests cannot reuse an allowance.

    @app.after_request
    def secure(response):
        response.headers["Content-Security-Policy"] = (
            f"default-src 'self'; connect-src 'self' wss://{helpdesk.HOST}; media-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'; object-src 'none'; form-action 'self'")
        response.headers["Permissions-Policy"] = "microphone=(self), camera=(self), geolocation=()"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        if request.path in TURNS and request.method == "POST" and response.status_code == 200:
            parts = response.get_json()["say"]
            spoken = aloud(parts)
            # A page that was open before 29 December asks for every part. shortcut: remove the second half after the hackathon
            spoken += {(p["language"], p["text"]) for p in parts} - set(spoken)
            allowed = Counter(fingerprint(text, language) for language, text in spoken)
            session = secrets.token_urlsafe(32)
            now = clock()
            with lock:
                grants.pop(request.cookies.get(COOKIE), None)
                while grants and (len(grants) >= MAX_SESSIONS or next(iter(grants.values()))[0] <= now):
                    grants.popitem(last=False)
                grants[session] = (now + LIFETIME, allowed)
            response.set_cookie(COOKIE, session, max_age=LIFETIME, httponly=True,
                                secure=True, samesite="Strict", path="/")
        return response

    return app


def keep_awake(url, wait=sleep):
    """Visit our own public page forever, so the free plan does not stop the app."""
    # shortcut: once the app is down it cannot wake itself, use a paid plan or an outside monitor for judging
    while True:
        wait(AWAKE_EVERY)
        try:
            requests.get(url + "/health", timeout=60)
        except requests.RequestException:
            pass  # try again next time


def real_visitor(site):
    """Render is behind Cloudflare, which names the visitor and refuses a request that brings this header itself.
    Without it, every visitor comes from the same address and all of them share one hourly limit."""
    def named(environ, start_response):
        environ["REMOTE_ADDR"] = environ.get("HTTP_CF_CONNECTING_IP") or environ.get("REMOTE_ADDR", "")
        return site(environ, start_response)
    return named


def create_app():
    from app import app
    if url := os.getenv("RENDER_EXTERNAL_URL"):  # Render sets this by itself
        Thread(target=keep_awake, args=(url,), daemon=True).start()
        app.wsgi_app = real_visitor(app.wsgi_app)
    return protect(app)

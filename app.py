"""Flask routes only. The real work lives in the kannakku/ package."""

import json
import os

from flask import Flask, Response, jsonify, request
from werkzeug.middleware.proxy_fix import ProxyFix

from kannakku import sarvam
from kannakku.limits import RUPEES_PER_CLIP, RUPEES_PER_COMMAND, RUPEES_PER_LETTER, Budget
from kannakku.notebook import load, take_turn
from kannakku.replies import ENGLISH, TAMIL, reply, service_error

LANGUAGES = (TAMIL, ENGLISH)
SPEECH_MODE = "codemix"  # writes "2x plus 5 equals 15", which our parser reads best
MAX_SPOKEN_TEXT = 2500  # characters, the most Bulbul accepts
VISITOR_RUPEES_PER_HOUR = 20  # about 50 spoken lines. A whole class on one Wi-Fi counts as one visitor
EVERYONE_RUPEES_PER_DAY = 200

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
# On a host, visitors reach us through its proxies. Set this to how many there are, or everyone looks like one visitor.
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=int(os.getenv("TRUSTED_PROXIES", "0")), x_proto=0, x_host=0)
budget = Budget(VISITOR_RUPEES_PER_HOUR, EVERYONE_RUPEES_PER_DAY)


@app.get("/")
def index():
    return app.send_static_file("index.html")


@app.get("/health")
def health():
    return jsonify(ok=True)


@app.post("/api/turn")
def turn():
    language = request.form.get("language")
    if language not in LANGUAGES:
        return _problem("Please choose Tamil or English.", 400)
    try:
        notebook = load(json.loads(request.form.get("notebook", "")))
    except (ValueError, RecursionError):
        return _problem(reply("bad_notebook", language), 400, language)

    audio, heard = None, request.form.get("text")
    if "audio" in request.files:
        clip = request.files["audio"]
        audio = clip.read()
        if limit := _spend(RUPEES_PER_CLIP):
            return _problem(reply(f"limit_{limit}", language), 429, language)
        try:
            heard = sarvam.transcribe(audio, clip.filename, language, SPEECH_MODE)
        except sarvam.SarvamError as error:
            return _problem(service_error(str(error), language), 502, language)
    if heard is None:
        return _problem(reply("heard_nothing", language), 400, language)
    return jsonify(**take_turn(heard, notebook, audio, _read_command, language), error=None)


@app.post("/api/speak")
def speak():
    """Turn one of our replies into sound."""
    body = request.get_json(silent=True)
    text, language = (body.get("text"), body.get("language")) if isinstance(body, dict) else (None, None)
    if language not in LANGUAGES:
        return _problem("Please choose Tamil or English.", 400)
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_SPOKEN_TEXT:
        return _problem("There is nothing to say, or it is too long.", 400)
    if limit := _spend(len(text) * RUPEES_PER_LETTER):
        return _problem(reply(f"limit_{limit}", language), 429, language)
    try:
        return Response(sarvam.speak(text, language), mimetype="audio/wav")
    except sarvam.SarvamError as error:
        return _problem(service_error(str(error), language), 502, language)


@app.errorhandler(413)
def too_big(_):
    return _problem("That is too big to send.", 413)


def _read_command(heard: str, line_count: int) -> dict | None:
    """Ask the AI what an unusual command means. If that fails, we just say we didn't get it."""
    if _spend(RUPEES_PER_COMMAND):
        return None
    try:
        return sarvam.read_command(heard, line_count)
    except sarvam.SarvamError:
        return None


def _spend(rupees: float) -> str | None:
    return budget.spend(request.remote_addr or "unknown", rupees)


def _problem(message: str, status: int, language: str = ENGLISH):
    """A short message to show and speak. No notebook is sent, so the browser keeps the one it has."""
    return jsonify(error=message, say=[{"text": message, "language": language, "side": "centre"}]), status


if __name__ == "__main__":
    app.run()

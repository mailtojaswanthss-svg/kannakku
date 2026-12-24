"""Flask routes only. The real work lives in the kannakku/ package."""

import json

from flask import Flask, jsonify, request

from kannakku.notebook import load, take_turn

try:
    from kannakku import sarvam
except ImportError:  # shortcut: sarvam.py is not built yet, remove this check once it is merged
    sarvam = None

LANGUAGES = ("ta-IN", "en-IN")
SPEECH_MODE = "codemix"  # writes "2x plus 5 equals 15", which our parser reads best

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024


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
        return _problem("I couldn't read your notebook.", 400)

    audio, heard = None, request.form.get("text")
    if "audio" in request.files:
        if sarvam is None:
            return _problem("Voice is not connected yet.", 501)
        clip = request.files["audio"]
        audio = clip.read()
        try:
            heard = sarvam.transcribe(audio, clip.filename, language, SPEECH_MODE)
        except sarvam.SarvamError as error:
            return _problem(str(error), 502)
    if heard is None:
        return _problem("I didn't hear anything.", 400)
    return jsonify(**take_turn(heard, notebook, audio, _read_command), error=None)


@app.post("/api/speak")
def speak():
    return jsonify(error="/api/speak is not built yet"), 501


@app.errorhandler(413)
def too_big(_):
    return _problem("That is too big to send.", 413)


def _read_command(heard: str, line_count: int) -> dict | None:
    """Ask the AI what an unusual command means. If that fails, we just say we didn't get it."""
    if sarvam is None:
        return None
    try:
        return sarvam.read_command(heard, line_count)
    except sarvam.SarvamError:
        return None


def _problem(message: str, status: int):
    """A short message to show and speak. No notebook is sent, so the browser keeps the one it has."""
    return jsonify(error=message, say=[{"text": message, "language": "en-IN", "side": "centre"}]), status


if __name__ == "__main__":
    app.run()

"""Flask routes only. The real work lives in the kannakku/ package."""

import base64
import json
import os
import re

from flask import Flask, Response, jsonify, request
from itsdangerous import BadData, URLSafeTimedSerializer
from werkzeug.middleware.proxy_fix import ProxyFix

from kannakku import conversation, dialogue, drafts, dubbing, helpdesk, higher, homework, navigation, sarvam, tamil_maths, tutor
from kannakku.limits import (RUPEES_PER_CALL, RUPEES_PER_CLIP, RUPEES_PER_COMMAND, RUPEES_PER_DICTATION, RUPEES_PER_DRAFT,
                              RUPEES_PER_LETTER, RUPEES_PER_PHOTO, RUPEES_PER_TRANSLATED_LETTER, Budget)
from kannakku.notebook import MAX_TEXT, load, take_turn
from kannakku.photo import MAX_QUESTIONS, instruction_in, language_of, questions_in, say_question
from kannakku.progress import load_progress
from kannakku.replies import ENGLISH, LANGUAGES, TAMIL, reply, service_error
from kannakku.tamil_words import SENTENCES
from kannakku.working import has_steps, take_steps, typed_lines

SPEECH_MODE = "codemix"  # writes "2x plus 5 equals 15", which our parser reads best
MAX_TYPED_QUESTIONS = 2000  # characters, from a teacher
SLOW = 0.8  # the speed after "slower", the same as in sound.js
MAX_SPOKEN_TEXT = 2500  # characters, the most Bulbul accepts
VISITOR_RUPEES_PER_HOUR = 60  # about 150 spoken lines. A whole class on one Wi-Fi counts as one visitor
EVERYONE_RUPEES_PER_DAY = 200
VISITOR_CALLS_PER_HOUR, EVERYONE_CALLS_PER_DAY = 2, 20  # to the help desk
VISITOR_NOTES_PER_HOUR, EVERYONE_NOTES_PER_DAY = 1, 2  # a voice note of one minute costs 40 rupees
NOTE_LIFETIME = 24 * 3600  # seconds in which a teacher can come back for a voice note

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
# On a host, visitors reach us through its proxies. Set this to how many there are, or everyone looks like one visitor.
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=int(os.getenv("TRUSTED_PROXIES", "0")), x_proto=0, x_host=0)
budget = Budget(VISITOR_RUPEES_PER_HOUR, EVERYONE_RUPEES_PER_DAY)
calls = Budget(VISITOR_CALLS_PER_HOUR * RUPEES_PER_CALL, EVERYONE_CALLS_PER_DAY * RUPEES_PER_CALL)  # apart, so calls never use up the students' part
notes = Budget(VISITOR_NOTES_PER_HOUR, EVERYONE_NOTES_PER_DAY)  # counts notes, not rupees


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
        return _problem("Please choose a language.", 400)
    try:
        notebook = load(json.loads(request.form.get("notebook", "")))
        choices = _load_choices(json.loads(request.form.get("choices", "[]")))
        progress = load_progress(json.loads(request.form.get("progress", "[]")))
        last = dialogue.load_topic(json.loads(request.form.get("topic", "null")), len(notebook["lines"]))
        work = homework.load_work(json.loads(request.form.get("homework", "[]")))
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
            if str(error) != reply("heard_nothing", ENGLISH):
                return _problem(service_error(str(error), language), 502, language)
            heard = ""  # nothing is broken. take_turn() asks again
    if heard is None:
        return _problem(reply("heard_nothing", language), 400, language)
    if homework.asks(tamil_maths.in_english(heard[:MAX_TEXT]) if language == TAMIL else heard) and not notebook["pending"]:
        page = homework.read_out(work)
        return jsonify(heard=heard, action="homework", notebook=notebook, say=tamil_maths.in_tamil(page) if language == TAMIL else page, slip=None, topic=last, error=None)
    if audio and "screen" in request.form:
        try:
            labels = json.loads(request.form.get("controls", "[]"))
        except (ValueError, RecursionError):
            labels = []
        intent = navigation.navigate(heard, request.form["screen"], labels if isinstance(labels, list) else [],
                                     lambda: _spend(RUPEES_PER_COMMAND))
        if intent:
            line = intent.removeprefix("dictate:")  # read back to the student. The page has all the other words
            say = [{"text": line, "language": language, "side": "centre"}] if line != intent and line.strip() else []
            return jsonify(action="navigate", intent=intent, say=say, error=None)
    if has_steps(heard, notebook):
        answer = take_steps(heard, _find_steps(audio, language) if audio else typed_lines(heard), notebook, language)
        if audio or answer["action"] == "add":
            return jsonify(**_with_homework(answer, language), error=None)
    answer = take_turn(heard, notebook, audio, _read_command, language, choices, progress, _read_move, _ask_question, last=last)
    return jsonify(**_with_homework(answer, language), error=None)


def _with_homework(answer: dict, language: str) -> dict:
    """Tell the page when a question is finished, so it keeps it for the teacher. The page says each tip once in a visit."""
    finished = answer["action"] in ("add", "edit") and homework.is_finished(answer["notebook"])
    tips = []
    if finished:
        tips.append(homework.ON_THE_PAGE)
    if answer["action"] == "help" and not answer["notebook"]["lines"] and answer["say"][-1]["text"] not in (higher.MENU, SENTENCES[higher.MENU]):
        tips.append(higher.MORE_MATHS)
    if language in (ENGLISH, TAMIL):  # nobody has checked the words in another language
        tips = [{"text": tip, "language": ENGLISH, "side": "centre", "hint": True} for tip in tips]
        answer["say"] += tamil_maths.in_tamil(tips) if language == TAMIL else tips
    return {**answer, "finished": finished}


@app.post("/api/photo")
def photo():
    """Find the questions in a photo of a textbook. The photo is not kept."""
    language = request.form.get("language")
    if language not in LANGUAGES or "photo" not in request.files:
        return _problem("Please send a photo.", 400)
    if limit := _spend(RUPEES_PER_PHOTO):
        return _problem(reply(f"limit_{limit}", language), 429, language)
    try:
        page = sarvam.read_page(request.files["photo"].read(), language)
    except sarvam.SarvamError as error:
        return _problem(service_error(str(error), language), 502, language)
    questions = questions_in(page)

    def say(name, **values):
        return {"text": reply(name, language, **values), "language": language, "side": "centre"}

    if not questions:
        return jsonify(questions=[], say=[say("no_questions")], error=None)
    spoken = [say("found", n=len(questions)) if len(questions) > 1 else say("found_one")]
    if instruction := instruction_in(page):
        spoken.append(_in_their_language(instruction, language))
    for number, question in enumerate(questions, 1):
        spoken += [say("photo_question", n=number),
                   {"text": say_question(question) + ".", "language": ENGLISH, "side": "centre"}]
    return jsonify(questions=questions, say=spoken, error=None)


@app.post("/api/questions")
def questions():
    """Which of a teacher's typed lines can we use? The page puts them in a link. This needs no Sarvam call."""
    body = request.get_json(silent=True)
    text = body.get("text") if isinstance(body, dict) else None
    if not isinstance(text, str) or len(text) > MAX_TYPED_QUESTIONS:
        return _problem("Please type fewer questions.", 400)
    return jsonify(questions=questions_in(text), say=[], error=None)


@app.post("/api/draft")
def draft():
    """Questions that an agent wrote for a teacher, and that our own checker could solve. The teacher reads them first."""
    body = request.get_json(silent=True)
    text = body.get("text") if isinstance(body, dict) else None
    if not isinstance(text, str) or not text.strip() or len(text) > drafts.MAX_REQUEST:
        return _problem("Please say in one short line what you need.", 400)
    if limit := _spend(RUPEES_PER_DRAFT):
        return _problem(reply(f"limit_{limit}", ENGLISH), 429)
    try:
        return jsonify(questions=drafts.draft(text), say=[], error=None)
    except sarvam.SarvamError as error:
        return _problem(str(error), 502)


@app.get("/api/helpdesk")
def has_help_desk():
    return jsonify(ready=helpdesk.agent() is not None)


@app.post("/api/helpdesk")
def call_help_desk():
    """The address of one call. The browser then talks to Sarvam directly."""
    if not helpdesk.agent():
        return _problem(helpdesk.UNAVAILABLE, 404)
    visitor = request.remote_addr or "unknown"
    if limit := calls.spend(visitor, RUPEES_PER_CALL):
        return _problem("The help desk has had all its calls for today. Please try tomorrow." if limit == "day"
                        else "That was many calls in one hour. Please try again later.", 429)
    try:
        return jsonify(address=helpdesk.call_address(), say=[])
    except sarvam.SarvamError as error:
        calls.spend(visitor, -RUPEES_PER_CALL)  # there was no call
        return _problem(str(error), 502)


@app.post("/api/voice-note")
def make_voice_note():
    """A teacher's recording in English, to be dubbed. It takes minutes, so the page gets a ticket and asks again."""
    language = request.form.get("language")
    if language not in LANGUAGES or language == ENGLISH or "sound" not in request.files:
        return _problem("Please choose a language and record your voice note.", 400)
    try:
        recording = dubbing.as_wav(request.files["sound"].read())
    except ValueError:
        return _problem("I didn't hear a voice note. Please record it again, for up to one minute.", 400)
    visitor = request.remote_addr or "unknown"
    if limit := notes.spend(visitor, 1):
        return _problem("The two voice notes for today are used up. Please try tomorrow." if limit == "day"
                        else "That was one voice note this hour. Please try again later.", 429)
    try:
        job = dubbing.prepare("voice note", recording, "audio/wav", language)
    except sarvam.SarvamError as error:
        notes.spend(visitor, -1)  # nothing was paid
        return _problem(str(error), 502)
    try:
        dubbing.start(job)
    except sarvam.SarvamError as error:
        return _problem(str(error), 502)  # it may have started, so it still counts
    return jsonify(note=_tickets().dumps([job, language]), error=None)


@app.post("/api/voice-note/look")
def look_at_voice_note():
    body = request.get_json(silent=True)
    try:
        job, language = _tickets().loads(body.get("note") if isinstance(body, dict) else "", max_age=NOTE_LIFETIME)
    except (BadData, TypeError):
        return _problem("That voice note is not here any more.", 404)
    try:
        found = dubbing.look(job)
        if found["state"] != "done":
            return jsonify(**found, error=None)
        sound = base64.b64encode(dubbing.as_mp3(dubbing.download(found["audio"]))).decode()
        return jsonify(state="done", language=language, sound=sound, words=dubbing.words_in(dubbing.download(found["srt"])), error=None)
    except sarvam.SarvamError as error:
        return _problem(str(error), 502)


def _tickets() -> URLSafeTimedSerializer:
    """Signed with our key, so a restart does not lose a note that is already paid, and nobody can look at another job."""
    return URLSafeTimedSerializer(sarvam.api_key(), salt="voice-note")


@app.post("/api/speak")
def speak():
    """Turn one of our replies into sound."""
    body = request.get_json(silent=True)
    text, language = (body.get("text"), body.get("language")) if isinstance(body, dict) else (None, None)
    if language not in LANGUAGES:
        return _problem("Please choose a language.", 400)
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_SPOKEN_TEXT:
        return _problem("There is nothing to say, or it is too long.", 400)
    if limit := _spend(len(text) * RUPEES_PER_LETTER):
        return _problem(reply(f"limit_{limit}", language), 429, language)
    try:
        # On a Tamil page, one voice says everything, also the equations, which are in English
        speaker = [sarvam.VOICES[TAMIL]] if language == ENGLISH and body.get("reader") == TAMIL else []
        return Response(sarvam.speak(text, language, SLOW if body.get("slow") is True else 1.0, *speaker), mimetype="audio/wav")
    except sarvam.SarvamError as error:
        return _problem(service_error(str(error), language), 502, language)


@app.errorhandler(413)
def too_big(_):
    return _problem("That is too big to send.", 413)


def _load_choices(choices) -> list[str]:
    """The questions from the last photo, sent back by the browser. Raises ValueError."""
    if not isinstance(choices, list) or len(choices) > MAX_QUESTIONS or \
            not all(isinstance(text, str) and len(text) <= MAX_TEXT for text in choices):
        raise ValueError("bad choices")
    return choices


def _in_their_language(printed: str, language: str) -> dict:
    """The printed words, translated for the student. If that fails, the words as they are printed."""
    source = language_of(printed)
    if source == language or {source, language} == {"hi-IN", "mr-IN"}:  # these two share a script
        return {"text": printed, "language": language, "side": "centre"}
    if not _spend(len(printed) * RUPEES_PER_TRANSLATED_LETTER):
        try:
            translated = sarvam.translate(printed, source, language)
            if _numbers(translated) == _numbers(printed):  # "Solve any 3" must never become "solve any 1"
                return {"text": translated, "language": language, "side": "centre"}
        except sarvam.SarvamError:
            pass  # the printed words are still useful
    return {"text": printed, "language": source, "side": "centre"}


def _numbers(text: str) -> list[int]:
    return sorted(int(number) for number in re.findall(r"\d+", text))


def _ask_question(turn):
    if refusal := tutor.blocked(turn):
        return refusal
    if len(turn.tokens) < 2 or _spend(RUPEES_PER_COMMAND):
        return False
    try:
        if tutor.composing(turn.text) and len(turn.tokens) >= 3:
            return tutor.route(turn)
        if sarvam.asks_about_maths(turn.text):
            return not _spend(RUPEES_PER_COMMAND) and conversation.respond(turn)
        if len(turn.tokens) >= 3 and not _spend(RUPEES_PER_COMMAND):
            return tutor.route(turn)
        return False
    except sarvam.SarvamError:
        return False


def _find_steps(audio: bytes, language: str) -> str:
    """Several steps in one clip, each on its own line. If that fails, the student hears "I didn't get that"."""
    if _spend(RUPEES_PER_DICTATION):
        return ""
    try:
        return sarvam.dictate_steps(audio, language)
    except sarvam.SarvamError:
        return ""


def _read_command(heard: str, line_count: int) -> dict | None:
    """Ask the AI what an unusual command means. If that fails, we just say we didn't get it."""
    if _spend(RUPEES_PER_COMMAND):
        return None
    try:
        return sarvam.read_command(heard, line_count)
    except sarvam.SarvamError:
        return None


def _read_move(heard: str) -> str | None:
    """Ask the AI which step the student describes. Our own code knows which step they did."""
    if _spend(RUPEES_PER_COMMAND):
        return None
    try:
        return sarvam.choose_move(heard)
    except sarvam.SarvamError:
        return None


def _spend(rupees: float) -> str | None:
    return budget.spend(request.remote_addr or "unknown", rupees)


def _problem(message: str, status: int, language: str = ENGLISH):
    """A short message to show and speak. No notebook is sent, so the browser keeps the one it has."""
    return jsonify(error=message, say=[{"text": message, "language": language, "side": "centre"}]), status


if __name__ == "__main__":
    app.run()

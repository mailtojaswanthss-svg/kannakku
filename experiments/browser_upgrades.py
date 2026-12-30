"""Hands-free, the guided camera, "my progress" and the teacher's link, in real Chrome with a made-up Sarvam.

It costs nothing. Each check has its own Chrome, because Chrome gets its made-up microphone when it starts.
They run at the same time and take about a minute. It needs ffmpeg, and the same setup as browser_smoke.py:
    python -m experiments.browser_upgrades
"""
import base64
import json
import logging
import os
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import wave
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

from app import app
from experiments.browser_smoke import short_silence
from experiments.page_voice import VOICE, sentences
from kannakku import helpdesk
from kannakku.sarvam import SarvamError

RATE = 48000
SPOKEN = "I didn't get that."  # a short recording of our own, for the made-up microphone. The words do not matter
NOTHING_HEARD = SarvamError("I didn't hear anything. Please say it again.")
BROKEN = SarvamError("The service is unavailable. Please try again later.")
PHONE = {"viewport": {"width": 390, "height": 844}, "has_touch": True, "is_mobile": True}
WATCH = """() => {
    window.seen = []; // [state, is a microphone open?]
    const isOpen = (stream) => Boolean(stream) && stream.getTracks().some((track) => track.readyState === 'live');
    new MutationObserver(() => seen.push([state, isOpen(recorder?.stream)]))
        .observe(document.body, { attributeFilter: ['data-state'] });
}"""


def microphone(folder, pieces, fan) -> list[str]:
    """Chrome hears this each time the microphone opens. A number is a pause in seconds, and "talk" is a voice.
    fan is how loud a made-up ceiling fan is, all the time. 0.06 is a loud one."""
    if not pieces:
        return []
    file = Path(folder) / "microphone.wav"
    trim = "silenceremove=start_periods=1:start_threshold=-45dB,areverse"  # so the pauses are as long as we say
    talk = subprocess.run(["ffmpeg", "-v", "error", "-i", str(VOICE / sentences()["en-IN", SPOKEN]), "-af", f"{trim},{trim}",
                           "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"], capture_output=True, check=True).stdout
    with wave.open(str(file), "wb") as sound:
        sound.setparams((1, 2, RATE, 0, "NONE", ""))
        for piece in pieces:
            sound.writeframes(talk if piece == "talk" else bytes(2 * int(RATE * piece)))
    if fan:
        quiet, file = file, file.with_name("fan.wav")
        noise = f"anoisesrc=color=brown:sample_rate={RATE}:seed=7,volume={fan * 2.2}[noise];sine=frequency=100:sample_rate={RATE},volume={fan * 3}[hum]"
        subprocess.run(["ffmpeg", "-v", "error", "-i", str(quiet), "-filter_complex",
                        f"{noise};[0][noise][hum]amix=inputs=3:normalize=0:duration=first", str(file)], check=True)
    return [f"--use-file-for-fake-audio-capture={file}%noloop"]


def seconds(clip) -> float:
    """How long is a clip that the page sent?"""
    samples = subprocess.run(["ffmpeg", "-v", "error", "-i", "-", "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"],
                             input=clip.args[0], capture_output=True, check=True).stdout
    return len(samples) / 2 / RATE


@contextmanager
def opened(heard=(), read=(), mic=(), fan=0.0, voice=True, **options):
    """The app in its own Chrome. heard and read are what the made-up Sarvam returns, one for each clip or photo.
    mic and fan are for microphone(). voice=False skips the replies, so a check that does not need them is quick."""
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    start_at = options.pop("start_at", "/?notebook")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder, \
            patch("requests.sessions.Session.request", side_effect=AssertionError("Unexpected external HTTP in browser check")), \
            patch("app.sarvam.transcribe", side_effect=list(heard)) as clips, \
            patch("app.sarvam.speak", side_effect=short_silence), \
            patch("app.sarvam.read_command", return_value=None), \
            patch("app.sarvam.read_page", side_effect=list(read)) as photos, \
            make_server("127.0.0.1", 0, app, threaded=True) as server, sync_playwright() as pw:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(channel="chrome", args=["--use-fake-device-for-media-stream", *microphone(folder, mic, fan)])
        page = browser.new_page(permissions=["microphone", "camera"], locale="en-IN", bypass_csp=True, **options)
        page.set_default_timeout(40000)
        failures = []
        page.on("pageerror", lambda error: failures.append(str(error)))
        page.goto(f"http://127.0.0.1:{server.server_port}{start_at}")
        page.evaluate(WATCH)
        if not voice:
            page.evaluate("sound.play = async () => 'done'")
        yield page, clips, photos
        assert not failures, failures
        browser.close()
        server.shutdown()


def wait_until(page, state):
    page.wait_for_function(f"state === '{state}'")


def stays_ready(page):
    """Hands-free is over: the microphone does not open again by itself."""
    wait_until(page, "ready")
    page.wait_for_timeout(1500)
    assert page.evaluate("state === 'ready' && !going && !awake && !recorder.stream.getTracks().some((t) => t.readyState === 'live')")


def reply(page):
    return page.locator("#reply").inner_text()


def a_new_student_hears_what_to_say_first():
    with opened(["2x plus 5 equals 15", "2x = 20", "2x = 22"], mic=(4, "talk", 60)) as (page, clips, _):
        page.evaluate("""() => { window.heard = []; const play = sound.play;
            sound.play = (parts, ...rest) => { heard.push(parts.map((part) => part.text).join(" ")); return play(parts, ...rest) } }""")
        page.click("#talk")  # a mouse, so the line ends by itself
        wait_until(page, "listening")
        assert page.evaluate("heard.length === 1 && heard[0] === FIRST_TALK && introduced")
        page.wait_for_function("notebook.lines.length === 1")  # nobody pressed anything
        wait_until(page, "ready")
        assert clips.call_count == 1 and page.evaluate("heard.length === 2 && heard[1].endsWith('Now say your first step.')")
        for _ in range(2):  # with the keyboard, only a second press ends it
            page.focus("#talk")
            page.keyboard.press("Space")
            wait_until(page, "listening")
            assert not page.evaluate("stopsByItself")
            page.wait_for_timeout(500)
            page.keyboard.press("Space")
            page.wait_for_function("state === 'thinking' || state === 'speaking'")
            wait_until(page, "ready")
        third, fourth = page.evaluate("heard.slice(2)")  # it explains nothing twice
        assert "To hear where to look, say, why." in third and "Check line 3" in fourth and "To hear" not in fourth, (third, fourth)
        assert not page.evaluate("heard.slice(1).includes(FIRST_TALK)")


def a_press_skips_the_first_sentence():
    with opened(["x = 5"], mic=(60,)) as (page, _, __):
        page.evaluate("() => { sound.play = () => new Promise((resolve) => { sound.stop = () => resolve('stopped') }) }")
        page.click("#talk")
        wait_until(page, "speaking")
        page.click("#talk")
        wait_until(page, "listening")
        page.keyboard.press("Escape")
        stays_ready(page)


def a_pause_inside_a_line_does_not_end_it():
    with opened(["2x plus 5 equals 15", "stop"], mic=(0.3, "talk", 2.4, "talk", 60), fan=0.025) as (page, clips, _):
        page.click("#hands-free")
        page.locator("#lines li").first.wait_for()
        page.wait_for_function("seen.filter(([name]) => name === 'listening').length === 2")  # nobody pressed anything
        page.wait_for_function("notebook.lines.length === 1 && !going")  # "stop" was said
        stays_ready(page)
        assert clips.call_count == 2 and "stopped listening" in reply(page)
        assert 7 < seconds(clips.call_args_list[0]) < 10  # both halves, and then the quiet that ends a line
        assert not page.evaluate("seen.some(([name, isOpen]) => isOpen && (name === 'speaking' || name === 'thinking'))")


def somebody_who_thinks_first_is_not_cut_off():
    with opened(["2x plus 5 equals 15"], mic=(24, "talk", 2, "talk", 60)) as (page, clips, _):
        page.click("#hands-free")
        page.locator("#lines li").first.wait_for()
        assert clips.call_count == 1 and 6 < seconds(clips.call_args) < 16  # not the 24 seconds before it
        page.keyboard.press("Escape")
        stays_ready(page)


def silence_is_never_sent():
    with opened(mic=(60,), fan=0.06) as (page, clips, _):
        page.click("#hands-free")
        wait_until(page, "listening")
        page.click("#talk")  # it shows "Stop", so it stops
        stays_ready(page)
        page.click("#talk")
        wait_until(page, "listening")
        page.click("[data-say='give me a question']")  # the other buttons work while the microphone is open
        page.locator("#lines li").first.wait_for()
        wait_until(page, "listening")
        page.keyboard.press("Escape")
        stays_ready(page)
        page.click("#talk")
        wait_until(page, "listening")
        page.focus("#typed")
        stays_ready(page)
        page.click("#talk")
        wait_until(page, "listening")
        page.wait_for_function("document.getElementById('reply').textContent.includes('stopped listening')")  # 28 seconds
        stays_ready(page)
        assert clips.call_count == 0


def it_does_not_go_on_after_a_problem():
    # Allow the listening cue and Chrome audio setup to finish before the short test phrase.
    with opened([NOTHING_HEARD, BROKEN, "blah", "blah", "blah"], mic=(1.2, "talk", 60), voice=False) as (page, clips, _):
        page.click("#hands-free")
        page.wait_for_function("document.getElementById('reply').textContent.includes('unavailable')")
        stays_ready(page)
        assert "stopped listening" in reply(page)
        assert clips.call_count == 2  # after "I didn't hear anything. Please say it again." it did listen again
        page.click("#talk")
        page.wait_for_function("document.getElementById('reply').textContent.includes('stopped listening')")
        stays_ready(page)
        assert clips.call_count == 5  # three turns that it did not understand, and no more


def only_with_our_own_voice():
    with opened(["2x plus 5 equals 15"], mic=(0.2, "talk", 60)) as (page, clips, _):
        page.click("#hands-free")
        wait_until(page, "listening")
        page.evaluate("""() => { Object.defineProperty(document, 'hidden', { value: true, configurable: true });
            document.dispatchEvent(new Event('visibilitychange')); delete document.hidden; }""")  # another app is in front
        stays_ready(page)
        page.evaluate("sound.measure = () => false")  # a browser that can't tell how loud it is
        page.click("#talk")
        page.wait_for_function("document.getElementById('reply').textContent.includes('in this browser')")
        stays_ready(page)
        assert page.get_attribute("#hands-free", "aria-pressed") == "false" and clips.call_count == 0
        page.click("#open-settings-drawer")
        page.click("#voice label:has([value=reader])")
        assert page.locator("#hands-free").is_hidden() and page.locator("#no-hands-free").is_visible()
        page.click("#voice label:has([value=kannakku])")
        page.click("#close-settings-drawer")
        page.click("#hands-free")  # off, and it was saved
        wait_until(page, "ready")


def the_camera_takes_the_photo():
    with opened(read=["", "(1) 3x = 12\n(2) x + 1/2 = 6", "", "", ""], **PHONE) as (page, _, photos):
        is_closed = "$('view').srcObject === null && $('view').hidden && state === 'ready'"
        page.click("#more-tools > summary")
        page.click("#guide")
        page.locator("#view").wait_for()
        page.locator("#options button").nth(1).wait_for()  # the first photo had no question
        page.wait_for_function(is_closed)
        assert photos.call_count == 2 and photos.call_args.args[0].startswith(b"\xff\xd8\xff")
        page.click("#guide")
        page.wait_for_function("document.getElementById('reply').textContent.includes('three photos')")
        page.wait_for_function(is_closed)
        assert photos.call_count == 5 and page.evaluate("document.activeElement.id") == "take-photo"
        page.click("#guide")
        page.wait_for_function("$('view').srcObject !== null && state === 'starting'")
        page.keyboard.press("Escape")
        page.wait_for_function(is_closed)
        page.evaluate("""() => { navigator.mediaDevices.getUserMedia = async () => {
            throw new DOMException('Denied', 'NotAllowedError')
        } }""")
        page.click("#guide")
        page.wait_for_function("document.getElementById('reply').textContent.includes(\"can't use the camera\")")
        page.wait_for_function(is_closed)
        assert photos.call_count == 5


def the_teacher_sends_a_link():
    with opened(viewport={"width": 1280, "height": 800}) as (page, _, __):
        page.click(".header-links a[href='#teachers']")
        page.fill("#questions", "Q1. 2x + 5 = 15 (2 marks)\nhello\n3*(x - 4) = 18")
        page.click("#make-link button")
        page.locator("#send-link").wait_for()
        assert "only" in page.locator("#link-status").inner_text() and page.locator("#link-questions li").count() == 2
        page.evaluate("() => { navigator.share = async (data) => { window.shared = data.url } }")
        page.click("#send-link")
        link = page.evaluate("shared")
        assert "*" not in link

        student = page.context.browser.new_page()
        student.goto(link)
        assert student.locator("#options button").all_inner_texts() == ["Question 1: 2x + 5 = 15", "Question 2: 3*(x - 4) = 18"]
        student.wait_for_function("document.getElementById('announcer').textContent.includes('Your teacher')")
        student.locator("#options button").nth(1).click()
        student.wait_for_function("notebook.lines.length === 1 && state === 'ready'")
        student.goto(link.split("#")[0] + "#q=" + "Call+me+now%0A%3Cb%3E%3D1")  # not a question
        student.reload()
        assert student.locator("#options").is_hidden() and "Call" not in student.get_by_role("main").inner_text()


def the_agent_writes_for_the_teacher():
    with opened(viewport={"width": 1280, "height": 800}) as (page, _, __), \
            patch("app.drafts.ask", side_effect=[(["2x + 3 = x + 7", "The answer is x = 4", "x = 4"], {}), ([], {}), BROKEN]) as agent, \
            patch("app.drafts._classify", side_effect=BROKEN) as backup:
        page.click(".header-links a[href='#teachers']")
        page.fill("#questions", "3x = 12")
        for wanted, said in [("easy ones", "in the box"), ("solve it", "couldn't get questions"), ("more", "unavailable")]:
            page.fill("#wanted", wanted)
            page.press("#wanted", "Enter")
            page.wait_for_function("said => $('link-status').textContent.includes(said)", arg=said)
            assert page.input_value("#questions") == "3x = 12\n2x + 3 = x + 7"  # the teacher's own line stays, and no answer comes in
        assert agent.call_count == 3 and not page.evaluate("notebook.lines.length")
        backup.assert_called_once()
        page.click("#make-link button")
        page.locator("#send-link").wait_for()
        assert page.locator("#link-questions li").count() == 2
        page.select_option("#language", "ta-IN")
        assert page.locator("#ask-questions").is_hidden()


def the_help_desk_is_a_call_of_its_own():
    address, calls = f"wss://{helpdesk.HOST}/call?token=1", []

    def sarvam_answers(socket):
        got = []
        calls.append((socket, got))

        def heard(text):
            message = json.loads(text)
            got.append(message)
            if message["type"] == "client.action.interaction_start":
                socket.send(json.dumps({"type": "server.action.interaction_connected", "interaction_id": "1"}))
                socket.send(json.dumps({"type": "server.system.ping", "event_id": "7"}))
                sound = base64.b64encode(bytes(2 * 16000 * 2)).decode()  # 2 seconds
                socket.send(json.dumps({"type": "server.media.audio_chunk", "audio_base64": sound}))

        socket.on_message(heard)

    with patch.dict(os.environ, HELPDESK_AGENT="o/w/a", VOICE_AGENTS_API_KEY="test"), patch("app.helpdesk.call_address", return_value=address) as asked, \
            patch("app.calls.spend", side_effect=[None] * 6 + ["day"]), \
            opened(viewport={"width": 1280, "height": 800}, start_at="/") as (page, _, __):
        page.route_web_socket(f"wss://{helpdesk.HOST}/**", sarvam_answers)
        page.evaluate("""() => { const real = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices); window.streams = [];
            navigator.mediaDevices.getUserMedia = async (wish) => { const stream = await real(wish); streams.push(stream); return stream; }; }""")
        open_microphones = "streams.filter((stream) => stream.getTracks().some((track) => track.readyState === 'live')).length"
        page.click("#example")
        page.wait_for_function("state === 'speaking'")
        page.click(".header-links a[href='#teachers']")
        page.locator("#help-desk").wait_for()
        assert page.evaluate("state") == "ready"  # Kannakku stopped talking
        assert asked.call_count == 0  # opening the page costs nothing

        def start():
            page.click("#call")
            page.wait_for_function("$('call').textContent === 'End the call' && $('call-status').textContent === ''")
            page.wait_for_timeout(400)
            assert page.evaluate(open_microphones) == 1
            return calls[-1]

        socket, got = start()
        kinds = {message["type"] for message in got}
        assert {"client.system.pong", "client.media.audio_chunk"} <= kinds
        piece = next(message for message in got if message["type"] == "client.media.audio_chunk")
        assert len(base64.b64decode(piece["audio_base64"])) == 960 and piece["sample_rate"] == 16000
        socket.send(json.dumps({"type": "server.action.interaction_end"}))  # it hangs up, and we hear its last words
        page.wait_for_function(f"{open_microphones} === 0")
        assert page.inner_text("#call") == "End the call"
        page.wait_for_function("$('call').textContent === 'Talk to the help desk'", timeout=5000)

        for stop in (lambda: page.click("#call"), lambda: page.keyboard.press("Escape"), lambda: page.click(".brand"), lambda: page.click("#talk")):
            page.click(".header-links a[href='#teachers']")
            start()
            stop()
            page.wait_for_function("$('call-status').textContent === 'The call has ended.'")
        wait_until(page, "listening")
        page.click(".header-links a[href='#teachers']")
        assert page.evaluate(open_microphones) == 1  # only the notebook's
        start()  # and the other way: a call closes the notebook's microphone
        assert page.evaluate("state") == "ready"
        page.select_option("#language", "ta-IN")
        assert page.locator("#help-desk").is_hidden() and page.evaluate(open_microphones) == 0
        page.select_option("#language", "en-IN")
        page.click("#call")
        page.wait_for_function("$('call-status').textContent.includes('tomorrow')")
        assert page.evaluate(open_microphones) == 0


def the_teacher_gets_a_voice_note():
    sound = (VOICE / sentences()["en-IN", SPOKEN]).read_bytes()
    looks = [{"state": "working", "progress": 10}, {"state": "done", "audio": "a", "srt": "s"}]
    with patch.dict(os.environ, SARVAM_API_KEY="test"), patch("app.notes.spend", return_value=None) as paid, patch("app.dubbing.prepare", return_value="dub_1") as sent, \
            patch("app.dubbing.start"), patch("app.dubbing.look", side_effect=looks), patch("app.dubbing.download", return_value="1\n0 --> 1\nவணக்கம்".encode()), \
            patch("app.dubbing.as_mp3", return_value=sound), opened(mic=("talk", 60), viewport={"width": 390, "height": 844}) as (page, _, __):
        page.click(".header-links a[href='#teachers']")
        name = page.inner_text("#record-note")
        page.click("#record-note")
        page.wait_for_function("$('record-note').classList.contains('strong')")
        page.wait_for_timeout(2500)
        assert page.inner_text("#record-note") == name and page.inner_text("#note-status") == ""  # nothing talks into the microphone
        page.click("#talk")  # the notebook comes first, and this recording is gone
        wait_until(page, "listening")
        page.keyboard.press("Escape")
        page.click(".header-links a[href='#teachers']")
        page.wait_for_function("$('note-status').textContent.includes('not kept')")
        assert page.locator("#make-note").is_hidden()
        page.click("#record-note")
        page.wait_for_function("$('record-note').classList.contains('strong')")
        page.wait_for_timeout(2500)
        page.click("#record-note")
        page.locator("#make-note").wait_for()
        assert not paid.called  # until they press the next button
        page.select_option("#note-language", "hi-IN")
        page.click("#make-note")
        page.wait_for_function("sessionStorage['voice-note']")
        name, recording, kind, language = sent.call_args.args
        assert 2 < len(recording) / 32000 < 4 and recording[:4] == b"RIFF" and language == "hi-IN" and paid.call_count == 1
        page.reload()  # the note is paid, so it must come back
        page.locator("#note").wait_for()
        assert page.inner_text("#note-words") == "வணக்கம்" and page.get_attribute("#note-words", "lang") == "hi-IN"
        assert page.evaluate("$('note-sound').paused && !sessionStorage['voice-note'] && $('save-note').href === $('note-sound').src && !notebook.lines.length")
        page.evaluate("() => $('note-sound').play()")
        page.wait_for_function("$('note-sound').currentTime > 0")
        page.click("#talk")
        wait_until(page, "listening")
        assert page.evaluate("$('note-sound').paused && document.documentElement.scrollWidth <= innerWidth")
        page.keyboard.press("Escape")
        page.select_option("#language", "ta-IN")
        assert page.locator("#voice-note").is_hidden()


def the_tamil_demo_plays_alone():
    with opened(["stop"], viewport={"width": 1280, "height": 800}, start_at="/") as (page, _, __):
        plays = "!$('demo-tamil').paused && $('demo-tamil').currentTime > 0"
        page.click("#example")
        page.wait_for_function("state === 'speaking'")
        page.evaluate("openFolds($('demo-tamil'))")
        page.focus("#demo-tamil")
        page.keyboard.press("Space")  # the browser's own player
        page.wait_for_function(plays)
        page.wait_for_timeout(1500)
        assert page.evaluate(f"state === 'ready' && {plays}")  # the example has stopped, and does not come back
        page.keyboard.press("Escape")
        assert page.evaluate("$('demo-tamil').paused")
        page.evaluate("() => $('demo-tamil').play()")
        page.click("#talk")
        page.wait_for_function("state === 'listening'")
        assert page.evaluate("$('demo-tamil').paused")
        page.evaluate("() => $('demo-tamil').play()")  # and the other way: playing closes the microphone
        page.wait_for_function("state === 'ready' && !recorder.stream.getTracks().some((track) => track.readyState === 'live')")
        assert page.get_by_label("The demo in Tamil. Dubbed by Sarvam.").count() == 1


def talk_covers_no_button_on_a_phone():
    for width, height in ((375, 812), (375, 667), (360, 640), (768, 1024)):
        with opened(viewport={"width": width, "height": height}, start_at="/") as (page, _, __):
            for code in ("en-IN", "ta-IN", "ml-IN"):  # Malayalam has the longest words
                page.select_option("#language", code)
                page.evaluate("document.fonts.ready")
                for selector in ("#example", "#open-notebook", "#hear-tamil"):
                    page.locator(selector).focus()
                    page.wait_for_function("""selector => {
                      const button = document.querySelector(selector).getBoundingClientRect();
                      const dock = document.querySelector('.bar').getBoundingClientRect();
                      const covered = button.left < dock.right && button.right > dock.left &&
                        button.top < dock.bottom && button.bottom > dock.top;
                      return button.height > 0 && button.top >= 0 && button.bottom <= innerHeight && !covered;
                    }""", arg=selector)


def the_home_page_starts_with_the_example():
    with opened(voice=False, start_at="/") as (page, _, __):
        strong = "[...document.querySelectorAll('.hero .starts .strong')].filter((button) => !button.hidden).map((button) => button.id).join()"
        assert page.evaluate(strong) == "example"
        for code in page.evaluate("LANGUAGES"):
            page.select_option("#language", code)
            assert page.locator("#example-note").is_visible() and "45" in page.locator("#example-note").inner_text(), code
        page.select_option("#language", "en-IN")
        page.focus("#hear-tamil")
        page.keyboard.press("Enter")
        page.wait_for_function("!$('demo-tamil').paused && $('demo-tamil').currentTime > 0 && $('hear-tamil').getAttribute('aria-label') === 'Stop'")
        page.keyboard.press("Enter")
        page.wait_for_function("$('demo-tamil').paused && $('hear-tamil').getAttribute('aria-label') === 'Hear it in Tamil'")
        page.keyboard.press("Enter")
        page.wait_for_function("!$('demo-tamil').paused")
        page.keyboard.press("Escape")
        page.wait_for_function("$('demo-tamil').paused")
        page.click("#open-notebook")
        type_line(page, "2x + 5 = 15")
        page.click(".brand")  # they have work now, so the example is away and their own notebook is the main button
        assert page.evaluate(strong) == "open-notebook"
        assert page.locator("#example").is_hidden() and page.locator("#example-note").is_hidden()


def three_tools_and_the_rest_under_more():
    with opened(voice=False) as (page, _, __):
        shown = "[...document.querySelectorAll('#more button, #more summary')].filter((one) => one.checkVisibility()).map((one) => one.textContent.trim())"
        assert page.evaluate(shown) == ["Hands-free", "Teach me", "Give me a question", "More"]
        page.focus("#get-question")
        page.keyboard.press("Tab")
        assert page.evaluate("document.activeElement.parentElement.id") == "more-tools"
        page.keyboard.press("Enter")
        page.keyboard.press("Tab")
        assert page.evaluate("$('more-tools').open && document.activeElement.id === 'progress'")
        page.keyboard.press("Shift+Tab")
        page.keyboard.press("Space")
        assert not page.evaluate("$('more-tools').open") and page.evaluate("state") == "ready"  # Space on More is never the Talk key
        page.evaluate("location.hash = 'demo-tamil'")  # a link from All tools opens what is folded
        page.wait_for_function("$('more-tools').open && $('extra-help').open && document.activeElement.id === 'demo-tamil'")
        for code in page.evaluate("LANGUAGES"):
            page.select_option("#language", code)
            name = page.evaluate("[document.querySelector('#more-tools > summary').textContent, words('more')]")
            assert name[0] == name[1] and name[0], code


def why_shows_only_beside_a_line_to_check():
    with opened(voice=False) as (page, _, __):
        why = page.locator("#options [data-say='why']")
        for line, shows in (("2x + 5 = 15", 0), ("2x = 20", 1), ("tell me the answer", 0), ("check", 1), ("help", 0), ("read line 2", 1), ("edit line 2. 2x = 10", 0), ("is x 5", 0)):
            type_line(page, line)
            assert why.count() == shows, line
        type_line(page, "edit line 2. 2x = 20")
        page.reload()
        assert why.count() == 1
        type_line(page, "why")
        page.reload()
        assert why.count() == 0


def type_line(page, line):
    with page.expect_response("**/api/turn"):
        page.fill("#typed", line)
        page.press("#typed", "Enter")
    wait_until(page, "ready")


def the_example_needs_no_live_voice():
    with opened(start_at="/") as (page, _, __):
        live = []
        page.on("request", lambda request: live.append(request.post_data) if request.url.endswith("/api/speak") else None)
        page.click("#example")
        page.wait_for_function("state === 'speaking' && $('reply').textContent.includes('“Why?”')", timeout=60000)
        page.keyboard.press("Escape")  # the student's voice stops too, and the example does not go on by itself
        page.wait_for_timeout(1500)
        assert page.evaluate("state === 'ready' && notebook.lines[1].status === 'check'")
        for left in (1, 0):
            page.click("[data-say=undo]")
            page.wait_for_function(f"state === 'ready' && notebook.lines.length === {left}")
        page.locator(".brand").click()  # the introduction's example belongs to Home
        page.click("#example")
        page.wait_for_function("state === 'ready' && notebook.pending", timeout=60000)
        assert page.evaluate("notebook.lines.map((line) => line.status).join()") == "start,ok" and "Did you mean" in reply(page)
        page.click("#options button:nth-child(2)")  # no microphone and no typing
        page.wait_for_function("state === 'ready' && !notebook.pending")
        assert page.locator("#lines li").count() == 1 and "New question. Line 1." in reply(page)
        assert not live, live
        page.click("[data-say=undo]")
        page.wait_for_function("state === 'ready' && notebook.lines.length === 2")
        for line in ("5x + 3 = 2x + 24", "3x = 27", "why?"):  # their own question, right after ours
            page.fill("#typed", line)
            page.press("#typed", "Enter")
            page.wait_for_function("state === 'ready' && $('typed').value === ''")
        assert page.locator("#lines li").count() == 2 and "Look at the 3." in reply(page), reply(page)


def a_stuck_student_gets_help():
    with opened() as (page, _, __):
        def say(words):
            page.fill("#typed", words)
            page.press("#typed", "Enter")
            page.wait_for_function("state === 'ready' && $('typed').value === ''")

        page.evaluate("""() => { window.speeds = []; window.asked = [];
            const play = HTMLMediaElement.prototype.play;
            HTMLMediaElement.prototype.play = function () { speeds.push([this.playbackRate, this.preservesPitch]); return play.call(this); };
            const get = window.fetch;
            window.fetch = (url, options) => { if (url === '/api/speak') asked.push(JSON.parse(options.body).slow); return get(url, options); } }""")
        for line in ("2x + 7 = 19", "2x = 12", "slower"):
            say(line)
        assert page.evaluate("slow && document.querySelector('[name=slow]').checked")
        say("why?")
        say("say it another way")  # the page sends back what was explained
        assert "level scale" in reply(page) and page.evaluate("!localStorage.kannakku.includes('times')")
        page.click("#notebook [data-say=\"I'm stuck\"]")
        page.wait_for_function("state === 'ready' && notebook.example")
        assert "It is not your question" in reply(page) and page.evaluate("speeds.length && speeds.every(([rate, pitch]) => rate === 0.8 && pitch)")
        assert page.evaluate("!asked.length || asked.at(-1) === true")
        page.click("#options [data-say=next]")
        page.wait_for_function("state === 'ready' && !notebook.example")
        assert "end of the example" in reply(page) and page.locator("#lines li").count() == 2
        page.reload()
        assert page.evaluate("slow")  # it is saved


def each_part_lights_up_as_it_is_read():
    with opened() as (page, _, __):
        page.evaluate("""() => { window.lit = [];
            sound.play = async (parts, isQuestion, onPart) => {
              lit = parts.map((part, index) => { onPart(index); return [$("reply").querySelector(".lit")?.textContent, $("lines").querySelector(".now")?.textContent]; });
              return "done"; }; }""")

        def say(words):
            page.fill("#typed", words)
            page.press("#typed", "Enter")
            page.wait_for_function("state === 'ready' && $('typed').value === ''")
            return page.evaluate(r"""[lit, Array.from($('lines').children).map(row =>
              `${row.querySelector('.left').textContent}=${row.querySelector('.right').textContent}`.replace(/\s/g, '')),
              document.querySelectorAll('.now, .lit').length]""")

        nothing = [None, None]
        lit, shown, left_over = say("2x + 7 = 19")
        assert lit == [nothing, ["2 x plus 7", "2x + 7"], ["equals", "="], ["19.", "19"], nothing] and shown == ["2x+7=19"] and not left_over
        assert say("2x = 12")[0][-1] == nothing  # "Matches line 1." is not part of the equation
        for side, words, maths in (("left", "2 x plus 7.", "2x + 7"), ("right", "19.", "19")):  # only the side they asked for
            assert say(f"read the {side} side of line 1")[0] == [nothing, [words, maths]]
        assert len(say("what changed")[0]) == 3
        say("x plus 1 by 2 equals 3")  # a question that is open must not stop the page
        assert say("read the left side")[0][1][0] == "2 x." and page.evaluate("notebook.pending !== null")
        say("no")
        lit, shown, left_over = say("I'm stuck")
        assert page.evaluate("notebook.example.question !== null")
        # A separate example is read; the learner's rendered lines remain unchanged and dark.
        assert shown == ["2x+7=19", "2x=12"] and not left_over
        assert [line for _, line in lit] == [None] * len(lit) and [bool(words) for words, _ in lit] == [False, True, True, True, False]
        assert say("no")[1][-1] == "2x=12"  # back to their own line


def they_explain_their_step():
    with opened(voice=False) as (page, _, __), patch("app.sarvam.choose_move", side_effect=["divide", "subtract"]) as asked:
        def say(words):
            page.fill("#typed", words)
            page.press("#typed", "Enter")
            page.wait_for_function("state === 'ready' && $('typed').value === ''")

        say("2x + 5 = 15")
        say("2x = 10")
        for ending in ("no", None):
            page.click("[data-say='let me explain']")
            page.wait_for_function("state === 'ready' && notebook.explain")
            assert reply(page).startswith("What did you do")
            if ending:
                page.click("#options [data-say=no]")  # it only closes the question
                page.wait_for_function("state === 'ready' && !notebook.explain")
        say("I divided")
        assert "does not fit your step" in reply(page) and "Line 2. 2 x equals 10." in reply(page)
        say("I took away 5")
        assert reply(page) == "I heard, subtract. That fits your step." and asked.call_count == 2
        assert page.locator("#lines li").count() == 2 and page.locator("#options").is_hidden()


def progress_counts_the_mistakes():
    with opened(voice=False) as (page, _, __):
        def enter(*lines):
            for line in lines:
                page.fill("#typed", line)
                page.press("#typed", "Enter")
                page.wait_for_function("state === 'ready' && $('typed').value === ''")

        def new_question():
            page.click("[data-say='new question']")
            page.wait_for_function("state === 'ready' && notebook.pending")
            page.click("#options [data-say='yes']")
            page.wait_for_function("state === 'ready' && !notebook.lines.length && document.activeElement.id === 'talk'")

        enter("2x + 5 = 15", "2x = 20", "x = 10", "undo", "undo", "2x = 10")  # the slip was not taken back at once
        new_question()
        enter("3x + 1 = 10", "3x = 11", "no", "3x = 9")  # this one was, so it was only misheard
        new_question()
        enter("x + 4 = 90")
        page.click("#more-tools > summary")
        page.click("[data-say='my progress']")
        page.wait_for_function("document.getElementById('reply').textContent.includes('Do a few questions first')")
        wait_until(page, "ready")
        enter("x = 5", "edit line 1. x + 4 = 9")  # the question was misheard, so x = 5 was never a slip
        page.reload()  # it is saved
        page.evaluate("sound.play = async () => 'done'")
        page.click("#more-tools > summary")
        page.click("[data-say='my progress']")
        page.wait_for_function("document.getElementById('reply').textContent.includes('Sign mistakes: 1 in your last 3 questions.')")
        wait_until(page, "ready")


def initial_screen_is_lightweight_without_3d():
    with opened(voice=False, start_at="/") as (page, _, _):
        for width, height in ((390, 844), (768, 1024), (1440, 1000)):
            page.set_viewport_size({"width": width, "height": height})
            assert page.locator("#hero-title").is_visible() and page.locator(".sample-sheet").is_visible()
            assert page.evaluate("""() => state === 'ready' && !document.querySelector('canvas') &&
                !document.querySelector('script[src*="/field.js"], script[src*="/stage.js"]')"""), (width, height)
        page.click("#open-settings-drawer")
        page.click("#contrast")
        page.click("#close-settings-drawer")
        assert page.locator("#contrast").get_attribute("aria-pressed") == "true"
        assert page.locator(".sample-sheet").is_visible()


def an_equation_from_nowhere_asks_if_it_is_new():
    with opened(voice=False) as (page, _, __):
        def enter(line):
            page.fill("#typed", line)
            page.press("#typed", "Enter")
            page.wait_for_function("state === 'ready' && $('typed').value === ''")

        enter("2x + 5 = 19")
        for answer, lines in (("no", "2x+5,3x+1"), ("yes", "3x+1")):
            enter("3x + 1 = 10")
            assert "3 x plus 1 equals 10. Put these lines away" in reply(page) and page.locator("#options button").count() == 2
            page.click(f"#options [data-say='{answer}']")
            page.wait_for_function(f"state === 'ready' && notebook.lines.map((line) => line.meaning.left).join() === '{lines}'")
            if answer == "no":
                enter("undo")


def language_and_control_names():
    """Inspect Chrome's accessibility tree. Physical TalkBack speech still needs a phone test."""
    with opened(is_mobile=True, has_touch=True, viewport={"width": 360, "height": 780}) as (page, _, _):
        client = page.context.new_cdp_session(page)
        page.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")
        codes = page.locator("#language option").evaluate_all("options => options.map(o => o.value)")
        assert len(codes) == 11
        for code in codes:
            page.select_option("#language", code)
            selected = page.locator("#language option:checked").text_content()
            assert selected in page.locator("#announcer").text_content(), code
            nodes = client.send("Accessibility.getFullAXTree")["nodes"]
            buttons = [n for n in nodes if n["role"]["value"] in ("button", "DisclosureTriangle")]
            assert buttons and all(n["name"]["value"].strip() for n in buttons), code
            assert any(n["role"]["value"] == "combobox" and n.get("description", {}).get("value")
                       == page.locator("#language-help").text_content() for n in nodes)
        assert "double-tap" in page.locator("#language-help").text_content()
        # Capture the actual speech request without opening the microphone.
        page.evaluate("""() => {
          openMicrophone = intro => intro();
          tell = async parts => { window.testSpeech = parts; return true; };
        }""")
        page.click("#begin")
        assert "After the tone" in page.evaluate("testSpeech[0].text")
        for code in codes:
            page.evaluate("code => pilot.act(code)", code)
            assert page.evaluate("testSpeech[0].text === pilot.selection() && testSpeech[0].language === language")
            assert page.locator("#language").input_value() == code
        assert not page.evaluate("notebook.lines.length")



def android_audio_and_labels():
    # Mobile Chrome with mocked speech. Observe scheduled audio, not physical Bluetooth output.
    with opened(["2x+5=15"], is_mobile=True, has_touch=True, user_agent="Mozilla/5.0 (Linux; Android 14) Chrome/131 Mobile") as (page, _, _):
        page.evaluate("""() => {
          window.events = [];
          for (const type of [OscillatorNode, AudioBufferSourceNode]) {
            const start = type.prototype.start;
            type.prototype.start = function(time, ...args) {
              events.push([this.frequency?.value || "voice", this.context.currentTime, time, performance.now()]);
              return start.call(this, time, ...args);
            };
          }
        }""")
        page.click("#talk")
        wait_until(page, "listening")
        page.wait_for_timeout(1100)
        page.click("#talk")
        page.wait_for_function("notebook.lines.length === 1 && state === 'ready'")
        events = page.evaluate("events")
        stop, = [row for row in events if row[0] == 440]
        assert stop[2] - stop[1] >= 0.28
        assert next(row[2] for row in events[events.index(stop):] if row[0] == "voice") >= stop[2] + 0.23
        assert page.locator("#lines").get_by_role("button", name="Line 1", exact=False).count() == 1
        assert not page.locator("#announcer").text_content()
        page.evaluate("""() => {
          events.length = 0;
          document.querySelector('#language').focus();
          window.focusTime = performance.now();
          tellWords('stopped');
        }""")
        page.wait_for_function("events.some(e => e[0] === 'voice')")
        assert page.evaluate("events.find(e => e[0] === 'voice')[3] - focusTime") >= 700
        wait_until(page, "ready")
        page.evaluate("() => { events.length = 0; $('talk').focus(); tellWords('stopped'); stopVoice(); }")
        page.wait_for_timeout(900)
        assert not page.evaluate("events.length")



AXE = "async () => (await axe.run()).violations.map((v) => [v.id, v.nodes.map((node) => node.target.join())])"


def axe_finds_nothing():
    """The home page, the notebook and the open settings, by day, at night and in high contrast."""
    if not os.getenv("AXE_JS"):
        return
    with opened(start_at="/", voice=False, reduced_motion="reduce") as (page, _, _):
        page.add_script_tag(path=os.environ["AXE_JS"])
        for change in ("", "$('theme-night').click()", "$('contrast').click()"):
            page.evaluate(change or "0")
            for step in ("showPlace('notebook')", "showPlace('teachers')", "showPlace('tools')", "showPlace('home')", "$('open-settings-drawer').click()"):
                page.evaluate(step)
                page.wait_for_timeout(500)
                page.evaluate("document.getAnimations().forEach((move) => { try { move.finish(); } catch { move.cancel(); } })")
                problems = page.evaluate(AXE)
                assert not problems, (change, step, problems)
            page.keyboard.press("Escape")


CONTRAST = r"""(name) => {
  const light = ([r, g, b]) => { const [x, y, z] = [r, g, b].map((v) => (v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4); return 0.2126 * x + 0.7152 * y + 0.0722 * z; };
  const read = (text) => { const [r, g, b, a = 1] = (text.match(/rgba?\([^)]+\)/)?.[0].match(/[\d.]+/g) ?? [0, 0, 0, 0]).map(Number); return [r, g, b, a]; };
  const node = document.querySelector(name), layers = [];
  for (let at = node; at; at = at.parentElement) {
    const style = getComputedStyle(at);
    layers.unshift(read(style.backgroundImage.includes("gradient") ? style.backgroundImage : style.backgroundColor));
  }
  const back = layers.reduce((under, [r, g, b, a]) => [r, g, b].map((v, i) => v * a + under[i] * (1 - a)), [255, 255, 255]);
  const [one, two] = [light(read(getComputedStyle(node).color)), light(back)];
  return (Math.max(one, two) + 0.05) / (Math.min(one, two) + 0.05);
}"""


def a_mouse_never_hides_the_words():
    """Resting on a button must not make its words unreadable."""
    with opened(start_at="/", voice=False, reduced_motion="reduce", viewport={"width": 1440, "height": 900}) as (page, _, _):
        def rest_on(*names):
            for name in names:
                page.hover(name)
                page.wait_for_timeout(350)
                ratio = page.evaluate(CONTRAST, name)
                assert ratio >= 4.5, (look, name, ratio)
        for look in ("day", "night"):
            page.evaluate(f"$('theme-{look}').click()")
            rest_on("#begin", "#language", "#open-notebook", "#example", "#open-settings-drawer")
            page.click("#open-settings-drawer")
            rest_on("#voice-nav", "#theme-day", "#theme-night", "#lights-off")
            page.keyboard.press("Escape")


def unified_interface_is_the_fresh_home():
    """The root route is the current notebook interface, not a separate cinema/studio shell."""
    with opened(voice=False, start_at="/", **PHONE) as (page, _, _):
        assert page.locator("#story").is_visible()
        assert " ".join(page.locator("#hero-title").inner_text().split()) == "Maths was made to be seen. Now hear it."
        for selector in ("#open-notebook", "#example", "#talk", "#begin", "#open-settings-drawer", "#language"):
            assert page.locator(selector).is_visible(), selector
        for anchor in ("#workspace", "#features", "#teachers"):
            assert page.locator(f".header-links a[href='{anchor}']").count() == 1
        assert not page.locator("#cinema, #openBook, #returnStudio, #readerBtn, #typeBtn").count()
        page.locator("#open-notebook").click()
        page.locator("#empty-notebook").wait_for()
        assert page.locator("#lines li").count() == 0


def the_user_started_example_works_without_autoplay():
    with opened(voice=False, start_at="/") as (page, _, __):
        live = []
        page.on("request", lambda request: live.append(request.url) if request.url.endswith("/api/speak") else None)
        assert page.locator(".sample-caption").inner_text() == "An example, not your saved work."
        assert page.evaluate("state === 'ready' && $('demo-tamil').paused && !notebook.lines.length")
        assert not live
        page.click("#example")
        page.wait_for_function("state === 'ready' && notebook.pending?.options?.length === 2", timeout=20000)
        assert page.locator("#lines li").count() == 2
        assert page.locator("#options [data-say='first']").is_visible()
        assert page.locator("#options [data-say='second']").is_visible()
        assert "Did you mean" in page.locator("#reply").inner_text()
        page.click("#options [data-say='first']")
        page.wait_for_function("state === 'ready' && !notebook.pending && notebook.lines.length === 3", timeout=20000)
        assert not live, live



CHECKS = [the_home_page_starts_with_the_example, three_tools_and_the_rest_under_more, why_shows_only_beside_a_line_to_check, a_new_student_hears_what_to_say_first, a_press_skips_the_first_sentence, axe_finds_nothing, a_mouse_never_hides_the_words, unified_interface_is_the_fresh_home, the_user_started_example_works_without_autoplay, android_audio_and_labels, language_and_control_names, an_equation_from_nowhere_asks_if_it_is_new, initial_screen_is_lightweight_without_3d, silence_is_never_sent, somebody_who_thinks_first_is_not_cut_off, a_pause_inside_a_line_does_not_end_it, it_does_not_go_on_after_a_problem,
          only_with_our_own_voice, the_camera_takes_the_photo, the_teacher_sends_a_link, the_agent_writes_for_the_teacher, the_help_desk_is_a_call_of_its_own, the_teacher_gets_a_voice_note, the_tamil_demo_plays_alone, talk_covers_no_button_on_a_phone, the_example_needs_no_live_voice, a_stuck_student_gets_help,
          each_part_lights_up_as_it_is_read, they_explain_their_step, progress_counts_the_mistakes]


def run(check) -> bool:
    started = time.monotonic()
    try:
        check()
        problem = ""
    except Exception:  # show every check that fails, not only the first
        problem = traceback.format_exc()
    print("FAILED" if problem else "ok", f"{time.monotonic() - started:.0f}s", check.__name__.replace("_", " "), problem, flush=True)
    return not problem


def main():
    with ProcessPoolExecutor(4) as pool:  # more would slow the clocks that hands-free needs
        sys.exit(0 if all(list(pool.map(run, [check for check in CHECKS if not sys.argv[1:] or check.__name__ in sys.argv[1:]]))) else 1)


if __name__ == "__main__":
    main()

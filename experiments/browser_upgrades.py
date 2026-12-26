"""Hands-free, the guided camera, "my progress" and the teacher's link, in real Chrome with a made-up Sarvam.

It costs nothing. Each check has its own Chrome, because Chrome gets its made-up microphone when it starts.
They run at the same time and take about a minute. It needs ffmpeg, and the same setup as browser_smoke.py:
    python -m experiments.browser_upgrades
"""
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
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder, \
            patch("app.sarvam.transcribe", side_effect=list(heard)) as clips, \
            patch("app.sarvam.speak", side_effect=short_silence), \
            patch("app.sarvam.read_command", return_value=None), \
            patch("app.sarvam.read_page", side_effect=list(read)) as photos, \
            make_server("127.0.0.1", 0, app, threaded=True) as server, sync_playwright() as pw:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        # GitHub has no graphics card, and there our 3D floor makes everything too slow. browser_smoke.py checks the page with it
        flat = ["--disable-3d-apis"] if os.getenv("CI") else []
        browser = pw.chromium.launch(channel="chrome", args=["--use-fake-device-for-media-stream", *flat, *microphone(folder, mic, fan)])
        page = browser.new_page(permissions=["microphone", "camera"], locale="en-IN", bypass_csp=True, **options)
        page.set_default_timeout(40000)
        failures = []
        page.on("pageerror", lambda error: failures.append(str(error)))
        page.goto(f"http://127.0.0.1:{server.server_port}")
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
        page.click("#more details:first-of-type summary")
        page.click("#voice label:has([value=reader])")
        assert page.locator("#hands-free").is_hidden() and page.locator("#no-hands-free").is_visible()
        page.click("#voice label:has([value=kannakku])")
        page.click("#hands-free")  # off, and it was saved
        wait_until(page, "ready")


def the_camera_takes_the_photo():
    with opened(read=["", "(1) 3x = 12\n(2) x + 1/2 = 6", "", "", ""], **PHONE) as (page, _, photos):
        is_closed = "$('view').srcObject === null && $('view').hidden && state === 'ready'"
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
        page.click("#more details:last-of-type summary")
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
        assert student.locator("#options").is_hidden() and "Call" not in student.locator("main").inner_text()


def the_agent_writes_for_the_teacher():
    with opened(viewport={"width": 1280, "height": 800}) as (page, _, __), \
            patch("app.drafts.ask", side_effect=[(["2x + 3 = x + 7", "The answer is x = 4", "x = 4"], {}), ([], {}), BROKEN]) as agent:
        page.click("#more details:last-of-type summary")
        page.fill("#questions", "3x = 12")
        for wanted, said in [("easy ones", "in the box"), ("solve it", "couldn't get questions"), ("more", "unavailable")]:
            page.fill("#wanted", wanted)
            page.press("#wanted", "Enter")
            page.wait_for_function("said => $('link-status').textContent.includes(said)", arg=said)
            assert page.input_value("#questions") == "3x = 12\n2x + 3 = x + 7"  # the teacher's own line stays, and no answer comes in
        assert agent.call_count == 3 and not page.evaluate("notebook.lines.length")
        page.click("#make-link button")
        page.locator("#send-link").wait_for()
        assert page.locator("#link-questions li").count() == 2
        page.select_option("#language", "ta-IN")
        assert page.locator("#ask-questions").is_hidden()


def the_tamil_demo_plays_alone():
    with opened(["stop"], viewport={"width": 1280, "height": 800}) as (page, _, __):
        plays = "!$('demo-tamil').paused && $('demo-tamil').currentTime > 0"
        page.click("#example")
        page.wait_for_function("state === 'speaking'")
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
    for width, height in ((375, 812), (375, 667), (360, 640)):
        with opened(viewport={"width": width, "height": height}) as (page, _, __):
            gaps = page.evaluate("[$('example'), $('lights-off')].map((button) => $('talk').getBoundingClientRect().top - button.getBoundingClientRect().bottom)")
            assert min(gaps) > 0, (width, height, gaps)


def the_example_needs_no_live_voice():
    with opened() as (page, _, __):
        live = []
        page.on("request", lambda request: live.append(request.post_data) if request.url.endswith("/api/speak") else None)
        page.click("#example")
        page.wait_for_function("state === 'ready' && notebook.lines.length === 2", timeout=60000)
        assert not live, live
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
        page.evaluate("""() => { window.lit = []; window.floor = [];
            const show = field.show;
            field.show = (lines) => { floor.push(lines.map(({ left, right }) => `${left}=${right}`).join()); show(lines); };
            sound.play = async (parts, isQuestion, onPart) => {
              lit = parts.map((part, index) => { onPart(index); return [$("reply").querySelector(".lit")?.textContent, $("lines").querySelector(".now")?.textContent]; });
              return "done"; }; }""")

        def say(words):
            page.evaluate("floor = []")
            page.fill("#typed", words)
            page.press("#typed", "Enter")
            page.wait_for_function("state === 'ready' && $('typed').value === ''")
            return page.evaluate("[lit, floor, document.querySelectorAll('.now, .lit').length]")

        nothing = [None, None]
        lit, floor, left_over = say("2x + 7 = 19")
        assert lit == [nothing, ["2 x plus 7", "2x + 7"], ["equals", "="], ["19.", "19"]] and floor[0] == "2x+7=19" and not left_over
        assert say("2x = 12")[0][-1] == nothing  # "Matches line 1." is not part of the equation
        lit, floor, left_over = say("I'm stuck")
        example = page.evaluate("notebook.example.question")
        # the example is on the floor, and stays there. The student's own lines stay dark
        assert floor == [f"{example['left']}={example['right']}"] and not left_over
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
        page.click("[data-say='my progress']")
        page.wait_for_function("document.getElementById('reply').textContent.includes('Do a few questions first')")
        wait_until(page, "ready")
        enter("x = 5", "edit line 1. x + 4 = 9")  # the question was misheard, so x = 5 was never a slip
        page.reload()  # it is saved
        page.evaluate("sound.play = async () => 'done'")
        page.click("[data-say='my progress']")
        page.wait_for_function("document.getElementById('reply').textContent.includes('Sign mistakes: 1 in your last 3 questions.')")
        wait_until(page, "ready")


CHECKS = [silence_is_never_sent, somebody_who_thinks_first_is_not_cut_off, a_pause_inside_a_line_does_not_end_it, it_does_not_go_on_after_a_problem,
          only_with_our_own_voice, the_camera_takes_the_photo, the_teacher_sends_a_link, the_agent_writes_for_the_teacher, the_tamil_demo_plays_alone, talk_covers_no_button_on_a_phone, the_example_needs_no_live_voice, a_stuck_student_gets_help,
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
        sys.exit(0 if all(list(pool.map(run, CHECKS))) else 1)


if __name__ == "__main__":
    main()

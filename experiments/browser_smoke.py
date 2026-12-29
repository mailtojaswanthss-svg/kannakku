"""The teammate's browser test, made to fit the page in static/.

It opens real Chrome with a made-up microphone and a made-up Sarvam, so it costs nothing. The app
runs only on this computer, and only while the test runs. How to run it:
    pip install -r requirements-browser.txt
    python -m experiments.browser_smoke
"""
import io
import os
import threading
import wave
from unittest.mock import patch

from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

from app import app
from kannakku.sarvam import SarvamError


def short_silence(*args):
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as f:
        f.setparams((1, 2, 16000, 0, "NONE", ""))
        f.writeframes(bytes(3200))
    return buffer.getvalue()


def main():
    with patch("app.sarvam.transcribe", return_value="2x + 5 = 17") as stt, \
            patch("app.sarvam.speak", side_effect=short_silence) as tts, \
            patch("app.sarvam.read_command", return_value=None), \
            patch("app.sarvam.read_page", return_value="(1) 3x = 12\n(2) x + 1/2 = 6") as vision, \
            make_server("127.0.0.1", 0, app, threaded=True) as server, sync_playwright() as pw:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(channel="chrome", args=["--use-fake-device-for-media-stream"])
        page = browser.new_page(permissions=["microphone"], viewport={"width": 320, "height": 700}, locale="en-IN")
        page.set_default_timeout(15000)
        failures = []
        page.on("pageerror", lambda error: failures.append(str(error)))

        def scan():  # optional: AXE_JS is the path of axe.min.js, which looks for accessibility mistakes
            if os.getenv("AXE_JS"):
                violations = page.evaluate("async () => (await axe.run()).violations.map(v => [v.id, v.nodes.map(n => n.target)])")
                print("axe violations", violations)
                assert not violations

        def fits():
            return page.evaluate("document.documentElement.scrollWidth <= innerWidth")

        def wait_until(state):
            page.wait_for_function(f"state === '{state}'")

        def enter(line):
            page.fill("#typed", line)
            page.press("#typed", "Enter")
            wait_until("ready")

        def choose(name, value):
            if name == "language":
                page.select_option("#language", value)
            else:
                page.click(f"#{name} label:has([value={value}])")

        def text(place):
            return page.locator(place).inner_text()

        page.goto(f"http://127.0.0.1:{server.server_port}/?notebook")
        if os.getenv("AXE_JS"):
            page.add_script_tag(path=os.environ["AXE_JS"])
        scan()
        assert fits()

        # Only the keyboard: the first Tab is a link that jumps to Talk, then Space starts and stops
        page.keyboard.press("Tab")
        assert page.locator(".skip").evaluate("el => el === document.activeElement")
        page.keyboard.press("Enter")
        assert page.locator("#talk").evaluate("el => el === document.activeElement")
        page.keyboard.press("Space")
        wait_until("listening")
        page.wait_for_timeout(600)
        page.keyboard.press("Space")
        page.locator("#lines li").first.wait_for()
        wait_until("ready")
        assert stt.call_count == 1 and stt.call_args.args[0] and tts.call_count > 0
        assert page.evaluate("recorder.stream.getTracks().every(track => track.readyState === 'ended')")
        assert not text("#announcer")  # our voice said it, so the screen reader stays quiet

        # Escape discards a manual recording without sending it.
        page.click("#talk")
        wait_until("listening")
        page.keyboard.press("Escape")
        wait_until("ready")
        assert page.evaluate("recorder.stream.getTracks().every(t => t.readyState === 'ended')")
        assert stt.call_count == 1

        # The user may cancel before the browser returns the stream.
        page.evaluate("""() => {
            const devices = navigator.mediaDevices;
            const original = devices.getUserMedia.bind(devices);
            devices.getUserMedia = () => new Promise(resolve => {
                window.releaseMic = async () => {
                    devices.getUserMedia = original;
                    window.lateStream = await original({audio:true});
                    resolve(window.lateStream);
                };
            });
        }""")
        page.click("#talk")
        page.wait_for_function("!!window.releaseMic")
        page.keyboard.press("Escape")
        wait_until("ready")
        page.evaluate("releaseMic()")
        page.wait_for_function("lateStream.getTracks().every(t => t.readyState === 'ended')")
        assert stt.call_count == 1

        # Why, sending the lines, a practice question, and undo to come back
        enter("2x = 22")
        page.click("#options [data-say=why]")  # right under the reply, because this line needs a check
        wait_until("ready")
        assert "Look at the 5" in text("#reply")
        page.evaluate("() => { navigator.share = async (data) => { window.shared = data.text } }")
        page.click("#share")
        assert page.evaluate("shared") == "1.  2x+5 = 17\n2.  2x = 22"
        page.click("[data-say='teach me']")
        wait_until("speaking")
        page.keyboard.press("Escape")  # an example takes about 20 seconds to say
        wait_until("ready")
        assert page.locator("#lines li").count() == 2 and "It is not your question" in text("#reply")
        page.click("[data-say='give me a question']")
        wait_until("ready")
        assert page.locator("#lines li").count() == 1 and "Here is a question" in text("#reply")
        page.click("[data-say=undo]")
        wait_until("ready")
        assert page.locator("#lines li").count() == 2

        # A photo of a textbook. The browser makes it smaller first
        page.set_input_files("#photo", "docs/page.jpg")
        page.locator("#options button").nth(1).wait_for()
        wait_until("ready")
        assert vision.call_args.args[0].startswith(b"\xff\xd8\xff") and "x + 1/2 = 6" in text("#options")
        page.locator("#options button").first.click()
        wait_until("ready")
        assert page.evaluate("notebook.lines[0].meaning.left") == "3x" and page.locator("#options").is_hidden()
        page.set_input_files("#photo", "README.md")
        page.wait_for_function("document.getElementById('reply').textContent.includes('read that photo')")
        wait_until("ready")
        assert vision.call_count == 1
        page.click("[data-say=undo]")
        wait_until("ready")
        page.click("[data-say=undo]")
        wait_until("ready")
        assert page.locator("#lines li").count() == 1

        # The other setting: the screen reader says everything, and our voice is never made
        calls = tts.call_count
        page.click("#open-settings-drawer")
        choose("voice", "reader")
        page.click("#close-settings-drawer")
        enter("2x = 22")
        assert "Check" in text("#lines") and "Check line 2" in text("#announcer")
        enter("edit line 2. 2x = 12")
        assert "Matches" in text("#lines")
        page.click("[data-say=undo]")
        wait_until("ready")
        assert "Check" in text("#lines")
        page.locator("#lines button").first.click()
        wait_until("ready")
        assert "17" in text("#reply")
        enter("15 percent of 200 equals 30")  # a sum without x is right or wrong by itself
        assert "Both sides are equal" in text("#reply") and "15% of 200" in text("#lines") and "Equal" in text("#lines")
        enter("1/2 + 1/3 = 2/5")
        assert "Check line" in text("#reply") and fits()
        enter("undo")
        enter("undo")
        choose("language", "ta-IN")
        enter("x plus one by two equals three")
        assert page.evaluate("notebook.pending.options.length") == 2
        enter("முதல்")
        assert page.evaluate("notebook.pending.line.left") == "(x+1)/2"  # it has nothing to do with the lines above: a new question?
        enter("இல்ல")
        assert page.locator("#lines li").count() == 3 and tts.call_count == calls
        for value, line in {"hi-IN": "लाइन", "te-IN": "లైన్", "ml-IN": "ലൈൻ", "kn-IN": "ಲೈನ್", "bn-IN": "লাইন",
                            "mr-IN": "ओळ", "gu-IN": "લાઇન", "pa-IN": "ਲਾਈਨ", "od-IN": "ଲାଇନ"}.items():
            choose("language", value)
            enter(f"read {line} 1")
            assert line in text("#reply") and line in text("#lines") and fits(), value
        assert fits()
        scan()
        page.set_viewport_size({"width": 360, "height": 410})  # what a 720 x 820 window shows at 200% zoom
        assert fits()

        # When things go wrong, the words are always there
        page.click("#open-settings-drawer")
        choose("voice", "kannakku")
        page.click("#close-settings-drawer")
        tts.side_effect = SarvamError("Speech unavailable.")
        enter("x = 87")  # a number with no recording, so it needs the voice that has just failed
        assert text("#announcer") == text("#reply")
        choose("language", "en-IN")
        stt.side_effect = SarvamError("I didn't hear anything. Please say it again.")
        page.click("#talk")
        wait_until("listening")
        page.wait_for_timeout(450)
        page.click("#talk")
        wait_until("ready")
        assert "hear anything" in text("#reply")
        page.context.set_offline(True)
        enter("x = 2")
        assert "can't connect" in text("#reply")
        assert page.input_value("#typed") == "x = 2"
        page.context.set_offline(False)
        page.evaluate("""() => { navigator.mediaDevices.getUserMedia = async () => {
            throw new DOMException('Denied', 'NotAllowedError')
        } }""")
        page.click("#talk")
        wait_until("ready")
        assert "can't use the microphone" in text("#reply")
        assert not failures, failures
        browser.close()
        server.shutdown()
        print("Chrome smoke passed")


if __name__ == "__main__":
    main()

"""Optional Chrome smoke test. Runs a loopback server with a fake microphone and mocked provider."""
import io
import os
import threading
import wave
from unittest.mock import patch

from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

from app import app
from kannakku.sarvam import SarvamError


def silent_fixture(*args):
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as f:
        f.setparams((1, 2, 16000, 0, "NONE", ""))
        f.writeframes(bytes(3200))
    return buffer.getvalue()


def main():
    with patch("app.sarvam.transcribe", return_value="2x + 5 = 15") as stt, \
            patch("app.sarvam.speak", side_effect=silent_fixture) as tts, \
            patch("app.sarvam.read_command", return_value=None), \
            make_server("127.0.0.1", 0, app, threaded=True) as server, sync_playwright() as pw:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(channel="chrome", args=["--use-fake-device-for-media-stream"])
        page = browser.new_page(permissions=["microphone"], viewport={"width": 320, "height": 700})
        page.set_default_timeout(8000)
        def scan():
            if os.getenv("AXE_JS"):
                violations = page.evaluate("async () => (await axe.run()).violations.map(v => v.id)")
                print("axe violations", violations)
                assert not violations

        failures = []
        page.on("pageerror", lambda error: failures.append(str(error)))
        page.goto(f"http://127.0.0.1:{server.server_port}")
        if os.getenv("AXE_JS"):
            page.add_script_tag(path=os.environ["AXE_JS"])
        scan()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.keyboard.press("Tab")
        assert page.locator("#language").evaluate("el => el === document.activeElement")
        page.keyboard.press("Tab")
        page.keyboard.press("Tab")
        assert page.get_by_role("button", name="Start talking").evaluate("el => el === document.activeElement")
        page.keyboard.press("Space")
        page.get_by_text("Stop and send").wait_for()
        page.wait_for_timeout(600)
        page.keyboard.press("Space")
        page.locator("#lines li").first.wait_for()
        page.wait_for_function("!busy")
        assert stt.call_count == 1 and stt.call_args.args[0] and tts.call_count > 0
        assert not page.locator("#error").inner_text()
        assert page.evaluate("audio.state === 'running' && !recorder")
        assert page.locator("#reply").get_attribute("aria-live") == "off"
        calls = tts.call_count
        page.select_option("#output", "reader")
        assert page.locator("#reply").get_attribute("aria-live") == "polite"

        def enter(line):
            page.fill("#text", line)
            page.press("#text", "Enter")
            page.wait_for_function("!busy")

        enter("2x = 20")
        assert "Check" in page.locator("#lines").inner_text()
        enter("edit line 2. 2x = 10")
        assert "Matches" in page.locator("#lines").inner_text()
        page.click("#undo")
        page.wait_for_function("!busy")
        assert "Check" in page.locator("#lines").inner_text()
        page.locator("#lines button").first.click()
        page.wait_for_function("!busy")
        assert "15" in page.locator("#reply").inner_text()
        page.select_option("#language", "ta-IN")
        enter("x plus one by two equals three")
        assert page.evaluate("book.pending.options.length") == 2
        enter("முதல்")
        assert page.locator("#lines li").count() == 3 and tts.call_count == calls
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        scan()
        page.set_viewport_size({"width": 720, "height": 820})
        page.evaluate("document.body.style.zoom = '200%'")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.evaluate("document.body.style.zoom = '100%'")
        page.select_option("#output", "voice")
        tts.side_effect = SarvamError("Speech unavailable.")
        enter("repeat")
        assert "Reply available as text" in page.locator("#error").inner_text()
        page.select_option("#language", "en-IN")
        stt.side_effect = SarvamError("I didn't hear anything. Please say it again.")
        page.click("#mic")
        page.wait_for_timeout(450)
        page.click("#mic")
        page.wait_for_function("!busy")
        assert "hear anything" in page.locator("#error").inner_text()
        page.context.set_offline(True)
        enter("x = 2")
        assert "connection" in page.locator("#error").inner_text()
        assert page.input_value("#text") == "x = 2"
        page.context.set_offline(False)
        page.evaluate("""() => { navigator.mediaDevices.getUserMedia = async () => {
            throw new DOMException('Denied', 'NotAllowedError')
        } }""")
        page.click("#mic")
        assert "denied" in page.get_by_role("alert").inner_text()
        assert not failures, failures
        browser.close()
        server.shutdown()
        print("Chrome smoke passed")


if __name__ == "__main__":
    main()

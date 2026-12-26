"""Real Chrome, fake microphone/camera, scripted Saaras, silent Bulbul. No student data."""
from unittest.mock import patch

from experiments.browser_upgrades import opened, reply, stays_ready, wait_until, PHONE


def loop():
    # No keyboard, clicks or simulated end-of-line after activating the page.
    with opened(["Let's begin", "English", "stop"], mic=(1.2, "talk", 60)) as (page, clips, _):
        assert page.evaluate("state === 'ready' && !recorder")
        page.keyboard.press("Tab")
        page.keyboard.press("Tab")
        assert page.evaluate("document.activeElement.id === 'voice-nav'")
        page.keyboard.press("Enter")
        wait_until(page, "listening")
        assert "Welcome to Kannakku. Say Start to begin." in reply(page)
        page.wait_for_function("!pilot.active && seen.filter(([s]) => s === 'listening').length === 3")
        stays_ready(page)
        assert clips.call_count == 3
        assert not page.evaluate("seen.some(([s, open]) => open && ['speaking','thinking'].includes(s))")


def turn(page):
    # For the longer workflows simulate the end of a phrase. Real MediaRecorder, Flask and notebook.
    wait_until(page, "listening")
    count = page.evaluate("seen.filter(([s]) => s === 'listening').length")
    page.wait_for_timeout(550)
    page.evaluate("spoke = true; endLine()")
    page.wait_for_function(f"seen.filter(([s]) => s === 'listening').length > {count} || !pilot.active", timeout=15000)
    print(page.evaluate("pilot.screen"), reply(page)[:90], flush=True)
    assert page.evaluate("pilot.active && going"), reply(page)


def solve(commands, language):
    with opened(commands, voice=False, **PHONE) as (page, clips, _):
        page.click("#voice-nav")
        for index, _ in enumerate(commands):
            turn(page)
            if index == 0:
                assert page.evaluate("pilot.screen === 'language'")
            if index == 1:
                assert page.evaluate("language") == language
            if index == 3:
                assert page.evaluate("notebook.lines[1].status") == "check"
            if index == 6:
                assert "15" in reply(page)
        assert page.evaluate("pilot.screen === 'home' && document.activeElement.id === 'begin'")
        assert page.evaluate("notebook.lines.map(l=>l.meaning.right)") == ["15", "10", "5"]
        assert page.evaluate("notebook.lines[2].status") == "ok"
        assert clips.call_count == len(commands)
        page.keyboard.press("Escape")
        stays_ready(page)


def features():
    commands = ["open Kannakku", "next option", "previous option", "select this", "settings",
                "next option", "where am I", "slower", "repeat", "go back", "practice",
                "my progress", "scan textbook", "question 1", "home"]
    with opened(commands, read=["(1) 3x = 12"], voice=False, **PHONE) as (page, _, photos):
        page.keyboard.press("Alt+v")
        for command in commands:
            turn(page)
            if command == "slower":
                assert page.evaluate("slow")
            if command == "practice":
                assert page.evaluate("notebook.lines.length === 1")
            if command == "scan textbook":
                assert photos.call_count == 1 and page.evaluate("choosing && !$('view').srcObject")
        assert page.evaluate("pilot.screen === 'home'")
        page.keyboard.press("Escape")


def cursor():
    commands = ["begin", "read options", "more options", "English", "teacher", "next option",
                "select this", "3x=12", "make the link", "home", "play an example", "where am I",
                "settings", "next option", "next option"]
    with opened(commands, voice=False) as (page, _, _):
        page.click("#voice-nav")
        for command in commands:
            turn(page)
            if command == "make the link":
                assert page.locator("#link").is_visible()
            if command == "play an example":
                assert page.evaluate("notebook.lines.length === 2 && notebook.lines[1].status === 'check'")
        assert page.evaluate("document.activeElement.value === 'reader'")
        page.evaluate("() => pilot.act('select')")
        stays_ready(page)
        assert page.evaluate("voice === 'reader' && !$('no-hands-free').hidden && $('voice-nav').hidden")


def interrupt():
    with opened(["try it in the dark", "lights on", "where am I"], voice=False) as (page, _, _):
        page.click("#voice-nav")
        turn(page)
        assert page.evaluate("$('dark').open && $('dark').contains(document.activeElement)")
        turn(page)
        assert page.evaluate("!$('dark').open")
        page.keyboard.press("Escape")
        stays_ready(page)
    with opened() as (page, clips, _):
        page.route("**/api/speak", lambda route: None)
        page.click("#voice-nav")
        wait_until(page, "speaking")
        assert page.evaluate("micRequest.stream.getTracks().every(t=>!t.enabled) && !recorder")
        page.keyboard.press("Escape")
        wait_until(page, "ready")
        assert page.evaluate("!pilot.active && !micRequest && !going") and not clips.call_count


def pending_requests():
    # Hold a real Flask response during decoding. Even if abort cannot prevent
    # delivery, the old turn must not overwrite a newer session or its notebook.
    with opened(["English", "2x=10", "start", "start", "முகப்பு"], voice=False) as (page, clips, _):
        page.click("#begin")
        turn(page)
        page.evaluate("""() => {
          const original = window.fetch;
          window.fetch = async (url, options) => {
            const response = await original(url, options);
            if (url !== '/api/turn' || !window.hold) return response;
            window.hold = false;
            const result = await response.json();
            return {json: () => new Promise(resolve => {
              window.held = {signal: options.signal, finish: () => resolve(result)};
            })};
          };
        }""")

        def hold():
            wait_until(page, "listening")
            page.evaluate("window.hold = true; window.held = null")
            page.wait_for_timeout(550)
            page.evaluate("spoke = true; endLine()")
            page.wait_for_function("window.held && state === 'thinking'")

        hold()
        for code in ["ta-IN", "hi-IN", "en-IN", "ta-IN"]:
            page.select_option("#language", code)
            assert page.evaluate("state === 'ready' && !going && !pilot.active && !pendingPost")
        assert page.evaluate("held.signal.aborted && language === 'ta-IN'")
        page.click("#voice-nav")
        wait_until(page, "listening")
        page.evaluate("held.finish()")
        assert page.evaluate("pilot.active && state === 'listening' && !notebook.lines.length")
        hold()
        page.keyboard.press("Escape")
        assert page.evaluate("held.signal.aborted && state === 'ready' && !pilot.active")
        page.evaluate("held.finish()")
        page.click("#voice-nav")
        hold()
        page.click("#talk")
        wait_until(page, "listening")
        assert page.evaluate("held.signal.aborted && pilot.active && going")
        page.evaluate("held.finish()")
        turn(page)
        assert page.evaluate("pilot.screen === 'home' && language === 'ta-IN' && !notebook.lines.length")
        assert clips.call_count == 5
        page.keyboard.press("Escape")
        stays_ready(page)


def lessons_and_misses():
    commands = ["English", "2x=10", "show me an example", "could you show me an example please",
                "தமிழ்", "உதாரணம் சொல்லுங்க", "udharanam sollunga", "option 99", "option 98",
                "முகப்பு", "option 99", "option 98", "option 97"]
    with opened(commands, voice=False) as (page, clips, _):
        page.click("#begin")
        for index, command in enumerate(commands[:-1]):
            turn(page)
            if index in (2, 3, 5, 6):
                assert "example" in reply(page).lower() or "உதாரண" in reply(page), command
                assert page.evaluate("notebook.lines.length === 1 && notebook.lines[0].meaning.right === '10'")
            if index >= 7:
                assert page.evaluate("misses") == [1, 2, 0, 1, 2][index - 7]
        page.wait_for_timeout(550)
        page.evaluate("spoke = true; endLine()")
        page.wait_for_function("!pilot.active")
        stays_ready(page)
        assert clips.call_count == len(commands) and page.evaluate("misses === MISSES")
        assert page.evaluate("$('reply').textContent.trim() === words('stopped')")


def recovery():
    with opened(voice=False) as (page, clips, _):
        page.evaluate("() => {navigator.mediaDevices.getUserMedia = async () => {throw new DOMException('Denied','NotAllowedError')}}")
        page.click("#voice-nav")
        wait_until(page, "ready")
        assert "browser settings" in reply(page) and clips.call_count == 0
        assert page.evaluate("!going && !pilot.active")
    with opened(["start"], voice=False) as (page, _, _):
        page.route("**/api/turn", lambda route: route.abort())
        page.click("#begin")
        wait_until(page, "listening")
        assert "language" in reply(page)
        page.wait_for_timeout(550)
        page.evaluate("spoke = true; endLine()")
        stays_ready(page)
        assert "internet" in reply(page) and not page.evaluate("pilot.active")


if __name__ == "__main__":
    with patch("app._spend", return_value=None), patch("app.sarvam._post", side_effect=AssertionError("No live calls")):
        for start, lang, read, home, code in [
            ("Start", "English", "read line one", "go home", "en-IN"),
            ("தொடங்கு", "தமிழ்", "லைன் 1 படிங்க", "முகப்பு", "ta-IN"),
            ("start pannunga", "tamil", "line 1 padinga", "home ku po", "ta-IN"),
        ]:
            solve([start, lang, "2x+5=15", "2x=20", "edit line two 2x=10", "x=5", read, home], code)
        features()
        cursor()
        interrupt()
        recovery()
        pending_requests()
        lessons_and_misses()
        loop()
    print("Navigation checks passed")

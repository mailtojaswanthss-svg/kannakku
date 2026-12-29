"""Real Chrome, fake microphone/camera, scripted Saaras, silent Bulbul. No student data."""
from time import monotonic
from unittest.mock import patch

from app import app
from production import protect
from experiments.browser_upgrades import opened, reply, stays_ready, wait_until, PHONE


def loop():
    # No keyboard, clicks or simulated end-of-line after activating the page.
    with opened(["Let's begin", "English", "stop"], mic=(1.2, "talk", 60)) as (page, clips, _):
        assert page.evaluate("state === 'ready' && !recorder")
        page.keyboard.press("Tab")
        assert page.locator(".skip").evaluate("node => node === document.activeElement")
        for control in ("open-settings-drawer", "voice-nav"):
            for _ in range(16):
                page.keyboard.press("Tab")
                if page.evaluate("document.activeElement.id") == control:
                    break
            assert page.evaluate("document.activeElement.id") == control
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


def as_on_render(environ, start, inner=app.wsgi_app):
    # The real site has https. This one is on this computer, so only that part is made up.
    if "HTTP_ORIGIN" in environ:
        environ["HTTP_ORIGIN"] = environ["HTTP_ORIGIN"].replace("http:", "https:")
    return inner(environ, start)


def every_word_is_spoken_on_the_live_site(commands, code):
    """The live server speaks only our page's words and its own last reply. Nothing here may be refused."""
    with opened(commands, **PHONE) as (page, clips, _):
        refused = []
        page.on("response", lambda r: "/api/" in r.url and r.status != 200 and
                refused.append((r.url, r.status, r.request.post_data)))
        page.keyboard.press("Alt+v")
        for command in commands:
            turn(page)
            assert not refused, (command, refused)
        assert page.evaluate("language") == code and clips.call_count == len(commands)
        page.keyboard.press("Escape")
        stays_ready(page)


def solve(commands, language):
    with opened(commands, voice=False, **PHONE) as (page, clips, _):
        page.keyboard.press("Alt+v")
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


STEPS = 12  # from the top of the settings to "Reduce motion"


def motion_preference_by_voice():
    commands = ["start", "English", "settings", *["next option"] * STEPS, "select this", "select this"]
    with opened(commands, voice=False) as (page, _, _):
        page.keyboard.press("Alt+v")
        for index, _ in enumerate(commands):
            turn(page)
            if index == 2 + STEPS:
                assert page.evaluate("document.activeElement.id === 'reduce-motion'")
            if index == 3 + STEPS:
                assert page.locator("#reduce-motion").is_checked()
                assert page.evaluate("localStorage.getItem('kannakku-motion') === 'reduce'")
        assert not page.locator("#reduce-motion").is_checked()
        assert page.evaluate("localStorage.getItem('kannakku-motion') === 'full'")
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
                "select this", "3x=12", "make the link", "home", "play an example", "first", "where am I",
                "settings", "next option", "next option"]
    with opened(commands, voice=False) as (page, _, _):
        page.keyboard.press("Alt+v")
        for command in commands:
            turn(page)
            if command == "make the link":
                assert page.locator("#link").is_visible()
            if command == "play an example":
                assert page.evaluate("notebook.lines.length === 2 && notebook.pending !== null"), reply(page)
            if command == "first":
                assert page.evaluate("notebook.lines.length === 3 && notebook.pending === null"), reply(page)
        assert page.evaluate("document.activeElement.value === 'reader'")
        page.evaluate("() => pilot.act('select')")
        stays_ready(page)
        assert page.evaluate("voice === 'reader' && !$('no-hands-free').hidden && $('voice-nav').hidden")


def the_agent_by_voice():
    commands = ["start", "English", "teacher", "next option", "next option", "next option", "select this",
                "2 easy questions", "write questions", "home"]
    with opened(commands, voice=False) as (page, _, _), \
            patch("app.drafts.ask", return_value=(["2x + 3 = x + 7", "x = 4"], {})) as agent:
        page.keyboard.press("Alt+v")
        for command in commands:
            turn(page)
            if command == "write questions":
                assert page.input_value("#questions") == "2x + 3 = x + 7" and "in the box" in reply(page)
        agent.assert_called_once_with("2 easy questions")
        assert not page.evaluate("notebook.lines.length")
        page.keyboard.press("Escape")
        stays_ready(page)


def the_tamil_demo_by_voice():
    with opened(["start", "English", "Tamil demo"], voice=False) as (page, clips, _):
        page.keyboard.press("Alt+v")
        turn(page)
        turn(page)
        wait_until(page, "listening")
        page.wait_for_timeout(550)
        page.evaluate("spoke = true; endLine()")
        page.wait_for_function("$('demo-tamil').currentTime > 0 && !$('demo-tamil').paused")
        stays_ready(page)  # the microphone is closed, so it can't hear the demo
        assert clips.call_count == 3


def a_list_is_never_silent():
    with opened(["start", "English", "teacher", *["next option"] * 5, "select this"], voice=False) as (page, _, _):
        page.keyboard.press("Alt+v")
        for _ in range(8):
            turn(page)
        assert page.evaluate("document.activeElement.id") == "note-language"
        wait_until(page, "listening")
        page.wait_for_timeout(550)
        page.evaluate("spoke = true; endLine()")
        page.wait_for_function("!pilot.active")
        stays_ready(page)
        assert "Listening paused" in reply(page)


def interrupt():
    with opened(["try it in the dark", "lights on", "where am I"], voice=False) as (page, _, _):
        page.keyboard.press("Alt+v")
        turn(page)
        assert page.evaluate("$('dark').open && $('dark').contains(document.activeElement)")
        turn(page)
        assert page.evaluate("!$('dark').open")
        page.keyboard.press("Escape")
        stays_ready(page)
    with opened() as (page, clips, _):
        page.route("**/api/speak", lambda route: None)
        page.keyboard.press("Alt+v")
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
        page.keyboard.press("Alt+v")
        wait_until(page, "listening")
        page.evaluate("held.finish()")
        assert page.evaluate("pilot.active && state === 'listening' && !notebook.lines.length")
        hold()
        page.keyboard.press("Escape")
        assert page.evaluate("held.signal.aborted && state === 'ready' && !pilot.active")
        page.evaluate("held.finish()")
        page.keyboard.press("Alt+v")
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
        page.keyboard.press("Alt+v")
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
        # The same rules as on the live site. Without the voice this robot talks 4 times faster than a student, so its minutes are shorter
        protect(app, clock=lambda: monotonic() * 4)
        app.wsgi_app = as_on_render
        every_word_is_spoken_on_the_live_site(
            ["start", "English", "2x+5=15", "repeat", "2x=20", "read options", "next option", "repeat", "settings",
             "next option", "high contrast", "slower", "faster", "go back", "type a line", "2x=10", "repeat", "home"], "en-IN")
        every_word_is_spoken_on_the_live_site(
            ["தொடங்கு", "விருப்பங்கள்", "தமிழ்", "2x+5=15", "விருப்பங்கள்", "மேலும்", "அடுத்த விருப்பம்", "குரல் உதவி", "முகப்பு"], "ta-IN")
        for start, lang, read, home, code in [
            ("Start", "English", "read line one", "go home", "en-IN"),
            ("தொடங்கு", "தமிழ்", "லைன் 1 படிங்க", "முகப்பு", "ta-IN"),
            ("start pannunga", "tamil", "line 1 padinga", "home ku po", "ta-IN"),
        ]:
            solve([start, lang, "2x+5=15", "2x=20", "edit line two 2x=10", "x=5", read, home], code)
        motion_preference_by_voice()
        features()
        cursor()
        the_agent_by_voice()
        the_tamil_demo_by_voice()
        a_list_is_never_silent()
        interrupt()
        recovery()
        pending_requests()
        lessons_and_misses()
        loop()
    print("Navigation checks passed")

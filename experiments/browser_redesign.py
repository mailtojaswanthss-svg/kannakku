"""Browser regressions for the unified Kannakku shell and its preserved notebook controls.

The tests use the installed Chrome channel and an ephemeral localhost Flask server.
No Sarvam request is permitted: speech output is a short mocked WAV and spending is
stubbed. Run with ``python -m experiments.browser_redesign``. Set SCREENSHOTS=1 to
write optional captures under .frontend-tools/screenshots, or AXE_JS to run axe.
"""
from __future__ import annotations

import os
import logging
import sys
import threading
import time
import traceback
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

from app import app
from experiments.browser_smoke import short_silence

ROOT = Path(__file__).resolve().parents[1]
SCREENSHOTS = ROOT / ".frontend-tools" / "screenshots"
LANGUAGES = (
    "ta-IN", "hi-IN", "te-IN", "ml-IN", "kn-IN", "bn-IN",
    "mr-IN", "gu-IN", "pa-IN", "od-IN", "en-IN",
)
VIEWPORTS = (
    (1440, 1000),  # desktop
    (320, 700),    # smallest supported phone width
    (390, 844),    # common phone viewport
    (360, 410),    # zoom-equivalent short viewport
)


@contextmanager
def opened(*, url="/", viewport=(1440, 1000), reduced_motion="no-preference"):
    """Serve one clean browser context; fail closed if anything tries Sarvam's API."""
    logger = logging.getLogger("werkzeug")
    previous_level = logger.level
    logger.setLevel(logging.ERROR)
    try:
        with patch("requests.sessions.Session.request", side_effect=AssertionError("Unexpected external HTTP in browser check")), \
                patch("app.sarvam.speak", side_effect=short_silence), \
                patch("app.sarvam._post", side_effect=AssertionError("Unexpected external Sarvam request")), \
                patch("app._spend", return_value=None), \
                make_server("127.0.0.1", 0, app, threaded=True) as server, \
                sync_playwright() as playwright:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            browser = playwright.chromium.launch(channel="chrome", headless=True)
            context = browser.new_context(
                viewport={"width": viewport[0], "height": viewport[1]},
                locale="en-IN",
                reduced_motion=reduced_motion,
            )
            context.route("https://**", lambda route: route.abort())
            page = context.new_page()
            page.set_default_timeout(15000)
            failures = []
            page.on("pageerror", lambda error: failures.append(str(error)))
            page.add_init_script("""(() => {
              window.__testSpeakRequests = [];
              const originalFetch = window.fetch.bind(window);
              window.fetch = (input, init) => {
                if (String(input).includes('/api/speak')) window.__testSpeakRequests.push(String(input));
                return originalFetch(input, init);
              };
            })();""")
            try:
                page.goto(f"http://127.0.0.1:{server.server_port}{url}", wait_until="networkidle")
                if os.getenv("AXE_JS"):
                    # A section that is still fading in is pale for a moment. Measure the colours that stay.
                    page.add_style_tag(content=".sample-sheet, .sample-sheet * { animation: none !important; }")
                    page.add_script_tag(path=os.environ["AXE_JS"])
                    violations = page.evaluate("""async () => (await axe.run()).violations.map(v => ({
                      id: v.id, targets: v.nodes.map(n => n.target)
                    }))""")
                    print("axe violations", violations, flush=True)
                    assert not violations, violations
                yield page
                assert not failures, failures
            finally:
                context.close()
                browser.close()
                server.shutdown()
    finally:
        logger.setLevel(previous_level)


def capture(page, name):
    """Screenshots are opt-in so normal regression runs do not leave artifacts."""
    if os.getenv("SCREENSHOTS") == "1":
        SCREENSHOTS.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(SCREENSHOTS / f"{name}.png"), full_page=True)


def wait_ready(page):
    page.wait_for_function("state === 'ready'")


def enter(page, text):
    page.locator("#typed").fill(text)
    page.locator("#typed").press("Enter")
    page.wait_for_function("state === 'ready' && $('typed').value === ''")


def assert_no_horizontal_overflow(page, width):
    metrics = page.evaluate("""() => ({
      viewport: innerWidth,
      root: document.documentElement.scrollWidth,
      body: document.body.scrollWidth,
      main: document.querySelector('main').scrollWidth,
      dock: document.querySelector('.bar').getBoundingClientRect().right
    })""")
    assert metrics["viewport"] == width, metrics
    assert metrics["root"] <= width and metrics["body"] <= width, metrics
    assert metrics["dock"] <= width + 1, metrics


def assert_voice_dock_fits(page, width):
    dock = page.locator(".bar").bounding_box()
    assert dock and dock["x"] >= 0 and dock["x"] + dock["width"] <= width + 1, dock
    controls = page.locator(".bar button")
    assert controls.count() == 3
    for index in range(controls.count()):
        control = controls.nth(index)
        box = control.bounding_box()
        assert control.is_visible() and box, index
        assert box["x"] >= dock["x"] and box["x"] + box["width"] <= dock["x"] + dock["width"] + 1, box


def fresh_home_has_unified_controls():
    with opened(url="/") as page:
        assert page.evaluate("location.pathname === '/' && location.hash === ''")
        assert page.locator("#story").is_visible()
        assert "Now hear it." in page.locator("#hero-title").inner_text()
        assert page.locator(".sample-sheet").is_visible()
        assert page.locator(".sample-sheet").get_attribute("aria-label")
        assert page.locator(".sample-caption").inner_text() == "An example, not your saved work."
        for selector in (
            ".skip", "#open-notebook", "#example", "#talk", "#play-line", "#dark-demo",
            "#begin", "#open-settings-drawer", "#language",
        ):
            assert page.locator(selector).is_visible(), selector
        for selector in ("#workspace", "#teacher-studio", "#features", "#repeat", "#undo"):
            assert page.locator(selector).is_hidden(), selector  # one place at a time
        assert page.locator("#notebook").is_hidden() and page.locator("#lines li").count() == 0
        assert not page.locator("#cinema, #openBook, #returnStudio, #readerBtn, #typeBtn").count()
        assert not page.evaluate("document.querySelector('canvas')")
        assert not page.evaluate("window.__testSpeakRequests.length")
        assert page.evaluate("$('demo-tamil').paused && state === 'ready'")
        capture(page, "browser-redesign-home")


def open_notebook_and_hash_views_keep_focus_and_reopen():
    with opened(url="/") as page:
        page.locator("#open-notebook").click()
        page.wait_for_function("location.hash === '#workspace' && document.activeElement.id === 'workspace'")
        assert page.locator("#empty-notebook").is_visible()

        link = page.locator(".header-links a[href='#teachers']")
        summary = "location.hash === '#teachers' && $('teachers').open && document.activeElement === $('teachers').querySelector('summary')"
        link.click()
        page.wait_for_function(summary)
        page.evaluate("$('teachers').querySelector('summary').click()")
        link.click()  # the same link opens it again
        page.wait_for_function(summary)

        for opener in ("#open-settings-drawer",):
            page.locator(opener).click()
            page.wait_for_function("document.activeElement.id === 'close-settings-drawer'")
            for _ in range(30):  # Tab never goes to the page behind the panel
                page.keyboard.press("Tab")
                assert page.evaluate("!document.activeElement.closest('header, main, footer')")
            page.keyboard.press("Escape")
            page.wait_for_function("name => document.activeElement === document.querySelector(name)", arg=opener)
            page.locator("#settings-drawer").wait_for(state="hidden")

        page.locator(".brand").click()
        page.wait_for_function("location.hash === '#home' && document.activeElement.id === 'example'")
        assert page.locator("#story").is_visible()

        page.goto(f"{page.url.split('#')[0].split('?')[0]}?notebook", wait_until="networkidle")
        assert page.evaluate("location.hash === '' && document.body.dataset.place === 'notebook'")
        assert page.locator("#story").is_hidden() and page.locator("#empty-notebook").is_visible()


def each_place_shows_alone():
    places = {"home": "#story", "workspace": "#workspace", "features": "#features", "teachers": "#teacher-studio"}
    for viewport in ((1440, 900), (390, 844)):
        with opened(url="/", viewport=viewport) as page:
            for name in ("workspace", "features", "teachers", "home"):
                page.locator(f"header a[href='#{name}']").click()
                page.locator(places[name]).wait_for()
                assert [key for key, place in places.items() if page.locator(place).is_visible()] == [name]
                assert page.evaluate("scrollY") == 0, name
            page.go_back()
            page.wait_for_function("document.body.dataset.place === 'teachers'")


def the_home_page_is_short():
    """People said that the first page had too much on it. It was 9.3 phone screens and 1,018 words."""
    with opened(url="/", viewport=(390, 844)) as page:
        height, words = page.evaluate("[document.documentElement.scrollHeight / innerHeight, document.body.innerText.split(/\\s+/).length]")
        assert height < 4.5 and words < 450, (height, words)


def a_tool_on_the_home_page_opens_in_the_notebook():
    with opened(url="/", viewport=(390, 844)) as page:
        for _ in range(2):  # also when the address is the same as before
            page.locator(".extras a[href='#hear-graph']").click()
            page.wait_for_function("document.body.dataset.place === 'notebook' && document.activeElement.id === 'hear-graph'")
            assert page.locator("#hear-graph").is_visible()
            page.locator(".brand").click()
            page.wait_for_function("document.body.dataset.place === 'home'")
        page.locator("#talk").click()  # the big button always leads to the notebook
        page.wait_for_function("document.body.dataset.place === 'notebook'")


def the_wall_of_languages_changes_the_whole_page():
    with opened(url="/") as page:
        for language in LANGUAGES:
            page.locator(f"[data-tongue='{language}']").click()
            assert page.locator("#language").input_value() == language
            assert page.locator("[data-tongue][aria-pressed='true']").get_attribute("data-tongue") == language


def the_big_equation_lights_up_as_it_is_read():
    with opened(url="/") as page:
        page.evaluate("""() => {
          window.__sides = [];
          new MutationObserver(() => window.__sides.push($('ears').dataset.now)).observe($('ears'), { attributeFilter: ['data-now'] });
        }""")
        page.locator("#play-line").click()
        page.wait_for_function("window.__sides.length >= 4 && state === 'ready'")
        assert page.evaluate("window.__sides") == ["left", "centre", "right", ""]
        assert page.evaluate("document.body.dataset.place") == "home"


def the_example_never_writes_in_somebodys_own_notebook():
    with opened(url="/?notebook") as page:
        enter(page, "2x + 5 = 15")
        page.locator(".brand").click()
        page.locator("#hero-title").wait_for()  # the home page is still there for somebody with lines
        assert page.locator("#example").is_hidden() and page.locator("#dark-demo").is_hidden()
        page.goto(page.url.split("?")[0], wait_until="networkidle")
        assert page.evaluate("document.body.dataset.place") == "notebook"  # they go on where they were


def empty_notebook_transitions_to_real_work():
    with opened(url="/?notebook") as page:
        assert page.locator("#empty-notebook").is_visible()
        assert page.locator("#notebook").is_hidden()
        enter(page, "2x + 5 = 15")
        assert page.locator("#notebook").is_visible()
        assert page.locator("#empty-notebook").is_hidden()
        assert page.locator("#lines li").count() == 1
        assert page.locator("#lines li").first.evaluate("node => node.classList.contains('start')")


def focused_typed_field_stays_clear_of_the_voice_dock():
    for viewport in ((1440, 1000), (390, 844)):
        with opened(url="/?notebook", viewport=viewport) as page:
            for text in ("2x + 5 = 15", "2x = 20"):
                enter(page, text)
                page.wait_for_function("""() => {
                  const field = $('typed').getBoundingClientRect();
                  const dock = document.querySelector('.bar').getBoundingClientRect();
                  const overlaps = field.left < dock.right && field.right > dock.left &&
                    field.top < dock.bottom && field.bottom > dock.top;
                  return document.activeElement.id === 'typed' && field.top >= 0 &&
                    field.bottom <= innerHeight && !overlaps;
                }""")
                field = page.locator("#typed").bounding_box()
                assert field and page.locator("#typed").evaluate("element => element === document.activeElement")


def typed_check_why_edit_and_undo_remain_available():
    with opened(url="/?notebook") as page:
        enter(page, "2x + 5 = 15")
        enter(page, "2x = 20")
        assert page.locator("#lines li").count() == 2
        assert page.locator("#lines li").nth(1).evaluate("node => node.classList.contains('check')")

        page.locator("#notebook [data-say='check']").click()
        wait_ready(page)
        assert page.locator("#lines li").nth(1).evaluate("node => node.classList.contains('check')")
        page.locator("#options [data-say='why']").click()
        wait_ready(page)
        assert page.locator("#reply").inner_text().strip()

        enter(page, "edit line 2. 2x = 10")
        assert page.locator("#lines li").nth(1).evaluate("node => node.classList.contains('ok')")
        assert page.evaluate("notebook.lines[1].meaning.left === '2x' && notebook.lines[1].meaning.right === '10'")

        page.locator(".bar [data-say='undo']").click()
        wait_ready(page)
        assert page.locator("#lines li").count() == 2
        assert page.locator("#lines li").nth(1).evaluate("node => node.classList.contains('check')")
        assert page.evaluate("notebook.lines[1].meaning.right === '20'")


def both_ambiguity_choices_add_their_selected_meaning():
    with opened(url="/?notebook") as page:
        selected = []
        for choice in ("first", "second"):
            enter(page, "x plus 1 by 2 equals 3")
            page.wait_for_function("state === 'ready' && notebook.pending?.options?.length === 2")
            assert page.locator("#options [data-say='first']").is_visible()
            assert page.locator("#options [data-say='second']").is_visible()
            assert page.locator("#lines li").count() == 0
            page.locator(f"#options [data-say='{choice}']").click()
            page.wait_for_function("state === 'ready' && !notebook.pending && notebook.lines.length > 0")
            selected.append(page.evaluate("notebook.lines.at(-1).meaning"))
            if choice == "first":
                page.locator(".bar [data-say='undo']").click()
                page.wait_for_function("state === 'ready' && notebook.lines.length === 0")
        assert selected[0] != selected[1], selected
        assert len(selected) == 2


def saved_notebook_survives_reload():
    with opened(url="/?notebook") as page:
        enter(page, "2x + 5 = 15")
        enter(page, "2x = 10")
        assert page.evaluate("localStorage.getItem('kannakku') !== null")
        capture(page, "browser-redesign-notebook")
        page.reload(wait_until="networkidle")
        wait_ready(page)
        assert page.locator("#lines li").count() == 2
        assert [page.locator("#lines li").nth(i).get_attribute("class") for i in range(2)] == ["start", "ok"]
        assert page.evaluate("notebook.lines[0].meaning.left === '2x+5' && notebook.lines[1].meaning.right === '10'")


def a_line_moves_over_the_graph_with_the_tone():
    with opened(url="/?notebook") as page:
        page.locator("#more-tools > summary").click()
        page.locator("#hear-graph").click()
        page.wait_for_function("document.querySelector('#reply .graph.playing')", timeout=60000)
        place = "new DOMMatrix(getComputedStyle(document.querySelector('.graph.playing .playhead')).transform).e"
        before = page.evaluate(place)
        page.wait_for_function(f"document.querySelector('.graph.playing') && {place} > {before}")
        page.keyboard.press("Escape")
        page.wait_for_function("state === 'ready' && !document.querySelector('.graph.playing')")
        page.locator("#language").select_option("ta-IN")
        assert page.locator("#hear-graph").is_hidden()  # the harder maths is in English for now


def a_reply_is_on_the_screen_with_an_empty_notebook():
    for viewport in ((1440, 900), (390, 844)):
        with opened(url="/", viewport=viewport) as page:
            page.evaluate("document.querySelector('#all-maths').click()")  # a reply that adds no line
            page.wait_for_function("document.querySelector('#reply').textContent.length > 20", timeout=60000)
            page.wait_for_timeout(500)
            top = page.evaluate("document.querySelector('#reply').getBoundingClientRect().top")
            assert 0 < top < viewport[1] - 200, (viewport, top)
            page.keyboard.press("Escape")


def a_reply_is_on_the_screen_after_a_real_press():
    """A press also moves the focus. The page must not go back to the button."""
    top, why = "document.querySelector('#reply').getBoundingClientRect().top", ".notebook-actions [data-say='why']"
    for viewport in ((1440, 900), (390, 844)):
        for button in ("#teach-me", "#get-question", "#hear-graph", "#story-question", why):
            with opened(url="/?notebook", viewport=viewport) as page:
                if button == why:
                    enter(page, "2x + 5 = 15")
                    enter(page, "2x = 20")
                if button in ("#hear-graph", "#story-question"):
                    page.locator("#more-tools > summary").click()
                before = page.evaluate("$('reply').innerText")
                page.locator(button).click()
                page.wait_for_function("(old) => $('reply').textContent.length > 10 && $('reply').innerText !== old", arg=before)
                page.wait_for_timeout(500)
                assert 0 < page.evaluate(top) < viewport[1] - 200, (viewport, button, page.evaluate(top))


def a_typed_line_gets_a_reply_on_the_screen():
    """They stay in the typing box, so the reply comes to them. A screen reader must not find it twice."""
    seen = """() => {
        const top = Math.max(0, document.querySelector('header').getBoundingClientRect().bottom);
        const bottom = document.querySelector('.bar').getBoundingClientRect().top;
        const isSeen = (item) => { const box = item.getBoundingClientRect(); return box.height > 0 && box.top >= top - 1 && box.bottom <= bottom + 1; };
        return [$('reply'), $('reply-here')].filter(isSeen).map((item) => item.innerText.trim());
    }"""
    for viewport in ((1536, 730), (390, 844)):
        with opened(url="/?notebook", viewport=viewport) as page:
            for line in ("5x + 3 = 2x + 24", "3x = 27", "why?", "new question", "yes", "x plus one by two equals three"):
                enter(page, line)
                page.wait_for_timeout(400)
                assert page.evaluate("document.activeElement.id") == "typed"
                assert page.evaluate(seen) == [page.locator("#reply").inner_text().strip()], (viewport, line, page.evaluate(seen))
                box = page.locator("#typed").bounding_box()
                assert box["y"] >= 0 and box["y"] + box["height"] <= page.locator(".bar").bounding_box()["y"] + 1, (viewport, line, box)
            assert page.locator("#reply-here").get_attribute("aria-hidden") == "true"
            assert_no_horizontal_overflow(page, viewport[0])


def high_contrast_is_black_on_white_at_night_too():
    colour = "getComputedStyle(document.querySelector('#hero-title')).color"
    with opened(url="/") as page:
        assert page.evaluate("document.documentElement.dataset.theme") == "light"  # day is the first look
        page.keyboard.press("Alt+t")
        page.wait_for_function("document.documentElement.dataset.theme === 'dark'")
        page.wait_for_timeout(1500)
        night = page.evaluate(colour)
        page.locator("#open-settings-drawer").click()
        page.locator("#contrast").click()
        page.wait_for_function(f"{colour} !== '{night}'")
        page.wait_for_timeout(600)  # the colours fade
        for selector in ("#hero-title span", ".hero-pitch", "#promises-title", "#workspace-title", ".feature-map h2"):
            red, green, blue = page.evaluate(
                "(one) => getComputedStyle(document.querySelector(one)).color.match(/[0-9.]+/g).slice(0, 3).map(Number)", selector)
            assert max(red, green, blue) < 110, (selector, red, green, blue)
        page.reload(wait_until="networkidle")
        assert page.evaluate(colour) != night
        page.locator("#open-settings-drawer").click()
        page.locator("#contrast").click()
        assert page.evaluate("document.documentElement.dataset.theme") == "dark"  # the student's own choice is back


def settings_are_kept_and_can_be_reset():
    text = "parseFloat(getComputedStyle(document.documentElement).fontSize)"
    with opened(url="/?notebook") as page:
        enter(page, "2x + 5 = 15")
        page.locator(".header-links a[href='#features']").click()
        page.locator(".feature-links a[href='#text-size']").click()  # a link goes to the control itself
        page.wait_for_function("document.activeElement.dataset.textSize === 'normal'")
        page.locator("[data-text-size='largest']").click()
        page.locator("#theme-night").click()
        page.locator("label:has(#slow)").click()
        for _ in range(2):
            assert page.evaluate(text) == 20 and page.evaluate("slow")
            page.wait_for_function("document.documentElement.dataset.theme === 'dark'")
            page.reload(wait_until="networkidle")
            wait_ready(page)
        for size, width in (("large", 390), ("largest", 390), ("largest", 1440)):
            page.set_viewport_size({"width": width, "height": 900})
            page.evaluate("(size) => document.querySelector(`[data-text-size='${size}']`).click()", size)
            assert_no_horizontal_overflow(page, width)
        page.locator("#open-settings-drawer").click()
        page.locator("#reset-settings").click()
        page.wait_for_function("document.readyState === 'complete' && document.documentElement.dataset.theme === 'light'")
        wait_ready(page)
        assert page.evaluate(text) == 16 and not page.evaluate("slow")
        assert page.locator("#lines li").count() == 1  # the work is still there


def ear_buttons_play_in_that_ear():
    with opened(url="/") as page:
        page.evaluate("""() => {
          window.__pans = [];
          const Real = window.StereoPannerNode;
          window.StereoPannerNode = function (context, options) { window.__pans.push(options.pan); return new Real(context, options); };
        }""")
        for ear in ("left", "centre", "right"):
            page.locator(f".ear-line [data-ear='{ear}']").click()
        page.wait_for_function("window.__pans.length === 3")
        left, middle, right = page.evaluate("window.__pans")
        assert left < middle == 0 < right


def reader_mode_uses_text_without_competing_audio():
    with opened(url="/?notebook") as page:
        requests = []
        page.on("request", lambda request: requests.append(request.url) if request.url.endswith("/api/speak") else None)
        page.locator("#open-settings-drawer").click()
        page.locator("#voice label:has(input[value='reader'])").click()
        assert page.evaluate("voice === 'reader'")
        page.locator("#close-settings-drawer").click()
        enter(page, "2x + 5 = 15")
        assert page.locator("#announcer").inner_text().strip()
        assert page.locator("#reply").inner_text().strip()
        assert page.evaluate("$('demo-tamil').paused && $('note-sound').paused")
        assert not requests and not page.evaluate("window.__testSpeakRequests.length")


def all_eleven_languages_fit_required_viewports():
    with opened(url="/") as page:
        options = page.locator("#language option").evaluate_all("items => items.map(item => item.value)")
        assert len(options) == 11 and set(options) == set(LANGUAGES), options
        for width, height in VIEWPORTS:
            page.set_viewport_size({"width": width, "height": height})
            page.evaluate("document.fonts.ready")
            for language in LANGUAGES:
                page.locator("#language").select_option(language)
                for place in ("teachers", "tools", "notebook"):
                    page.evaluate("place => showPlace(place)", place)
                    assert_no_horizontal_overflow(page, width)
                if width in (1440, 390):
                    assert_voice_dock_fits(page, width)
                page.evaluate("showPlace('home')")
                assert_no_horizontal_overflow(page, width)
                if width == 390:
                    rows = page.evaluate("document.querySelector('.header-links a').getBoundingClientRect().height")
                    assert rows < 50, (language, rows)  # the menu never breaks into three lines
                    example_box = page.locator("#play-line").bounding_box()
                    assert example_box and example_box["width"] >= 100, (language, example_box)
            if (width, height) == (360, 410):
                assert page.locator(".bar").evaluate("element => getComputedStyle(element).position") == "static"
            capture(page, f"browser-redesign-layout-{width}x{height}")


def high_contrast_and_reduced_motion_preferences_work_and_persist():
    with opened(url="/", reduced_motion="reduce") as page:
        assert page.locator("#reduce-motion").is_checked()
        assert page.evaluate("document.documentElement.dataset.motion === 'reduce'")
        assert page.evaluate("getComputedStyle(document.documentElement).scrollBehavior === 'auto'")

        page.locator("#open-settings-drawer").click()
        page.locator("#contrast").click()
        assert page.locator("#contrast").get_attribute("aria-pressed") == "true"
        assert page.evaluate("document.documentElement.dataset.look === 'plain'")
        assert page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--ink').trim() === '#000'")
        assert page.locator(".sample-sheet").is_visible()

        page.locator("#reduce-motion").uncheck()
        assert page.evaluate("document.documentElement.dataset.motion === 'full' && localStorage.getItem('kannakku-motion') === 'full'")
        page.reload(wait_until="networkidle")
        wait_ready(page)
        assert page.locator("#contrast").get_attribute("aria-pressed") == "true"
        assert not page.locator("#reduce-motion").is_checked()
        assert page.evaluate("document.documentElement.dataset.motion === 'full'")


def run(check):
    started = time.monotonic()
    try:
        check()
        problem = ""
    except Exception:
        problem = traceback.format_exc()
    print("FAILED" if problem else "ok", f"{time.monotonic() - started:.1f}s", check.__name__.replace("_", " "), problem, flush=True)
    return not problem


CHECKS = [
    fresh_home_has_unified_controls,
    open_notebook_and_hash_views_keep_focus_and_reopen,
    each_place_shows_alone,
    the_home_page_is_short,
    a_tool_on_the_home_page_opens_in_the_notebook,
    the_wall_of_languages_changes_the_whole_page,
    the_big_equation_lights_up_as_it_is_read,
    the_example_never_writes_in_somebodys_own_notebook,
    empty_notebook_transitions_to_real_work,
    focused_typed_field_stays_clear_of_the_voice_dock,
    typed_check_why_edit_and_undo_remain_available,
    both_ambiguity_choices_add_their_selected_meaning,
    saved_notebook_survives_reload,
    a_line_moves_over_the_graph_with_the_tone,
    ear_buttons_play_in_that_ear,
    high_contrast_is_black_on_white_at_night_too,
    a_reply_is_on_the_screen_with_an_empty_notebook,
    a_reply_is_on_the_screen_after_a_real_press,
    a_typed_line_gets_a_reply_on_the_screen,
    settings_are_kept_and_can_be_reset,
    reader_mode_uses_text_without_competing_audio,
    all_eleven_languages_fit_required_viewports,
    high_contrast_and_reduced_motion_preferences_work_and_persist,
]


def main():
    wanted = sys.argv[1:]  # some names, to run only those
    results = [run(check) for check in CHECKS if not wanted or check.__name__ in wanted]
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()

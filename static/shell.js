// The shell never interprets maths or owns the microphone. Existing modules do.
(() => {
  const workspace = $("workspace");
  const motion = $("reduce-motion");
  const preference = matchMedia("(prefers-reduced-motion: reduce)");
  let motionChoice = null;
  try { motionChoice = localStorage.getItem("kannakku-motion"); } catch { /* optional preference */ }
  motion.checked = motionChoice === null ? preference.matches : motionChoice === "reduce";
  function applyMotion() {
    document.documentElement.dataset.motion = motion.checked ? "reduce" : "full";
  }
  applyMotion();
  motion.addEventListener("change", () => {
    applyMotion();
    motionChoice = motion.checked ? "reduce" : "full";
    try { localStorage.setItem("kannakku-motion", motionChoice); } catch { /* optional preference */ }
  });
  preference.addEventListener("change", () => {
    if (motionChoice !== null) return;
    motion.checked = preference.matches;
    applyMotion();
  });

  // Day is the first look. The student's own choice is kept.
  const themeMeta = document.querySelector('meta[name="theme-color"]');
  const themeButtons = document.querySelectorAll("[data-theme-choice]");
  let currentTheme = "light";
  try { if (localStorage.getItem("kannakku-theme") === "dark") currentTheme = "dark"; } catch { /* optional preference */ }

  function applyTheme(announce = false) {
    // High contrast is black on white, so it needs the day colours, also when the student chose night.
    document.documentElement.dataset.theme = look === "plain" ? "light" : currentTheme;
    themeMeta.content = document.documentElement.dataset.theme === "light" ? "#f4efe4" : "#0d1526";
    for (const button of themeButtons) button.setAttribute("aria-pressed", String(look !== "plain" && button.dataset.themeChoice === currentTheme));
    if (announce) $("announcer").textContent = currentTheme === "light" ? "Day colours are on." : "Night colours are on.";
  }

  function setTheme(next, from) {
    if (look === "plain") $("contrast").click(); // or the new colours would not show
    try { localStorage.setItem("kannakku-theme", next); } catch { /* optional preference */ }
    const show = () => { currentTheme = next; applyTheme(true); };
    if (motion.checked || !document.startViewTransition) return show();
    const { left, top, width, height } = from.getBoundingClientRect();
    document.documentElement.style.setProperty("--lamp-x", `${Math.round(left + width / 2)}px`);
    document.documentElement.style.setProperty("--lamp-y", `${Math.round(top + height / 2)}px`);
    document.startViewTransition(show);
  }
  const switchTheme = (from) => setTheme(currentTheme === "dark" ? "light" : "dark", from);

  applyTheme();
  for (const button of themeButtons) button.addEventListener("click", () => setTheme(button.dataset.themeChoice, button));
  $("contrast").addEventListener("click", () => applyTheme()); // app.js has changed "look" by now
  document.addEventListener("keydown", (event) => {
    if (event.altKey && !event.ctrlKey && !event.metaKey && event.key.toLowerCase() === "t") {
      event.preventDefault();
      switchTheme($("open-settings-drawer"));
    }
  });

  const textButtons = document.querySelectorAll("[data-text-size]");
  function setTextSize(size) {
    document.documentElement.dataset.text = size;
    for (const button of textButtons) button.setAttribute("aria-pressed", String(button.dataset.textSize === size));
  }
  try { setTextSize(localStorage.getItem("kannakku-text") || "normal"); } catch { /* optional preference */ }
  for (const button of textButtons) {
    button.addEventListener("click", () => {
      setTextSize(button.dataset.textSize);
      try { localStorage.setItem("kannakku-text", button.dataset.textSize); } catch { /* optional preference */ }
    });
  }

  for (const button of document.querySelectorAll("[data-ear]")) {
    button.addEventListener("click", () => { if (!isBusy()) sound.inEar(button.dataset.ear); }); // is each earphone in the right ear?
  }

  // The lines, the progress and the language stay.
  $("reset-settings").addEventListener("click", () => {
    try {
      const work = JSON.parse(localStorage.getItem("kannakku")) ?? {};
      for (const name of ["look", "voice", "slow", "handsFree"]) delete work[name];
      localStorage.setItem("kannakku", JSON.stringify(work));
      for (const name of ["motion", "theme", "text", "calm-bg", "hide-companion"]) localStorage.removeItem(`kannakku-${name}`);
    } catch { /* nothing was saved */ }
    location.reload();
  });

  // Interactive quick-action & voice-command companion pills in #workspace
  document.querySelectorAll("[data-quick-action]").forEach(btn => {
    btn.addEventListener("click", () => {
      const action = btn.dataset.quickAction;
      if (action === "theme") switchTheme(btn);
      else if (action === "voice-nav") $("voice-nav")?.click();
      else if (action === "talk") $("talk")?.focus();
    });
  });
  document.querySelectorAll("[data-quick-fill]").forEach(btn => {
    btn.addEventListener("click", () => {
      const input = $("typed");
      if (!input) return;
      input.value = btn.dataset.quickFill || "";
      input.focus();
    });
  });

  // Slide-over Settings Studio Drawer (#settings-drawer) + Main-Page Comfort & Focus toggles
  const settingsDrawer = $("settings-drawer");
  const settingsBackdrop = $("settings-backdrop");
  const openSettingsBtn = $("open-settings-drawer");
  const closeSettingsBtn = $("close-settings-drawer");
  let lastSettingsTrigger = null;

  function setSettingsDrawer(open, triggerEl = null) {
    if (!settingsDrawer) return;
    const isOpen = Boolean(open);
    if (isOpen && triggerEl) lastSettingsTrigger = triggerEl;
    if (!isOpen && settingsDrawer.dataset.open !== "true") return;
    settingsDrawer.dataset.open = String(isOpen);
    for (const part of document.querySelectorAll("#native > header, #main, .site-footer")) part.inert = isOpen; // Tab stays in the panel. Talk still works
    settingsBackdrop?.classList.toggle("is-open", isOpen);
    openSettingsBtn?.setAttribute("aria-expanded", String(isOpen));
    if (isOpen) {
      const det = $("settings");
      if (det) det.open = true;
      closeSettingsBtn?.focus({ preventScroll: true });
    } else if (lastSettingsTrigger instanceof HTMLElement) {
      lastSettingsTrigger.focus({ preventScroll: true });
      lastSettingsTrigger = null;
    }
  }

  window.showSettings = setSettingsDrawer; // for voice navigation

  openSettingsBtn?.addEventListener("click", () => {
    const open = settingsDrawer?.dataset.open !== "true";
    setSettingsDrawer(open, openSettingsBtn);
  });
  document.querySelectorAll("[data-open-settings]").forEach(btn => {
    btn.addEventListener("click", () => setSettingsDrawer(true, btn));
  });
  closeSettingsBtn?.addEventListener("click", () => setSettingsDrawer(false));
  settingsBackdrop?.addEventListener("click", () => setSettingsDrawer(false));
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && settingsDrawer?.dataset.open === "true") {
      setSettingsDrawer(false);
    }
  });
  // If voice navigation focuses inside #settings, automatically reveal the drawer.
  settingsDrawer?.addEventListener("focusin", () => {
    if (settingsDrawer.dataset.open !== "true") setSettingsDrawer(true);
  });

  // Main-Page Comfort & Focus switches (persisted locally)
  const calmBg = $("calm-background");
  const hideCompanion = $("hide-companion");
  function bindComfortToggle(input, storageKey, attrName) {
    if (!input) return;
    let saved = null;
    try { saved = localStorage.getItem(storageKey); } catch { /* optional */ }
    input.checked = saved === "true";
    const sync = () => {
      if (input.checked) document.documentElement.dataset[attrName] = "true";
      else delete document.documentElement.dataset[attrName];
    };
    sync();
    input.addEventListener("change", () => {
      sync();
      try { localStorage.setItem(storageKey, String(input.checked)); } catch { /* optional */ }
    });
  }
  bindComfortToggle(calmBg, "kannakku-calm-bg", "calmBg");
  bindComfortToggle(hideCompanion, "kannakku-hide-companion", "hideCompanion");

  // Short English labels that other languages say with a word the app already has.
  const shortLabels = Array.from(document.querySelectorAll("[data-word-elsewhere]"), (node) => [node, node.textContent]);
  function translateLabels() {
    for (const [node, english] of shortLabels) {
      const own = document.documentElement.lang.startsWith("en");
      node.textContent = own ? english : words(node.dataset.wordElsewhere);
      node.lang = document.documentElement.lang;
    }
  }
  translateLabels();
  new MutationObserver(() => { translateLabels(); markTongue(); }).observe(document.documentElement, { attributeFilter: ["lang"] });

  const placeOf = { home: "home", workspace: "notebook", teachers: "teachers", features: "tools" };
  // The place that a control lives in. The top bar and the settings panel are in every place.
  const placeWith = (node) => node.closest("#story") ? "home" : node.closest("#workspace, .bar") ? "notebook" :
    node.closest("#teacher-studio") ? "teachers" : node.closest("#features") ? "tools" : document.body.dataset.place;
  const placeLinks = Array.from(document.querySelectorAll(".header-links a"));
  function markPlace() {
    for (const link of placeLinks) {
      if (placeOf[link.hash.slice(1)] === document.body.dataset.place) link.setAttribute("aria-current", "page");
      else link.removeAttribute("aria-current");
    }
  }
  markPlace();
  new MutationObserver(markPlace).observe(document.body, { attributeFilter: ["data-place"] });

  function focusView(id, focus = true) {
    if (state === "speaking" && !window.pilot?.active) stopVoice(); // or the example would bring them back to the notebook
    if (id === "settings") {
      setSettingsDrawer(true, openSettingsBtn);
      return;
    }
    if (!placeOf[id]) { // a link to one control, such as "Hear a graph"
      const control = $(id);
      if (control) { showPlace(placeWith(control)); openFolds(control); }
      if (control && focus) {
        control.focus({ preventScroll: true, focusVisible: true });
        control.scrollIntoView({ block: "center", behavior: "instant" });
      }
      return;
    }
    showPlace(placeOf[id]);
    if (!focus) return;
    if (id === "teachers") $("teachers").open = true;
    const target = { home: $("example").hidden ? $("open-notebook") : $("example"), teachers: $("teachers").querySelector("summary") }[id] ?? $(id);
    target.focus({ preventScroll: true });
    scrollTo({ top: 0, behavior: "instant" });
  }
  function route() {
    // #q=... belongs exclusively to teacher.js. Do not parse or replace its payload.
    if (location.hash.startsWith("#q=")) { showPlace("notebook"); return; }
    const id = location.hash.slice(1);
    if (id) focusView(id);
    else if (new URLSearchParams(location.search).has("notebook") || document.body.dataset.mode === "notebook") focusView("workspace", false); // somebody who has lines goes on where they were
    else showPlace("home");
  }
  $("open-notebook").addEventListener("click", () => {
    if (location.hash !== "#workspace") location.hash = "workspace";
    else focusView("workspace");
  });
  document.querySelectorAll('a[href^="#"]').forEach(link => {
    link.addEventListener("click", event => {
      const target = $(link.hash.slice(1));
      if (settingsDrawer.contains(target)) {
        event.preventDefault();
        setSettingsDrawer(true, link);
        if (target.id === "settings") return;
        const control = target.matches("button, input") ? target : target.querySelector("[aria-pressed='true'], input:checked, button");
        control.focus({ preventScroll: true, focusVisible: true });
        control.scrollIntoView({ block: "center", behavior: "instant" });
        return;
      }
      // The page can have moved on since this link was last used, and then the address does not change.
      if (link.hash === location.hash) {
        event.preventDefault(); // native fragment focus would override our own
        focusView(link.hash.slice(1));
      }
    });
  });
  $("example").addEventListener("click", () => { if (!isBusy()) showPlace("notebook"); });

  // The wall of languages on the home page does the same as the list at the top.
  const tongues = Array.from(document.querySelectorAll("[data-tongue]"));
  function markTongue() {
    for (const button of tongues) button.setAttribute("aria-pressed", String(button.dataset.tongue === $("language").value));
  }
  for (const button of tongues) {
    button.addEventListener("click", () => {
      $("language").value = button.dataset.tongue;
      $("language").dispatchEvent(new Event("change", { bubbles: true }));
    });
  }
  markTongue();

  function syncEmptyState() {
    $("empty-notebook").hidden = !$("notebook").hidden || !$("stage").hidden;
  }
  let revealTimer = null;
  function revealFocusedControl() {
    const control = document.activeElement;
    if (!(control instanceof HTMLElement) || !workspace.contains(control) ||
        !control.matches("input, textarea, select, button, summary, a[href]")) return;
    const dock = document.querySelector(".bar");
    const field = control.getBoundingClientRect();
    const bar = dock.getBoundingClientRect();
    const outsideViewport = field.top < 0 || field.bottom > innerHeight;
    const covered = getComputedStyle(dock).position === "fixed" && field.top < bar.bottom &&
      field.bottom > bar.top && field.left < bar.right && field.right > bar.left;
    const replyHere = $("reply-here").getBoundingClientRect(); // its height is 0 when it is not shown
    const header = document.querySelector("header").getBoundingClientRect();
    const replyCut = control === $("typed") && replyHere.height > 0 && replyHere.top < Math.max(0, header.bottom);
    if (outsideViewport || covered || replyCut) {
      control.scrollIntoView({ block: "center", behavior: "instant" });
    }
  }
  function queueReveal() {
    if (revealTimer !== null) return;
    // A one-shot layout check after a real change, not an animation loop.
    revealTimer = setTimeout(() => { revealTimer = null; revealFocusedControl(); }, 0);
  }
  const observer = new MutationObserver(() => {
    syncEmptyState();
    if (document.activeElement?.matches("input, textarea, select")) queueReveal(); // a button's answer is somewhere else, so the page may leave the button
  });
  observer.observe($("notebook"), { attributes: true, attributeFilter: ["hidden"] });
  observer.observe($("stage"), { attributes: true, attributeFilter: ["hidden"] });
  observer.observe($("lines"), { childList: true, subtree: true });
  observer.observe($("reply"), { childList: true, subtree: true });
  // Somebody who types stays in the box. When the reply is off the screen, style.css shows it above the box too.
  if ("IntersectionObserver" in window) {
    new IntersectionObserver((entries) => {
      $("typing").toggleAttribute("data-reply-away", entries.at(-1).intersectionRatio < 0.99);
    }, { rootMargin: "-66px 0px -92px 0px", threshold: [0, 0.5, 0.99, 1] }).observe($("reply")); // not under the bars at the top and the bottom
    observer.observe($("typing"), { attributes: true, attributeFilter: ["data-reply-away"] });
  }
  document.addEventListener("focusin", queueReveal);
  addEventListener("resize", queueReveal);
  addEventListener("hashchange", route);
  syncEmptyState();
  route();
})();

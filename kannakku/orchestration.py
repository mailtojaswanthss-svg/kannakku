"""A bounded planner for unresolved turns. No model output is executed as code or read aloud."""
import json
import re

from kannakku import conversation, dialogue, navigation, sarvam, tutor
from kannakku.parser import maths_in, parse

ACTIONS = {"ask", "add", "edit", "why", "check", "repeat", "read_all", "read_line",
           "conversation", "unclear", "help", "cancel", "new", "practice", "refuse"}


def recent(raw, count):
    """Accept only semantic summaries. No raw dialogue, audio, client verdicts or undo buffers."""
    if not isinstance(raw, str) or len(raw) > 2000:
        return []
    try:
        values = json.loads(raw)
    except (ValueError, RecursionError):
        return []
    if not isinstance(values, list):
        return []
    return [{"action": item["action"], "lesson": dialogue.load_topic(item.get("lesson"), count)}
            for item in values[-4:] if isinstance(item, dict) and isinstance(item.get("action"), str)
            and item["action"] in ACTIONS]


def evidence(text):
    """Find maximal parser-readable windows, retaining all readings of a spoken fraction."""
    words = text.split()
    # Bound parser work on malformed long inputs. Directly dictating a long line still uses the fast path.
    if len(words) > 48:
        return []
    anchors = [i for i, word in enumerate(words) if "=" in maths_in(word)]
    if not anchors:
        return []
    found = []
    for start in range(max(anchors) + 1):
        if any(a <= start < b for a, b, _ in found):
            continue
        for end in range(len(words), start, -1):
            if not any(start <= i < end for i in anchors):
                break
            phrase = " ".join(words[start:end]).strip(" ,;:?!।").removesuffix(".")
            if not parse(phrase):
                continue
            # Never quietly truncate a broken operator, decimal or bracket.
            left = maths_in(words[start - 1]) if start else []
            right = maths_in(words[end]) if end < len(words) else []
            if left[-1:] and left[-1] in {"+", "-", "/", "*", "("}:
                break
            if right and right[0] in {"+", "-", "/", "*", ")"}:
                break
            found.append((start, end, phrase))
            break
        if len(found) >= 3:
            break
    return [item[2] for item in found]


def context(turn, screen, memory):
    rows = turn.book["lines"]
    asked = turn.line_number()[0]
    shown = {1, *range(len(rows) - 4, len(rows) + 1)}
    for ref in (asked, (turn.last or {}).get("line"), next((r["id"] for r in rows if r["status"] == "check"), None)):
        if ref:
            shown.update((ref - 1, ref))
    lines = [{"line": row["id"], **row["meaning"], "status": row["status"],
              **({"depends_on": row["depends_on"]} if row.get("depends_on") else {})}
             for row in rows if row["id"] in shown]
    return lines, {"screen": screen or "notebook", "navigation": bool(screen), "count": len(rows),
                   "last": turn.last, "recent": recent(memory, len(rows)), "candidates": evidence(turn.text)}


def clarify(turn, reason):
    if reason == "equation":
        return tutor.recover(turn)
    if reason == "edit":
        tutor.say(turn, "Which line should change? Say its number and the full replacement equation.",
                  "எந்த லைனை மாத்தணும்? லைன் நம்பரும் முழு சமன்பாடும் சொல்லுங்க.")
    elif reason == "line":
        tutor.say(turn, "Which notebook line do you mean? Say its number or ask me to read all lines.",
                  "எந்த லைன்? நம்பரை சொல்லுங்க அல்லது எல்லா லைனையும் படிக்க சொல்லுங்க.")
    elif reason == "multiple":
        tutor.say(turn, "I heard more than one request. Which should we do first? Your lines are unchanged.",
                  "ஒன்றுக்கு மேல் கேட்டீங்க. எதை முதலில் செய்யணும்? எதுவும் மாறல.")
    elif turn.book["lines"]:
        tutor.say(turn, "Would you like me to read a line, check your work or explain a step?",
                  "ஒரு லைனை படிக்கவா, செக் பண்ணவா, இல்லை விளக்கவா?")
    else:
        tutor.say(turn, "Are you giving me an equation or asking about a maths idea?",
                  "சமன்பாடு சொல்றீங்களா அல்லது கணக்கு பற்றி கேட்கிறீங்களா?")
    return "unclear"


def correction(text, line):
    """Two explicit terms, one unique direction that fits the line. Still requires confirmation."""
    items = maths_in(text)
    terms = []
    for item in items:
        if item == "x" and terms and terms[-1].isdecimal():
            terms[-1] += item
        elif item.isdecimal() or item == "x":
            terms.append(item)
        elif item != "of":
            return None
    if len(terms) != 2 or terms[0] == terms[1]:
        return None
    options = [tutor.replacement(line, a, b) for a, b in (terms, terms[::-1])]
    return (options[0] or options[1]) if options.count(None) == 1 else None


def propose(turn, plan, candidates):
    intent, words = plan["intent"], plan["expression"]
    target = None
    if intent == "edit":
        target = turn.line_number()[0] or plan.get("line") or len(turn.book["lines"])
        if not 1 <= target <= len(turn.book["lines"]) or turn.is_other:
            return None, "edit"
    if intent == "new" and not candidates and not any(
            i in {"x", "=", "+", "-", "*", "/"} for i in maths_in(turn.text)):
        if turn.book["lines"]:
            return turn.propose("new", ""), None
        turn.tell("say_question")
        return "new", None
    if intent == "partial":
        piece = tutor.span(turn.text, words)
        if piece and not candidates:
            return tutor.partial(turn, piece), "equation"
        return None, "equation"
    if not candidates and intent in ("edit", "add") and turn.book["lines"]:
        if intent != "edit":
            return None, "equation"
        before = tutor.term_span(turn.text, plan["old"])
        after = tutor.term_span(turn.text, words)
        line = turn.book["lines"][target - 1]["meaning"]
        phrase = tutor.replacement(line, before, after) if before and after else None
        if not phrase:
            phrase = correction(turn.text, line)
    else:
        # Normalize only to compare evidence. Always parse and store the student's original grouping.
        matching = [s for s in candidates if s == words or parse(words) == parse(s)]
        phrase = matching[0] if len(matching) == 1 else None
    options = parse(phrase) if phrase else []
    if not options:
        return None, "edit" if target else "equation"
    if target and options == [turn.book["lines"][target - 1]["meaning"]]:
        return None, "edit"
    if len(options) == 2:
        turn.book["pending"] = {"options": options, "replace_id": target, "heard": phrase, "purpose": intent}
        turn.ask()
        return "ask", None
    return turn.propose(intent, phrase, options[0], target), None


def dispatch(turn, plan, state):
    intent = plan["intent"]
    ref = plan.get("line")
    if intent in ("new", "add", "edit", "partial"):
        return propose(turn, plan, state["candidates"])
    if intent == "clarify":
        return None, "multiple"
    if state["candidates"] and intent == "outside":
        return None, "equation"
    if intent == "outside":
        tutor.say(turn, "I'm your maths assistant. Ask about a line, check your steps or practise another problem.",
                  "நான் கணக்குல உதவி பண்ணுவேன். உங்க கணக்கை சொல்லுங்க, இல்லன்னா ஒரு லைனை பத்தி கேளுங்க.")
        return "refuse", None
    if intent == "answer":
        turn.tell("no_answers")
        return "refuse", None
    if intent == "unsupported":
        tutor.say(turn, "I can check arithmetic and algebra. Can you give me an equation in one variable?",
                  "ஒரே மாறி உள்ள சமன்பாட்டை சொல்ல முடியுமா?")
        return "unclear", None
    if intent == "navigate":
        dest = plan.get("destination")
        if state["navigation"] and dest in navigation.SAFE and dest != "unknown" and not state["candidates"]:
            turn.navigation = dest
            return "navigate", None
        return None, "intent"
    if state["candidates"] and intent in ("recall", "read_all", "check"):
        return None, "equation"
    if intent in ("check", "recall", "read_all"):
        ref = turn.line_number()[0] or ref
        if intent == "check" and not turn.line_number()[0]:
            # Require a grounded reference before narrowing a whole-book verdict.
            refs = dialogue.references(turn, turn.text.lower())
            ref = refs[0] if len(refs) == 1 else None
        if intent == "recall" and not turn.line_number()[0]:
            refs = dialogue.references(turn, turn.text.lower())
            if len(refs) == 1:
                ref = refs[0]
        if ref is not None and not 1 <= ref <= state["count"]:
            return None, "line"
        action = ("read_line" if ref else "repeat") if intent == "recall" else intent
        return turn.run(action, ref), None
    if intent == "explain" and plan.get("topic") in {"compare", "walk", "mistake"} and any(n is not None and n > state["count"] for n in (ref, plan.get("other"))):
        return None, "line"
    if intent == "alternative":
        if turn.last and turn.last["times"]:
            return turn.differently(), None
        if state["count"]:
            conversation.explain(turn, "hint", ref)
            return "conversation", None
        return None, "line"
    if intent == "explain" and plan.get("topic") in sarvam.TOPICS:
        if plan["topic"] == "walk" and state["count"] < 2:
            return None, "line"
        route = {"line": ref, "other": plan.get("other"), "topic": plan["topic"]}
        if conversation.respond(turn, route):
            return "conversation", None
    return None, "intent"


def route(turn, charge, screen=None, memory=""):
    if refusal := tutor.blocked(turn):
        return refusal
    lines, state = context(turn, screen, memory)
    reason = "intent"
    for attempt in range(2):
        if charge():
            break
        try:
            plan = sarvam.student_intent(turn.text, turn.language, lines, state)
            if not attempt and plan["intent"] == "unknown" and not state["candidates"]:
                return None  # let the existing allowlisted command reader try once
            action, reason = dispatch(turn, plan, state)
            if action:
                return action
        except sarvam.SarvamError as error:
            if str(error) != sarvam.INVALID:
                break
            reason = "schema"
        state = {**state, "validation_error": reason, "attempt": attempt + 2}
    return clarify(turn, reason)

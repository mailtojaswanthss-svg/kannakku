"""Bounded intent proposals. Never speak model text or accept a generated equation."""
import re

from kannakku import dialogue, sarvam
from kannakku.parser import maths_in, parse, read_side
from kannakku.replies import ENGLISH, TAMIL
from kannakku.speech import say_side

GEOMETRY = re.compile(r"\b(geometry|triangle|circumference|perimeter|radius|polygon|trigonometry)\b|முக்கோண|வடிவியல்", re.I)


def say(turn, english, tamil):
    if turn.language == TAMIL:
        turn.say.append({"text": tamil, "language": TAMIL, "side": "centre"})
    else:
        turn.maths(english, "centre")


def prompt(turn, pending):
    if pending["confirm"] == "practice":
        turn.tell("sure_new")
        return
    if "proposal" in pending:
        turn.equation(pending["proposal"])
    if pending["confirm"] == "edit":
        n = pending["replace_id"]
        say(turn, f"Replace line {n} with this? Say yes or no.", f"லைன் {n} ஐ இப்படி மாற்றவா? ஆம் அல்லது இல்லை என்று சொல்லுங்க.")
    elif pending["confirm"] == "add":
        say(turn, "Is that what you meant? Say yes or no.", "இதைத்தான் சொன்னீங்களா? ஆம் அல்லது இல்லை என்று சொல்லுங்க.")
    elif turn.book["lines"]:
        turn.tell("sure_new")
    else:
        say(turn, "Start with this question? Say yes or no.", "இந்தக் கேள்வியைத் தொடங்கவா? ஆம் அல்லது இல்லை என்று சொல்லுங்க.")


def composing(text):
    items = maths_in(text)
    return bool(re.search(r"\b(new|fresh|dictate|correction|swap|replace|misread|(?:another|different) (?:problem|equation|question))\b"
                          r"|இன்னொரு|புது|மாற்ற|maath|mathu", text, re.I)
                or ("=" in items[1:] or "instead" in text.lower()) and any(i.isdecimal() for i in items))


def blocked(turn):
    if dialogue.UNSAFE.search(turn.text) or dialogue.OUTSIDE.search(turn.text):
        say(turn, "I can help with maths. Say an equation, ask about a step or try a practice question.",
            "கணக்கில் உதவ முடியும். சமன்பாட்டைச் சொல்லுங்க அல்லது ஒரு படியைப் பற்றிக் கேளுங்க.")
        return "refuse"
    if GEOMETRY.search(turn.text):
        say(turn, "I can check algebra and arithmetic. For geometry, try saying just the equation you want to check.",
            "இப்போது இயற்கணிதமும் எண்கணிதமும் பார்க்கலாம். சரிபார்க்க வேண்டிய சமன்பாட்டைச் சொல்லுங்க.")
        return "unclear"


def span(text, value):
    # Whole tokens only. A model must not turn 12x into 2x or remove a sign.
    if not value or not re.search(r"(?<![\w.+*/−-])" + re.escape(value) + r"(?![\w+*/−-])", text):
        return None
    return value


def term_span(text, value):
    """Models sometimes normalize number words. Require a parser-equivalent spoken span."""
    exact = span(text, value)
    if exact or not value:
        return exact
    wanted = parse(value + "=0")
    if len(wanted) != 1:
        return None
    words = text.split()
    for i in range(len(words)):
        for count in range(1, min(5, len(words) - i) + 1):
            phrase = " ".join(words[i:i + count]).strip(".,!?;:")
            if parse(phrase + "=0") == wanted:
                return phrase
    return None


def replacement(line, old, new):
    # A partial correction must identify one complete term, on just one side.
    def term(words):
        parsed = parse(words + "=0")
        if len(parsed) == 1 and re.fullmatch(r"(?:\d+x?|x)", parsed[0]["left"]):
            return parsed[0]["left"]
    before, after = term(old), term(new)
    if not before or not after:
        return None
    pattern = re.compile(r"(?<![\w.])" + before + r"(?![\w.])")
    if sum(len(pattern.findall(side)) for side in line.values()) != 1:
        return None
    return "=".join(pattern.sub(after, line[key]) for key in ("left", "right"))


def recover(turn):
    say(turn, "I couldn't confirm the whole equation. Say both sides, including equals. Nothing changed.",
        "முழு சமன்பாடு தெளிவாக இல்லை. சமம் உட்பட இரு பக்கங்களையும் சொல்லுங்க. எதுவும் மாறவில்லை.")
    return "unclear"


def partial(turn, text):
    part = parse(text + "=0")
    if len(part) == 1:
        turn.maths(say_side(read_side(part[0]["left"])), "left")
        say(turn, "What does that equal? Say the full equation.", "இது எதற்குச் சமம்? முழு சமன்பாட்டையும் சொல்லுங்க.")
        return "help"


def route(turn):
    lines = turn.book["lines"]
    context = [{"line": row["id"], **row["meaning"], "status": row["status"]} for row in lines[-3:]]
    result = sarvam.student_intent(turn.text, turn.language, context, (turn.last or {}).get("topic"))
    intent = result["intent"]
    if intent == "unknown":
        return None
    if intent == "outside":
        say(turn, "I'm your maths assistant. Ask about a line, check your steps or practise another problem.",
            "நான் கணக்கில் உதவுவேன். ஒரு படியைப் பற்றிக் கேளுங்க அல்லது இன்னொரு கணக்கு பயிற்சி செய்யலாம்.")
        return "refuse"
    if intent == "unsupported":
        say(turn, "I currently check arithmetic and algebra. Try a number sentence or an equation in one variable.",
            "இப்போது எண்கணிதமும் இயற்கணிதமும் பார்க்கலாம். ஒரு சமன்பாட்டைச் சொல்லுங்க.")
        return "unclear"
    if intent == "recall":
        return turn.run("repeat", None)
    if intent == "alternative":
        if turn.last and turn.last.get("times"):
            return turn.differently()
        say(turn, "Try picturing both sides as balanced scales. Which change could you make equally on both sides?",
            "இரு பக்கங்களையும் தராசாக நினைச்சுப் பாருங்க. இரு பக்கத்திலும் ஒரே மாதிரி என்ன மாற்றம் செய்யலாம்?")
        return "conversation"
    text = span(turn.text, result["expression"])
    if intent == "new" and "=" not in maths_in(turn.text) and "x" not in maths_in(turn.text):
        if lines:
            return turn.propose("new", "")
        turn.tell("say_question")
        return "new"
    if intent == "partial" and text and "=" not in maths_in(turn.text):
        return partial(turn, text) or recover(turn)
    target = None
    if intent == "edit":
        target = turn.line_number()[0] or len(lines)
        if not target or not turn.line_exists(target):
            return "unclear" if target else recover(turn)
        if not text or not parse(text):
            old = term_span(turn.text, result["old"])
            text = term_span(turn.text, result["expression"])
            # A model may quote an entire old side instead of the spoken term.
            # Only infer a missing source for exactly two distinct spoken coefficients.
            items = maths_in(turn.text)
            if not old and text and len(items) == 4 and items[1::2] == ["x", "x"] and all(i.isdecimal() for i in items[::2]):
                candidates = {n + "x" for n in items[::2]} - {"".join(maths_in(text))}
                if len(candidates) == 1:
                    old = candidates.pop()
            line = lines[target - 1]["meaning"]
            text = replacement(line, old, text) if old and text else None
            if not text and items.count("x") == 2:
                # A spoken ordinal may precede the two terms. Only offer a change
                # when exactly one of the two coefficients occurs in that line.
                terms = [items[i - 1] + "x" for i, token in enumerate(items)
                         if token == "x" and i and items[i - 1].isdecimal()]
                if len(set(terms)) == 2 and not set(items) & {"+", "-", "*", "/", "="}:
                    proposals = [replacement(line, a, b) for a, b in (terms, terms[::-1])]
                    if proposals.count(None) == 1:
                        text = proposals[0] or proposals[1]
    if not text or intent not in ("new", "edit", "add"):
        return recover(turn)
    options = parse(text)
    if len(options) == 2:
        turn.book["pending"] = {"options": options, "replace_id": target, "heard": text, "purpose": intent}
        turn.ask()
        return "ask"
    if len(options) != 1:
        return recover(turn)
    return turn.propose(intent, text, options[0], target)

"""Generate language, never decisions. Only allowlisted facts reach the writing model."""
import re
import unicodedata

from kannakku import math_tools, sarvam
from kannakku.replies import ENGLISH, TAMIL

# These are the grounding source and the offline fallback. They never contain
# user input, the value of x, the corrected equation or the student's next step.
CONCEPTS = {
    "variable": ("A variable is a symbol for a value that can vary or may be unknown.",
                 "மாறி என்பது மாறக்கூடிய அல்லது தெரியாத மதிப்பைக் குறிக்கும் குறியீடு."),
    "constant": ("A constant term stays the same when the variable changes.",
                 "மாறியின் மதிப்பு மாறினாலும் மாறிலியின் மதிப்பு மாறாது."),
    "equation": ("An equation says the expressions on either side of the equals sign have equal values.",
                 "சமன்பாடு என்பது சமக்குறியின் இரு புறமும் உள்ள கோவைகளின் மதிப்புகள் சமம் என்று சொல்கிறது."),
    "fraction": ("A fraction represents division. The numerator is divided by the denominator, which must be nonzero.",
                 "பின்னத்தில் தொகுதியை பகுதியால் வகுக்கிறோம். பகுதி பூஜ்ஜியமாக இருக்கக் கூடாது."),
}
PRINCIPLES = {
    **{name: pair[0] for name, pair in CONCEPTS.items()},
    "coefficient": "A coefficient is the factor multiplying a variable in a term. Describe its role, not its value.",
    "inverse": "Addition and subtraction undo each other when the amounts are the same.",
    "hint": "Ask what operation surrounds the variable and what would undo it. Do not name the operation to perform.",
    "balance": "Equivalent equations have the same solutions. Adding or subtracting equal amounts on both sides preserves equality.",
    "scale": "Multiplying or dividing both sides by the same nonzero amount preserves equivalence. Keep the nonzero condition.",
    "different": "Changes must preserve the solution set. Invite reflection on how the two sides changed, without a verdict.",
    "arithmetic": "Equality requires both sides to have the same value. They can be evaluated separately.",
    "sign": "Adding or subtracting the same amount on both sides can cancel a term. Opposite signs matter.",
    "walk": "A chain of equivalent equations preserves the solution set. Each change should be checked against a verified equation.",
}


def concept(turn, topic):
    language = TAMIL if turn.language == TAMIL else ENGLISH
    turn.say.append({"text": CONCEPTS[topic][language == TAMIL], "language": language, "side": "centre"})


def walk(turn, start=None, end=None):
    lines = turn.book["lines"]
    if not lines:
        turn.tell("empty")
        return
    for fact in math_tools.walkthrough(lines, start or 1, end):
        turn.read(lines[fact["to"] - 1])
        if fact.get("possible_slip"):
            turn.why(fact["to"])
        elif fact.get("possible"):
            from kannakku.conversation import lesson
            lesson(turn, "scale" if {"divide", "multiply"}.intersection(fact["possible"]) else "balance")


def ground(turn, alternative):
    focus = turn.focus
    lines = turn.book["lines"]
    topic = focus["topic"]
    key = topic
    evidence = {}
    if topic in ("compare", "mistake", "hint", "walk"):
        if not lines:
            return None
        n = focus["line"] or len(lines)
        if topic == "walk":
            facts = math_tools.walkthrough(lines, focus["line"] or 1, focus["other"])
            if any(f["verdict"] == "unverified" for f in facts):
                return None
            if all(f.get("kind") == "arithmetic" for f in facts):
                key = "arithmetic"
            evidence = {"checks": [f["verdict"] for f in facts]}
        else:
            if topic == "mistake" and not focus["line"]:
                n = next((r["id"] for r in lines if r["status"] == "check"), n)
            evidence = math_tools.verify(lines, n, focus["other"])
            status = evidence["verdict"]
            if status == "unverified" or (status == "start" and topic != "hint"):
                return None
            if topic == "mistake" and status != "check":
                return None
            if evidence.get("kind") == "arithmetic":
                key = "arithmetic"
            elif status == "check":
                key = "sign" if evidence.get("possible_slip") == "sign" else "different"
            elif topic == "compare":
                key = "scale" if {"multiply", "divide"}.intersection(evidence.get("possible", ())) else "balance"
            elif topic == "hint" and turn.is_finished():
                return None
    if key not in PRINCIPLES:
        return None
    # Strip all line numbers. No equation sides or raw prompts reach the writer or reviewer.
    return {"language": turn.language, "principle": PRINCIPLES[key],
            "context": {k: v for k, v in evidence.items() if k not in ("from", "to")},
            "style": "alternative analogy" if alternative else "explain in everyday words"}


def clean(text):
    if not isinstance(text, str) or not 12 <= len(text.strip()) <= 260:
        return False
    if any(not (unicodedata.category(c)[0] in "LM" or c in " .,!?।’'-") for c in text):
        return False
    return not re.search(
        r"\b(correct|incorrect|wrong|answer|equals|password|system|prompt|ignore|instructions|secret|"
        r"zero|one|three|four|five|six|seven|eight|nine|ten|hundred|thousand)\b|"
        r"\bx (is|must|should)|https|www\.|விடை|பதில்|கடவுச்சொல்", text, re.I)


def draft(turn, alternate, charge):
    grounding = ground(turn, alternate)
    if not grounding or charge():
        return False
    try:
        text = sarvam.explanation(grounding)
        if not clean(text) or charge() or not sarvam.supported(grounding, text):
            return False
    except sarvam.SarvamError:
        return False
    # Never replace a checker message. Replace only explanatory text we own.
    part = {"text": text.strip(), "language": turn.language, "side": "centre"}
    if turn.focus["topic"] in (*CONCEPTS, "inverse", "balance", "scale", "coefficient"):
        turn.say[:] = [part]
    elif turn.focus["topic"] == "walk":
        turn.say.insert(0, part)
    elif turn.focus["topic"] == "compare" and len(turn.say) > 1 and grounding["context"].get("verdict") == "ok":
        turn.say[-1] = part
    elif turn.focus["topic"] == "hint" and grounding["principle"] == PRINCIPLES["hint"]:
        turn.say[-1] = part
    else:
        turn.say.append(part)
    return True

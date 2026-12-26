"""What people say around the maths when nobody told them the commands: "add 3x = 21", "no, I meant 3x = 21", "that's wrong"."""
import re

from kannakku.parser import WORDS, parse
from kannakku.replies import ENGLISH

DO_THE_STEP = "Do that step yourself. Then say the whole new line, with equals in it."
NEEDS_EQUALS = "That is not a whole line yet. Say the whole line, with equals in it."
VOLUME = "I can't change the volume. Use the volume buttons on your phone or computer."

_GAP = r"(?:[\s,:;]|\.(?!\d))+"  # never a minus or the point of .5, which belong to the equation
_SOFT = rf"(?:(?:um|uh|uhm|umm|er|hmm|ok|okay|so|now|then|and|please|well|yes|actually|maybe|sorry|wait){_GAP})*"
_NEXT = r"(?:(?:my|the|this|a|new|next|another)\s+)*(?:line|step|one|equation)"
_LEADS = re.compile(
    rf"{_SOFT}(?:(?:can|could|will) you\s+|(?:let me|i want to|i will|i'll)\s+)?(?:please\s+)?"
    rf"(?:(?:add|write|put|type|enter)(?:\s+down)?(?:\s+{_NEXT}|\s+this)?(?:\s+is)?|{_NEXT} is|(?:i think|i said)(?:\s+(?:it is|it's|that))?|"
    rf"(?:my |the )?final ?answer(?: is)?|(?:this|that|it|which) means|meaning|(?:we are|we're|i am|i'm) (?:left with|getting)|(?:that |which |this )?(?:leaves|leaving)(?: me| us)?|"
    rf"step (?:one|two|three|four|five|[1-9]) ?(?=[,:.])|"
    rf"it is|it's|that is|that's|this is|here is my (?:question|line)|(?:that|this|it|which) (?:gives|becomes)(?: me)?|(?:actually|maybe|well|please|yes|sorry|wait)){_GAP}", re.IGNORECASE)
# They take back the last line, so it changes. Not "sorry" alone: they also say that after "I didn't get that", when the last line is fine
_CORRECTS = re.compile(
    rf"{_SOFT}(?:(?:(?:no|nope|illa|illai|இல்ல|இல்லை|nahi|नहीं){_GAP})+{_SOFT}(?:(?:i said|it's|it is){_GAP})?|"
    rf"(?=i m|change|correct|make|replace|it|that|this))(?:(?:i (?:meant|mean)|(?:change|correct|make) (?:it|that)(?: to)?|replace (?:it |that )?with|(?:it|that|this) should be){_GAP})?",
    re.IGNORECASE)
# "Subtracting 3 from both sides, we get 3x = 21". Only the equation is a line. Its start must be clear, so "take 3 3x = 21" is asked again
_DESCRIBES = re.compile(rf"{_SOFT}(?:(?:if|after|by|when|i|we|let me|let's) )*(?:subtract|minus|add|divid|multipl|tak|took|mov|bring|shift|cancel|remov)", re.IGNORECASE)
_THEN = re.compile(r"[,:]\s+(?=\w)|\b(?:so|then|gives?|(?:we|i) (?:get|have|got))\b\s*(?:me|us)?[\s,:]*", re.IGNORECASE)
_TAIL = re.compile(r"(?:[\s,.:;?!]+(?:(?:is (?:that|this|it) )?(?:right|correct)|please|done|that's it|that is it|(?:is )?(?:my |the )?final answer|add (?:that|this|it)))+[\s?!.]*$", re.IGNORECASE)


def _phrases(text: str) -> set[str]:
    """As the notebook cuts them: "that's" is "that s". Saaras can also leave the ' out."""
    said = {phrase.strip() for phrase in text.split(";")}
    return {phrase.replace("'", " ") for phrase in said} | {phrase.replace("'", "") for phrase in said}


# The whole utterance only, so a longer request is never half obeyed
SAID = {phrase: kind for kind, text in {
    "help": "hi there; hey there; hello there; who are you; what is this; what's this; what is this app; what can you do; how does this work; how does it work; "
            "how does this app work; ok; okay; can you hear me; are you there; done; i finished; i have finished; i've finished; i have a question; i have a sum; "
            "i want to solve a sum; i want to solve a question; i want to solve a problem; i want to solve an equation; i want to do a sum; i want to do maths",
    "no": "that's wrong; that is wrong; that was wrong; that's not right; that is not right; not that; that's not it; that's not what i said; that is not what i said; "
          "i didn't say that; i did not say that; scratch that; you heard wrong; you heard it wrong; you heard me wrong; you got it wrong",
    "new": "clear my notebook; clear the notebook; empty my notebook; delete everything; erase everything; remove everything",  # not "clear everything": teachers ask "everything clear?"
    "check": "was that right; was that correct; was it right; was it correct",
    "practice": "another one; give me another; give me another one; one more",
    "stop": "wait; hold on; pause; one second; one minute; one moment",
    "cancel": "never mind; nevermind; no thanks; no thank you",
    "repeat": "did you get that; did you save it; did you save that; is it saved; is that saved; save; save it; save that; what did i say; what did i just say; what's my last line; what is my last line; what was my last line; what was that",
    "read_all": "read my work; read all my work; go through my lines; go through my work; what have i got so far; what do i have so far; how many lines; how many lines do i have; how many lines are there",
    "volume": "louder; speak louder; speak up; volume up; volume down; quieter; softer; too quiet; i can't hear you; i cannot hear you; i can't hear",
}.items() for phrase in _phrases(text)}

_STEP = re.compile(r"(?:(?:ok|okay|so|now|then|next|first|and|please|i|we|will|ll|want|to|let|me|us|lets|s) )*"
                   r"(?:subtract|minus|add|take|divide|multiply|move|bring|shift|cancel|remove) (?!.*\b(?:line|question|why|what|how|equals?)\b)")
_AROUND_A_NUMBER = set("i it s is the my answer got get so and value think ok okay".split())


def equation_in(text: str) -> tuple[str, bool]:
    """The equation without the words before it, and True if it corrects the last line. Any other text comes back as it is."""
    if parse(text):
        return text, False
    text, whole = _TAIL.sub("", text), text
    if parse(text):
        return text, False
    for pattern in (_CORRECTS, _LEADS):
        found = pattern.match(text)
        if found and found.end() and parse(text[found.end():]):
            return text[found.end():], pattern is _CORRECTS
    for found in _THEN.finditer(text) if _DESCRIBES.match(text) else ():
        if "=" in map(WORDS.get, text[:found.start()].lower().split()) or "=" in text[:found.start()]:
            break
        if parse(text[found.end():]):
            return text[found.end():], False
    return whole, False


def answer(turn) -> str | None:
    """Do what they mean, or say what is missing. None if this is something else. It never says a step or a number."""
    said, lines = [token[0] for token in turn.tokens], turn.book["lines"]
    kind = SAID.get(" ".join(said))
    if kind == "volume":
        turn.maths(VOLUME, "centre")
        return "help"
    if kind == "no" and (turn.book.get("example") or turn.book.get("explain")):  # never remove a line of their own
        turn.tell("not_changed")
        return "cancel"
    if kind == "cancel":
        turn.tell("not_changed")
        return "cancel"
    if kind == "stop":
        turn.tell("stopped")
        return "stop"
    if kind == "practice":
        return turn.practice()
    if kind == "help":
        return turn.help_with("help")
    if kind == "new":
        return turn.new_question("")
    if kind:
        return turn.run(kind, None)
    if turn.language != ENGLISH or not lines or turn.book.get("explain"):  # these two sentences are in English only
        return None
    maths = [word for word in said if word.isdecimal() or word in WORDS]
    if not maths or WORDS.get(said[-1]) == "=":  # "x equals" was cut off, so they have to say it again
        return None
    if set(said) <= {*maths, *_AROUND_A_NUMBER}:  # "7", "the answer is 7", "3x plus 5"
        turn.maths(NEEDS_EQUALS, "centre")
        return "help"
    if _STEP.match(" ".join(said)):
        turn.maths(DO_THE_STEP, "centre")
        return "help"
    return None

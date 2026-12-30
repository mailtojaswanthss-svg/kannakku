"""What people say around the maths when nobody told them the commands: "add 3x = 21", "no, I meant 3x = 21", "that's wrong"."""
import re

from kannakku.parser import WORDS, parse, read_side
from kannakku.replies import ENGLISH
from kannakku.speech import say_side

DO_THE_STEP = "Do that step yourself. Then say the whole new line, with equals in it."
CHECKS_SUMS = "I can't work it out for you. Say it with your answer, and I will check it. Like this. 2 plus 3 equals 5."
NEEDS_EQUALS = "That is not a whole line yet. Say the whole line, with equals in it."
SAY_THE_LINE = "Say it as a line, x equals {value}, and I will check it."  # the same for a right and a wrong value
VOLUME = "I can't change the volume. Use the volume buttons on your phone or computer."

_GAP = r"(?:[\s,:;]|\.(?!\d))+"  # never a minus or the point of .5, which belong to the equation
_SOFT = rf"(?:(?:um|uh|uhm|umm|er|hmm|ok|okay|so|now|then|and|please|well|yes|actually|maybe|sorry|wait){_GAP})*"
_NEXT = r"(?:(?:my|the|this|a|new|next|another)\s+)*(?:line|step|one|equation)"
_LEADS = re.compile(
    rf"{_SOFT}(?:(?:can|could|will) you\s+|(?:let me|i want to|i will|i'll)\s+)?(?:please\s+)?"
    rf"(?:add (?:pannu|pannunga|பண்ணு|பண்ணுங்க)|(?:add|write|put|type|enter)(?:\s+down)?(?:\s+{_NEXT}|\s+this)?(?:\s+is)?|{_NEXT} is|(?:(?:my|the)\s+)?next (?:line|step)|(?:i think|i said)(?:\s+(?:it is|it's|that))?|"
    rf"(?:my |the )?(?:final ?)?answer(?: is)?|(?:this|that|it|which) means|meaning|(?:we are|we're|i am|i'm) (?:left with|getting)|(?:that |which |this )?(?:leaves|leaving)(?: me| us)?|"
    rf"(?:adutha|அடுத்த) (?:step|ஸ்டெப்)|adhu|idhu|அது|இது|"
    rf"step (?:one|two|three|four|five|[1-9])(?: ?(?=[,:.])|(?= \d))|"  # not "step 2 x = 4", which may be 2x = 4
    rf"(?:it|this|that) (?:will be|will become)|it'll be|(?:it |this |that |which )?implies|check(?: if| whether)?|is(?: it| this| that)?|(?:the )?value of(?= x\b)|apo|appo|appadina|அப்போ|agla (?:step|line)|अगला (?:step|स्टेप|line|लाइन)|"
    rf"it is|it's|that is|that's|this is|here is my (?:question|line)|(?:that|this|it|which) (?:gives|becomes)(?: me)?|(?:actually|maybe|well|please|yes|sorry|wait)){_GAP}", re.IGNORECASE)
# "Okay so the question is 2x = 10", "hi, 2x = 10". What comes after these is read as if they had not said them
_HELLO = re.compile(rf"(?:(?:hi|hello|hey|alright|toh|ab|phir|vanakkam|namaste|ok|okay|so|now|then|and|well){_GAP})*", re.IGNORECASE)
SOLVING = r"(?:(?:i|we) (?:want|need|have) to|let['’ ]?s|let us|let me|can we|can i) (?:do|try|solve|find)"
_THEIR_QUESTION = re.compile(rf"(?:(?:my|the) question is|{SOLVING}|(?:(?:can|could|will) you )?(?:please )?solve)\b", re.IGNORECASE)
# They take back the last line, so it changes. Not "sorry" alone: they also say that after "I didn't get that", when the last line is fine
_CORRECTS = re.compile(
    rf"{_SOFT}(?:(?:(?:no|nope|illa|illai|இல்ல|இல்லை|nahi|नहीं){_GAP})+{_SOFT}(?:(?:i said|it's|it is){_GAP})?|"
    rf"(?=i m|change|correct|make|replace|it|that|this))(?:(?:i (?:meant|mean)|correction|(?:change|correct|make) (?:it|that)(?: to)?|replace (?:it |that )?with|(?:it|that|this) should be){_GAP})?",
    re.IGNORECASE)
# "Subtracting 3 from both sides, we get 3x = 21". Only the equation is a line. Its start must be clear, so "take 3 3x = 21" is asked again
_DESCRIBES = re.compile(rf"{_SOFT}(?:(?:if|after|by|when|i|we|let me|let's) )*(?:subtract|minus|add|divid|multipl|tak|took|mov|bring|shift|cancel|remov)", re.IGNORECASE)
_BOTH_SIDES = re.compile(r"\s*(?:rendu|irandu|ரெண்டு|இரண்டு|2) (?:pakkamum|pakkathulayum|பக்கமும்|பக்கத்துலயும்)(?=\s)", re.IGNORECASE)
_TAMIL_THEN = re.compile(r"\b(?:kazhich+a+|koot+ina+|vaguth+a+|vaguthaa|perukkina+)\b[\s,:]*|(?:கழிச்சா|கழித்தால்|கூட்டினா|கூட்டினால்|வகுத்தா|வகுத்தால்|பெருக்கினா|பெருக்கினால்)[\s,:]+", re.IGNORECASE)
_THEN = re.compile(r"[,:]\s+(?=\w)|\b(?:so|then|gives?|it is|it's|it becomes|(?:we|i) (?:get|have|got))\b\s*(?:me|us)?[\s,:]*", re.IGNORECASE)
_TAIL = re.compile(r"(?:[\s,.:;?!]+(?:(?:is (?:that|this|it) )?(?:right|correct)|please|for me|done|is (?:my |the )?(?:next |new )?(?:line|step)|(?:nu |ன்னு )?(?:varum|varudhu|வரும்|வருது)|aayega|aata hai|hoga|आएगा|आता है|होगा|that's it|that is it|(?:is )?(?:my |the )?final answer|add (?:that|this|it)|(?:add |ஆட் )?(?:pannu|pannunga|பண்ணு|பண்ணுங்க)|podu|podunga|போடு|போடுங்க|(?:correct|right) ?ah|sariya|சரியா))+[\s?!.]*$", re.IGNORECASE)
# "If 5x + 3 = 2x + 24, find x", the way a textbook says it
_ASKED_AFTER = re.compile(r"(?:if|when|given(?: that)?|suppose|let)\s+(?P<question>.+?)[\s,.;]+(?:(?:then|and)\s+)?(?:please\s+)?(?:find|solve(?: for)?|what(?: is|'s|s))(?: the value of| out)? x[\s?!.]*$", re.IGNORECASE)
_X_VALUE = re.compile(r"\bx(?:'s)? value(?= (?:is|equals)\b| ?=)", re.IGNORECASE)  # "x value is 7"
_TAIL_CORRECTS = re.compile(r"[\s,]+(?:nu |ன்னு |-?ன்னு )?(?:maathu|maathunga|maaththunga|மாத்து|மாத்துங்க|மாற்றுங்க)[\s?!.]*$", re.IGNORECASE)


def _phrases(text: str) -> set[str]:
    """As the notebook cuts them: "that's" is "that s". Saaras can also leave the ' out."""
    said = {phrase.strip() for phrase in text.split(";")}
    return {phrase.replace("'", " ") for phrase in said} | {phrase.replace("'", "") for phrase in said}


# The whole utterance only, so a longer request is never half obeyed
SAID = {phrase: kind for kind, text in {
    "help": "hi there; hey there; hello there; who are you; what is this; what's this; what is this app; what can you do; what should i do; what do i do; what should i do now; what do i do now; i am ready; i'm ready; good morning; good afternoon; good evening; test; testing; "
            "i have a doubt; what do you mean; what does it mean; what does that mean; what do you mean by check; how; how do i fix it; how can i fix it; how to correct it; "
            "is it done; is that it; is it over; all done; ok thank you; okay thank you; ok thanks; okay thanks; thank you so much; thank you very much; great; nice; cool; wow; super; good; "
            " how does this work; how does it work; "
            "how does this app work; ok; okay; can you hear me; are you there; done; i finished; i have finished; i've finished; i have a question; i have a sum; "
            "i want to solve a sum; i want to solve a question; i want to solve a problem; i want to solve an equation; i want to do a sum; i want to do maths; "
            "how do i start; how do we start; how to start; how should i start; where do i start; how do i begin; where do i begin; i am blind; i'm blind; i can't see; i cannot see; "
            "yaaru nee; nee yaaru; idhu eppadi work aagum; idhu epdi work aagum; நீ யாரு; நீங்க யாரு; இது எப்படி வேலை செய்யும்; இது எப்படி work ஆகும்",
    "no": "that's wrong; that is wrong; that was wrong; that's not right; that is not right; not that; that's not it; that's not what i said; that is not what i said; "
          "i didn't say that; i did not say that; scratch that; you heard wrong; you heard it wrong; you heard me wrong; you got it wrong; "
          "thappa ketta; thappa kettuta; தப்பா கேட்டுட்ட; தப்பா கேட்டுட்டீங்க",
    "why": "what's wrong; what's wrong with it; what is wrong with it; what's wrong with that; what's wrong with my line; what did i do wrong; what have i done wrong; where did i go wrong; where am i wrong; where did it go wrong; "
           "what's the mistake; what's my mistake; what's the problem; what is the problem; explain the mistake; explain my mistake; am i wrong; is it wrong; is that wrong; what should i check",
    "refuse": "fix it; fix that; can you fix it; can you fix that; can you correct it; what should it be; what should it have been",
    "new": "reset; restart; clear my notebook; clear the notebook; empty my notebook; delete everything; erase everything; remove everything",  # not "clear everything": teachers ask "everything clear?"
    "check": "verify; verify it; verify my answer; verify my steps; idhu sariya; ithu sariya; idhu correct; ithu correct; இது சரியா; kya yeh sahi hai; kya ye sahi hai; yeh sahi hai kya; क्या यह सही है; क्या ये सही है; was that right; was that correct; was it right; was it correct",
    "practice": "another one; give me another; give me another one; one more; can i do another one; can i try another one; can i have another one; can i do another; one more question; one more please; try another one",
    "stop": "wait; hold on; pause; one second; one minute; one moment",
    "cancel": "never mind; nevermind; no thanks; no thank you",
    "repeat": "pardon; pardon me; what did you say; what did you just say; come again; say it again; say it once more; once more; one more time; i missed that; i didn't hear that; i did not hear that; i didn't catch that; phir se bolo; फिर से बोलो; did you get that; did you save it; did you save that; is it saved; is that saved; save; save it; save that; what did i say; what did i just say; what's my last line; what is my last line; what was my last line; what was that; "
              "naan enna sonnen; save aayiducha; நான் என்ன சொன்னேன்; save ஆயிடுச்சா; சேவ் ஆயிடுச்சா",
    "read_all": "what have i written; what have i written so far; what did i write; what are my lines; read my work; read all my work; go through my lines; go through my work; what have i got so far; what do i have so far; how many lines; how many lines do i have; how many lines are there",
    "volume": "louder; speak louder; speak up; volume up; volume down; quieter; softer; too quiet; i can't hear you; i cannot hear you; i can't hear",
}.items() for phrase in _phrases(text)}

_STEP = re.compile(r"(?:(?:ok|okay|so|now|then|next|first|and|please|i|we|will|ll|want|to|let|me|us|lets|s) )*"
                   r"(?:subtract|minus|add|take|divide|multiply|move|bring|shift|cancel|remove) (?!.*\b(?:line|question|why|what|how|equals?)\b)")
_AROUND_A_NUMBER = set("i it s is the my answer got get so and value think ok okay".split())


# "Is x 5?" asks for the answer. Their own number goes back to them as a line to say, and nothing is checked yet
_ASKS_X = re.compile(rf"{_SOFT}is x (?P<value>.+?)(?:\s+(?:right|correct))?[\s?!.]*$", re.IGNORECASE)


_ASKS_SUM = re.compile(r"(?:(?:and|so|ok|okay|please|then|can you|tell me)[\s,]+)*(?:what(?:'s|s| is)|how much is|calculate|compute|work out)\s+(?P<a>.+)"
                       r"|(?P<b>.+?)\s+(?:enna|evlo|evvalavu|kitna|kitna hai|kitna hota hai|என்ன|எவ்ளோ|எவ்வளவு|कितना|कितना है|कितना होता है)", re.IGNORECASE)


def asks_for_sum(text: str) -> bool:
    """"What is 15 minus 5?" We never work it out for them. A sum with x in it is something else."""
    asked = _ASKS_SUM.fullmatch(text.strip(" ?.!।"))
    sums = parse(re.sub(r"\s+(?:equals?|is)(?: to)?$", "", asked["a"] or asked["b"]) + " = 1") if asked else []
    return any(re.search(r"\d.*[-+*/].*\d", one["left"]) and "x" not in one["left"] for one in sums)


def equation_in(text: str) -> tuple[str, bool]:
    """The equation without the words before it, and True if it corrects the last line. Any other text comes back as it is."""
    if parse(text):
        return text, False
    if (asked := _ASKED_AFTER.match(text)) and parse(asked["question"]):
        return "the question is " + asked["question"], False  # with work still open, the notebook asks first
    text, whole = _X_VALUE.sub("x", _TAIL.sub("", text)), text
    if parse(text):
        return text, False
    if parse(changed := _TAIL_CORRECTS.sub("", text)):
        return changed, True
    for pattern in (_CORRECTS, _LEADS):
        found = pattern.match(text)
        if found and found.end() and parse(text[found.end():]):
            return text[found.end():], pattern is _CORRECTS
    then = _TAMIL_THEN if _BOTH_SIDES.match(text) else _THEN if _DESCRIBES.match(text) else None  # "3x-ல இருந்து 4 கழிச்சா 11" is an equation
    for found in then.finditer(text) if then else ():
        if "=" in map(WORDS.get, text[:found.start()].lower().split()) or "=" in text[:found.start()]:
            break
        if parse(text[found.end():]):
            return text[found.end():], False
    rest = text[_HELLO.match(text).end():]
    if rest != text and parse((found := equation_in(rest))[0]):
        return found
    if (asks := _THEIR_QUESTION.match(rest)) and parse(rest[asks.end():]):
        return rest, False  # the notebook decides if it starts a new question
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
    if kind == "refuse":
        turn.tell("no_answers")
        return "refuse"
    if kind == "new":
        return turn.new_question("")
    if kind:
        return turn.run(kind, None)
    if not lines or turn.book.get("explain"):
        return None
    in_english = turn.language == ENGLISH  # these two sentences are in English only. The others hear "say your next line"
    maths = [word for word in said if word.isdecimal() or word in WORDS]
    if not any(word.isdecimal() or isinstance(WORDS[word], int) or WORDS[word] == "x" for word in maths) or WORDS.get(said[-1]) == "=":  # "x equals" was cut off, so they have to say it again
        return None
    if in_english and (asks := _ASKS_X.match(turn.text)) and len(meant := parse(f"x equals {asks['value']}")) == 1 and "x" not in meant[0]["right"]:
        turn.maths(SAY_THE_LINE.format(value=say_side(read_side(meant[0]["right"]))), "centre")
        return "help"
    if set(said) <= {*maths, *_AROUND_A_NUMBER}:  # "7", "the answer is 7", "3x plus 5"
        turn.maths(NEEDS_EQUALS, "centre") if in_english else turn.tell("help_open")
        return "help"
    if _STEP.match(" ".join(said)) or _BOTH_SIDES.match(turn.text):
        turn.maths(DO_THE_STEP, "centre") if in_english else turn.tell("help_open")
        return "help"
    return None

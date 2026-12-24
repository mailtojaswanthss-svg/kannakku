"""Everything Kannakku says, in English and Tamil.

Tamil speakers: correct the second sentence of each pair here. Keep the parts in {curly brackets}.
Avoid "சரி" (it sounds like "correct") and "கூட" (it can mean "also") when saying how a line did.
The equations themselves are read with English maths words, the way most classes say them.
"""

ENGLISH, TAMIL = "en-IN", "ta-IN"

REPLIES = {
    # reading lines
    "line": ("Line {n}.", "லைன் {n}."),
    "matches": ("Matches line {other}.", "லைன் {other}-ஓட பொருந்துது."),
    "check": ("Check line {n}.", "லைன் {n} செக் பண்ணுங்க."),
    "cannot_verify_step": ("I can't verify that step.", "இந்த ஸ்டெப்பை என்னால செக் பண்ண முடியல."),
    "cannot_check_question": ("I can't check steps for this kind of question.",
                              "இந்த மாதிரி கேள்விக்கு என்னால ஸ்டெப் செக் பண்ண முடியாது."),
    # after a change
    "removed": ("Removed line {n}.", "லைன் {n} நீக்கியாச்சு."),
    "matches_now": ("Line {n} matches now.", "லைன் {n} இப்போ பொருந்துது."),
    "cannot_verify_line": ("I can't verify line {n}.", "லைன் {n} என்னால செக் பண்ண முடியல."),
    "undone": ("Undone.", "பழையபடி மாத்தியாச்சு."),
    "nothing_to_undo": ("There is nothing to undo.", "பழையபடி மாத்த எதுவும் இல்ல."),
    "full": ("Your notebook is full. It holds {n} lines.", "உங்க நோட்டு நிறைஞ்சிடுச்சு. இதுல {n} லைன் தான் எழுத முடியும்."),
    "empty": ("Your notebook is empty.", "உங்க நோட்டு காலியா இருக்கு."),
    # checking
    "line_matches": ("Line {n} matches line {other}.", "லைன் {n}, லைன் {other}-ஓட பொருந்துது."),
    "is_question": ("Line 1 is the question.", "லைன் 1 தான் கேள்வி."),
    "no_steps": ("There is no step to check yet.", "செக் பண்ண இன்னும் ஸ்டெப் எதுவும் இல்ல."),
    "all_match": ("Every line matches.", "எல்லா லைனும் பொருந்துது."),
    # questions
    "which": ("Did you mean {first}? Or {second}? Say first, second, or no.",
              "நீங்க சொன்னது, {first}? இல்லனா, {second}? முதல், ரெண்டாவது, வேண்டாம், இதுல ஒண்ணு சொல்லுங்க."),
    "say_new_line": ("Say the new line {n}.", "புது லைன் {n} சொல்லுங்க."),
    "say_line_number": ("Say edit line, then the line number.", "எடிட் லைன்னு சொல்லி, லைன் நம்பரை சொல்லுங்க."),
    "not_added": ("Cancelled. Nothing was added.", "சரி, விட்டுட்டேன். எதுவும் சேர்க்கல."),
    "not_changed": ("Cancelled. Nothing changed.", "சரி, விட்டுட்டேன். எதுவும் மாத்தல."),
    # problems
    "unclear": ("I didn't get that. Please say it again.", "எனக்கு புரியல. திரும்ப சொல்லுங்க."),
    "unclear_short": ("I didn't get that.", "எனக்கு புரியல."),
    "heard_nothing": ("I didn't hear anything. Please say it again.", "எதுவும் கேக்கல. திரும்ப சொல்லுங்க."),
    "no_such_line": ("There is no line {n}.", "உங்க நோட்டுல லைன் {n} இல்ல."),
    "no_answers": ("I can't give the answer or the next step. I can read your lines or check them.",
                   "விடையோ அடுத்த ஸ்டெப்போ என்னால சொல்ல முடியாது. உங்க லைனை படிச்சு காட்ட முடியும், செக் பண்ணவும் முடியும்."),
    "bad_notebook": ("I couldn't read your notebook.", "உங்க நோட்டை என்னால படிக்க முடியல."),
    "service_problem": ("The service is unavailable. Please try again later.",
                        "இப்போ சர்வீஸ் வேலை செய்யல. கொஞ்ச நேரம் கழிச்சு திரும்ப முயற்சி பண்ணுங்க."),
    "limit_hour": ("You have used Kannakku a lot this hour. Please wait a while, then try again.",
                   "இந்த ஒரு மணி நேரத்துல நிறைய பயன்படுத்திட்டீங்க. கொஞ்ச நேரம் கழிச்சு திரும்ப முயற்சி பண்ணுங்க."),
    "limit_day": ("Kannakku has reached its limit for today. Please try again tomorrow.",
                  "இன்னைக்கு இந்த ஆப் பயன்படுத்துற அளவு முடிஞ்சிடுச்சு. நாளைக்கு திரும்ப முயற்சி பண்ணுங்க."),
}


TAMIL_FOR = dict(REPLIES.values())


def reply(name: str, language: str, **values) -> str:
    english, tamil = REPLIES[name]
    return (tamil if language == TAMIL else english).format(**values)


def service_error(message: str, language: str) -> str:
    """sarvam.py writes its errors in English. In Tamil, say the same thing if we have it, or a general message."""
    return TAMIL_FOR.get(message, reply("service_problem", TAMIL)) if language == TAMIL else message

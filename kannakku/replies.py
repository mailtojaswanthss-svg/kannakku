"""Everything Kannakku says, in English and Tamil. The other languages are in kannakku/languages.

Tamil speakers: correct the second sentence of each pair here. Keep the parts in {curly brackets}.
Avoid "சரி" (it sounds like "correct") and "கூட" (it can mean "also") when saying how a line did.
The equations themselves are read with English maths words, the way most classes say them.
"""

from kannakku.languages import MORE

ENGLISH, TAMIL = "en-IN", "ta-IN"
LANGUAGES = (TAMIL, ENGLISH, *MORE)

REPLIES = {
    # reading lines
    "line": ("Line {n}.", "லைன் {n}."),
    "matches": ("Matches line {other}.", "லைன் {other}-ஓட பொருந்துது."),
    "check": ("Check line {n}.", "லைன் {n} செக் பண்ணுங்க."),
    # a sum without x, such as 1/2 + 1/3 = 5/6
    "equal": ("Both sides are equal.", "ரெண்டு பக்கமும் சமம்."),
    "all_equal": ("In every line, both sides are equal.", "எல்லா லைன்லயும், ரெண்டு பக்கமும் சமம்."),
    "not_equal": ("The two sides are not equal. Work out each side again.",
                  "ரெண்டு பக்கமும் சமமா இல்ல. ஒவ்வொரு பக்கத்தையும் திரும்ப கணக்கு பண்ணுங்க."),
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
    # asking why. Say the kind of slip and where to look, never the corrected line
    "slip_sign": ("Look at the {part}. When something moves across equals, its sign changes.",
                  "{part}-ஐ பாருங்க. ஈக்குவல்ஸை தாண்டி போகும்போது, அதோட சைன் மாறும்."),
    "slip_lost": ("Look at the {part}. It was in the line above, and now it is gone.",
                  "{part}-ஐ பாருங்க. மேல இருக்குற லைன்ல அது இருந்துச்சு, இப்போ காணோம்."),
    "slip_bracket": ("Look at the bracket. What is outside must go to every part inside it.",
                     "பிராக்கெட்டை பாருங்க. வெளிய இருக்குறது, உள்ள இருக்குற ஒவ்வொண்ணுக்கும் போகணும்."),
    "slip_joined": ("A number with x and a plain number can't be joined into one.",
                    "x இருக்குற நம்பரையும், x இல்லாத நம்பரையும் ஒண்ணா சேர்க்க முடியாது."),
    "slip_one_side": ("Look at the {part}. You took it off one side only. Do the same to the other side.",
                      "{part}-ஐ பாருங்க. ஒரு பக்கம் மட்டும் எடுத்துட்டீங்க. அதே மாதிரி இன்னொரு பக்கமும் பண்ணணும்."),
    "slip_opposite": ("Look at the {part}. When it moves across equals, multiply becomes divide, and divide becomes multiply.",
                      "{part}-ஐ பாருங்க. ஈக்குவல்ஸை தாண்டி போகும்போது, பெருக்கல் வகுத்தலா மாறும், வகுத்தல் பெருக்கலா மாறும்."),
    "slip_took_away": ("Look at the {part}. It multiplies x, so taking it away does not remove it.",
                       "{part}-ஐ பாருங்க. அது x-ஐ பெருக்குது. அதனால, கழிச்சா அது போகாது."),
    "slip_upside_down": ("Look at the division. It is upside down.", "வகுத்தலை பாருங்க. அது தலைகீழா இருக்கு."),
    "slip_minus": ("Look at the minus in front of x. It got lost.", "x-க்கு முன்னாடி இருக்குற மைனஸை பாருங்க. அது விட்டுப்போச்சு."),
    "slip_numbers": ("The x part is fine. Work out the plain number again.",
                     "x இருக்குற பகுதியில தப்பு இல்ல. x இல்லாத நம்பரை திரும்ப கணக்கு பண்ணுங்க."),
    "slip_x_part": ("The plain number is fine. Work out the x part again.",
                    "x இல்லாத நம்பர்ல தப்பு இல்ல. x இருக்குற பகுதியை திரும்ப கணக்கு பண்ணுங்க."),
    "slip_unknown": ("I can't tell what kind of slip it is. Try going in smaller steps.",
                     "இது என்ன மாதிரி தப்புன்னு என்னால சொல்ல முடியல. சின்ன சின்ன ஸ்டெப்பா போய் பாருங்க."),
    "follows": ("It follows from line {other}. Look at line {other} first.",
                "இது லைன் {other}-ல இருந்து வந்தது. முதல்ல லைன் {other}-ஐ பாருங்க."),
    # practice
    "practice": ("Here is a question.", "இதோ ஒரு கணக்கு."),
    "practice_slip": ("Here is a question to practise that slip.", "அந்த தப்பு திரும்ப வராம இருக்க, இதோ ஒரு கணக்கு."),
    "ask_why": ("If I say check a line, you can ask why.", "ஒரு லைனை செக் பண்ணுங்கன்னு சொன்னா, ஏன்னு கேக்கலாம்."),
    "old_lines_kept": ("Say undo to get your old lines back.", "பழைய லைன்கள் வேணும்னா, பழையபடின்னு சொல்லுங்க."),
    "finished": ("This question is finished. For more, say another question.",
                 "இந்த கணக்கு முடிஞ்சது. இன்னும் வேணும்னா, இன்னொரு கணக்குன்னு சொல்லுங்க."),
    # teaching with an example. No numbers and no "line 1" here: the page would light up the student's own line
    "teach_start": ("Here is an example. It is not your question.", "இதோ ஒரு உதாரணம். இது உங்க கணக்கு இல்ல."),
    "teach_move": ("Move the plain number across equals. Its sign changes.",
                   "x இல்லாத நம்பரை ஈக்குவல்ஸை தாண்டி கொண்டு போங்க. அதோட சைன் மாறும்."),
    "teach_both": ("Bring the x parts to one side, and the plain numbers to the other.",
                   "x இருக்குறதை ஒரு பக்கமும், x இல்லாத நம்பரை இன்னொரு பக்கமும் கொண்டு வாங்க."),
    "teach_bracket": ("Open the bracket. The number outside goes to every part inside.",
                      "பிராக்கெட்டை பிரிங்க. வெளிய இருக்குற நம்பர், உள்ள இருக்குற ஒவ்வொண்ணுக்கும் போகும்."),
    "teach_fraction": ("Multiply both sides by the number under the line.",
                       "கீழ இருக்குற நம்பரால ரெண்டு பக்கமும் பெருக்குங்க."),
    "teach_divide": ("Divide both sides by the number in front of x.",
                     "x-க்கு முன்னாடி இருக்குற நம்பரால ரெண்டு பக்கமும் வகுங்க."),
    "teach_split": ("Split the big number into two parts that are easy to divide.",
                    "பெரிய நம்பரை, ஈஸியா வகுக்குற மாதிரி ரெண்டா பிரிங்க."),
    "teach_share": ("Divide each part.", "ஒவ்வொரு பகுதியையும் வகுங்க."),
    "teach_add": ("Now add the two parts.", "இப்போ ரெண்டு பகுதியையும் கூட்டுங்க."),
    "teach_same": ("Give both fractions the same number under the line.",
                   "ரெண்டு பின்னத்துக்கும், கோட்டுக்கு கீழ ஒரே நம்பர் வர மாதிரி மாத்துங்க."),
    "teach_tops": ("Now work with the numbers on top. The number under the line stays.",
                   "இப்போ மேல இருக்குற நம்பர்களை மட்டும் கணக்கு பண்ணுங்க. கோட்டுக்கு கீழ இருக்குற நம்பர் மாறாது."),
    "teach_end": ("Now try one like it. Say, give me a question.",
                  "இப்போ இதே மாதிரி ஒண்ணு போடுங்க. ஒரு கணக்கு குடுங்கன்னு சொல்லுங்க."),
    # "let me explain": the student says what they did in their last step. Never say what they did if they told us something else
    "explain_ask": ("What did you do to get your last line? Say it in your own words.",
                    "கடைசி லைன் வர என்ன பண்ணீங்க? உங்க வார்த்தையில சொல்லுங்க."),
    "explain_none": ("There is no step to explain yet. When a line matches, say, let me explain.",
                     "விளக்க இன்னும் ஸ்டெப் எதுவும் இல்ல. ஒரு லைன் பொருந்தினதும், நான் விளக்குறேன்னு சொல்லுங்க."),
    "explain_fits": ("That fits your step.", "அது உங்க ஸ்டெப்போட பொருந்துது."),
    "explain_not": ("That does not fit your step. Listen to both lines, then tell me again.",
                    "அது உங்க ஸ்டெப்போட பொருந்தல. ரெண்டு லைனையும் கேட்டுட்டு, திரும்ப சொல்லுங்க."),
    "move_add": ("I heard, add.", "எனக்கு கேட்டது, கூட்டல்."),
    "move_subtract": ("I heard, subtract.", "எனக்கு கேட்டது, கழித்தல்."),
    "move_multiply": ("I heard, multiply.", "எனக்கு கேட்டது, பெருக்கல்."),
    "move_divide": ("I heard, divide.", "எனக்கு கேட்டது, வகுத்தல்."),
    "move_move": ("I heard, move to the other side.", "எனக்கு கேட்டது, இன்னொரு பக்கம் கொண்டு போறது."),
    "move_expand": ("I heard, open the bracket.", "எனக்கு கேட்டது, பிராக்கெட்டை பிரிக்குறது."),
    "move_combine": ("I heard, work it out.", "எனக்கு கேட்டது, கணக்கு போட்டு சுருக்குறது."),
    "move_swap": ("I heard, swap the two sides.", "எனக்கு கேட்டது, ரெண்டு பக்கத்தையும் மாத்திப் போடுறது."),
    # progress
    "progress_early": ("Do a few questions first. Then I can tell you how it is going.",
                       "முதல்ல சில கணக்கு போடுங்க. அப்புறம், எப்படி போகுதுன்னு சொல்றேன்."),
    "progress_none": ("I found no mistakes in your last {n} questions.", "உங்க கடைசி {n} கணக்குல, எனக்கு தப்பு எதுவும் தெரியல."),
    "progress_recent": ("{what}: {now} in your last {n} questions.", "{what}: கடைசி {n} கணக்குல {now}."),
    "progress_change": ("{what}: {now} in your last {n} questions, and {before} in the {m} before that.",
                        "{what}: கடைசி {n} கணக்குல {now}, அதுக்கு முன்னாடி {m} கணக்குல {before}."),
    # hands-free
    "stopped": ("I have stopped listening. Press Talk to start again.",
                "கேக்குறதை நிறுத்திட்டேன். திரும்ப ஆரம்பிக்க, “பேசுங்க” பட்டனை அழுத்துங்க."),
    # a photo of a textbook
    "found_one": ("I found one question I can use. Say question 1.", "எனக்கு தெரிஞ்ச கணக்கு ஒண்ணு இருக்கு. கணக்கு 1-ன்னு சொல்லுங்க."),
    "found": ("I found {n} questions I can use. Say a question number.", "எனக்கு தெரிஞ்ச கணக்கு {n} இருக்கு. எந்த கணக்கு வேணும்னு நம்பரை சொல்லுங்க."),
    "photo_question": ("Question {n}.", "கணக்கு {n}."),
    "no_questions": ("I couldn't find a question I can use in that photo.", "அந்த போட்டோல எனக்கு தெரிஞ்ச கணக்கு எதுவும் இல்ல."),
    "bad_photo": ("I couldn't read that photo. Please try again.", "அந்த போட்டோவை என்னால படிக்க முடியல. திரும்ப முயற்சி பண்ணுங்க."),
    "no_such_question": ("There is no question {n}.", "கணக்கு {n} இல்ல."),
    # questions
    "new_question": ("New question.", "புது கேள்வி."),
    "sure_new": ("Put these lines away and start a new question? Say yes or no.",
                 "இந்த லைன்களை எடுத்து வெச்சுட்டு, புது கேள்வி ஆரம்பிக்கலாமா? ஆமா, வேண்டாம், இதுல ஒண்ணு சொல்லுங்க."),
    "say_question": ("Say your new question.", "உங்க புது கேள்வியை சொல்லுங்க."),
    "which": ("Did you mean {first}? Or {second}? Say first, second, or no.",
              "நீங்க சொன்னது, {first}? இல்லனா, {second}? முதல், ரெண்டாவது, வேண்டாம், இதுல ஒண்ணு சொல்லுங்க."),
    "say_new_line": ("Say the new line {n}.", "புது லைன் {n} சொல்லுங்க."),
    "say_line_number": ("Say edit line, then the line number.", "எடிட் லைன்னு சொல்லி, லைன் நம்பரை சொல்லுங்க."),
    "not_added": ("Cancelled. Nothing was added.", "சரி, விட்டுட்டேன். எதுவும் சேர்க்கல."),
    "not_changed": ("Cancelled. Nothing changed.", "சரி, விட்டுட்டேன். எதுவும் மாத்தல."),
    # problems
    "unclear": ("I didn't get that. Please say it again, or say, help.", "எனக்கு புரியல. திரும்ப சொல்லுங்க, இல்லன்னா உதவின்னு சொல்லுங்க."),
    "only_x": ("For now, I can do sums, and equations with one letter. I can't do squares, two letters, or greater than and less than yet.",
               "இப்போதைக்கு சாதாரண கணக்கும், x இருக்குற கணக்கும் மட்டும் தான் எனக்கு தெரியும். ஸ்கொயர், வேற எழுத்து, பெருசு சிறுசு கணக்கெல்லாம் இன்னும் தெரியாது."),
    # when a student is stuck
    "help_start": ("Say your question. Or say, give me a question. Or say, teach me. You can also say all your steps in one go.",
                   "உங்க கணக்கை சொல்லுங்க. இல்லன்னா, ஒரு கணக்கு குடுங்கன்னு சொல்லுங்க. இல்லன்னா, சொல்லிக் குடுங்கன்னு சொல்லுங்க."),
    "help_open": ("Say your next line. To hear your lines, say, read all. To hear an example, say, I'm stuck.",
                  "உங்க அடுத்த லைனை சொல்லுங்க. உங்க லைன்களை கேக்க, எல்லாம் படிங்கன்னு சொல்லுங்க. ஒரு உதாரணம் கேக்க, புரியலன்னு சொல்லுங்க."),
    "help_check": ("To hear where to look, say, why. To hear your lines, say, read all. To hear an example, say, I'm stuck.",
                   "எங்க பாக்கணும்னு தெரிஞ்சுக்க, ஏன்னு கேளுங்க. உங்க லைன்களை கேக்க, எல்லாம் படிங்கன்னு சொல்லுங்க. ஒரு உதாரணம் கேக்க, புரியலன்னு சொல்லுங்க."),
    "help_done": ("This question is finished. For more, say, another question. For your own, say, new question. Or say, my progress.",
                  "இந்த கணக்கு முடிஞ்சது. இன்னும் வேணும்னா, இன்னொரு கணக்குன்னு சொல்லுங்க. உங்க கணக்குக்கு, புது கேள்வின்னு சொல்லுங்க. "
                  "இல்லன்னா, என் முன்னேற்றம்னு சொல்லுங்க."),
    "help_example": ("For the next step, say, next. To hear this one again, say, repeat. To leave the example, say, no.",
                     "அடுத்த ஸ்டெப்புக்கு, அடுத்துன்னு சொல்லுங்க. இதை மறுபடி கேக்க, திரும்ப சொல்லுங்கன்னு சொல்லுங்க. "
                     "உதாரணத்தை விட, வேண்டாம்னு சொல்லுங்க."),
    "say_next": ("When you are ready, say, next.", "ரெடி ஆனதும், அடுத்துன்னு சொல்லுங்க."),
    "example_over": ("That is the end of the example. Now try your own line. To hear your lines, say, read all.",
                     "உதாரணம் முடிஞ்சது. இப்போ உங்க லைனை போடுங்க. உங்க லைன்களை கேக்க, எல்லாம் படிங்கன்னு சொல்லுங்க."),
    "easier": ("Here is an easier question.", "இதோ ஒரு ஈஸியான கணக்கு."),
    "slower": ("I will speak slower now.", "இனிமே மெதுவா பேசறேன்."),
    "faster": ("I will speak at normal speed now.", "இனிமே பழைய வேகத்துல பேசறேன்."),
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

MISTAKES = {  # their names in progress_recent and progress_change
    "sign": ("Sign mistakes", "சைன் தப்பு"),
    "bracket": ("Bracket mistakes", "பிராக்கெட் தப்பு"),
    "divide": ("Dividing mistakes", "வகுத்தல் தப்பு"),
    "other": ("Other mistakes", "மத்த தப்பு"),
}

NAMES = {english: name for name, (english, _) in REPLIES.items()}


def reply(name: str, language: str, **values) -> str:
    text = MORE[language].REPLIES[name] if language in MORE else REPLIES[name][language == TAMIL]
    return text.format(**values)


def mistake(kind: str, language: str) -> str:
    return MORE[language].MISTAKES[kind] if language in MORE else MISTAKES[kind][language == TAMIL]


def service_error(message: str, language: str) -> str:
    """sarvam.py writes its errors in English. Say the same thing in the student's language, or a general message."""
    return message if language == ENGLISH else reply(NAMES.get(message, "service_problem"), language)

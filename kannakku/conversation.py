"""Read-only follow-ups. Only the router sees model output. The notebook speaks verified facts."""
import re

from kannakku import sarvam
from kannakku.checker import check, has_x
from kannakku.moves import find_moves
from kannakku.notebook import ORDINALS
from kannakku.parser import WORDS
from kannakku.replies import ENGLISH, TAMIL

# Never interpolate generated prose.
LESSONS = {
    "different": {
        "te-IN": "ఈ సమీకరణాల సాధనలు వేరు. రెండు వైపులా ఒకే మార్పు చేశారా?",
        "kn-IN": "ಈ ಸಮೀಕರಣಗಳ ಪರಿಹಾರಗಳು ಬೇರೆ. ಎರಡೂ ಕಡೆ ಒಂದೇ ಬದಲಾವಣೆ ಮಾಡಿದಿರಾ?",
        "ml-IN": "ഈ സമവാക്യങ്ങളുടെ ഉത്തരങ്ങൾ വ്യത്യസ്തമാണ്. ഇരുവശത്തും ഒരേ മാറ്റമാണോ ചെയ്തത്?",
        "bn-IN": "সমীকরণ দুটির সমাধান আলাদা। দুই পাশে একই পরিবর্তন করেছ কি?",
        "mr-IN": "या समीकरणांची उत्तरे वेगळी आहेत. दोन्ही बाजूंना सारखाच बदल केला का?",
        "gu-IN": "આ સમીકરણોના ઉકેલ અલગ છે. બંને બાજુ એકસરખો ફેરફાર કર્યો હતો?",
        "pa-IN": "ਇਨ੍ਹਾਂ ਸਮੀਕਰਨਾਂ ਦੇ ਹੱਲ ਵੱਖਰੇ ਹਨ। ਕੀ ਦੋਵੇਂ ਪਾਸੇ ਇੱਕੋ ਬਦਲਾਅ ਕੀਤਾ?",
        "od-IN": "ଏହି ସମୀକରଣ ଦୁଇଟିର ସମାଧାନ ଅଲଗା। ଦୁଇ ପଟେ ସମାନ ପରିବର୍ତ୍ତନ କଲ କି?",
        "en-IN": "These equations have different solutions. Did you change both sides in the same way?",
        "ta-IN": "இந்தச் சமன்பாடுகளின் தீர்வுகள் வேறு. இருபுறமும் ஒரே மாற்றத்தைச் செய்தீர்களா?",
        "hi-IN": "इन समीकरणों के हल अलग हैं। क्या आपने दोनों तरफ एक ही बदलाव किया?",
    },
    "coefficient": {
        "te-IN": "చరరాశిని గుణించే సంఖ్యే గుణకం. మూడు ఎక్స్‌లో అది మూడు.",
        "kn-IN": "ಚರವನ್ನು ಗುಣಿಸುವ ಸಂಖ್ಯೆಯೇ ಗುಣಾಂಕ. ಮೂರು ಎಕ್ಸ್‌ನಲ್ಲಿ ಅದು ಮೂರು.",
        "ml-IN": "ചരത്തെ ഗുണിക്കുന്ന സംഖ്യയാണ് ഗുണകം. മൂന്ന് എക്സിൽ അത് മൂന്നാണ്.",
        "bn-IN": "চলকের সঙ্গে যে সংখ্যা গুণ করা হয় সেটাই সহগ। তিন এক্সে সহগ তিন।",
        "mr-IN": "चलाला गुणणारी संख्या म्हणजे सहगुणक. तीन एक्समध्ये तो तीन आहे.",
        "gu-IN": "ચલને ગુણતી સંખ્યા સહગુણક છે. ત્રણ એક્સમાં તે ત્રણ છે.",
        "pa-IN": "ਚਲ ਨੂੰ ਗੁਣਾ ਕਰਨ ਵਾਲੀ ਸੰਖਿਆ ਗੁਣਾਂਕ ਹੈ। ਤਿੰਨ ਐਕਸ ਵਿੱਚ ਇਹ ਤਿੰਨ ਹੈ।",
        "od-IN": "ଚଳକକୁ ଗୁଣୁଥିବା ସଂଖ୍ୟା ହେଉଛି ସହଗ। ତିନି ଏକ୍ସରେ ସହଗ ତିନି।",
        "en-IN": "A coefficient is the number multiplying a variable. In three x, three is the coefficient of x.",
        "ta-IN": "மாறியைப் பெருக்கும் எண் அதன் குணகம். மூன்று எக்ஸில் எக்ஸின் குணகம் மூன்று.",
        "hi-IN": "चर से गुणा होने वाली संख्या उसका गुणांक है। तीन एक्स में एक्स का गुणांक तीन है।",
    },
    "inverse": {
        "te-IN": "కలిపిన దాన్ని తీసివేయాలి. తీసివేసిన దాన్ని కలపాలి. ఏ గుర్తు వినిపిస్తోంది?",
        "kn-IN": "ಕೂಡಿಸಿದ್ದನ್ನು ಕಳೆಯಿರಿ. ಕಳೆದದ್ದನ್ನು ಕೂಡಿಸಿ. ಯಾವ ಚಿಹ್ನೆ ಕೇಳಿಸುತ್ತದೆ?",
        "ml-IN": "കൂട്ടിയത് കുറച്ചും കുറച്ചത് കൂട്ടിയും പഴയപടി ആക്കാം. ഏത് ചിഹ്നമാണ് കേൾക്കുന്നത്?",
        "bn-IN": "যোগ করলে বিয়োগ করে আর বিয়োগ করলে যোগ করে আগের অবস্থায় ফেরা যায়। কোন চিহ্ন শুনছ?",
        "mr-IN": "बेरीज उलटवायला वजाबाकी आणि वजाबाकी उलटवायला बेरीज करतात. कोणते चिन्ह ऐकू येते?",
        "gu-IN": "સરવાળો ઉલટાવવા બાદબાકી અને બાદબાકી ઉલટાવવા સરવાળો કરીએ. કયું ચિહ્ન સંભળાય છે?",
        "pa-IN": "ਜੋੜ ਨੂੰ ਘਟਾ ਕੇ ਤੇ ਘਟਾਓ ਨੂੰ ਜੋੜ ਕੇ ਉਲਟਦੇ ਹਾਂ। ਕਿਹੜਾ ਚਿੰਨ੍ਹ ਸੁਣਦਾ ਹੈ?",
        "od-IN": "ଯୋଗର ଓଲଟା ବିୟୋଗ ଓ ବିୟୋଗର ଓଲଟା ଯୋଗ। କେଉଁ ଚିହ୍ନ ଶୁଣୁଛ?",
        "en-IN": "Subtracting cancels an added amount. Adding cancels a subtracted amount. Which sign do you hear?",
        "ta-IN": "கூட்டியதை நீக்கக் கழிக்கிறோம். கழித்ததை நீக்கக் கூட்டுகிறோம். எந்தக் குறி கேட்கிறது?",
        "hi-IN": "जोड़ को घटाकर और घटाव को जोड़कर उलटते हैं। कौन सा चिह्न सुनाई देता है?",
    },
    "balance": {
        "te-IN": "సమానార్థక సమీకరణాలకు ఒకే సాధనలు ఉంటాయి. రెండు వైపులా ఒకే సంఖ్యను కలిపినా తీసివేసినా సాధన మారదు.",
        "kn-IN": "ಸಮಾನ ಸಮೀಕರಣಗಳಿಗೆ ಒಂದೇ ಪರಿಹಾರವಿದೆ. ಎರಡೂ ಕಡೆ ಒಂದೇ ಸಂಖ್ಯೆಯನ್ನು ಕೂಡಿಸಿದರೂ ಕಳೆದರೂ ಪರಿಹಾರ ಬದಲಾಗುವುದಿಲ್ಲ.",
        "ml-IN": "തുല്യമായ സമവാക്യങ്ങൾക്ക് ഒരേ ഉത്തരങ്ങളാണ്. ഇരുവശത്തും ഒരേ സംഖ്യ കൂട്ടിയാലും കുറച്ചാലും ഉത്തരം മാറില്ല.",
        "bn-IN": "সমতুল্য সমীকরণের সমাধান একই। দুই পাশে একই সংখ্যা যোগ বা বিয়োগ করলে সমাধান বদলায় না।",
        "mr-IN": "समतुल्य समीकरणांची उत्तरे समान असतात. दोन्ही बाजूंना तीच संख्या मिळवली किंवा वजा केली तरी उत्तर बदलत नाही.",
        "gu-IN": "સમકક્ષ સમીકરણોના ઉકેલ સરખા છે. બંને તરફ એક જ સંખ્યા ઉમેરવા કે બાદ કરવાથી ઉકેલ બદલાતો નથી.",
        "pa-IN": "ਬਰਾਬਰ ਸਮੀਕਰਨਾਂ ਦੇ ਹੱਲ ਇੱਕੋ ਹਨ। ਦੋਵੇਂ ਪਾਸੇ ਇੱਕੋ ਸੰਖਿਆ ਜੋੜਨ ਜਾਂ ਘਟਾਉਣ ਨਾਲ ਹੱਲ ਨਹੀਂ ਬਦਲਦਾ।",
        "od-IN": "ସମତୁଲ୍ୟ ସମୀକରଣର ସମାଧାନ ସମାନ। ଦୁଇ ପଟେ ଏକା ସଂଖ୍ୟା ଯୋଗ କିମ୍ବା ବିୟୋଗ କଲେ ସମାଧାନ ବଦଳେ ନାହିଁ।",
        "en-IN": "Equivalent equations have the same solutions. Adding or subtracting the same amount on both sides preserves them.",
        "ta-IN": "சமான சமன்பாடுகளின் தீர்வுகள் ஒன்றே. இருபுறமும் ஒரே எண்ணைக் கூட்டினாலும் கழித்தாலும் தீர்வு மாறாது.",
        "hi-IN": "समतुल्य समीकरणों के हल समान होते हैं। दोनों तरफ एक ही संख्या जोड़ने या घटाने से हल नहीं बदलता।",
    },
    "hint": {
        "te-IN": "ఎక్స్ ఒక్కటే మిగలాలంటే రెండు వైపులా ఏ వ్యతిరేక క్రియ చేయవచ్చు?",
        "kn-IN": "ಎಕ್ಸ್ ಮಾತ್ರ ಉಳಿಯಲು ಎರಡೂ ಕಡೆ ಯಾವ ವಿರುದ್ಧ ಕ್ರಿಯೆ ಮಾಡಬಹುದು?",
        "ml-IN": "എക്സ് മാത്രം ശേഷിക്കാൻ ഇരുവശത്തും എന്ത് വിപരീത ക്രിയ ചെയ്യാം?",
        "bn-IN": "এক্সকে একা রাখতে দুই পাশে কোন বিপরীত কাজটি করা যায়?",
        "mr-IN": "फक्त एक्स उरण्यासाठी दोन्ही बाजूंना कोणती उलट क्रिया करता येईल?",
        "gu-IN": "એક્સ એકલો રહે તે માટે બંને તરફ કઈ ઊલટી ક્રિયા કરી શકાય?",
        "pa-IN": "ਐਕਸ ਨੂੰ ਇਕੱਲਾ ਕਰਨ ਲਈ ਦੋਵੇਂ ਪਾਸੇ ਕਿਹੜੀ ਉਲਟੀ ਕਿਰਿਆ ਕਰ ਸਕਦੇ ਹੋ?",
        "od-IN": "ଏକ୍ସକୁ ଏକା ରଖିବା ପାଇଁ ଦୁଇ ପଟେ କେଉଁ ଓଲଟା କ୍ରିୟା କରିପାରିବ?",
        "en-IN": "What is keeping x from being alone? Which operation would undo it on both sides?",
        "ta-IN": "எக்ஸ் தனியாக வர எது தடையாக இருக்கிறது? இருபுறமும் எந்தச் செயலால் அதை நீக்கலாம்?",
        "hi-IN": "एक्स को अकेला करने में क्या बाधा है? दोनों तरफ कौन सी उलटी क्रिया कर सकते हैं?",
    },
    "scale": {
        "te-IN": "రెండు వైపులా సున్నా కాని ఒకే సంఖ్యతో గుణించినా భాగించినా సాధన మారదు.",
        "kn-IN": "ಎರಡೂ ಕಡೆ ಸೊನ್ನೆಯಲ್ಲದ ಒಂದೇ ಸಂಖ್ಯೆಯಿಂದ ಗುಣಿಸಿದರೂ ಭಾಗಿಸಿದರೂ ಪರಿಹಾರ ಬದಲಾಗುವುದಿಲ್ಲ.",
        "ml-IN": "ഇരുവശത്തും പൂജ്യമല്ലാത്ത ഒരേ സംഖ്യ കൊണ്ട് ഗുണിച്ചാലും ഹരിച്ചാലും ഉത്തരം മാറില്ല.",
        "bn-IN": "দুই পাশে শূন্য ছাড়া একই সংখ্যা দিয়ে গুণ বা ভাগ করলে সমাধান বদলায় না।",
        "mr-IN": "दोन्ही बाजूंना शून्य नसलेल्या एकाच संख्येने गुणले किंवा भागले तरी उत्तर बदलत नाही.",
        "gu-IN": "બંને તરફ શૂન્ય સિવાયની એક જ સંખ્યા વડે ગુણાકાર કે ભાગાકાર કરવાથી ઉકેલ બદલાતો નથી.",
        "pa-IN": "ਦੋਵੇਂ ਪਾਸੇ ਸਿਫ਼ਰ ਤੋਂ ਬਿਨਾਂ ਇੱਕੋ ਸੰਖਿਆ ਨਾਲ ਗੁਣਾ ਜਾਂ ਭਾਗ ਕਰਨ ਨਾਲ ਹੱਲ ਨਹੀਂ ਬਦਲਦਾ।",
        "od-IN": "ଦୁଇ ପଟେ ଶୂନ ବ୍ୟତୀତ ଏକା ସଂଖ୍ୟାରେ ଗୁଣନ କିମ୍ବା ଭାଗ କଲେ ସମାଧାନ ବଦଳେ ନାହିଁ।",
        "en-IN": "Multiplying or dividing both sides by the same nonzero number preserves the solution.",
        "ta-IN": "இருபுறமும் பூஜ்ஜியம் அல்லாத ஒரே எண்ணால் பெருக்கினாலும் வகுத்தாலும் தீர்வு மாறாது.",
        "hi-IN": "दोनों पक्षों को शून्य के अलावा एक ही संख्या से गुणा या भाग करने पर हल नहीं बदलता।",
    },
}

CONCEPTS = {  # what a maths word means, in English and Tamil
    "variable": ("A variable is a symbol for a value that can vary or may be unknown.",
                 "மாறி என்பது மாறக்கூடிய அல்லது தெரியாத மதிப்பைக் குறிக்கும் குறியீடு."),
    "constant": ("A constant term stays the same when the variable changes.",
                 "மாறியின் மதிப்பு மாறினாலும் மாறிலியின் மதிப்பு மாறாது."),
    "equation": ("An equation says the expressions on either side of the equals sign have equal values.",
                 "சமன்பாடு என்பது சமக்குறியின் இரு புறமும் உள்ள கோவைகளின் மதிப்புகள் சமம் என்று சொல்கிறது."),
    "fraction": ("A fraction represents division. The numerator is divided by the denominator, which must be nonzero.",
                 "பின்னத்தில் தொகுதியை பகுதியால் வகுக்கிறோம். பகுதி பூஜ்ஜியமாக இருக்கக் கூடாது."),
}


# 105B also picks "coefficient" for "what does x mean" and "what is a constant", so the student must really ask about one
COEFFICIENT = re.compile("co-?efficient|number (?:in front|before)|குணக|கெழு|गुणांक|गुणक|గుణక|ಗುಣಾಂಕ|ಗುಣಕ|ഗുണക|ഗുണാങ്ക|সহগ|গুণাঙ্ক|"
                         "ગુણક|ગુણાંક|ਗੁਣਾਂਕ|ਗੁਣਕ|ଗୁଣାଙ୍କ|ଗୁଣକ|ସହଗ", re.IGNORECASE)


def lesson(turn, topic):
    words = LESSONS[topic]
    language = turn.language
    turn.say.append({"text": words[language], "language": language, "side": "centre"})


def respond(turn, route=None):
    # load() already recomputed statuses. Send only canonical sides, never raw transcripts or undo snapshots.
    lines = turn.book["lines"]
    asked = turn.line_number()[0]
    shown = {1, *range(len(lines) - 4, len(lines) + 1), *((asked - 1, asked) if asked else ())}
    context = [{"line": row["id"], **row["meaning"], "status": row["status"]} for row in lines if row["id"] in shown]
    last = turn.last if turn.last and turn.last["times"] else None
    route = route or sarvam.question_topic(turn.text, turn.language, context, last and last["topic"])
    topic, number, other = route["topic"], route["line"], route["other"]
    if topic == "follow":
        if not last:
            return False
        from kannakku.dialogue import differently  # here, because it imports from this file
        differently(turn)
        return True
    # Implicit references point to the latest step. Do not let a guessed index redirect them.
    numbered = any(w.isdecimal() or w in ORDINALS or isinstance(WORDS.get(w), int) for w in turn.words)
    if asked is None and not numbered and not turn.words & {"earlier", "previous", "middle", "last", "original", "final"}:
        number, other = None, None
        if topic in ("hint", "compare") and {"this", "step"} <= turn.words:
            topic = "compare"
    elif asked is not None and topic in ("mistake", "hint", "compare") and other is None:
        number = asked
    if topic == "walk" and not numbered:
        number, other = None, None
    if topic == "unknown" and {"why", "both", "sides"} <= turn.words:
        topic = "balance"  # 105B misses "why do we do the same on both sides"
    if topic == "unknown" or topic == "coefficient" and not COEFFICIENT.search(turn.text):
        return False
    return explain(turn, topic, number, other)


def explain(turn, topic: str, number: int | None = None, other: int | None = None) -> bool:
    """Say our own sentences about this topic. turn.topic lets the student ask for it in another way."""
    lines = turn.book["lines"]
    for ref in (number, other):
        if ref is not None and not turn.line_exists(ref):
            return True
    turn.explained_topic(topic, number, other)
    if topic in CONCEPTS:
        in_tamil = turn.language == TAMIL
        turn.say.append({"text": CONCEPTS[topic][in_tamil], "language": TAMIL if in_tamil else ENGLISH, "side": "centre"})
    elif topic in ("inverse", "coefficient", "balance", "scale"):
        lesson(turn, topic)
    elif not lines:
        turn.topic = None
        turn.tell("empty")
    elif topic == "walk":
        walk(turn, number or 1, other or len(lines))
    elif topic == "mistake":
        turn.why(number)
    else:
        target = lines[(number or len(lines)) - 1]
        index = target["id"]
        if target.get("depends_on") and not other:
            turn.feedback(target)
        elif topic == "hint" and target["status"] == "check":
            turn.why(index)
        elif not has_x(target["meaning"]) and not other:
            turn.say_check([target], one=True)
        elif topic == "hint":
            if turn.is_finished() or target["status"] == "unverified":
                turn.say_check([target], one=True)
            else:
                turn.tell("line", n=index)
                lesson(turn, "hint")
        else:
            compare(turn, lines, index, other)
    return True


def walk(turn, start: int, end: int) -> None:
    """Every line, what our checker says about it, and the rule behind it. Each rule only once."""
    told = set()
    for line in turn.book["lines"][min(start, end) - 1:max(start, end)]:
        turn.read(line)
        if line["status"] == "check" and not line.get("depends_on"):
            turn.why(line["id"])
        elif line["status"] == "ok" and has_x(line["meaning"]):
            topic = rule(turn.book["lines"][turn.compared_with(line) - 1]["meaning"], line["meaning"])
            if topic not in told:
                lesson(turn, topic)
            told.add(topic)
    turn.explained_topic("walk", start, end)


def rule(before: dict, after: dict) -> str:
    return "scale" if find_moves(before, after) & {"multiply", "divide"} else "balance"


def compare(turn, lines, index, other):
    if other is None:
        other = next((row["id"] for row in reversed(lines[:index - 1])
                      if row["status"] in ("start", "ok") and has_x(row["meaning"])), None)
    if not other or other == index:
        turn.tell("no_steps")
        return
    first, second = sorted((index, other))
    before, after = (lines[i - 1]["meaning"] for i in (first, second))
    if not has_x(before) or not has_x(after):
        turn.tell("cannot_verify_step")
        return
    verdict = check(before, after)
    if verdict == "unverified":
        turn.tell("cannot_verify_step")
    elif verdict == "check":
        turn.tell("line", n=first)
        turn.tell("line", n=second)
        lesson(turn, "different")
    else:
        turn.tell("line_matches", n=second, other=first)
        lesson(turn, rule(before, after))

"""Rule-based reading of Hindi, Hinglish and English replies.

Two jobs:
1. Safety net: danger and do-not-call are always checked here, even when an LLM is used.
2. Fallback: the full parser runs when there is no API key or the model call fails.
"""
import re
import unicodedata

from app.schemas import CustomerReply

DANGER = [
    r"burning", r"\bsmoke", r"\bspark", r"electric shock", r"\bshock", r"\bfire\b", r"gas leak", r"smell of gas",
    r"\bjal(ne|ne ki|i hui|a hua)\b", r"\bdhu(a|an|aan)\b", r"\bcurrent lag", r"\baag\b", r"chingari",
    "जलने", "जल रह", "धुआं", "धुआँ", "धुंआ", "करंट", "आग लग", "चिंगारी",
]
DO_NOT_CALL = [
    r"(do not|don'?t|never|stop) (ever )?call(ing)?\b", r"no more calls", r"remove my number",
    r"(call|phone) (mat|na|nahi) kar", r"(dobara|phir se) (call|phone) mat", r"(कॉल|फोन|फ़ोन) (मत|ना|न) कर",
]
NOT_HOME = [
    r"(not|won'?t|wont) be (at )?home", r"not (at )?home", r"out of (town|station)",
    r"ghar (par|pe|mein)? ?(nahi|nahin)", "घर (पर|पे|में)? ?(नहीं|नही)",
]
CANCEL = [r"\bcancel", r"visit (nahi|nahin) chahiye", "कैंसल", "कैंसिल", "रद्द"]
HEDGE = [r"\bmaybe\b", r"sometime", r"not sure", r"whenever", r"\bshayad\b", r"dekh(te|o|enge)\b", "शायद", "देखते"]
QUESTION = [r"\?", r"^how (much|long|can|do)", r"^(what|which|when|will|do you|is there)\b", r"\bkitn[aeio]\b", "कितन", "क्या .*(है|हैं)$"]

APPLIANCES = {
    "washing machine": [r"washing machine", "वॉशिंग मशीन", "वाशिंग मशीन"],
    "refrigerator": [r"\bfridge", r"refrigerator", "फ्रिज", "फ्रिज़"],
    "air conditioner": [r"\bac\b", r"\ba\.c\.", r"air conditioner", "एसी", "ए सी"],
    "geyser": [r"\bgeyser", "गीजर", "गीज़र"],
    "microwave": [r"microwave", "माइक्रोवेव"],
    "television": [r"\btv\b", r"television", "टीवी"],
    "water purifier": [r"water purifier", r"\bro\b", "आरओ", "प्यूरीफायर"],
}
PROBLEMS = {
    "burning smell": [r"burning", r"jalne ki", "जलने की"],
    "smoke": [r"\bsmoke", r"\bdhu(a|an|aan)\b", "धुआं", "धुआँ"],
    "sparks": [r"\bspark", "चिंगारी"],
    "electric shock": [r"\bshock", r"current lag", "करंट"],
    "not cooling": [r"not cool", r"no cooling", r"thand[ai] nah", r"cooling nah", "ठंडा नह", "ठंडी नह", "कूलिंग नह"],
    "not heating": [r"not heat", r"no hot water", r"garam nah", "गर्म नह", "गरम नह"],
    "water leak": [r"\bleak", r"paani (gir|tapak)", r"pani (gir|tapak)", "पानी गिर", "पानी टपक", "लीक"],
    "loud noise": [r"noise", r"noisy", r"awa+z", "आवाज"],
    "not spinning": [r"not spin", r"ghoom nah", "घूम नह"],
    "not turning on": [r"not (turning|switching) on", r"(won'?t|does not|doesn'?t) (turn|switch|start)", r"(chalu|on) nah", "चालू नह", "ऑन नह"],
    "no picture": [r"no picture", r"screen (is )?(black|blank)", "तस्वीर नह"],
    "not working": [r"not working", r"stopped working", r"(kaam|kam) nah", r"chal nah", r"kharab", "काम नह", "चल नह", "खराब", "ख़राब"],
}
HINDI_WORDS = r"\b(hai|nahi|nahin|mera|meri|ghar|baje|kal|parso|subah|dopahar|shaam|sham|paas|mat|karo|kitna|kitne|raha|rahi|ke|ka|ki|mujhe|karna|dobara)\b"

NUMBERS = {
    "ten": 10, "eleven": 11, "twelve": 12, "nine": 9, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "one": 1,
    "nau": 9, "das": 10, "gyarah": 11, "barah": 12, "ek": 1, "teen": 3, "char": 4, "chaar": 4, "paanch": 5, "chhe": 6,
    "ग्यारह": 11, "बारह": 12, "चार": 4, "पांच": 5, "पाँच": 5, "नौ": 9, "दस": 10, "एक": 1, "दो": 2, "तीन": 3, "छह": 6, "छः": 6,
}
SLOT_BY_HOUR = {9: "09-11", 10: "09-11", 11: "11-13", 12: "11-13", 14: "14-16", 15: "14-16", 16: "16-18", 17: "16-18"}
SLOT_START = {9: "09-11", 11: "11-13", 14: "14-16", 16: "16-18"}
VAGUE_TIMES = [
    (r"\bmorning\b|\bsubah\b|सुबह", ["09-11", "11-13"]),
    (r"after ?noon|after lunch|\bdopahar\b|lunch ke baad|दोपहर|लंच के बाद", ["14-16", "16-18"]),
    (r"\bevening\b|\bsha+m\b|शाम", ["16-18"]),
    (r"any ?time|kabhi bhi|कभी भी", ["09-11", "11-13", "14-16", "16-18"]),
]


def normalize(text: str) -> str:
    """Lower case, plain apostrophes, 0-9 digits, and no nukta dot (so ज़ and ज match)."""
    text = unicodedata.normalize("NFC", text.lower()).replace("\u093c", "").replace("’", "'")
    return text.translate(str.maketrans("०१२३४५६७८९", "0123456789"))


def _any(patterns: list[str], text: str) -> bool:
    """Search text that is already normalized."""
    return any(re.search(unicodedata.normalize("NFC", p).replace("\u093c", ""), text) for p in patterns)


def _first(table: dict[str, list[str]], text: str) -> str | None:
    return next((name for name, patterns in table.items() if _any(patterns, text)), None)


def is_dangerous(text: str) -> bool:
    return _any(DANGER, normalize(text))


def wants_no_calls(text: str) -> bool:
    return _any(DO_NOT_CALL, normalize(text))


def _number(word: str) -> int | None:
    return int(word) if word.isdigit() else NUMBERS.get(word)


def find_time(text: str) -> tuple[str | None, list[str]]:
    """Return (exact slot, possible slots). Only a clear time gives an exact slot."""
    word = r"(\d{1,2}|" + "|".join(sorted(NUMBERS, key=len, reverse=True)) + r"|do)"
    clock = r"(?::\d\d)?\s*(?:am|pm|a\.m\.|p\.m\.|baje|बजे|o'?clock)?\s*"
    found = None

    pair = re.search(rf"(?<!\w){word}{clock}(?:-|–|to|se|से)\s*{word}(?!\w)", text)
    if pair:
        start, end = _number(pair[1]) or 2, _number(pair[2]) or 2  # "do" is 2 in Hindi
        start = start + 12 if 1 <= start <= 6 else start
        end = end + 12 if 1 <= end <= 6 else end
        if SLOT_START.get(start) and end == start + 2:
            found = SLOT_START[start]
    else:
        single = re.search(rf"(?<!\w){word}(?::\d\d)?\s*(am|pm|a\.m\.|p\.m\.|baje|बजे|o'?clock)", text)
        if single:
            hour = _number(single[1]) or 2
            hour = hour + 12 if 1 <= hour <= 6 else hour
            found = SLOT_BY_HOUR.get(hour)

    if found:
        return (None, [found]) if _any(HEDGE, text) else (found, [])
    for pattern, slots in VAGUE_TIMES:
        if re.search(pattern, text):
            exact = slots[0] if len(slots) == 1 and not _any(HEDGE, text) else None
            return exact, [] if exact else slots
    return None, []


def _find_day(text: str) -> str | None:
    if re.search(r"day after|\bparso+n?\b|परसों", text):
        return "day_after_tomorrow"
    if re.search(r"\btomorrow\b|\bkal\b", text) or re.search(r"(^|\s)कल(\s|$|,)", text):
        return "tomorrow"
    return None


def _find_landmark(text: str) -> str | None:
    english = re.search(r"\b(near|opposite|behind|next to|beside)\s+(?:the\s+)?([^,.;?!]+)", text, re.I)
    if english:
        place = re.split(r"\s+(?:and|but|please|at \d|my|the)\s+", english[2])[0].strip()
        return f"{english[1].lower()} {place}"
    words = {"ke paas": "near", "ke pas": "near", "ke saamne": "opposite", "ke samne": "opposite", "ke peeche": "behind",
             "के पास": "near", "के सामने": "opposite", "के पीछे": "behind"}
    hindi = re.search(rf"([^,.;?!।]+?)\s+({'|'.join(words)})", text, re.I)
    if hindi:
        place = re.sub(r"^(ghar|mera ghar|घर|मेरा घर|aur|और)\s+", "", hindi[1].strip(), flags=re.I)
        return f"{words[hindi[2].lower()]} {place}"
    return None


def _find_question(text: str) -> str | None:
    for sentence in re.split(r"(?<=[.?!।])\s+", text):
        if _any(QUESTION, normalize(sentence.strip())):
            return sentence.strip()
    return None


def parse_reply(text: str) -> CustomerReply:
    low = normalize(text)
    slot, possible = find_time(low)
    if wants_no_calls(low):
        intent = "do_not_call"
    elif _any(NOT_HOME, low):
        intent = "not_home"
    elif _any(CANCEL, low) and not _find_question(text):
        intent = "cancel"
    else:
        intent = "give_details"
    is_hindi = bool(re.search(r"[\u0900-\u097F]", text)) or len(re.findall(HINDI_WORDS, low)) >= 2
    return CustomerReply(
        language="hi" if is_hindi else "en",
        intent=intent,
        appliance=_first(APPLIANCES, low),
        problem=_first(PROBLEMS, low),
        landmark=_find_landmark(text),
        preferred_day=_find_day(low),
        preferred_slot=slot,
        possible_slots=possible,
        urgent=is_dangerous(low),
        question=_find_question(text),
    )

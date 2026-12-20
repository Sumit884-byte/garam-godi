"""Scripted check-in: the same five questions and output, with no language model.

Used when Bedrock is unavailable, or always when AGENT_MODE=fallback. It is careful
by design: anything it cannot read clearly counts as unclear and is asked again.
"""
import re

import texts

DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

# Longer phrases come first, because "ठंडे नहीं" must win over "ठंडे".
PATTERNS = {
    "feet_cold": [
        (False, r"(ठंडे?|ठंडा|thand\w*|cold)\s*(नहीं|nahi\w*|nai)|not\s+(\w+\s+)?cold|(गरम|गर्म|garam|warm)(?!\s*(नहीं|nahi|nai))"),
        (True, r"ठंड|thand|cold|(गरम|गर्म|garam)\s*(नहीं|nahi|nai)|not\s+warm"),
    ],
    "feeding": [
        ("none", r"बिल्कुल\s*(भी\s*)?नहीं|bilkul\s*(bhi\s*)?nahi|not at all|नहीं\s*पी|nahi\s*pee?|(दूध|doodh)\s*(छोड़|chhod|chod)|(not|n't|stopped|refus\w*)\s*(\w+\s+)?(feed|drink|eat|suck)"),
        ("less", r"कम|\bkam\b|थोड़ा|thoda|thora|\bless\b|\blittle\b"),
        ("well", r"पहले जैसा|pehle jaisa|ठीक|अच्छ|theek|thik|acch?h?a|\bwell\b|as usual|normal|\bfine\b|\bgood\b"),
    ],
    "hard_to_wake": [
        (False, r"(मुश्किल|दिक्कत|mushkil|dikkat)\s*(नहीं|nahi|nai)|आराम से|आसानी|aaram se|aasani|asani|turant|तुरंत|wakes? (up )?(easily|fine|normally)|not (hard|difficult)"),
        (True, r"मुश्किल|mushkil|(जाग|उठ|jaa?g|uth)\S*\s*(ही\s*|hi\s*)?(नहीं|nahi|nai)|(नहीं|nahi|nai)\s*(जाग|उठ|jaa?g|uth)|सुस्त|sust|\bhard\b|difficult|(not|n't|won't)\s*wak"),
    ],
    "chest_indrawing": [
        (False, r"(धँस|धंस|dhans|dhas)\S*\s*(नहीं|nahi|nai)|(नहीं|nahi|nai)\s*(धँस|धंस|dhans|dhas)|ठीक|theek|thik|normal|not pull|n't pull|doesn't"),
        (True, r"धँस|धंस|dhans|dhas|अंदर|andar|pull|\bsinks?\b"),
    ],
}
YES = re.compile(r"^\s*(हाँ|हां|जी हाँ|जी हां|जी|haa?n?|ji|yes|yeah|yep)(?=[\s,.!।]|$)", re.I)
NO = re.compile(r"^\s*(जी नहीं|नहीं|ना|ji nahi|nahi\w*|nai|no|nope)(?=[\s,.!।]|$)", re.I)
NOT_SURE = re.compile(r"पता नहीं|pata nahi|not sure|don'?t know|मालूम नहीं|malum nahi", re.I)

HOURS_WORDS = [
    (0.5, r"आधा|aadha|half"), (1.5, r"डेढ़|dedh"), (2.5, r"ढाई|dhai"),
    (1, r"एक|\bek\b|\bone\b"), (2, r"दो|\bdo\b|\btwo\b"), (3, r"तीन|\bteen\b|\bthree\b"),
    (4, r"चार|\bchaa?r\b|\bfour\b"), (5, r"पाँच|पांच|\bpaa?nch\b|\bfive\b"), (6, r"छह|छः|\bchh?e\b|\bsix\b"),
]


def match_option(question: str, text: str):
    """Exact tap on a quick answer. Returns (matched, value); value None means "not sure"."""
    text = text.strip()
    if text in texts.NOT_SURE.values():
        return True, None
    for value, label in texts.OPTIONS[question]:
        if text in label.values():
            return True, value
    return False, None


def parse_hours(text: str):
    text = text.translate(DIGITS).lower()
    number = re.search(r"\d+(\.\d+)?", text)
    value = float(number[0]) if number else next(
        (v for v, pattern in HOURS_WORDS if re.search(pattern, text)), None
    )
    if value is not None:
        if re.search(r"मिनट|minute|\bmin\b", text):
            value /= 60
        return round(value, 1) if 0 <= value <= 24 else None
    if re.search(r"नहीं|nahi|\bnot\b|\bno\b|\bnone\b", text):
        return 0.0
    return None


def parse(question: str, text: str):
    """The answer to `question`, or None if it is not clear."""
    text = text.strip().lower()
    if NOT_SURE.search(text):
        return None
    if question == "kmc_hours":
        return parse_hours(text)
    hits = [value for value, pattern in PATTERNS[question] if re.search(pattern, text)]
    if hits:
        return hits[0]
    if question != "feeding":
        if NO.match(text):
            return False
        if YES.match(text):
            return True
    return None


def next_line(question: str, lang: str, understood: bool) -> str:
    lead = texts.THANKS if understood else texts.UNCLEAR
    return f"{lead[lang]} {texts.QUESTIONS[question][lang]}"

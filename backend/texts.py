"""All fixed wording, in Hindi (hi), English (en) and romanised Hindi for SMS (sms)."""

LANGS = ("hi", "en")


def norm_lang(lang) -> str:
    return lang if lang in LANGS else "hi"


REASONS = {
    "feeding_none": {"hi": "दूध बिल्कुल नहीं पी रहा", "en": "Not feeding at all", "sms": "doodh bilkul nahi"},
    "hard_to_wake": {"hi": "जगाने पर मुश्किल से जागता है", "en": "Hard to wake", "sms": "jagana mushkil"},
    "chest_indrawing": {"hi": "साँस लेते समय छाती धँसती है", "en": "Chest pulls in while breathing", "sms": "chhati dhansti hai"},
    "feet_cold_low_weight": {"hi": "पैर ठंडे हैं और जन्म का वज़न 2 किलो से कम", "en": "Cold feet and birth weight under 2 kg", "sms": "pair thande, wazan 2kg se kam"},
    "feet_cold": {"hi": "पैर ठंडे हैं", "en": "Cold feet", "sms": "pair thande"},
    "feeding_less": {"hi": "दूध कम पी रहा है", "en": "Feeding less than usual", "sms": "doodh kam"},
    "kmc_low": {"hi": "ठंडी रात में 2 घंटे से कम सीने से लगाया", "en": "Under 2 hours of kangaroo care on a cold night", "sms": "KMC 2 ghante se kam"},
    "incomplete": {"hi": "कुछ सवालों का जवाब नहीं मिला", "en": "Some questions were not answered", "sms": "jawab adhure"},
}

GUIDE = {
    "call_108": {"hi": "अभी 108 पर फ़ोन करें और बच्चे को अस्पताल ले जाएँ।", "en": "Call 108 now and take the baby to hospital."},
    "skin_to_skin": {"hi": "बच्चे को सीने से लगाएँ, त्वचा से त्वचा, और ऊपर से कंबल ओढ़ें।", "en": "Hold the baby skin-to-skin on your chest, with a blanket over you both."},
    "cap_socks": {"hi": "बच्चे को टोपी और मोज़े पहनाएँ।", "en": "Put a cap and socks on the baby."},
    "keep_warm_travel": {"hi": "रास्ते में भी बच्चे को सीने से लगाकर रखें।", "en": "Keep the baby against your chest on the way too."},
    "feed_now": {"hi": "अभी दूध पिलाएँ, फिर हर 2 घंटे में।", "en": "Feed the baby now, then every 2 hours."},
    "feed_often": {"hi": "रात में भी हर 2 से 3 घंटे में दूध पिलाएँ।", "en": "Keep feeding every 2 to 3 hours, at night too."},
    "watch_signs": {"hi": "बच्चा दूध छोड़ दे, मुश्किल से जागे या छाती धँसे, तो तुरंत 108 पर फ़ोन करें।", "en": "If the baby stops feeding, is hard to wake, or the chest pulls in, call 108 at once."},
}

QUESTIONS = {
    "feet_cold": {
        "hi": "बच्चे के पैर छूकर देखिए। क्या पैर ठंडे लग रहे हैं?",
        "en": "Please touch the baby's feet. Do they feel cold?",
    },
    "feeding": {
        "hi": "बच्चा दूध कैसे पी रहा है: पहले जैसा, पहले से कम, या बिल्कुल नहीं?",
        "en": "How is the baby feeding: as usual, less than usual, or not at all?",
    },
    "kmc_hours": {
        "hi": "आज आपने बच्चे को कुल कितने घंटे सीने से लगाकर रखा, त्वचा से त्वचा?",
        "en": "How many hours today did you hold the baby skin-to-skin on your chest?",
    },
    "hard_to_wake": {
        "hi": "क्या बच्चे को दूध के लिए जगाना मुश्किल हो रहा है?",
        "en": "Is it hard to wake the baby for a feed?",
    },
    "chest_indrawing": {
        "hi": "बच्चे की छाती देखिए। साँस लेते समय क्या छाती अंदर की ओर धँसती है?",
        "en": "Look at the baby's chest. Does it pull inwards with each breath?",
    },
}

NOT_SURE = {"hi": "पता नहीं", "en": "Not sure"}

# One-tap answers. Tapping one is read exactly, without the language model.
OPTIONS = {
    "feet_cold": [
        (True, {"hi": "हाँ, ठंडे हैं", "en": "Yes, cold"}),
        (False, {"hi": "नहीं, गरम हैं", "en": "No, warm"}),
    ],
    "feeding": [
        ("well", {"hi": "पहले जैसा", "en": "As usual"}),
        ("less", {"hi": "पहले से कम", "en": "Less than usual"}),
        ("none", {"hi": "बिल्कुल नहीं", "en": "Not at all"}),
    ],
    "kmc_hours": [
        (0, {"hi": "आज नहीं रखा", "en": "Not today"}),
        (1, {"hi": "लगभग 1 घंटा", "en": "About 1 hour"}),
        (2, {"hi": "2 से 3 घंटे", "en": "2 to 3 hours"}),
        (4, {"hi": "4 घंटे या ज़्यादा", "en": "4 hours or more"}),
    ],
    "hard_to_wake": [
        (True, {"hi": "हाँ, मुश्किल है", "en": "Yes, hard to wake"}),
        (False, {"hi": "नहीं, आराम से जागता है", "en": "No, wakes easily"}),
    ],
    "chest_indrawing": [
        (True, {"hi": "हाँ, धँसती है", "en": "Yes, it pulls in"}),
        (False, {"hi": "नहीं, ठीक है", "en": "No, it looks normal"}),
    ],
}

GREETING = {
    "hi": "नमस्ते {name} जी। आज रात बच्चे का हाल जानने के लिए पाँच छोटे सवाल हैं।",
    "en": "Namaste {name}. Here are five short questions to check on your baby tonight.",
}
GREETING_COLD = {
    "hi": "नमस्ते {name} जी। आज रात ठंड ज़्यादा है, इसलिए बच्चे का हाल जानने के लिए पाँच छोटे सवाल हैं।",
    "en": "Namaste {name}. It is a cold night, so here are five short questions to check on your baby.",
}
UNCLEAR = {"hi": "माफ़ कीजिए, मैं समझ नहीं पाई।", "en": "Sorry, I did not understand that."}
THANKS = {"hi": "ठीक है।", "en": "Thank you."}

RESULT = {
    "RED": {
        "hi": "बच्चे को अभी डॉक्टर की ज़रूरत है। अभी 108 पर फ़ोन करें।",
        "en": "Your baby needs a doctor now. Call 108 right away.",
    },
    "AMBER": {
        "hi": "बच्चे को आज रात ज़्यादा गरमाहट और देखभाल चाहिए।",
        "en": "Your baby needs extra warmth and care tonight.",
    },
    "GREEN": {
        "hi": "आपके जवाबों में कोई ख़तरे का निशान नहीं मिला। बच्चे को ऐसे ही गरम रखें।",
        "en": "Your answers show no danger signs. Keep your baby warm like this.",
    },
}
ASHA_TOLD = {
    "hi": "आपकी आशा दीदी को संदेश भेज दिया गया है।",
    "en": "A message has been sent to your ASHA worker.",
}
ASHA_NOT_TOLD = {
    "hi": "अपनी आशा दीदी को भी फ़ोन करके बताएँ।",
    "en": "Please phone your ASHA worker as well.",
}
ASHA_LISTED = {
    "hi": "आपका घर आशा दीदी की आज की सूची में है। वे आज रात या कल सुबह आएँगी।",
    "en": "Your home is on your ASHA worker's list for a visit tonight or tomorrow morning.",
}


def reasons(codes, lang):
    return [REASONS[c][lang] for c in codes if c in REASONS]


def guide(codes, lang):
    return [GUIDE[c][lang] for c in codes if c in GUIDE]


def options(question, lang):
    return [label[lang] for _, label in OPTIONS[question]] + [NOT_SURE[lang]]

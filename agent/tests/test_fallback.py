import pytest
from fallback_flow import parse


@pytest.mark.parametrize("question,text,expected", [
    ("feet_cold", "हाँ ठंडे हैं", True),
    ("feet_cold", "pair thande lag rahe hain", True),
    ("feet_cold", "ठंडे नहीं हैं", False),
    ("feet_cold", "garam hain", False),
    ("feet_cold", "गरम नहीं हैं", True),
    ("feet_cold", "haan", True),
    ("feet_cold", "no they are warm", False),
    ("feet_cold", "पता नहीं", None),
    ("feet_cold", "मौसम कैसा है", None),
    ("feeding", "doodh kam pi raha hai", "less"),
    ("feeding", "bilkul nahi pi raha", "none"),
    ("feeding", "दूध नहीं पी रहा", "none"),
    ("feeding", "not feeding at all", "none"),
    ("feeding", "ठीक से पी रहा है", "well"),
    ("feeding", "haan", None),
    ("kmc_hours", "do ghante", 2),
    ("kmc_hours", "३ घंटे", 3),
    ("kmc_hours", "30 minute", 0.5),
    ("kmc_hours", "डेढ़ घंटा", 1.5),
    ("kmc_hours", "आज नहीं रखा", 0),
    ("kmc_hours", "50 ghante", None),
    ("hard_to_wake", "jaag nahi raha", True),
    ("hard_to_wake", "उठ ही नहीं रहा", True),
    ("hard_to_wake", "mushkil nahi hai", False),
    ("hard_to_wake", "aaram se uth jata hai", False),
    ("hard_to_wake", "नहीं", False),
    ("chest_indrawing", "हाँ, अंदर जाती है", True),
    ("chest_indrawing", "nahi dhansti", False),
    ("chest_indrawing", "yes it pulls in", True),
])
def test_parse(question, text, expected):
    assert parse(question, text) == expected

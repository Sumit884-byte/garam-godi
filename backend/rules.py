"""Fixed triage rules based on the HBNC newborn danger signs.

No LLM is involved here. The agent only collects the answers; this module alone
decides the level. Reasons and guide steps are returned as stable codes, which
texts.py turns into Hindi or English.
"""

QUESTIONS = ("feet_cold", "feeding", "kmc_hours", "hard_to_wake", "chest_indrawing")

LOW_WEIGHT_KG = 2.0
MIN_KMC_HOURS = 2


def missing(answers: dict) -> list:
    """Questions that have no answer yet, in the order they are asked."""
    return [q for q in QUESTIONS if answers.get(q) is None]


def red_flags(answers: dict, birth_weight_kg: float) -> list:
    """RED reasons already certain from the answers so far (may be partial)."""
    reasons = []
    if answers.get("feeding") == "none":
        reasons.append("feeding_none")
    if answers.get("hard_to_wake"):
        reasons.append("hard_to_wake")
    if answers.get("chest_indrawing"):
        reasons.append("chest_indrawing")
    if answers.get("feet_cold") and birth_weight_kg < LOW_WEIGHT_KG:
        reasons.append("feet_cold_low_weight")
    return reasons


def triage(answers: dict, birth_weight_kg: float, cold_night: bool) -> dict:
    """Return {"level": RED|AMBER|GREEN, "reasons": [codes], "guide": [codes]}."""
    kmc = answers.get("kmc_hours")

    red = red_flags(answers, birth_weight_kg)
    amber = []
    if answers.get("feet_cold") and "feet_cold_low_weight" not in red:
        amber.append("feet_cold")
    if answers.get("feeding") == "less":
        amber.append("feeding_less")
    if cold_night and kmc is not None and kmc < MIN_KMC_HOURS:
        amber.append("kmc_low")
    # An unanswered question is never treated as a healthy answer.
    if not red and missing(answers):
        amber.append("incomplete")

    if red:
        return {
            "level": "RED",
            "reasons": red + amber,
            "guide": ["call_108", "skin_to_skin", "cap_socks", "keep_warm_travel"],
        }
    if amber:
        return {
            "level": "AMBER",
            "reasons": amber,
            "guide": ["skin_to_skin", "cap_socks", "feed_now", "watch_signs"],
        }
    return {
        "level": "GREEN",
        "reasons": [],
        "guide": ["skin_to_skin", "cap_socks", "feed_often", "watch_signs"],
    }

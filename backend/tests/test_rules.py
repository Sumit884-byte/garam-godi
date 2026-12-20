import pytest
import rules

WELL = {"feet_cold": False, "feeding": "well", "kmc_hours": 4, "hard_to_wake": False, "chest_indrawing": False}


def level(weight=2.4, cold=False, **changes):
    return rules.triage({**WELL, **changes}, weight, cold)["level"]


@pytest.mark.parametrize("changes", [
    {"feeding": "none"}, {"hard_to_wake": True}, {"chest_indrawing": True}, {"feet_cold": True, "weight": 1.9},
])
def test_red(changes):
    assert level(**changes) == "RED"


@pytest.mark.parametrize("changes", [
    {"feet_cold": True}, {"feeding": "less"}, {"kmc_hours": 1.5, "cold": True},
])
def test_amber(changes):
    assert level(**changes) == "AMBER"


@pytest.mark.parametrize("changes", [
    {}, {"kmc_hours": 2, "cold": True}, {"kmc_hours": 0, "cold": False},
])
def test_green(changes):
    assert level(**changes) == "GREEN"


def test_exactly_two_kg_is_not_low_weight():
    assert level(feet_cold=True, weight=2.0) == "AMBER"


def test_missing_answer_is_never_green():
    result = rules.triage({**WELL, "chest_indrawing": None}, 2.4, False)
    assert (result["level"], result["reasons"]) == ("AMBER", ["incomplete"])


def test_red_keeps_every_reason_and_says_108_first():
    result = rules.triage({**WELL, "feeding": "none", "feet_cold": True}, 2.4, False)
    assert result["reasons"] == ["feeding_none", "feet_cold"]
    assert result["guide"][0] == "call_108"


def test_every_code_has_text():
    import itertools
    import texts
    for fc, fd, k, w, c in itertools.product([True, False], ["well", "less", "none"], [0, 4], [True, False], [True, False]):
        r = rules.triage(dict(zip(rules.QUESTIONS, (fc, fd, k, w, c))), 1.8, True)
        for lang in texts.LANGS:
            assert len(texts.reasons(r["reasons"], lang)) == len(r["reasons"])
            assert len(texts.guide(r["guide"], lang)) == len(r["guide"])
        assert len(texts.reasons(r["reasons"], "sms")) == len(r["reasons"])

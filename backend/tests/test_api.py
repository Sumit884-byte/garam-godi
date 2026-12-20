import json
from datetime import datetime

import pytest

import api
import asha_digest
import cold_night
import seed
import store


def call(method, path, body=None, **query):
    res = api.handler({
        "rawPath": path, "queryStringParameters": query or None,
        "requestContext": {"http": {"method": method}}, "body": json.dumps(body) if body is not None else None,
    }, None)
    return res["statusCode"], json.loads(res["body"])


@pytest.fixture
def seeded(aws):
    seed.seed_households()
    seed.seed_checkins()


@pytest.fixture
def forecast(monkeypatch):
    temps = {}
    monkeypatch.setattr(cold_night, "fetch_min_temps", lambda villages: {v: temps.get(v, 15.0) for v in villages})
    return temps


def test_household(seeded):
    status, home = call("GET", "/households/1", lang="en")
    assert status == 200
    assert home == {"id": "1", "motherName": "Sunita", "lang": "hi", "village": "Ladpura",
                    "babyAgeDays": 9, "birthWeightKg": 2.1, "coldTonight": False}
    assert call("GET", "/households/1")[1]["motherName"] == "सुनीता"
    assert call("GET", "/households/99")[0] == 404


def test_asha_list_is_ranked(seeded):
    _, rows = call("GET", "/asha/rekha/tonight", lang="en")
    order = [r["triage"] for r in rows]
    assert len(rows) == 12
    assert order == sorted(order, key=asha_digest.RANK.get)
    assert rows[0]["motherName"] == "Meena"
    assert rows[0]["reasons"] == ["Cold feet and birth weight under 2 kg", "Feeding less than usual"]


def test_dashboard(seeded):
    _, d = call("GET", "/dashboard")
    assert d["counts"] == {"RED": 1, "AMBER": 2, "PENDING": 4, "GREEN": 5}
    assert d["kmcHoursAvg"] == 3.6
    assert all("phone" not in c for c in d["checkIns"])


def test_forced_cold_night(seeded, forecast):
    status, out = call("POST", "/admin/cold-night", {"forceCold": True})
    assert status == 200 and out["coldTonight"] and out["forced"]
    assert call("GET", "/households/1")[1]["coldTonight"] is True


def test_real_check_is_per_village(seeded, forecast):
    forecast["Digod"] = 10.0
    _, out = call("POST", "/admin/cold-night", {})
    assert out["householdsToCheck"] == 4
    assert call("GET", "/households/5")[1]["coldTonight"] is True
    assert call("GET", "/households/1")[1]["coldTonight"] is False


def test_forecast_failure_is_not_reported_as_warm(seeded, monkeypatch):
    def down(_):
        raise OSError("down")
    monkeypatch.setattr(cold_night, "fetch_min_temps", down)
    assert call("POST", "/admin/cold-night", {})[0] == 500
    assert call("POST", "/admin/cold-night", {"forceCold": True})[0] == 200


def test_bad_json(aws):
    res = api.handler({"rawPath": "/admin/cold-night", "requestContext": {"http": {"method": "POST"}}, "body": "{"}, None)
    assert res["statusCode"] == 400


def test_digest_message():
    def row(name, level, codes=()):
        return {"householdId": name, "motherName": name, "triage": level, "reasonCodes": list(codes)}
    rows = [row("Sunita", "RED", ["feet_cold", "feeding_less"]), row("Meena", "AMBER"), row("Radha", "AMBER"), row("Anita", "GREEN")]
    assert asha_digest.build_message(rows) == \
        "Garam Godi: aaj raat pehle Sunita (RED: pair thande, doodh kam), phir Meena, Radha"
    assert "Jawab nahi mila: Pooja" in asha_digest.build_message([row("Pooja", "PENDING")])


def test_night_runs_until_six_am():
    at = lambda s: datetime.fromisoformat(s + "+05:30")
    assert store.night_key(at("2026-12-21T01:00:00")) == "2026-12-20"
    assert store.night_key(at("2026-12-21T06:00:00")) == "2026-12-21"

"""coldNightCheck: is tonight a cold night in each village?

Runs at 18:00 IST from EventBridge, and on demand from POST /admin/cold-night.
Uses the Open-Meteo forecast minimum for the coming morning (no API key needed).
"""
import json
import logging
import urllib.parse
import urllib.request
from datetime import date, timedelta

import store

log = logging.getLogger()
log.setLevel(logging.INFO)

COLD_LIMIT_C = 10.0


def fetch_min_temps(villages: dict) -> dict:
    """{village: (lat, lon)} -> {village: forecast minimum in deg C for the coming morning}."""
    names = list(villages)
    if not names:
        return {}
    query = urllib.parse.urlencode({
        "latitude": ",".join(str(villages[n][0]) for n in names),
        "longitude": ",".join(str(villages[n][1]) for n in names),
        "daily": "temperature_2m_min",
        "timezone": "Asia/Kolkata",
        "forecast_days": 3,
    })
    with urllib.request.urlopen(f"https://api.open-meteo.com/v1/forecast?{query}", timeout=8) as res:
        data = json.load(res)
    data = data if isinstance(data, list) else [data]
    # A night's low comes just before dawn, so it falls on the next calendar day.
    morning = (date.fromisoformat(store.night_key()) + timedelta(days=1)).isoformat()
    out = {}
    for name, place in zip(names, data):
        daily = place["daily"]
        out[name] = daily["temperature_2m_min"][daily["time"].index(morning)]
    return out


def run(force: bool = False) -> dict:
    homes = store.list_households()
    villages = {h["village"]: (h["lat"], h["lon"]) for h in homes}
    names_hi = {h["village"]: store.label(h, "village", "hi") for h in homes}
    try:
        temps = fetch_min_temps(villages)
    except Exception:
        if not force:
            raise  # A real check must not silently report "not cold".
        log.exception("forecast unavailable, continuing because forceCold is set")
        temps = {}
    state = {
        "forced": force,
        "limitC": COLD_LIMIT_C,
        "checkedAt": store.now_ist().isoformat(timespec="seconds"),
        "villages": {
            v: {"nameHi": names_hi[v], "minC": temps.get(v), "cold": force or temps[v] <= COLD_LIMIT_C}
            for v in villages
        },
    }
    store.put_cold_state(state)
    cold_homes = sum(1 for h in homes if state["villages"][h["village"]]["cold"])
    log.info("cold night check: forced=%s coldHomes=%d villages=%s", force, cold_homes, state["villages"])
    return {**state, "coldTonight": cold_homes > 0, "householdsToCheck": cold_homes}


def handler(event, context):
    return run(force=bool((event or {}).get("forceCold")))

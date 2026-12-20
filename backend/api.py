"""Read endpoints for the web app, plus the demo trigger for the cold-night check."""
import logging
import re

import asha_digest
import cold_night
import store
import texts
from respond import BadRequest, read_json, reply

log = logging.getLogger()
log.setLevel(logging.INFO)


def get_household(hid: str, lang: str) -> dict:
    home = store.get_household(hid)
    if not home:
        return reply(404, {"error": "Household not found"})
    return reply(200, {
        "id": hid,
        "motherName": store.label(home, "motherName", lang),
        "lang": home["lang"],
        "village": store.label(home, "village", lang),
        "babyAgeDays": store.baby_age_days(home),
        "birthWeightKg": home["birthWeightKg"],
        "coldTonight": store.is_cold_tonight(home),
    })


def with_reasons(rows: list, lang: str) -> list:
    return [{**r, "reasons": texts.reasons(r["reasonCodes"], lang)} for r in rows]


def get_asha_tonight(asha_id: str, lang: str) -> dict:
    return reply(200, with_reasons(asha_digest.tonight(asha_id, lang), lang))


def get_dashboard(lang: str) -> dict:
    rows = []
    for asha_id in sorted({h["ashaId"] for h in store.list_households()}):
        rows += asha_digest.tonight(asha_id, lang)
    counts = {level: 0 for level in asha_digest.RANK}
    for r in rows:
        counts[r["triage"]] += 1
    kmc = [r["kmcHours"] for r in rows if r["kmcHours"] is not None]
    answered = sorted((r for r in rows if r["lastCheckIn"]), key=lambda r: r["lastCheckIn"], reverse=True)
    for r in answered:
        r.pop("phone", None)
    return reply(200, {
        "counts": counts,
        "households": len(rows),
        "kmcHoursAvg": round(sum(kmc) / len(kmc), 1) if kmc else None,
        "checkIns": with_reasons(answered, lang),
        "coldNight": {k: v for k, v in (store.get_cold_state() or {}).items() if k not in ("pk", "ttl")} or None,
    })


def route(event: dict) -> dict:
    method = event["requestContext"]["http"]["method"]
    path = event["rawPath"].rstrip("/")
    lang = texts.norm_lang((event.get("queryStringParameters") or {}).get("lang"))

    if method == "OPTIONS":
        return reply(204, None)
    if method == "GET":
        if m := re.fullmatch(r"/households/([\w-]{1,40})", path):
            return get_household(m[1], lang)
        if m := re.fullmatch(r"/asha/([\w-]{1,40})/tonight", path):
            return get_asha_tonight(m[1], lang)
        if path == "/dashboard":
            return get_dashboard(lang)
    if method == "POST" and path == "/admin/cold-night":
        return reply(200, cold_night.run(force=read_json(event).get("forceCold") is True))
    return reply(404, {"error": "Not found"})


def handler(event, context):
    try:
        return route(event)
    except BadRequest as e:
        return reply(400, {"error": str(e)})
    except Exception:
        log.exception("request failed")
        return reply(500, {"error": "Something went wrong. Please try again."})

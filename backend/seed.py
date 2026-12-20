"""Load the demo data. SYNTHETIC: these are not real patients.

    python backend/seed.py             12 households
    python backend/seed.py --checkins  also adds tonight's check-ins for 8 other homes
    python backend/seed.py --reset     first removes tonight's check-ins, for a fresh demo
"""
import argparse
import os

from datetime import timedelta
from pathlib import Path

import rules
import store
from boto3.dynamodb.conditions import Key

SYNTHETIC = "SYNTHETIC - not a real patient"

VILLAGES = {
    "Kaithoon": (25.12, 75.97),
    "Ladpura": (25.18, 75.83),
    "Digod": (25.32, 76.19),
}

NAMES_HI = {
    "Sunita": "सुनीता", "Meena": "मीना", "Radha": "राधा", "Kavita": "कविता", "Pooja": "पूजा", "Geeta": "गीता",
    "Shabnam": "शबनम", "Anita": "अनीता", "Mamta": "ममता", "Farida": "फ़रीदा", "Lakshmi": "लक्ष्मी", "Seema": "सीमा",
    "Kaithoon": "कैथून", "Ladpura": "लाडपुरा", "Digod": "दीगोद",
}

# id, mother, language, village, baby's age in days, birth weight in kg
HOUSEHOLDS = [
    ("1", "Sunita", "hi", "Ladpura", 9, 2.1),
    ("2", "Meena", "hi", "Ladpura", 5, 1.8),
    ("3", "Radha", "hi", "Kaithoon", 12, 2.2),
    ("4", "Kavita", "hi", "Kaithoon", 20, 2.4),
    ("5", "Pooja", "en", "Digod", 7, 1.9),
    ("6", "Geeta", "hi", "Digod", 15, 2.3),
    ("7", "Shabnam", "hi", "Kaithoon", 3, 2.0),
    ("8", "Anita", "en", "Ladpura", 25, 2.4),
    ("9", "Mamta", "hi", "Digod", 18, 2.2),
    ("10", "Farida", "hi", "Kaithoon", 10, 2.3),
    ("11", "Lakshmi", "hi", "Ladpura", 14, 2.1),
    ("12", "Seema", "hi", "Digod", 22, 2.4),
]

# id -> feet_cold, feeding, kmc_hours, hard_to_wake, chest_indrawing
CHECKINS = {
    "2": (True, "less", 1, False, False),
    "3": (True, "well", 3, False, False),
    "4": (False, "well", 4, False, False),
    "6": (False, "less", 2.5, False, False),
    "7": (False, "well", 5, False, False),
    "8": (False, "well", 3, False, False),
    "10": (False, "well", 4, False, False),
    "11": (False, "well", 6, False, False),
}


def seed_households():
    today = store.now_ist().date()
    for hid, name, lang, village, age, weight in HOUSEHOLDS:
        lat, lon = VILLAGES[village]
        store.table("HOUSEHOLDS_TABLE").put_item(Item=store.to_db({
            "pk": f"HH#{hid}", "motherName": name, "motherNameHi": NAMES_HI[name], "lang": lang,
            "phone": f"+9100000000{int(hid):02d}",  # not a valid Indian number, on purpose
            "ashaId": "rekha", "ashaName": "Rekha", "village": village, "villageHi": NAMES_HI[village],
            "lat": lat, "lon": lon,
            "babyDob": (today - timedelta(days=age)).isoformat(), "birthWeightKg": weight,
            "note": SYNTHETIC,
        }))


def seed_checkins():
    state = store.get_cold_state()
    now = store.now_ist()
    for n, (hid, values) in enumerate(CHECKINS.items()):
        home = store.get_household(hid)
        answers = dict(zip(rules.QUESTIONS, values))
        result = rules.triage(answers, home["birthWeightKg"], store.is_cold_tonight(home, state or {}))
        when = max(now - timedelta(minutes=6 * (n + 1)), now.fromisoformat(store.night_start()))
        store.put_checkin(hid, answers, result, when)


def reset_tonight():
    table = store.table("CHECKINS_TABLE")
    for hid, *_ in HOUSEHOLDS:
        page = table.query(
            KeyConditionExpression=Key("pk").eq(f"HH#{hid}") & Key("sk").gte(store.night_start())
        )
        for item in page["Items"]:
            table.delete_item(Key={"pk": item["pk"], "sk": item["sk"]})
    store.table("SESSIONS_TABLE").delete_item(Key={"pk": f"COLD#{store.night_key()}"})


def load_env(path=Path(__file__).parent.parent / ".env"):
    for line in path.read_text().splitlines() if path.exists() else []:
        key, sep, value = line.partition("=")
        if sep and not line.lstrip().startswith("#"):
            os.environ.setdefault(key.strip(), value.strip())


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("--checkins", action="store_true")
    args.add_argument("--reset", action="store_true")
    opts = args.parse_args()
    load_env()
    if opts.reset:
        reset_tonight()
    seed_households()
    if opts.checkins:
        seed_checkins()
    print(f"Loaded {len(HOUSEHOLDS)} synthetic households" + (f" and {len(CHECKINS)} check-ins" if opts.checkins else ""))


"""DynamoDB access, shared by every Lambda.

Households: pk=HH#id
CheckIns:   pk=HH#id, sk=ISO timestamp in IST
Sessions:   pk=SESSION#id (chat state) and pk=COLD#date (cold-night state), TTL 1 day
"""
import os
import time
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import boto3
from boto3.dynamodb.conditions import Key

IST = timezone(timedelta(hours=5, minutes=30))
DAY = 24 * 3600

_tables = {}


def table(env_name: str):
    if env_name not in _tables:
        db = boto3.resource("dynamodb", region_name=os.environ.get("AWS_REGION", "us-east-1"))
        _tables[env_name] = db.Table(os.environ[env_name])
    return _tables[env_name]


def now_ist() -> datetime:
    return datetime.now(IST)


def night_key(now=None) -> str:
    """A night runs 06:00 to 06:00 IST, so 1 am still belongs to the evening before."""
    return ((now or now_ist()) - timedelta(hours=6)).date().isoformat()


def night_start(now=None) -> str:
    return f"{night_key(now)}T06:00:00+05:30"


def to_db(value):
    if isinstance(value, float):
        return Decimal(str(value))
    if isinstance(value, dict):
        return {k: to_db(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_db(v) for v in value]
    return value


def from_db(value):
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    if isinstance(value, dict):
        return {k: from_db(v) for k, v in value.items()}
    if isinstance(value, list):
        return [from_db(v) for v in value]
    return value


# Households

def get_household(household_id: str):
    item = table("HOUSEHOLDS_TABLE").get_item(Key={"pk": f"HH#{household_id}"}).get("Item")
    return from_db(item) if item else None


def list_households(asha_id=None) -> list:
    # A scan is fine for one ASHA's homes; add a GSI on ashaId before scaling up.
    items, kwargs = [], {}
    while True:
        page = table("HOUSEHOLDS_TABLE").scan(**kwargs)
        items += page["Items"]
        if "LastEvaluatedKey" not in page:
            break
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]
    items = [from_db(i) for i in items if i["pk"].startswith("HH#")]
    return [i for i in items if asha_id is None or i.get("ashaId") == asha_id]


def household_id(item: dict) -> str:
    return item["pk"].split("#", 1)[1]


def label(item: dict, field: str, lang: str) -> str:
    """motherName or village, in Devanagari when the reader uses Hindi and it is on record."""
    return (item.get(f"{field}Hi") if lang == "hi" else None) or item[field]


def baby_age_days(item: dict, now=None) -> int:
    born = datetime.fromisoformat(item["babyDob"]).date()
    return ((now or now_ist()).date() - born).days


# Check-ins

def put_checkin(household_id: str, answers: dict, result: dict, when=None) -> str:
    sk = (when or now_ist()).isoformat(timespec="seconds")
    table("CHECKINS_TABLE").put_item(Item=to_db({
        "pk": f"HH#{household_id}",
        "sk": sk,
        "answers": answers,
        "level": result["level"],
        "reasons": result["reasons"],
        "kmcHours": answers.get("kmc_hours"),
    }))
    return sk


def tonight_checkin(household_id: str):
    """The latest check-in of the current night, or None."""
    page = table("CHECKINS_TABLE").query(
        KeyConditionExpression=Key("pk").eq(f"HH#{household_id}") & Key("sk").gte(night_start()),
        ScanIndexForward=False,
        Limit=1,
    )
    return from_db(page["Items"][0]) if page["Items"] else None


# Sessions

def get_session(session_id: str):
    item = table("SESSIONS_TABLE").get_item(Key={"pk": f"SESSION#{session_id}"}).get("Item")
    return from_db(item) if item else None


def put_session(session_id: str, state: dict):
    table("SESSIONS_TABLE").put_item(
        Item=to_db({**state, "pk": f"SESSION#{session_id}", "ttl": int(time.time()) + DAY})
    )


# Cold-night state

def get_cold_state():
    item = table("SESSIONS_TABLE").get_item(Key={"pk": f"COLD#{night_key()}"}).get("Item")
    return from_db(item) if item else None


def put_cold_state(state: dict):
    table("SESSIONS_TABLE").put_item(
        Item=to_db({**state, "pk": f"COLD#{night_key()}", "ttl": int(time.time()) + 2 * DAY})
    )


def is_cold_tonight(household: dict, state=None) -> bool:
    state = state if state is not None else get_cold_state()
    if not state:
        return False
    return bool(state["villages"].get(household["village"], {}).get("cold"))

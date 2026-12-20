"""ashaDigest: one short message telling the ASHA worker which homes to visit first.

Sent straight away when a check-in is RED, and once at 21:00 IST as the nightly list.
"""
import logging
import os

import boto3

import store
import texts

log = logging.getLogger()
log.setLevel(logging.INFO)

# A home that did not answer is not assumed safe, so it ranks above GREEN.
RANK = {"RED": 0, "AMBER": 1, "PENDING": 2, "GREEN": 3}


def tonight(asha_id: str, lang: str = "en") -> list:
    """Every home of this ASHA with tonight's result, most urgent first."""
    rows = []
    for home in store.list_households(asha_id):
        hid = store.household_id(home)
        last = store.tonight_checkin(hid)
        rows.append({
            "householdId": hid,
            "motherName": store.label(home, "motherName", lang),
            "village": store.label(home, "village", lang),
            "phone": home.get("phone"),
            "babyAgeDays": store.baby_age_days(home),
            "birthWeightKg": home["birthWeightKg"],
            "triage": last["level"] if last else "PENDING",
            "reasonCodes": last["reasons"] if last else [],
            "kmcHours": last.get("kmcHours") if last else None,
            "lastCheckIn": last["sk"] if last else None,
        })
    rows.sort(key=lambda r: (RANK[r["triage"]], r["birthWeightKg"]))
    return rows


def build_message(rows: list, first=None) -> str:
    """E.g. "Garam Godi: aaj raat pehle Sunita (RED: pair thande, doodh kam), phir Meena, Radha"."""
    if first:
        rows = sorted(rows, key=lambda r: r["householdId"] != first)  # stable: keeps the ranking
    visit = [r for r in rows if r["triage"] in ("RED", "AMBER")]
    silent = [r["motherName"] for r in rows if r["triage"] == "PENDING"]

    if visit:
        top, rest = visit[0], visit[1:]
        why = ", ".join(texts.reasons(top["reasonCodes"], "sms"))
        msg = f"Garam Godi: aaj raat pehle {top['motherName']} ({top['triage']}: {why})"
        if rest:
            msg += ", phir " + ", ".join(
                r["motherName"] + (" (RED)" if r["triage"] == "RED" else "") for r in rest
            )
    else:
        msg = "Garam Godi: aaj raat kisi ghar se khatre ka nishan nahi mila"
    if silent:
        who = ", ".join(silent) if len(silent) <= 3 else f"{len(silent)} ghar"
        msg += f". Jawab nahi mila: {who}"
    return msg


def send(asha_id: str, first=None) -> dict:
    """Publish the digest. "delivered" is True only if someone is subscribed to the topic."""
    topic = os.environ["SNS_TOPIC_ARN"]
    sns = boto3.client("sns", region_name=topic.split(":")[3])
    message = build_message(tonight(asha_id), first)
    subscriptions = sns.list_subscriptions_by_topic(TopicArn=topic)["Subscriptions"]
    # Unconfirmed subscriptions show "PendingConfirmation" in place of an ARN.
    subscribers = sum(s["SubscriptionArn"].startswith("arn:") for s in subscriptions)
    sns.publish(TopicArn=topic, Subject="Garam Godi: visit first", Message=message)
    log.info("digest for %s sent to %d subscriber(s): %s", asha_id, subscribers, message)
    return {"message": message, "delivered": subscribers > 0}


def handler(event, context):
    ashas = sorted({h["ashaId"] for h in store.list_households()})
    return {a: send(a) for a in ashas}

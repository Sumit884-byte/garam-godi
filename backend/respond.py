"""Small helpers for API Gateway (HTTP API, payload v2) responses."""
import base64
import json

HEADERS = {
    "content-type": "application/json; charset=utf-8",
    "access-control-allow-origin": "*",
    "access-control-allow-headers": "content-type",
    "access-control-allow-methods": "GET,POST,OPTIONS",
}


class BadRequest(Exception):
    pass


def reply(status: int, body) -> dict:
    return {"statusCode": status, "headers": HEADERS, "body": json.dumps(body, ensure_ascii=False)}


def read_json(event: dict) -> dict:
    raw = event.get("body") or "{}"
    try:
        if event.get("isBase64Encoded"):
            raw = base64.b64decode(raw).decode("utf-8")
        body = json.loads(raw)
    except ValueError:
        raise BadRequest("Body must be valid JSON")
    if not isinstance(body, dict):
        raise BadRequest("Body must be a JSON object")
    return body

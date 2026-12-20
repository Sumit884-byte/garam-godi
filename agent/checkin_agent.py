"""checkinAgent: POST /checkin/message

A Strands agent on Amazon Bedrock reads the mother's free text and words the next
question. It never decides the triage level: once the answers are in, rules.triage
does, and the result is spoken from fixed, reviewed text.
"""
import json
import logging
import os
import re
from pathlib import Path
from typing import Literal, Optional

import asha_digest
import fallback_flow
import rules
import store
import texts
from respond import BadRequest, read_json, reply

log = logging.getLogger()
log.setLevel(logging.INFO)

PROMPTS = Path(__file__).parent / "prompts"
MAX_TEXT = 1000
MAX_UNCLEAR = 2  # after this many unclear replies the question is left unanswered
ID = re.compile(r"[\w-]{1,64}")

_model = None


def model_id() -> str:
    """Claude on bedrock-runtime is called through an inference profile, e.g. "us." + base ID."""
    mid = os.environ["BEDROCK_MODEL_ID"]
    return f"us.{mid}" if mid.startswith("anthropic.") else mid


def get_model():
    global _model
    if _model is None:
        from botocore.config import Config
        from strands.models import BedrockModel

        _model = BedrockModel(
            model_id=model_id(),
            region_name=os.environ.get("AWS_REGION", "us-east-1"),
            max_tokens=2000,
            additional_request_fields={"output_config": {"effort": "low"}},
            # Leaves time for the scripted flow inside API Gateway's 30 s limit.
            boto_client_config=Config(connect_timeout=3, read_timeout=10, retries={"total_max_attempts": 1}),
        )
    return _model


def agent_turn(state: dict, text: str, lang: str) -> str:
    """Run one Strands turn. Updates state["answers"] and returns the next line to say."""
    from strands import Agent, ToolContext, tool

    answers = state["answers"]

    @tool(context=True)
    def record_answers(
        tool_context: ToolContext,
        feet_cold: Optional[bool] = None,
        feeding: Optional[Literal["well", "less", "none"]] = None,
        kmc_hours: Optional[float] = None,
        hard_to_wake: Optional[bool] = None,
        chest_indrawing: Optional[bool] = None,
    ) -> str:
        """Save the answers the mother has clearly given. Leave out anything she did not say.

        Args:
            feet_cold: True if the baby's feet feel cold, False if they feel warm.
            feeding: "well" = as usual, "less" = less than usual, "none" = not feeding at all.
            kmc_hours: Total hours of skin-to-skin (kangaroo) care today, 0 to 24.
            hard_to_wake: True if the baby is hard to wake for a feed, False if the baby wakes easily.
            chest_indrawing: True if the chest pulls inwards with each breath, False if it does not.
        """
        if kmc_hours is not None and not 0 <= kmc_hours <= 24:
            return "kmc_hours must be between 0 and 24. Ask her again."
        given = {
            "feet_cold": feet_cold, "feeding": feeding, "kmc_hours": kmc_hours,
            "hard_to_wake": hard_to_wake, "chest_indrawing": chest_indrawing,
        }
        answers.update({k: v for k, v in given.items() if v is not None})
        if is_complete(state):
            tool_context.agent.cancel(after_current_tools=True)  # the fixed result text takes over
            return "All done."
        return f"Saved. Now ask only this: {texts.QUESTIONS[next_question(state)][lang]}"

    agent = Agent(
        model=get_model(),
        tools=[record_answers],
        system_prompt=(PROMPTS / f"{lang}.md").read_text(encoding="utf-8"),
        callback_handler=None,
    )
    result = agent(json.dumps({
        "answers_so_far": answers,
        "current_question": texts.QUESTIONS[next_question(state)][lang],
        "mother_said": text,
    }, ensure_ascii=False))
    return str(result).strip()


# Conversation state

def open_questions(state: dict) -> list:
    return [q for q in rules.missing(state["answers"]) if q not in state["skipped"]]


def next_question(state: dict):
    remaining = open_questions(state)
    return remaining[0] if remaining else None


def is_complete(state: dict) -> bool:
    """Done when nothing is left to ask, or as soon as a danger sign is certain."""
    return not open_questions(state) or bool(rules.red_flags(state["answers"], state["weight"]))


def ask(state: dict, line: str, lang: str) -> dict:
    question = next_question(state)
    return {
        "reply": line,
        "done": False,
        "question": question,
        "options": texts.options(question, lang),
        "progress": {"answered": len(rules.QUESTIONS) - len(open_questions(state)), "total": len(rules.QUESTIONS)},
        "engine": state["engine"],
    }


def finish(state: dict, home: dict, lang: str) -> dict:
    """Apply the fixed rules, save the check-in, alert the ASHA worker if RED."""
    if "result" not in state:
        result = rules.triage(state["answers"], home["birthWeightKg"], store.is_cold_tonight(home))
        store.put_checkin(state["householdId"], state["answers"], result)
        told = False
        if result["level"] == "RED":
            try:
                told = asha_digest.send(home["ashaId"], first=state["householdId"])["delivered"]
            except Exception:
                log.exception("could not alert the ASHA worker")
        state["result"] = {**result, "ashaNotified": told}

    result = state["result"]
    level = result["level"]
    lines = [texts.RESULT[level][lang]]
    if level == "RED":
        # Only say the ASHA worker was told if the message really had someone to reach.
        lines.append((texts.ASHA_TOLD if result["ashaNotified"] else texts.ASHA_NOT_TOLD)[lang])
    elif level == "AMBER":
        lines.append(texts.ASHA_LISTED[lang])
    return {
        "reply": " ".join(lines),
        "done": True,
        "triage": level,
        "reasons": texts.reasons(result["reasons"], lang),
        "guide": texts.guide(result["guide"], lang),
        "ashaNotified": result["ashaNotified"],
        "engine": state["engine"],
    }


def take_turn(state: dict, text: str, lang: str) -> str:
    """Read one reply from the mother into state and return the next line to say."""
    question = next_question(state)
    before = dict(state["answers"])
    line = ""

    tapped, value = fallback_flow.match_option(question, text)
    if tapped:
        state["engine"] = "tap"
        if value is None:
            state["skipped"].append(question)
        else:
            state["answers"][question] = value
    else:
        use_model = os.environ.get("AGENT_MODE", "strands") != "fallback"
        if use_model:
            try:
                line = agent_turn(state, text, lang)
                state["engine"] = "strands"
            except Exception:
                log.exception("agent failed, using the scripted flow")
                state["engine"] = "scripted"
                use_model = False
        if not use_model and state["answers"] == before:
            state["engine"] = "scripted"
            value = fallback_flow.parse(question, text)
            if value is not None:
                state["answers"][question] = value

    understood = tapped or state["answers"] != before
    if understood:
        state["unclear"] = 0
    else:
        state["unclear"] += 1
        if state["unclear"] >= MAX_UNCLEAR:
            state["skipped"].append(question)
            state["unclear"] = 0
            line = ""  # the agent has just re-asked the question being skipped
    if is_complete(state):
        return ""
    return line or fallback_flow.next_line(next_question(state), lang, understood)


def check_in(body: dict) -> dict:
    hid, sid = str(body.get("householdId", "")), str(body.get("sessionId", ""))
    if not ID.fullmatch(hid) or not ID.fullmatch(sid):
        raise BadRequest("householdId and sessionId are required")
    text = body.get("text") or ""
    if not isinstance(text, str) or len(text) > MAX_TEXT:
        raise BadRequest(f"text must be a string of at most {MAX_TEXT} characters")

    home = store.get_household(hid)
    if not home:
        return reply(404, {"error": "Household not found"})
    lang = texts.norm_lang(body.get("lang") or home["lang"])

    state = store.get_session(sid)
    if state and state["householdId"] != hid:
        raise BadRequest("This session belongs to another household")
    if not state:
        state = {
            "householdId": hid, "weight": home["birthWeightKg"], "answers": {},
            "skipped": [], "unclear": 0, "engine": "scripted",
        }
        greeting = texts.GREETING_COLD if store.is_cold_tonight(home) else texts.GREETING
        line = f"{greeting[lang].format(name=store.label(home, 'motherName', lang))} {texts.QUESTIONS[next_question(state)][lang]}"
        if text.strip():
            line = take_turn(state, text, lang)
    elif is_complete(state):
        line = ""
    elif text.strip():
        line = take_turn(state, text, lang)
    else:  # reopened, or the language was switched: repeat the current question
        line = texts.QUESTIONS[next_question(state)][lang]

    body = finish(state, home, lang) if is_complete(state) else ask(state, line, lang)
    store.put_session(sid, state)
    log.info("check-in hh=%s engine=%s done=%s triage=%s", hid, state["engine"], body["done"], body.get("triage"))
    return reply(200, body)


def handler(event, context):
    try:
        return check_in(read_json(event))
    except BadRequest as e:
        return reply(400, {"error": str(e)})
    except Exception:
        log.exception("check-in failed")
        return reply(500, {"error": "Something went wrong. Please try again."})

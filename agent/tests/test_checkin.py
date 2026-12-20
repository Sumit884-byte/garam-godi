import json
from pathlib import Path

import pytest

import checkin_agent
import cold_night
import seed
import store
import texts

CONVERSATIONS = sorted((Path(__file__).parent / "conversations").glob("*.json"))


@pytest.fixture
def ready(aws, monkeypatch):
    monkeypatch.setattr(cold_night, "fetch_min_temps", lambda villages: {v: 15.0 for v in villages})
    seed.seed_households()
    return aws


def say(text, hid="1", sid="s1", lang="hi"):
    res = checkin_agent.handler({"body": json.dumps({"householdId": hid, "sessionId": sid, "text": text, "lang": lang})}, None)
    return res["statusCode"], json.loads(res["body"])


@pytest.mark.parametrize("path", CONVERSATIONS, ids=lambda p: p.stem)
def test_conversation(ready, path):
    c = json.loads(path.read_text(encoding="utf-8"))
    cold_night.run(force=c["coldNight"])
    _, out = say("", c["household"], lang=c["lang"])
    assert out["done"] is False
    for n, turn in enumerate(c["turns"]):
        assert not out["done"], f"ended before turn {n}"
        _, out = say(turn, c["household"], lang=c["lang"])
    assert out["done"] and out["triage"] == c["expect"]["triage"]
    assert store.tonight_checkin(c["household"])["reasons"] == c["expect"]["reasons"]
    assert out["reasons"] == texts.reasons(c["expect"]["reasons"], c["lang"])


def test_all_taps_give_green(ready):
    _, out = say("", "4")
    for pick in (1, 0, 2, 1, 1):
        _, out = say(out["options"][pick], "4")
    assert out["triage"] == "GREEN"


def test_does_not_claim_asha_was_told_without_a_subscriber(ready):
    _, out = say("jaag nahi raha", sid="x")  # unclear for the feet question
    say("haan"); _, out = say("बिल्कुल नहीं")
    assert out["triage"] == "RED" and out["ashaNotified"] is False
    assert texts.ASHA_TOLD["hi"] not in out["reply"]


def test_asha_is_told_when_subscribed(ready):
    import os
    sns = ready.client("sns", region_name="us-east-1")
    sns.subscribe(TopicArn=os.environ["SNS_TOPIC_ARN"], Protocol="sms", Endpoint="+12065550100")
    say("haan"); _, out = say("बिल्कुल नहीं")
    assert out["ashaNotified"] is True and texts.ASHA_TOLD["hi"] in out["reply"]


def test_finished_session_repeats_result_without_saving_twice(ready):
    say("haan"); _, first = say("बिल्कुल नहीं")
    _, again = say("hello", lang="en")
    assert again["done"] and again["triage"] == first["triage"]
    assert again["reasons"][0] == "Not feeding at all"
    assert store.table("CHECKINS_TABLE").scan()["Count"] == 1


def test_language_switch_mid_chat(ready):
    say("haan", lang="hi")
    _, out = say("", lang="en")
    assert out["reply"] == texts.QUESTIONS["feeding"]["en"]


def test_bad_input(ready):
    assert say("x", hid="")[0] == 400
    assert say("x" * 1001)[0] == 400
    assert say("x", hid="404")[0] == 404
    say("", hid="1", sid="mine")
    assert say("", hid="2", sid="mine")[0] == 400


# The real Strands loop, with a scripted stand-in for Bedrock.

def fake_model(script):
    from strands.models import Model

    class Fake(Model):
        calls = 0

        def update_config(self, **kwargs): ...
        def get_config(self): return {}
        def structured_output(self, *a, **k): raise NotImplementedError

        async def stream(self, messages, *args, **kwargs):
            step = script[Fake.calls]
            Fake.calls += 1
            if isinstance(step, Exception):
                raise step
            yield {"messageStart": {"role": "assistant"}}
            if isinstance(step, dict):
                yield {"contentBlockStart": {"start": {"toolUse": {"name": "record_answers", "toolUseId": f"t{Fake.calls}"}}}}
                yield {"contentBlockDelta": {"delta": {"toolUse": {"input": json.dumps(step)}}}}
            else:
                yield {"contentBlockDelta": {"delta": {"text": step}}}
            yield {"contentBlockStop": {}}
            yield {"messageStop": {"stopReason": "tool_use" if isinstance(step, dict) else "end_turn"}}

    return Fake()


@pytest.fixture
def strands_on(ready, monkeypatch):
    monkeypatch.setenv("AGENT_MODE", "strands")

    def use(*script):
        model = fake_model(script)
        monkeypatch.setattr(checkin_agent, "_model", model)
        return model
    return use


def test_agent_records_several_answers_at_once(strands_on):
    strands_on({"feet_cold": False, "feeding": "less"}, "अच्छा। आज कितने घंटे सीने से लगाया?")
    _, out = say("पैर गरम हैं पर दूध कम पी रहा है")
    assert out["engine"] == "strands"
    assert out["reply"] == "अच्छा। आज कितने घंटे सीने से लगाया?"
    assert out["question"] == "kmc_hours" and out["progress"]["answered"] == 2


def test_agent_stops_on_danger_sign_and_rules_speak(strands_on):
    model = strands_on({"hard_to_wake": True}, "must never be used")
    _, out = say("bachcha uth hi nahi raha")
    assert out["triage"] == "RED" and type(model).calls == 1
    assert out["reply"].startswith(texts.RESULT["RED"]["hi"])


def test_bedrock_failure_falls_back_to_script(strands_on):
    strands_on(RuntimeError("AccessDenied"))
    _, out = say("haan thande hain")
    assert out["engine"] == "scripted" and out["question"] == "feeding"


def test_agent_cannot_save_impossible_hours(strands_on):
    strands_on({"kmc_hours": 90}, "कितने घंटे?")
    say("")
    _, out = say("90 ghante")
    assert "kmc_hours" not in store.get_session("s1")["answers"]


def test_model_id_gets_inference_profile_prefix(monkeypatch):
    monkeypatch.setenv("BEDROCK_MODEL_ID", "anthropic.claude-haiku-5-5")
    assert checkin_agent.model_id() == "us.anthropic.claude-haiku-5-5"
    monkeypatch.setenv("BEDROCK_MODEL_ID", "global.anthropic.claude-haiku-5-5")
    assert checkin_agent.model_id() == "global.anthropic.claude-haiku-5-5"

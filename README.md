# Garam Godi (गरम गोदी) · Warm Lap

A winter warmth watch for newborns. On cold nights, mothers of low-birth-weight babies answer five short questions by voice, tap or text, in Hindi or English. Their ASHA worker gets one short message saying which homes to visit first.

- **Live app:** https://main.d2kswu0qge7jq1.amplifyapp.com
- **Video:** _add the YouTube link_

> **Demo with synthetic data. Not medical advice. In an emergency in India, call 108.**

## The problem

About 8 million low-birth-weight babies are born in India every year. They lose heat quickly, and preventing hypothermia could reduce newborn deaths by up to 42% ([Scientific Reports, 2023](https://www.nature.com/articles/s41598-023-29388-0)). Skin-to-skin "kangaroo" care helps, and it costs nothing. What is missing on a cold night is a way to know which homes need a visit first.

## Who it is for

- **Sunita**, a mother at home with a 9-day-old baby born at 2.1 kg. She can answer by speaking, and can have the questions read aloud.
- **Rekha**, her ASHA worker. She has no new form to fill in. She reads one message:

  > Garam Godi: aaj raat pehle Sunita (RED: doodh bilkul nahi, pair thande), phir Meena, Radha

## How it works

![Architecture](docs/architecture.png)

1. At 18:00 IST, `coldNightCheck` reads the Open-Meteo forecast for each village. A forecast minimum of 10 °C or below makes it a cold night.
2. The mother opens the check-in and answers up to five questions. It stops early if an answer is already a danger sign.
3. Fixed rules set the level, and she sees what to do now.
4. A RED result alerts the ASHA worker at once. At 21:00 IST she also gets the full ranked list.

### The rules

The level comes from [`backend/rules.py`](backend/rules.py), based on the government HBNC danger signs. The language model never decides it.

| Level | When | What happens |
|---|---|---|
| **RED** | Not feeding at all, hard to wake, chest pulling in, or cold feet with a birth weight under 2 kg | Call 108 now. The ASHA worker is alerted. |
| **AMBER** | Cold feet, feeding less, under 2 hours of kangaroo care on a cold night, or a question left unanswered | ASHA visit tonight or tomorrow morning |
| **GREEN** | None of these | Warmth tips only |

## How the agent works

`POST /checkin/message` runs a [Strands](https://strandsagents.com) agent with Claude Haiku 5.5 on Amazon Bedrock.

- The agent has one tool, `record_answers`. It picks the answers out of free text in Hindi, Hinglish or English, and can take several from one sentence.
- It asks one question at a time and is told never to guess, diagnose or reassure.
- When the answers are complete, the agent stops. The result and advice are fixed, pre-written text.
- Quick-answer buttons are read exactly, without the model.
- If Bedrock fails, a scripted flow ([`agent/fallback_flow.py`](agent/fallback_flow.py)) takes over the same conversation.

The `engine` field in each reply shows which path was used: `strands`, `tap` or `scripted`.

## AWS services

| Service | Use |
|---|---|
| Amazon Bedrock | Claude Haiku 5.5, through the Strands Agents SDK |
| AWS Lambda | Four functions, each with its own least-privilege IAM role |
| Amazon API Gateway | HTTP API |
| Amazon DynamoDB | Households, check-ins and chat sessions (sessions expire after a day) |
| Amazon EventBridge | The 18:00 and 21:00 schedules |
| Amazon SNS | Messages to the ASHA worker |
| AWS Amplify Hosting | The web app |
| AWS SAM / CloudFormation | The whole stack in [`infra/template.yaml`](infra/template.yaml) |

## Safety

- Fixed, tested rules set the level.
- A missing answer is never treated as healthy. Homes that did not answer rank above GREEN ones.
- The app says the ASHA worker was told only when someone is actually subscribed to the alerts.
- All people, phone numbers and check-ins are made up.
- This demo has no login, so anyone with the link can use it, including the cold-night button. Real use would need sign-in, consent and clinical review.

## Run it locally

No AWS account is needed. This uses in-memory tables and the scripted flow.

```bash
pip install -r requirements-dev.txt
python backend/local_server.py
```

In a second terminal (PowerShell):

```powershell
cd web
npm install
$env:VITE_API_BASE_URL = "http://localhost:8000"
npm run dev
```

Run the tests with `python -m pytest`.

## Deploy

You need the AWS CLI (`aws login`), Python, [uv](https://docs.astral.sh/uv/) and Node, plus access to Claude Haiku 5.5 in the Bedrock console. The app goes to whichever AWS account you are signed in to.

```bash
python infra/deploy.py --check                  # shows what exists, changes nothing
python infra/deploy.py --email you@example.com  # deploys, loads demo data, tests the live API
```

Settings are in `.env`, which the script creates from `.env.example`. Run the script again after any change.

It also resets tonight's demo check-ins each time. Add `--skip-seed` to keep them.

## What's next

A voice call for mothers without a smartphone, using Amazon Polly, and a pilot with a primary health centre.

## Team

_Add names and roles_

## Sources

- [Neonatal hypothermia in India, Scientific Reports 2023](https://www.nature.com/articles/s41598-023-29388-0)
- [Immediate kangaroo mother care trial, NEJM 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8108485/)
- [Home Based Newborn Care programme, Government of India](https://hbnc-hbyc.mohfw.gov.in/AboutUs/aboutHBNC)
- Weather data by [Open-Meteo.com](https://open-meteo.com/)

# Garam Godi: handoff for the coding agent

Read this first. The code is finished and tested locally. **It has never been deployed.** Your job is to deploy it to the AWS account of the person you are working with, check it live, and help them finish the submission.

Garam Godi is a hackathon project (WeMakeDevs × AWS Winter Hacks 2026, due Sunday 20 December 2026, 23:59 IST). On cold nights, mothers of low-birth-weight babies answer five short questions in Hindi or English. Their ASHA worker (community health worker) gets one message saying which homes to visit first. See `README.md` for the product `docs/AWS_DETAILS.md` for every AWS resource, permission and check command, and `docs/BUILD_PLAN.md` for the original plan, including the video script and judging criteria.

## Rules to keep

1. **The language model never decides the triage level.** `backend/rules.py` does. The agent only reads answers and words the next question.
2. **A missing answer is never treated as healthy**, and the app says the ASHA worker was told only if someone is subscribed to the alerts.
3. **No credentials in any file.** Use the person's own AWS CLI sign-in. `.env` holds settings only and is ignored by git.
4. Keep the visible banner: demo, synthetic data, not medical advice, emergency 108.
5. Deploying creates resources in the person's account and may cost a little. Show them the `--check` output and get their OK before the first deploy.

## Deploy

Needed on the machine: AWS CLI v2, Python 3.10 or newer, `uv` (`pip install uv`), and Node 22.12 or newer. Docker and the SAM CLI are not needed.

1. **Sign in.** The person runs `aws login` (or `aws configure`) with an identity that can create IAM roles, Lambda, API Gateway, DynamoDB, SNS, EventBridge, Amplify, S3 and CloudFormation resources. Confirm the account with them: `aws sts get-caller-identity`.
2. **Bedrock access.** In the Bedrock console, region `us-east-1`, they check that Claude Haiku 5.5 is available to the account.
3. **Preview.** This changes nothing in AWS:
   ```
   python infra/deploy.py --check
   ```
4. **Deploy.** Ask which email address should receive the ASHA alerts:
   ```
   python infra/deploy.py --email person@example.com
   ```
   This builds the Lambda bundles, deploys the stack `garam-godi`, loads 12 made-up households, publishes the web app and tests the live API. It prints the API and web URLs.
5. **Confirm the email.** They click the link AWS sends. Until then, no alerts arrive.

The first run copies `.env.example` to `.env`. After a deploy, the script saves the new topic ARN and API URL there. No account ID has to be typed in anywhere.

Running the script again is safe. It resets tonight's demo check-ins unless you add `--skip-seed`.

### IAM

You do not create roles by hand. `infra/template.yaml` gives each of the four Lambdas its own role with only the actions it uses.

### Check that it worked

- The last step prints `engine=strands`. That means Bedrock answered.
- If it prints `engine=scripted`, the app still works, but without the model. See the table below.
- Open the web URL. On the dashboard, trigger the cold night, then do a check-in as Sunita and confirm that she appears on the ASHA page and the email arrives.

### If something fails

| Symptom | Likely cause and fix |
|---|---|
| `engine=scripted` | Read the `CheckinAgentFunction` logs in CloudWatch. `AccessDenied`: enable model access in Bedrock. Model not found: run `aws bedrock list-inference-profiles --region us-east-1` and set a listed Claude ID as `BEDROCK_MODEL_ID` in `.env`, then deploy again. |
| "you are signed in to account ..." | `.env` was saved by a deploy to another account. Delete `.env` and run again. |
| A table "has keys ..." | A table with that name exists with a different layout. Change the name in `.env`. |
| Stack fails on an IAM action | The signed-in identity cannot create roles. Use one that can. |
| No alert email | The subscription is not confirmed. Check spam. |

## What has and has not been tested

- **Tested, with simulated AWS:** 68 automated tests; the whole web flow in a real browser, on phone and desktop sizes; the template with cfn-lint; the Linux Lambda bundle (68 MB).
- **Not tested:** any real AWS call, so the deploy script itself, real Bedrock replies in Hindi, and real SNS delivery. Also the microphone, which needs a person with Chrome or Edge.

If a deploy step fails, fix the script or template rather than creating resources by hand.

## Run locally without AWS

```
pip install -r requirements-dev.txt
python -m pytest
python backend/local_server.py
```

Then, in a second terminal, in `web/`, run `npm install` and `npm run dev` with `VITE_API_BASE_URL=http://localhost:8000` set. The local API uses in-memory tables and the scripted questions.

On Windows, set `PYTHONUTF8=1` if Hindi text shows as garbage in the terminal.

## Where things are

| Path | What |
|---|---|
| `infra/deploy.py`, `infra/template.yaml` | Deployment |
| `backend/rules.py` | The triage rules |
| `backend/texts.py` | All fixed wording: Hindi, English, SMS |
| `backend/store.py` | DynamoDB access. A "night" runs 06:00 to 06:00 IST |
| `backend/api.py` | Household, ASHA list, dashboard, cold-night trigger |
| `backend/cold_night.py`, `backend/asha_digest.py` | The 18:00 and 21:00 IST jobs |
| `backend/seed.py` | Synthetic demo data |
| `agent/checkin_agent.py` | The check-in conversation (Strands on Bedrock) |
| `agent/fallback_flow.py` | The scripted version |
| `agent/prompts/` | System prompts, Hindi and English |
| `web/src/` | React app: `Mother.jsx`, `Asha.jsx`, `Dashboard.jsx`, text in `strings.js` |
| `infra/make_voice.py`, `web/src/voice.js` | Read-aloud: every fixed sentence pre-recorded with the Kokoro voice into `web/public/voice/`. Run the script again after changing `backend/texts.py`. |

### API

| Method and path | Request | Response |
|---|---|---|
| `GET /households/{id}` | `?lang=hi\|en` | `{id, motherName, lang, village, babyAgeDays, birthWeightKg, coldTonight}` |
| `POST /checkin/message` | `{householdId, sessionId, text, lang}` | `{reply, done, engine, question, options, progress}`, or when done `{reply, done, engine, triage, reasons, guide, ashaNotified}` |
| `GET /asha/{ashaId}/tonight` | `?lang=`; the demo ASHA is `rekha` | List, most urgent first: RED, AMBER, PENDING (no answer yet), GREEN |
| `GET /dashboard` | `?lang=` | `{counts, households, kmcHoursAvg, checkIns, coldNight}` |
| `POST /admin/cold-night` | `{forceCold: true}` for the demo, `false` for the real forecast | The cold-night state |

An empty `text` starts the check-in or repeats the current question.

## For the demo

- Sunita is household 1, born at 2.1 kg. For her to be RED, she must say the baby is **not feeding at all**, is **hard to wake**, or has a **chest that pulls in**. "Cold feet and feeding less" is AMBER for her, because the cold-feet RED rule applies only under 2.0 kg.
- The check-in ends as soon as one danger sign is certain.
- Type or speak an answer to show the Strands agent. The quick-answer buttons skip the model on purpose.
- Kota may be warmer than the 10 °C limit, so use the dashboard's demo button for the cold night.

## Still to do

1. Deploy and check, as above.
2. Fill in the live URL, video link and team names in `README.md`.
3. Push to a public GitHub repo, if the person asks. Check that `.env` is not included.
4. The person records the video (3 minutes at most; script in `docs/BUILD_PLAN.md`, section 4) and submits the form.

## Remove it afterwards

`aws cloudformation delete-stack --stack-name garam-godi --region us-east-1` removes the functions, API and web app. The three `GaramGodi-*` tables, the SNS topic and the `garam-godi-artifacts-*` bucket are kept on purpose. Delete those separately, with the person's OK.

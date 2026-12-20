# Garam Godi: 3-Person Build Plan
**WeMakeDevs × AWS Winter Hacks 2026** · Deadline: **Sun 20 Dec 2026, 23:59 IST** · Plan starts 12:00 IST

> A winter warmth watch for newborns. On cold-wave nights it runs a short check-in, in Hindi or English, with mothers of low-birth-weight babies. Their ASHA worker then gets a short message: visit these homes first.

---

## 0. Team at a glance

| Person | Role | Owns | Delivers |
|---|---|---|---|
| **P1: Backend & AWS lead** | Infra, data, rules | SAM template, DynamoDB, `rules.py`, `coldNightCheck`, `ashaDigest`, SNS, deploy | Working API and a live backend by 17:00 |
| **P2: Agent & AI** | Conversation | `checkinAgent` Lambda (Strands + Bedrock), Hindi/English prompts, fallback script flow | `POST /checkin/message` working end to end by 16:30 |
| **P3: Frontend & story** | UI, demo, submission | Amplify app (mother chat, ASHA list, dashboard), README, diagram, video, form | Live URL by 19:30, video by 22:00, submission by 23:30 |

**Each person does right now, before 12:15:**
- **P1:** create or confirm the AWS account, set the region to `us-east-1`, and request **Bedrock model access** (Claude Haiku or Nova Lite).
- **P2:** `pip install strands-agents strands-agents-tools boto3` and run a hello-world agent locally.
- **P3:** `npm create vite@latest web -- --template react`. Connect the GitHub repo to Amplify Hosting.
- **Everyone:** finish **student verification on AWS Builder Center**. The form needs it for every member.

---

## 1. Shared contract (agree on this at 12:15, then work in parallel)

### Repo layout
```
garam-godi/
  infra/template.yaml          # P1
  backend/rules.py             # P1
  backend/cold_night.py        # P1
  backend/asha_digest.py       # P1
  backend/api.py               # P1 (households, asha list, dashboard)
  backend/seed.py              # P1
  agent/checkin_agent.py       # P2
  agent/prompts/{hi,en}.md     # P2
  agent/fallback_flow.py       # P2
  web/                         # P3
  docs/architecture.png        # P3
  README.md                    # P3
```
Branches: `p1-backend`, `p2-agent`, `p3-web`. Merge to `main` at every sync point.

### API (API Gateway → Lambda)
| Method | Path | Owner | Request → Response |
|---|---|---|---|
| GET | `/households/{id}` | P1 | → `{id, motherName, lang, babyAgeDays, birthWeightKg, coldTonight}` |
| POST | `/checkin/message` | P2 | `{householdId, sessionId, text, lang}` → `{reply, done, triage?, reasons?, guide?}` |
| GET | `/asha/{ashaId}/tonight` | P1 | → `[{householdId, motherName, village, triage, reasons, lastCheckIn}]` sorted RED > AMBER > GREEN |
| GET | `/dashboard` | P1 | → `{counts:{RED,AMBER,GREEN}, kmcHoursAvg, checkIns:[...]}` |
| POST | `/admin/cold-night` | P1 | `{forceCold:true}` → runs the cold-night check now (for the demo button) |

### The rules interface (P1 writes it, P2 calls it)
```python
# backend/rules.py
def triage(answers: dict, birth_weight_kg: float, cold_night: bool) -> dict:
    # answers keys: feet_cold (bool), feeding ("well"|"less"|"none"),
    #               kmc_hours (float), hard_to_wake (bool), chest_indrawing (bool)
    # returns {"level": "RED"|"AMBER"|"GREEN", "reasons": [...], "guide": [...]}
```
**Rules.** Fixed logic based on the government HBNC danger signs. No LLM makes the decision.
- **RED:** feeding is "none", OR hard to wake, OR chest in-drawing, OR (feet cold AND weight < 2.0 kg). Refer now and show the 108 ambulance number.
- **AMBER:** feet cold, OR feeding "less", OR (cold night AND kangaroo care under 2 h). ASHA visits tonight or tomorrow morning.
- **GREEN:** show warmth tips only.

### DynamoDB (P1)
- `Households`: `pk=HH#id` → motherName, lang, phone, ashaId, village, lat, lon, babyDob, birthWeightKg
- `CheckIns`: `pk=HH#id`, `sk=ISO date` → answers, level, reasons, kmcHours
- `Sessions`: `pk=SESSION#id` → agent state, TTL of 1 day (P2 uses it)

### Synthetic data (P1, `seed.py`)
12 households in 3 villages near Kota (lat 25.18, lon 75.83) and 1 ASHA, "Rekha". The demo hero is household **HH#1, Sunita**: day 9, born at 2.1 kg, language `hi`. Label everything **SYNTHETIC — not real patients**.

---

## 2. Timeline with owners (IST)

| Time | P1: Backend | P2: Agent | P3: Frontend & story |
|---|---|---|---|
| 12:00–12:15 | AWS account, Bedrock access request | Strands hello world | Vite app, Amplify connected |
| **12:15–12:30** | **SYNC 1: agree on the contract (§1), split repo folders** | ← | ← |
| 12:30–14:00 | SAM template, 3 tables, `seed.py`, `rules.py` + 10 unit tests | Agent skeleton: the 5 questions as tools or slots, session in DynamoDB (local mock first) | Mother chat UI against mock JSON, mic button (Web Speech API, `hi-IN`) |
| 14:00–15:00 | Deploy; `GET /households`, `/asha/{id}/tonight`, `/dashboard` | Hindi and English prompts; parse free text into the answers dict | ASHA "tonight" list page + dashboard against mock data |
| **15:00–15:15** | **SYNC 2: P1 shares the API URL, everyone switches off mocks** | ← | ← |
| 15:15–16:30 | `cold_night.py` (Open-Meteo min temp ≤ 10 °C or forced) + EventBridge schedule at 18:00 | Agent calls `rules.triage`, writes the CheckIn, returns reply + triage; deploy the Lambda | Wire chat → `/checkin/message`; show the RED/AMBER/GREEN result card + warmth guide |
| **16:30** | **GATE: if the agent isn't working end to end, P2 switches to `fallback_flow.py` (scripted questions, Bedrock only words the reply). No debate.** | ← | ← |
| 16:30–17:30 | `asha_digest.py`: ranked list → SNS (email or verified number); `/admin/cold-night` | Edge cases: unclear answers, re-asking, switching language mid-chat | Demo control: "Trigger cold night" button; mobile layout |
| **17:30–17:45** | **SYNC 3: full end-to-end run on the live URL; log bugs in a shared list** | ← | ← |
| 17:45–19:30 | Fix bugs, CloudWatch logs, IAM least privilege, CORS | Polish the Hindi copy (natural, short), Polly voice only if time allows | Styling, colours, empty states, disclaimer banner, Amplify deploy |
| 19:30–20:00 | Break | Break | Break |
| 20:00–21:00 | Freeze backend; write the README "Run locally" + AWS section | Freeze agent; write the README "How the agent works" + rule table | Architecture diagram, screenshots, rehearse the demo |
| **21:00** | **CODE FREEZE: only fixes for something broken in the demo** | ← | ← |
| 21:00–22:00 | Operate the backend during recording (trigger the cold night, show SNS) | Plays Sunita in the live Hindi check-in | Records and edits the ≤ 3:00 video, uploads to YouTube |
| 22:00–23:00 | Final review of the README | Proofread the write-up | Assemble the README + write-up, make the repo public |
| **23:00–23:30** | ← | ← | **P3 submits the form** (repo, write-up, video). P1 and P2 check the links |
| 23:30–23:59 | Buffer | Buffer | Buffer |

---

## 3. Each person's checklist

### P1: Backend & AWS lead
- [ ] SAM template with 3 tables, 5 Lambdas, API Gateway (CORS on), EventBridge rule, SNS topic
- [ ] `rules.py` plus 10 tests (at least 3 RED, 3 AMBER, 3 GREEN, 1 edge case)
- [ ] `seed.py` loads the 12 synthetic households and Rekha
- [ ] `cold_night.py` calls Open-Meteo (`daily=temperature_2m_min`) and supports `forceCold`
- [ ] `asha_digest.py` builds the message: "Garam Godi: aaj raat pehle Sunita (RED: pair thande, doodh kam), phir Meena, Radha"
- [ ] Shares the API base URL in the team chat at SYNC 2
- [ ] Gives P2 the IAM permissions the agent needs: Bedrock invoke, DynamoDB read/write

### P2: Agent & AI
- [ ] Strands agent with a system prompt: warm, short, one question at a time, never diagnoses
- [ ] Pulls the 5 answers out of free text (Hindi, Hinglish or English) into the answers dict
- [ ] Calls `rules.triage`, never decides the level itself
- [ ] Reply includes the guide: skin-to-skin contact, cap and socks, feed now; for RED, "abhi 108 par call karein, ASHA ko bata diya gaya hai"
- [ ] `fallback_flow.py` is ready by 16:30 (deterministic questions, same output shape)
- [ ] 5 recorded test conversations saved in `agent/tests/`

### P3: Frontend & story
- [ ] Mother chat: Hindi by default, large text, mic button, result card coloured by triage level
- [ ] ASHA page: tonight's list sorted by risk, one tap to call
- [ ] Dashboard: RED/AMBER/GREEN counts, average kangaroo-care hours, the latest check-ins
- [ ] Always-visible banner: "Demo with synthetic data. Not medical advice. Emergency: 108."
- [ ] Architecture diagram (`docs/architecture.png`)
- [ ] Video ≤ 3:00 following §4; README following §5; form submitted by 23:30

---

## 4. Demo video script (≤ 3:00, recorded by P3)
1. **0:00–0:25 Problem:** about 8 million low-birth-weight babies a year; preventing hypothermia could avert up to 42% of newborn deaths; this week's cold-wave alert.
2. **0:25–0:45 Users:** Sunita (mother) and Rekha (ASHA). Garam Godi adds no forms and no tracking.
3. **0:45–1:50 Live flow:** trigger the cold night → Sunita's Hindi voice check-in on a phone (P2) → RED result and warmth guide → Rekha's message arrives (P1).
4. **1:50–2:20 Dashboard:** tonight's list, the GREEN homes that need no visit (time saved).
5. **2:20–2:45 AWS:** the diagram; Strands, Bedrock, Lambda, API Gateway, DynamoDB, EventBridge, SNS, Amplify.
6. **2:45–3:00 Safety and next steps:** fixed government-based rules, synthetic data; next a Polly voice call and a PHC pilot.

## 5. README outline (P3 assembles; P1 and P2 write their sections)
Pitch + live link + video · Problem (cited stats) · Users · How it works (diagram + rule table) · AWS services · Safety · Run locally (P1) · How the agent works (P2) · What's next · Team.

---

## 6. Judging checklist
| Criterion | Owner | How we hit it |
|---|---|---|
| Idea & impact | P3 | Cited problem, a gap no other entry covers (0 similar among 545 repos), urgent this week |
| Built on AWS | P1 | Strands + 8 AWS services, deployed with SAM, live |
| Design & usability | P3 | Hindi-first, voice, 5 questions, one-line ASHA message |
| Execution | P1 + P2 | End-to-end flow on a live URL, rules unit-tested |
| Demo video | P3 | Story-led, live phone demo, ≤ 3:00 |

## 7. Risks
| Risk | Owner | Mitigation |
|---|---|---|
| Bedrock access is slow | P1 | Request it at 12:00; P2's fallback flow at 16:30 |
| SNS SMS sandbox | P1 | Use email or a verified number in the demo |
| Looks like medical advice | P2 + P3 | Fixed rules only, a banner, always route to the ASHA or 108 |
| Integration breaks late | All | Contract fixed at SYNC 1; mocks until SYNC 2; code freeze at 21:00 |
| Student verification fails for someone | All | Do it now, before building |

## 8. Communication
- One team chat thread; post a blocker within 15 minutes of getting stuck.
- Sync points: **12:15, 15:00, 17:30, 21:00 freeze, 23:00 submit.**
- P1 is the tie-breaker on AWS questions, P2 on agent behaviour, P3 on UX and the story.

## 9. Sources
- Event and rules: https://www.wemakedevs.org/aws/winter
- Neonatal hypothermia in India: https://www.nature.com/articles/s41598-023-29388-0
- Immediate kangaroo care trial (NEJM 2021): https://pmc.ncbi.nlm.nih.gov/articles/PMC8108485/
- HBNC programme: https://hbnc-hbyc.mohfw.gov.in/AboutUs/aboutHBNC
- ASHA app burden: https://newlinesmag.com/reportage/indias-digital-health-push-is-overworking-its-front-line-women/
- Participant scan: winter_hacks_research.zip

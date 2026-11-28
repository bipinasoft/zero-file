# ZeroFile – Phase-by-phase implementation plan

Legend: ✅ done in this repo · 🔜 next · ⬜ later
Owners: **B** = Bipina, **S1** = Srikanth, **S2** = Sunil (swap as you like).

| Phase | When | Goal | Result |
|---|---|---|---|
| **0. Quick service** | Now → 31 Dec 2026 | Sell belated nil/refund returns with no app | 300–1,000 paid filings, price validated |
| **1. MVP app** | Dec 2026 → Mar 2027 | Web app + agent + staff console, partner CA's ERI | This repo ✅ |
| **2. Season-ready** | Apr → Jul 2027 | WhatsApp bot, payments live, documents, AWS | Handle 10k–50k filings |
| **3. Own the pipe** | Aug 2027 → Mar 2028 | Type 2 ERI APIs, OCR agent, year-round products | Direct filing from the app |
| **4. Scale** | 2028 → | More languages, voice, kiosks, B2B | 1 lakh+ filings / season |

---

## Phase 0 – Quick service (no code, start this week)

| # | Task | Owner | Status |
|---|---|---|---|
| 0.1 | Sign one partner CA who is (or will register as) a **Type 1 ERI**; fixed fee per return, no fee-sharing | B | ⬜ |
| 0.2 | WhatsApp Business number with a ZeroFile profile photo (`assets/social/whatsapp-profile-640x640.png`) | S2 | ⬜ |
| 0.3 | Intake Google Form: name, phone, income sources, TDS, bank account (no passwords) | S1 | ⬜ |
| 0.4 | Razorpay Payment Link at ₹99 / ₹149 | S2 | ⬜ |
| 0.5 | Privacy notice + terms pages (simple Google Sites / Notion) | B | ⬜ |
| 0.6 | Instagram / YouTube Shorts in Hindi + Telugu + Odia: "₹10 lakh salary, zero tax, but still file" | All | ⬜ |
| 0.7 | Track every case in a Google Sheet: time taken, issues, NPS | S1 | ⬜ |

---

## Phase 1 – MVP app (this repository)

### Step 1 · Foundation
| # | Task | Where | Status |
|---|---|---|---|
| 1.1 | Layout: `landing-page/` (marketing site) and `app/` (`backend/`, `frontend/`, `docs/`, `docker-compose.yml`) kept separate | root | ✅ |
| 1.2 | Settings from `.env` | `backend/app/config.py` | ✅ |
| 1.3 | Postgres connection + tables | `db.py`, `models.py`, `db/schema.sql` | ✅ |
| 1.4 | Docker Compose: Postgres + API + web | `docker-compose.yml` | ✅ |

### Step 2 · Tax brain (no AI, fully testable)
| # | Task | Where | Status |
|---|---|---|---|
| 2.1 | Versioned rules per tax year (slabs, 87A, std deduction, thresholds) | `tax/rules.py` | ✅ |
| 2.2 | Tax calculator for the new and old regimes, with marginal relief and cess | `tax/engine.py` | ✅ |
| 2.3 | Nil-eligibility verdict (must / should / optional) + Seventh Proviso + refund | `tax/eligibility.py` | ✅ |
| 2.4 | ITR form picker + triage (green / amber / red) + suggested plan | `tax/eligibility.py`, `tax/triage.py` | ✅ |
| 2.5 | Unit tests | `tests/test_tax.py` | ✅ |

### Step 3 · API
| # | Task | Endpoint | Status |
|---|---|---|---|
| 3.1 | Phone OTP login → JWT (dev OTP `123456`) | `POST /auth/otp/request`, `/auth/otp/verify` | ✅ |
| 3.2 | Consent capture (DPDP) | `POST /auth/consent` | ✅ |
| 3.3 | Public nil check | `POST /nil-check` | ✅ |
| 3.4 | Filings: create, list, detail, timeline, approve | `/filings…` | ✅ |
| 3.5 | CA help requests | `/ca-requests` | ✅ |
| 3.6 | Payment order stub + webhook | `/payments…` | ✅ |
| 3.7 | Staff queue: assign, move status, notes | `/staff…` | ✅ |

### Step 4 · AI agent
| # | Task | Where | Status |
|---|---|---|---|
| 4.1 | LLM provider interface (Claude + offline fallback) | `agent/llm.py` | ✅ |
| 4.2 | Tools + human confirmation for actions | `agent/tools.py` | ✅ |
| 4.3 | Guardrails: PII masking, no password requests | `pii.py`, `agent/prompts.py` | ✅ |
| 4.4 | Chat endpoint with history | `POST /agent/chat` | ✅ |
| 4.5 | Tests with a fake LLM | `tests/test_agent.py` | ✅ |

### Step 5 · Web app (React)
| # | Screen | File | Status |
|---|---|---|---|
| 5.1 | Brand tokens + logo + layout | `src/styles.css`, `components/` | ✅ |
| 5.2 | Landing page with pricing: **separate project** | `../landing-page/index.html` | ✅ |
| 5.3 | Free Nil Check wizard (3 steps) | `pages/NilCheck.tsx` | ✅ |
| 5.4 | OTP login + consent | `pages/Login.tsx` | ✅ |
| 5.5 | Dashboard: my filings + timeline | `pages/Dashboard.tsx`, `pages/FilingDetail.tsx` | ✅ |
| 5.6 | Talk to a CA | `pages/CaHelp.tsx` | ✅ |
| 5.7 | ZeroFile Assistant (agent chat) | `pages/Assistant.tsx` | ✅ |
| 5.8 | Staff console for preparers and CAs | `pages/Staff.tsx` | ✅ |

### Step 6 · Ship the pilot
| # | Task | Owner | Status |
|---|---|---|---|
| 6.1 | Run locally with `docker compose up` and click through every screen | S1 | 🔜 |
| 6.2 | Put a real `ANTHROPIC_API_KEY` in `.env` to switch on the AI agent | S1 | 🔜 |
| 6.3 | Deploy the app to Railway / a single VM (Stage 0) at app.zerofile.in | S2 | 🔜 |
| 6.3b | Publish `landing-page/` on Netlify / Cloudflare Pages at zerofile.in | S2 | 🔜 |
| 6.4 | Hindi + Telugu + Odia copy reviewed by native speakers | B | 🔜 |
| 6.5 | Partner CA tests the staff console with 20 real cases | B | 🔜 |

---

## Phase 2 – Season-ready (Apr → Jul 2027)
| # | Task | Status |
|---|---|---|
| 2.1 | Alembic migrations (replace `create_all`) | ⬜ |
| 2.2 | Real SMS OTP (MSG91 / Twilio) + rate limits in Redis | ⬜ |
| 2.3 | Razorpay live keys + signed webhook check | ⬜ |
| 2.4 | Document upload to S3 (presigned URLs) | ⬜ |
| 2.5 | WhatsApp Cloud API webhook → agent | ⬜ |
| 2.6 | Background worker (RQ) for reminders + e-verify nudges | ⬜ |
| 2.7 | Update rules for **Tax Year 2026-27** (new Income-tax Act 2025 forms) once CBDT notifies them | ⬜ |
| 2.8 | AWS Mumbai: ECS Fargate + RDS + S3 + CloudFront (Stage 1) | ⬜ |
| 2.9 | DPDP full compliance by **13 May 2027**; VAPT by a CERT-In-empanelled auditor | ⬜ |
| 2.10 | Apply for **Type 2 ERI** once net worth ≥ ₹1 crore | ⬜ |

## Phase 3 – Own the pipe (Aug 2027 → Mar 2028)
| # | Task | Status |
|---|---|---|
| 3.1 | ERI API integration: add client (OTP consent), prefill, submit, e-verify | ⬜ |
| 3.2 | Document agent: Form 16 / AIS OCR + mismatch alerts | ⬜ |
| 3.3 | Shield subscription: notices, refund chasing, ITR-U | ⬜ |
| 3.4 | React Native (Expo) app reusing the API | ⬜ |
| 3.5 | ISO 27001 programme starts | ⬜ |

## Phase 4 – Scale (2028 →)
| # | Task | Status |
|---|---|---|
| 4.1 | Voice notes in 8+ languages | ⬜ |
| 4.2 | CSC / kiosk assisted mode | ⬜ |
| 4.3 | B2B2C: employer + gig-platform dashboards | ⬜ |
| 4.4 | Aurora + read replicas + partitioning (Stage 3) | ⬜ |

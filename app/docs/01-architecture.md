# ZeroFile – Technical Architecture

> Goal: file **nil and refund ITRs** for ₹99–₹149, help the user over web and WhatsApp in their own language, and bring in a **CA** (Chartered Accountant) only when the case needs one.
> Stack: **React** (web) · **FastAPI** (API) · **PostgreSQL** (data) · an **AI agent** with tools · AWS **Mumbai** region.

---

## 1. The big picture

```mermaid
flowchart LR
    subgraph Users
        U1[Taxpayer<br/>web / mobile browser]
        U2[Taxpayer<br/>WhatsApp]
        U3[Preparer / CA<br/>Staff console]
    end

    subgraph Edge
        CF[CloudFront CDN + WAF]
        LP[Landing page zerofile.in<br/>static HTML]
    end

    subgraph App["ZeroFile Platform (AWS ap-south-1, Mumbai)"]
        FE[React SPA<br/>S3 + CloudFront]
        API[FastAPI service<br/>ECS Fargate, auto-scaling]
        WRK[Background workers<br/>OCR · reminders · ERI sync]
        AG[ZeroFile Agent<br/>LLM + tools + guardrails]
        RULES[Tax Rules Engine<br/>versioned per year]
    end

    subgraph Data
        PG[(PostgreSQL<br/>RDS Multi-AZ)]
        RD[(Redis<br/>cache + queue)]
        S3[(S3 documents<br/>KMS encrypted)]
    end

    subgraph External
        LLM[LLM provider<br/>Claude via API / Bedrock]
        WA[WhatsApp Cloud API<br/>via BSP]
        PAY[Razorpay / UPI]
        ITD[Income Tax e-filing<br/>ERI APIs – Phase 3]
    end

    U1 --> LP -->|Check for free| FE
    U1 --> CF --> FE
    FE -->|HTTPS JSON| API
    U3 --> CF
    U2 --> WA -->|webhook| API
    API --> RULES
    API --> AG --> RULES
    AG --> LLM
    API --> PG
    API --> RD
    API --> S3
    RD --> WRK
    WRK --> PG
    WRK --> S3
    API --> PAY
    WRK --> ITD
```

**In plain words**

1. The user opens the **React** app (or messages on **WhatsApp**).
2. Every request goes to one **FastAPI** service. It holds the business logic: login, nil check, filings, CA requests and payments.
3. The **Tax Rules Engine** is ordinary Python code with no AI in it. It decides "must file / should file / no need to file", works out the tax and estimates the refund, so the result is always the same and can be audited.
4. The **AI agent** talks to the user in simple language and calls the same engine and API functions as **tools**. It never makes up numbers and never sends or files anything without the user confirming.
5. Data lives in **PostgreSQL**. Documents (Form 16, AIS) live in encrypted **S3**. Slow jobs (OCR, reminders) run on **workers** fed by a **Redis** queue.
6. Preparers and CAs work cases in the **Staff console**, a part of the same React app that only staff roles can open.

---

## 2. Components

| Layer | Technology | Why this choice |
|---|---|---|
| Marketing site | Plain HTML/CSS in `landing-page/` (separate project) on Netlify / Cloudflare Pages / S3 at **zerofile.in** | Fast, SEO-friendly, editable without touching the app |
| Web app | React 18 + Vite + TypeScript (tiny built-in router) at **app.zerofile.in** | Fast to build, huge talent pool in India, and the same skills carry over to React Native later |
| Styling | Plain CSS with brand tokens (`--zf-indigo`, `--zf-green`, …) | No extra framework to learn; matches the brand kit exactly |
| API | FastAPI (Python 3.12) + Pydantic v2 | Automatic OpenAPI docs, type-checked requests, and Python is the best language for tax maths, OCR and AI |
| ORM | SQLAlchemy 2.0 (sync) + Alembic (from Phase 2) | Mature and simple; sync code is easier for a small team |
| Database | PostgreSQL 16 | Relational data (users, filings, payments) plus JSONB for flexible tax inputs |
| Queue / cache | Redis + RQ (Phase 2) | Simplest Python job queue |
| Files | S3 (Mumbai) with SSE-KMS, short-lived presigned URLs | Data stays in India; encrypted by default |
| AI | Claude (Anthropic API, or AWS Bedrock in Mumbai) with tool use | Strong reasoning, tool calling and Indian languages; Bedrock keeps traffic inside AWS |
| Auth | Phone OTP → JWT (short-lived access token) | Indian users expect OTP login and no passwords |
| Payments | Razorpay Payment Links / Checkout (UPI first) | No RBI licence needed as a merchant |
| Messaging | WhatsApp Cloud API via a BSP (Gupshup / Interakt) | Where users already are |
| Observability | Sentry (errors), CloudWatch / Grafana (metrics), audit table | CERT-In needs logs kept for 180 days in India |

---

## 3. Backend modules (what's in `backend/app`)

```
backend/app
├── main.py            # FastAPI app, CORS, routers, startup
├── config.py          # Settings from environment variables
├── db.py              # SQLAlchemy engine + session
├── models.py          # Tables (users, consents, filings, events, ca_requests, payments, agent_messages, audit_log)
├── schemas.py         # Request/response models (Pydantic)
├── security.py        # OTP, JWT, role checks
├── pii.py             # Masks PAN / Aadhaar / phone before logs and the LLM
├── tax/
│   ├── rules.py       # Slabs, rebates and thresholds PER TAX YEAR (versioned config)
│   ├── engine.py      # compute_tax(), compare_regimes()
│   ├── eligibility.py # must / should / optional verdict + refund estimate + ITR form
│   └── triage.py      # green / amber / red, and the suggested plan (₹99 / ₹499 / ₹999)
├── agent/
│   ├── llm.py         # LLM provider interface (Claude, or an offline rule-based fallback)
│   ├── tools.py       # Tools the agent may call (eligibility, regimes, filings, CA help)
│   ├── prompts.py     # System prompt + guardrails
│   └── agent.py       # The agent loop (think → call tool → answer)
└── routers/
    ├── auth.py        # /auth/otp/request, /auth/otp/verify, /auth/me
    ├── nilcheck.py    # /nil-check (public, no login needed)
    ├── filings.py     # /filings CRUD + status timeline + customer approval
    ├── ca.py          # /ca-requests (book CA help)
    ├── payments.py    # /payments (Razorpay stub + webhook)
    ├── agent.py       # /agent/chat
    └── staff.py       # /staff/queue, assign, move status (preparer / CA)
```

### Filing lifecycle (state machine)

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> docs_pending: plan chosen + paid
    docs_pending --> in_preparation: documents received
    in_preparation --> ca_review: amber / red, or 10% sample
    in_preparation --> awaiting_approval: green
    ca_review --> awaiting_approval: CA signs off
    awaiting_approval --> in_preparation: customer asks for changes
    awaiting_approval --> ready_to_file: customer approves summary
    ready_to_file --> filed: preparer/CA files via ERI (ack. no. saved)
    filed --> e_verified: customer e-verifies (within 30 days)
    e_verified --> refund_tracking: refund due
    e_verified --> closed: no refund
    refund_tracking --> closed: refund credited
```

Every move is written to `filing_events`, which gives a full audit trail and drives the timeline the user sees.

---

## 4. Data model (PostgreSQL)

```mermaid
erDiagram
    users ||--o{ consents : gives
    users ||--o{ eligibility_checks : runs
    users ||--o{ filings : owns
    filings ||--o{ filing_events : has
    filings ||--o{ documents : has
    filings ||--o{ payments : paid_by
    users ||--o{ ca_requests : raises
    users ||--o{ agent_messages : chats
    users {
        uuid id PK
        string phone UK
        string name
        string language
        string role "customer|preparer|ca|admin"
    }
    filings {
        uuid id PK
        uuid user_id FK
        string tax_year
        string itr_form
        string plan "nil|expert|presumptive"
        string triage "green|amber|red"
        string status
        int price_inr
        jsonb inputs
        jsonb computation
        uuid preparer_id FK
        uuid ca_id FK
    }
    consents {
        uuid id PK
        uuid user_id FK
        string purpose
        string version
        timestamp granted_at
        timestamp revoked_at
    }
```

The full SQL is in `backend/db/schema.sql`.

**Privacy rules built into the data model (DPDP Act):**
- **No e-filing passwords and no OTPs are ever stored.** The column doesn't exist.
- PAN is stored only after consent and is always shown masked (`ABCDE****F`). Full Aadhaar is never stored.
- `consents` keeps a record of every purpose and version the user agreed to; revoking consent stops processing.
- `audit_log` records who looked at or changed what, and when.

---

## 5. Scaling plan (as users grow)

ITR traffic is **very seasonal**: about 70–80% of it lands between June and August, and it spikes in the last 3 days before 31 July. So the design is to keep costs low for most of the year and scale out automatically in season.

| Stage | Users / season | Setup | Approx. cloud cost |
|---|---|---|---|
| **Stage 0 – Pilot** | < 5k | 1 small VM (Lightsail / EC2 t4g.small) running Docker Compose: API + Postgres + Nginx. Backups to S3 | ₹2–4k / month |
| **Stage 1 – Launch** | 5k–100k | API on **ECS Fargate** (2–6 tasks, auto-scaled on CPU / requests); **RDS Postgres** db.t4g.medium Multi-AZ; ElastiCache Redis; S3 + CloudFront; SQS/RQ workers | ₹25–60k / month |
| **Stage 2 – Growth** | 100k–1M | Fargate 4–40 tasks with **scheduled scaling** for July; RDS db.r6g.large + **1–2 read replicas** (dashboards, staff queue); **RDS Proxy** to pool connections; separate worker services for OCR / WhatsApp; WAF rate limits | ₹1.5–4 lakh / month in season |
| **Stage 3 – Scale** | 1M+ | Split into services only where needed (WhatsApp gateway, OCR, ERI sync); **Aurora PostgreSQL** with auto-scaling readers; partition `filing_events` / `agent_messages` by tax year; Kafka/SQS events; multi-AZ, with DR in Hyderabad (ap-south-2) | Scales with volume |

**Design rules that make scaling easy later**
1. **Stateless API.** No session in memory (JWT only), so you can run 1 or 100 copies.
2. **Slow work goes to the queue.** OCR, LLM calls on documents, WhatsApp sends and ERI submissions never block a web request.
3. **Idempotent jobs and webhooks.** Payment and WhatsApp webhooks carry an idempotency key, so retries are safe.
4. **Read-heavy screens use replicas or cache.** Examples are the dashboard and the staff queue.
5. **Tax rules are data, versioned per year.** A new Budget or the new Income-tax Act 2025 means a new rules entry, not a rewrite.
6. **LLM cost control.** Use the rule-based engine first and the LLM only for conversation, cache common answers, and use a cheaper model for classification and a stronger one for complex chats.
7. **Data residency.** All storage is in Mumbai or Hyderabad. The LLM can run on **AWS Bedrock in ap-south-1** so PII stays in India.

### Cloud services map

| Need | AWS (recommended) | Cheaper / simpler alternative |
|---|---|---|
| Run API | ECS Fargate | Railway / Render / a single EC2 VM with Docker |
| Database | RDS PostgreSQL → Aurora | Supabase (managed Postgres + auth + storage) |
| Files | S3 + KMS | Supabase Storage / Cloudflare R2 |
| Queue | SQS or ElastiCache Redis | Upstash Redis |
| CDN / WAF | CloudFront + AWS WAF | Cloudflare (free tier) |
| Secrets | Secrets Manager | Doppler / env vars on the platform |
| LLM | Bedrock (Claude) Mumbai | Anthropic API directly |
| Monitoring | CloudWatch + Sentry | Sentry + Better Stack |

---

## 6. Security checklist (built into the design)

- TLS everywhere; HSTS; strict CORS limited to the app domain.
- OTP login with rate limiting (5 per hour per phone) and lockout.
- JWT access tokens valid for 30 minutes; staff routes require `preparer`, `ca` or `admin` roles.
- PII masking in logs and in LLM prompts (`pii.py`); LLM providers set to **no training on our data**.
- S3 objects private and accessed only through presigned URLs valid for 5 minutes.
- Audit log for staff access to any customer filing.
- CERT-In: report incidents within 6 hours, keep logs for 180 days in India, and sync clocks via NTP.
- VAPT by a CERT-In-empanelled auditor before the 2027 season; ISO 27001 later.

---

## 7. Suggestions to make it simpler

| If you want… | Use this | Trade-off |
|---|---|---|
| **The fastest MVP (Phase 0)** | WhatsApp Business app + Razorpay Payment Links + Google Sheet / Airtable + partner CA's ERI. No code at all | Manual work, but you can start this week |
| **Less backend code** | **Supabase**: Postgres + phone-OTP auth + file storage + row-level security, with FastAPI kept only for the tax engine and the agent | Some vendor lock-in |
| **One language end to end** | Next.js (React) + tRPC + Prisma + Postgres | You lose Python's strengths in tax maths, OCR and AI |
| **A mobile app later** | **React Native (Expo)** reusing the API and the same React skills | Better than Flutter for this team, since you already know React |
| **No-code back office** | **Appsmith** or **Retool** on top of Postgres for the staff console | Faster for ops, but less polished |
| **Easier hosting** | **Railway** or **Render** for API + Postgres until about 50k users | Move to AWS when compliance and scale need it |
| **WhatsApp bot without coding** | **AiSensy / Interakt** flows calling our `/nil-check` and `/agent/chat` APIs | Per-message costs |

**Recommendation:** keep **React + FastAPI + Postgres** (this repo). Start Phase 0 with the no-code setup this week, run the app on **Railway or a single VM** for the pilot, and move to **AWS Mumbai (ECS + RDS)** before the July 2027 season.

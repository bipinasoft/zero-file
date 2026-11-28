<p align="center"><img src="frontend/public/zerofile-logo-horizontal.svg" width="320" alt="ZeroFile"></p>

# ZeroFile – App (product)

> This folder is **only the product app**: React frontend + FastAPI backend + Postgres.
> The marketing website is a separate project in [`../landing-page`](../landing-page).

Nil and refund ITR filing from ₹99, every return checked by a tax expert, with a **CA** (Chartered Accountant) when needed and an **AI assistant** that explains everything in simple words.

**Stack:** React (Vite + TypeScript) · FastAPI (Python) · PostgreSQL · Claude AI agent · Docker · AWS Mumbai (later)

| Read this | What's inside |
|---|---|
| [`docs/01-architecture.md`](docs/01-architecture.md) | System design, data model, scaling plan, cloud services, simpler alternatives |
| [`docs/02-implementation-plan.md`](docs/02-implementation-plan.md) | Phase-by-phase plan with a task checklist (what's done, what's next) |
| [`docs/03-agentic-ai.md`](docs/03-agentic-ai.md) | How the AI agent works: tools, guardrails, models |

---

## 1. Run it (easiest: Docker)

You need **Docker Desktop** installed.

```bash
cd app
copy .env.example .env        # Windows   (Mac/Linux: cp .env.example .env)
docker compose up --build
```

| Open | URL |
|---|---|
| Web app (opens on the Nil Check) | http://localhost:8080 |
| API docs (try every endpoint) | http://localhost:8000/docs |

## 2. Run it without Docker (for development)

**Database:** install PostgreSQL 16 and create a database `zerofile` (user/password `zerofile`).
For a quick try you can skip Postgres and use SQLite: `set DATABASE_URL=sqlite:///./zerofile.db`

**Backend**
```bash
cd app/backend
python -m venv .venv
.venv\Scripts\activate            # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload     # http://localhost:8000/docs
```

**Frontend** (new terminal)
```bash
cd app/frontend
npm install
npm run dev                       # http://localhost:5173
```

## 3. Try the whole flow (5 minutes)

1. **Nil Check:** open the web app (it starts on the Nil Check) → enter `600000` salary and `18000` TDS → see "Must file, tax ₹0, refund ₹18,000, ITR-1, ₹99 plan".
2. **Start filing:** click *Start my filing* → log in with any mobile number (e.g. `9876543210`). In dev mode the OTP is **123456** and is shown on screen → accept consent.
3. **Pay:** click *Pay ₹99* (simulated in dev) → *I've shared my documents*.
4. **Staff:** log out → log in as the **Preparer** `9000000002` → *Staff console* → open the filing → *→ Please check & approve*.
5. **Approve:** log in again as the customer → *Approve & file*.
6. **File:** as the Preparer → enter any acknowledgement number → *→ Filed*. The customer sees *Please e-verify*.
7. **CA review:** repeat with `900000` salary + `150000` 80C. The case becomes **amber** (₹499) and must go through the **CA** `9000000001`.
8. **Assistant:** open *Assistant* and try "6 lakh salary, TDS 18,000", "What is AIS?" or "start my filing".

## 4. Switch on the real AI

The assistant works **offline** (rule-based) out of the box. For the full Claude agent, put your key in `.env`:

```
ANTHROPIC_API_KEY=sk-ant-...
LLM_MODEL=claude-sonnet-5-5
```

Restart the API. `/api/health` will show `"agent_engine": "anthropic"`.

## 5. Tests

```bash
cd app/backend
pytest -q
```
- `tests/test_tax.py`: tax engine (slabs, 87A rebate and marginal relief, old regime, Seventh Proviso, ITR form, triage)
- `tests/test_agent.py`: agent loop, tool confirmation, PII masking, the "never ask for passwords" guard
- `tests/test_api.py`: full customer → preparer → CA flow on SQLite

## 6. Folder map

```
zero-tax/
├── landing-page/            Marketing website (separate, plain HTML)
└── app/                     ← you are here

app/
├── docker-compose.yml        Postgres + API + Web
├── .env.example              Settings (copy to .env)
├── docs/                     Architecture, plan, AI design
├── backend/
│   ├── app/
│   │   ├── main.py           FastAPI app
│   │   ├── models.py         Database tables
│   │   ├── services.py       Filing state machine and business rules
│   │   ├── tax/              Rules engine (rules.py, engine.py, eligibility.py, triage.py)
│   │   ├── agent/            AI agent (llm.py, tools.py, prompts.py, agent.py)
│   │   └── routers/          API endpoints
│   ├── db/schema.sql         Postgres schema (reference)
│   └── tests/
└── frontend/
    ├── public/               ZeroFile logos + favicon (from /assets)
    └── src/
        ├── styles.css        Brand tokens and the whole UI style
        ├── lib/              api, router, format helpers
        ├── components/       Layout (header, footer, login guard)
        └── pages/            NilCheck, Login, Dashboard, FilingDetail, CaHelp, Assistant, Staff
```

## 7. Important notes

- **Tax rules** live in `backend/app/tax/rules.py`, one entry per year. FY 2025-26 is set; **Tax Year 2026-27 (Income-tax Act 2025) is marked provisional** until CBDT notifies the new forms. Get every season's rules checked by your partner CA.
- **No passwords, ever:** the app has no field for income-tax portal passwords or OTPs. Filing happens through a partner CA's ERI login (Phase 1) or your own Type 2 ERI APIs (Phase 3).
- **Before going live:** set `OTP_DEV_MODE=false` with an SMS provider, use a strong `JWT_SECRET`, add Razorpay live keys, and complete the DPDP and VAPT items in the plan.

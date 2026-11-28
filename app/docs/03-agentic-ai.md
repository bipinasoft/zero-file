# ZeroFile Agent – how the AI works

The agent is the friendly "tax buddy" inside the app (and later on WhatsApp). It **talks**, **asks simple questions** and **calls tools**. All tax numbers come from the rules engine, never from the AI's imagination.

## 1. How one message is handled

```mermaid
sequenceDiagram
    participant U as User
    participant API as FastAPI /agent/chat
    participant G as Guardrails (pii.py)
    participant A as Agent loop
    participant L as LLM (Claude)
    participant T as Tools (tax engine, filings, CA)

    U->>API: "I earn 6 lakh salary, TDS 18,000 cut. Do I need to file?"
    API->>G: mask PAN / Aadhaar / phone
    G->>A: safe text + chat history
    A->>L: system prompt + history + tool list
    L-->>A: call check_eligibility(salary=600000, tds=18000)
    A->>T: run rules engine
    T-->>A: {verdict: "should_file", tax: 0, refund: 18000, form: "ITR-1"}
    A->>L: tool result
    L-->>A: "You don't owe any tax, and you can get ₹18,000 back…"
    A-->>API: reply + suggested actions [Start ₹99 filing] [Talk to a CA]
    API-->>U: answer + buttons
```

## 2. Tools the agent can use

| Tool | What it does | Changes data? |
|---|---|---|
| `check_eligibility` | Must / should / need-not file, tax due, refund estimate, ITR form, triage | No |
| `compare_regimes` | Old vs new regime tax side by side | No |
| `explain_term` | Plain-language glossary (AIS, 26AS, 87A, e-verify, …) | No |
| `list_my_filings` | Shows the user's filings and their status | No |
| `start_filing` | Creates a **draft** filing with the suggested plan | Yes, **only after the user confirms** |
| `request_ca_help` | Books a CA call-back | Yes, **only after the user confirms** |

Tools that change data return `needs_confirmation: true` the first time. The UI then shows a **Confirm** button, and only after the user taps it does the agent call the tool again with `confirmed: true`. This is the "human in the loop".

## 3. Guardrails

1. **Never ask for the income-tax portal password or OTP.** This is in the system prompt and also enforced in code: the reply is filtered and replaced with a safety message if it asks.
2. **PII masking** before anything goes to the LLM: PAN → `ABCDE****F`, Aadhaar → `XXXX-XXXX-1234`, phone → `98XXXXXX10`.
3. **Numbers come only from tools.** The prompt tells the model to call `check_eligibility` / `compare_regimes` for any tax figure.
4. **Scope limits.** No investment advice and no legal opinions. Complex cases (capital gains, business, foreign assets, notices) go to a CA.
5. **Language.** The agent replies in the user's language (English, Hindi, Telugu, Odia, Tamil, …).
6. **Offline fallback.** If no LLM API key is set, a built-in rule-based assistant handles the main flows. The app still works and the tests run without internet.
7. **Audit.** Every agent turn is saved in `agent_messages`, including the tool calls made.

## 4. Choosing the model

| Use | Model | Why |
|---|---|---|
| Chat + tool calling | Claude Sonnet (`claude-sonnet-5-5`) | Good reasoning, tool use and Indian languages at a fair cost |
| Bulk classification (doc type, intent) | Claude Haiku (`claude-haiku-5-5`) | Cheapest and fastest |
| Hard CA-assist summaries | Claude Opus (`claude-opus-5-5`) | Only when a CA asks for it |

Set the model with `LLM_MODEL` in `.env`. The provider sits behind `agent/llm.py`, so you can switch to AWS Bedrock (Mumbai) or another vendor without touching the agent logic.

## 5. Phase-wise agent roadmap

- **Phase 1 (built now):** chat in the web app; eligibility, regime comparison, glossary, filings and CA booking.
- **Phase 2:** the same agent on **WhatsApp** (a webhook calls `/agent/chat`), plus voice notes (speech-to-text → agent → text-to-speech).
- **Phase 3:** **document agent**: reads Form 16 / AIS PDFs (OCR + LLM extraction), fills the inputs and flags mismatches for the preparer.
- **Phase 4:** **preparer co-pilot**: drafts the computation sheet and the notice-reply draft for CA review; the AIS-change watcher sends proactive alerts.

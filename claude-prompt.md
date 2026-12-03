# ZeroFile – Prompts and answers with Claude

A record of the conversation that produced this project: the research, name, brand, app, landing page and GitHub repo.
Founders: Bipina, Srikanth and Sunil. Period: 28 November – 3 December 2026.

---

## 1. Idea, research and launch plan

**Prompt (28 Nov 2026, 12:41)**

> I want to create a system which will help individuals to filing there IT returns. Since there are applications already in the market that individuals are using but I want a unique system which will be different than them and cost less to do nil return with the process and also system should have process to offer CA assistance. Analyze and also refer what I should certify and give me a plan how to start a application and a quick service as startup to market.

**Answer**

Claude checked the (then empty) `zero-tax` folder and ran a deep research task. The full report is saved as [`docs/research/01-market-research-and-launch-plan.md`](docs/research/01-market-research-and-launch-plan.md). Key points:

- **Market:** 7.8 crore+ ITRs filed for AY 2026-27; about two-thirds of returns have zero tax liability, and the ₹12 lakh rebate will raise that share.
- **Positioning:** don't compete as the cheapest DIY app (free DIY already exists). Offer a human-reviewed, "done for you" nil/refund return at ₹99–₹149, WhatsApp-first and in regional languages, with CA review upgrades (₹499–₹999) and a notice/refund "Shield" subscription.
- **CA model:** the company contracts with the customer and pays CAs a fixed fee. No fee-sharing, per ICAI's Code of Ethics.
- **Certify / register, in order:** Pvt Ltd + DPIIT → partner CA's Type 1 ERI → DPDP-ready consent and security (VAPT, ISO 27001 later) → own Type 2 ERI once net worth ≥ ₹1 crore. Also GST, Udyam, CERT-In processes. Never collect portal passwords.
- **Plan:** Phase 0 belated nil/refund sprint until 31 Dec 2026 → Phase 1 foundation (Jan–Mar 2027) → Phase 2 first season under the new Income-tax Act 2025 → Phase 3 year-round products → Phase 4 scale. Budget about ₹10–25 lakh bootstrapped, or ₹1.5–3 crore seed-funded.

---

## 2. Startup name

**Prompt (28 Nov, 17:37)**

> Tell me a name for this startup app, as 3 friend decided to make this idea. Bipina, Srikanth and Sunil.

**Answer**

Name ideas, by theme:

- **Top pick:** ShunyaKar (*shunya* = zero, *kar* = tax).
- **Zero / nil:** NilKar, ZeroFile, Shunya.tax.
- **Friendly helper:** TaxSaathi, KarMitra, FileDost.
- **From the founders:** TriSakha ("three friends"), BiSS (from **Bi**pina, **S**rikanth, **S**unil).

Suggested setup: company TriSakha Technologies Pvt Ltd, app ShunyaKar. Before choosing, check the trademark (IP India classes 9/36/42), domain and social handles, MCA name availability, and avoid government-sounding names.

---

## 3. Meaning of BiSS

**Prompt (17:38)**

> What is the meaning of Biss

**Answer**

BiSS has no meaning of its own; it's made from **Bi**pina + **S**rikanth + **S**unil. Cautions: in Odia/Bengali "bish" sounds like *poison*; it looks like BIS (Bureau of Indian Standards); and in German it means "bite". The recommendation was to skip it and use TriSakha for the company if the founders should be reflected.

---

## 4. Name chosen: ZeroFile

**Prompt (17:40)**

> ok done ZeroFile is the name

**Answer**

ZeroFile was a good choice. A web search found only an old open-source file-sharing project using the name, nothing in tax or finance. Next steps:

1. Trademark ZeroFile in classes 9, 36, 42 (₹4,500 per class for startups).
2. Buy zerofile.in, plus .com or .app.
3. Claim social handles and a WhatsApp Business number.
4. Register e.g. ZeroFile Technologies Pvt Ltd.
5. Sign a founders' agreement (shares, roles, vesting).

---

## 5. Logo and brand design

**Prompt (17:41)**

> yes please design

**Answer**

Claude created a design canvas "ZeroFile — Logo & Brand Concepts" with three boards:

- **Logo concepts:** A · Zero Seal (recommended: an indigo "0" with a green tick), B · Folded Form, C · Z-Refund.
- **Colours & type:** Trust Indigo `#1B2A5E`, Refund Green `#0E9F6E`, Deep Green `#0B7A55`, Saffron `#F5A524` for CA help, Ink `#101828`, Mist `#F6F7F9`. Fonts: Space Grotesk / Inter, plus Noto Sans for Indian languages.
- **In use:** app icon, phone splash screen, visiting card and a sample WhatsApp chat.

Placeholders (tagline, prices, contact details) were marked, and the Telugu sample needs a native speaker's check.

---

## 6. Final logo files

**Prompt (17:48)**

> Yes Logo concept A is the final and make it and download into a assets folder

**Prompt (17:49, during the work)**

> Include other assets for download format.

**Answer**

74 files saved to `zero-tax\assets` (plus `zerofile-brand-assets.zip`):

- **Logos:** SVG, PDF, EPS, transparent PNG and JPG; horizontal and stacked; colour, white and black versions; icon only; `favicon.ico`.
- **Print:** visiting card (front/back, print-ready PDF + 300 dpi PNG) and an A4 letterhead.
- **Social:** LinkedIn, X, Facebook and YouTube covers; Instagram post and story; WhatsApp profile photo.
- **App:** icons, splash screen, Play Store feature graphic.
- **Brand:** colour palette sheet, `brand-colors.css`/`.json`, `README.txt` usage guide.

The wordmark was set in Inter Display Bold, converted to outlines, because Space Grotesk couldn't be downloaded in that session.

---

## 7. System design, AI agent and app build

**Prompt (17:59)**

> Okay now use the assets for branding and create a system design for this ideas and plan. Create it as a app with very clean look and feel. First design the technical architecture of this application considering React, FastAPI and Postgres tech stacks and also think about the Cloud services scale into the application in case the use base increase. Also Create an agentic AI model to simplify this application. Suggest in case any tech stack that will make the idea simpler. So create inside the app folder all the implementation. Start creating the phase by phase implementation plan and execute it task wise in a simpler manner which is very understandable.

**Answer**

Built in `zero-tax\app`:

- **`docs/01-architecture.md`:**
  - Architecture diagrams, data model and filing state machine.
  - Security checklist.
  - Scaling in four stages: single VM → AWS Mumbai (ECS Fargate, RDS, S3, CloudFront) → read replicas and July auto-scaling → Aurora.
  - Simpler alternatives: no-code Phase 0, Supabase, Railway, Appsmith, React Native.
- **`docs/02-implementation-plan.md`:** Phases 0–4 with task-wise checklists and owners.
- **`docs/03-agentic-ai.md`:** the AI agent's tools, guardrails and model choice.
- **Backend (FastAPI + Postgres):**
  - Versioned tax rules engine (new/old regime, 87A rebate with marginal relief, Seventh Proviso checks, ITR form picker, green/amber/red triage → ₹99/₹499/₹999 plans).
  - OTP login, DPDP consent records, filings with an audit trail, simulated payments, CA call-back requests, staff console API.
- **AI agent:** a Claude tool-calling loop that takes all numbers from the rules engine, asks the user to confirm before actions, masks PII, never asks for passwords, and has an offline fallback.
- **Frontend (React):** Nil Check wizard, OTP login and consent, dashboard, filing tracker, Talk to a CA, Assistant chat, staff console.
- **Tests:** 22 tax and agent tests passed; full API test included. Plus Docker Compose and README.

---

## 8. Landing page check

**Prompt (22:08)**

> ok, did you created the landing page

**Answer**

Yes. A screenshot showed that the pricing cards disappeared when the price list came back empty, so Claude fixed that. The page has a hero ("Nil return? Zero hassle."), how it works, pricing (₹99 / ₹499 / ₹999), who it's for, FAQ and footer. A screenshot was shared.

---

## 9. Running with Docker

**Prompt (22:19)**

> docker compose up --build

**Answer**

Claude created `app\.env` with a random secret, explained how to run `docker compose up --build`, the URLs (8080 web, 8000 API docs), and fixes for port conflicts.

---

## 10. Separate landing page from the app

**Prompt (22:28)**

> keep the landing page in a separate folder and developed solutions in app folder, do not mix landing page into app. Its confusing to manage frontend and backend, whether that is for landing-page or app

**Answer**

The project was split:

- **`landing-page/`:** plain HTML/CSS marketing site. `config.js` holds the single app-URL setting.
- **`app/`:** product only. The old landing file was removed; the app now opens on the Nil Check for guests, My filings for customers and the staff console for staff.
- **Root `README.md`:** explains which folder is for what. Docs and plan updated.

Rule of thumb: visitors → `landing-page`; users → `app`.

---

## 11. Claude runs and deploys

**Prompt (22:33)**

> not required keep it.
> But do not ask me to run docker for instead you can run and deploy.

**Prompt (22:38, during the work)**

> I just created this GitHub repo https://github.com/bipinasoft/zero-file, once complete move all the files into the repo into main branch including all the documentations and assets.

**Answer**

- **Landing page:** published as a private hosted page.
- **App on the PC:** already running in Docker. Claude rebuilt the web container from Docker Desktop's terminal, so it opens on the Nil Check. An end-to-end test against Postgres passed (nil check, OTP login, consent, filing, payment, assistant). Claude also added `start-zerofile.bat` / `stop-zerofile.bat` and a no-cache rule for the app's main page.
- **GitHub:** 172 files pushed to `main` of `bipinasoft/zero-file` (app, landing page, assets, design canvas, research report, screenshots, doc index). `.env` was excluded.
- **Public deployment** (zerofile.in / app.zerofile.in) needs a Netlify/Cloudflare Pages and Railway/AWS account in the founders' name.

---

## 12. Investor meeting

**Prompt (22:45)**

> Thanks this enough for now to go for investor meeting

**Answer**

Summary of what to show: working app, separate website, research-backed plan, brand kit, GitHub repo. Likely investor questions, all covered in `docs/research`:

- Why pay ₹99 when DIY is free.
- Keeping customer acquisition cost below the ₹99 margin.
- The ₹1 crore net worth needed for Type 2 ERI.
- The 13 May 2027 DPDP deadline.

Claude offered to make a pitch deck.

---

## 13. Run the app again

**Prompt (3 Dec 2026, 10:43)**

> run the app in docker

**Answer**

Docker Desktop had been updated (v4.100) and its window now uses a component that Claude can't control, and the File Explorer access request failed. So Claude couldn't start the app itself this time. Nothing was changed. The one-step way to start it is to double-click `app\start-zerofile.bat`. The lasting fix is online hosting so Claude can deploy from GitHub.

---

## 14. App not showing

**Prompt (10:51)**

> I don't see app is running in local http://localhost:8080/\

**Answer**

The start script had run at 10:50 and all three containers were up. Claude tested:

- http://localhost:8080 opens on the Free Nil Check.
- `/api/health` returns `ok`.
- A test nil check returns the correct result from the database.

Likely causes: the containers had only just started, and the URL had a trailing backslash. Use `http://localhost:8080` and press Ctrl+F5 if needed. Logins: any mobile number + OTP 123456; staff 9000000002 (Preparer) and 9000000001 (CA).

---

## 15. This document

**Prompt (13:23)**

> keep all this prompt and it's answer in a document called claude-prompt.md file

**Answer**

This file, saved as `zero-tax\claude-prompt.md` and added to the GitHub repo.

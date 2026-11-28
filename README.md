<p align="center"><img src="assets/svg/zerofile-logo-horizontal.svg" width="300" alt="ZeroFile"></p>

# ZeroFile – Nil return? Zero hassle.

Nil and refund income-tax returns for India from ₹99, checked by a tax expert, with CA help and an AI assistant.
Built by Bipina, Srikanth and Sunil.

Two separate projects. Each has its own README.

| Folder | What it is | Tech | Runs at |
|---|---|---|---|
| [`landing-page/`](landing-page) | **Marketing website**: hero, pricing, FAQ. Buttons send people to the app | Plain HTML + CSS (no build) | zerofile.in · local: http://localhost:5500 |
| [`app/`](app) | **The product**: Nil Check, login, filings, CA help, AI assistant, staff console | `app/frontend` = React · `app/backend` = FastAPI · Postgres | app.zerofile.in · local: http://localhost:8080 |
| [`assets/`](assets) | Brand kit: logos, colours, social images, print files, design canvas source | SVG / PNG / PDF | — |
| [`docs/`](docs) | Research report, screenshots, and links to all documentation | Markdown | — |

```
zero-tax/
├── landing-page/      ← edit marketing text and prices here
├── app/
│   ├── frontend/      ← React screens of the app (no marketing pages)
│   ├── backend/       ← FastAPI, tax engine, AI agent
│   └── docs/          ← architecture, phase plan, AI design
├── assets/            ← brand files
└── docs/              ← research report, screenshots, doc index
```

**Rule of thumb:** a change for *visitors who haven't signed up yet* goes in `landing-page/`. A change for *people using ZeroFile* goes in `app/`.

## Quick start

- **App:** `cd app` then double-click `start-zerofile.bat` (Windows) or run `docker compose up --build -d`. Open http://localhost:8080 (API docs at http://localhost:8000/docs). Copy `app/.env.example` to `app/.env` first.
- **Landing page:** open `landing-page/index.html`, or run `python -m http.server 5500` in that folder.

All documentation is listed in [`docs/README.md`](docs/README.md).

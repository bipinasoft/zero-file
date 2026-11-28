# ZeroFile – Landing page (marketing website)

A plain HTML/CSS website, **separate from the app**. You don't need a build step, React or a server.

```
landing-page/
├── index.html     The page (hero, how it works, pricing, FAQ)
├── styles.css     All styling (ZeroFile brand colours)
├── config.js      ONE setting: the app's address (ZEROFILE_APP_URL)
└── assets/        Logo, favicon, social preview image
```

## See it

Double-click `index.html`, or run a tiny local server:

```bash
cd landing-page
python -m http.server 5500      # open http://localhost:5500
```

## How it connects to the app

Buttons such as **Check for free**, **Ask the assistant** and **Log in** open the app. Set the app address once in `config.js`:

| Where the app runs | `ZEROFILE_APP_URL` |
|---|---|
| `docker compose up` in `app/` | `http://localhost:8080` (default) |
| `npm run dev` in `app/frontend` | `http://localhost:5173` |
| Production | `https://app.zerofile.in` |

## Publish it (free or almost free)

Upload this folder as it is to any static host:
- **Netlify / Vercel / Cloudflare Pages:** drag and drop the folder, then connect the `zerofile.in` domain.
- **AWS (later):** S3 bucket + CloudFront in Mumbai.

Recommended domains: **zerofile.in** for this landing page and **app.zerofile.in** for the app.

## Editing

- Text and prices: `index.html`. Keep the prices the same as `app/backend/app/tax/triage.py`.
- Colours and spacing: `styles.css`.

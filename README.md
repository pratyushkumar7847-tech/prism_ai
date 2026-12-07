# Prism AI — Complete Final Build (UI + Codespaces + Always-On Cron)

## What's Inside
- `index.html` — Complete White-Mode Prism AI Studio (Chat + Live Browser Box + SmoothUI Siri Orb + Multi-Tab Code Block + Analytics + Approval Inbox + Illos Webhooks + Settings + Persistent IndexedDB Game & App Vault + Background Schedule + Anti-AI-Slop Story Studio)
- `.devcontainer/devcontainer.json` — 1-click GitHub Codespaces environment (Python 3.11, Node 20, Browser-Use, Crawl4AI, Mem0, Playwright Chromium)
- `backend/prism_bridge.py` — Master FastAPI Bridge with live browser file upload/download hooks and Human-Novelist Story Writer prompt
- `.github/workflows/prism-weekly-story.yml` — Runs every Sunday 8:00 PM IST even when your phone is off

## Launch in 3 Steps
1. Upload this folder to GitHub (enable GitHub Pages for `index.html`).
2. Start **GitHub Codespaces** → run `python backend/prism_bridge.py` (and `npm install -g openclaw` for WhatsApp/Telegram).
3. Make Port **8000** Public → paste the HTTPS URL into **Prism → API Keys → GitHub Codespaces Backend URL**.

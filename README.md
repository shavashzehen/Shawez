# NOVA (Enhanced Local Assistant)

NOVA is a local-first personal assistant with authenticated remote dashboard access, voice support, and optional Gemini intelligence.

## What this build can do
- JWT login + protected API routes
- Dashboard control panel from browser/mobile (same network)
- Real-time WebSocket chat replies
- Smart chat mode using Gemini API (if `GEMINI_API_KEY` configured), with local fallback
- Safe system actions (allowlisted app open, website open, notes, screenshots, file listing, basic volume keys)
- **Voice command mapping** (speak or type spoken text like "open chrome", "screenshot")
- WhatsApp Web prefilled message link generation
- SMTP email sending helper
- Voice engine with female-voice preference + speech-to-text listener helpers
- SQLite logs + conversation memory

## Security model
- Designed only for user-owned devices.
- Requires login credentials and bearer token.
- Commands are explicit API actions; no hidden control channel.

## Run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn nova.api_server:app --reload
```

Open `http://127.0.0.1:8000`

Default login:
- username: `admin`
- password: `change-me-now`

Set these in production:
- `NOVA_SECRET_KEY`
- `NOVA_ADMIN_USER`
- `NOVA_ADMIN_PASS`
- `GEMINI_API_KEY`
- `GEMINI_MODEL` (optional, default: `gemini-1.5-flash`)

## Voice command endpoints
- `POST /voice/parse` with JSON `{ "text": "open chrome" }`
- `POST /voice/listen-once` to capture one mic command and execute if mapped

## Project structure

```
/nova
  main.py
  api_server.py
  voice.py
  brain.py
  gemini_client.py
  system_control.py
  whatsapp.py
  email.py
  memory.py
```

# Daffo Buddy — Deployment Guide

## 🚀 Free Deployment on Render.com

### Prerequisites
1. [Render.com account](https://render.com) (free)
2. [Supabase project](https://supabase.com) (free tier)
3. Telegram Bot Token (from [@BotFather](https://t.me/BotFather))
4. A private Telegram channel where the Bot is admin

---

### Step 1: Supabase Setup
1. Go to Supabase → New Project
2. Open **SQL Editor** → paste the contents of `database/migrations/001_init.sql` → Run
3. Copy your **Project URL**, **Anon Key**, and **Service Role Key** from Settings → API

---

### Step 2: Telegram Setup
1. Create a bot with [@BotFather](https://t.me/BotFather) → save the token
2. Create a **Private Channel** → add your Bot as admin with "Post Messages" permission
3. Get the channel ID: forward a message from the channel to [@username_to_id_bot](https://t.me/username_to_id_bot)
   - Channel IDs start with `-100...`

---

### Step 3: Generate Secrets
```bash
# Generate JWT_SECRET
openssl rand -hex 32

# Generate SIGNED_URL_SECRET  
openssl rand -hex 32
```

---

### Step 4: Deploy to Render
1. Push this repo to GitHub
2. Go to Render → **New Blueprint** → connect your GitHub repo → select `render.yaml`
3. Fill in environment variables for both services:

| Variable | Value |
|---|---|
| `BOT_TOKEN` | Your Telegram Bot Token |
| `STORAGE_CHANNEL_ID` | Your channel ID (e.g. `-100xxxxxxxxxx`) |
| `SUPABASE_URL` | `https://xxxx.supabase.co` |
| `SUPABASE_ANON_KEY` | From Supabase Settings → API |
| `SUPABASE_SERVICE_ROLE_KEY` | From Supabase Settings → API |
| `JWT_SECRET` | Generated above |
| `SIGNED_URL_SECRET` | Generated above |
| `PUBLIC_BASE_URL` | Your Render web service URL (e.g. `https://daffo-buddy-server.onrender.com`) |

4. Deploy! Render will start both `web` (FastAPI MCP server) and `bot` (Telegram bot)

---

### Step 5: Connect ChatGPT
1. Open ChatGPT → Settings → Connectors → **Add Custom MCP**
2. MCP Server URL: `https://your-server.onrender.com/mcp`
3. Authentication: **OAuth**
4. Enter your Knowledge ID when prompted → Approve in Telegram ✅

### Step 6: Connect Gemini
1. Open Gemini → Settings → Connected Apps → **Add Custom App**
2. MCP Server URL: `https://your-server.onrender.com/mcp`
3. Authentication: **OAuth** (same flow)

---

## ⚠️ Free Tier Limitations

| Limitation | Impact | Mitigation |
|---|---|---|
| Render free tier sleeps after 15 min inactivity | First request takes ~30–50s | Use UptimeRobot to ping `/health` every 10 min |
| Supabase pauses after 7 days no activity | DB unavailable | Same ping keeps it active |
| Telegram Bot API: 20 MB download limit | Files >20 MB can't be fetched | Enforce 10 MB upload limit in bot (already done) |
| Render free: 750 compute hours/month | ~25 hrs/day for 1 service | Use for 2 services carefully |

---

## 🏠 Self-Hosting (Local)

```bash
# Terminal 1: MCP + REST Server
uvicorn server.main:app --reload --port 8000

# Terminal 2: Telegram Bot
python bot/main.py
```

For local testing, use [ngrok](https://ngrok.com) to expose your server publicly:
```bash
ngrok http 8000
# Set PUBLIC_BASE_URL=https://xxxx.ngrok-free.app in .env
```

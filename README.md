# 🤖 Daffo Buddy — UniPilot File MCP

> **Upload Once. Organize Automatically. Access Original Files Through Any Compatible AI.**

A free, open-source, Telegram-based academic file management and AI access system for Daffodil International University (DIU) students — and any university student.

---

## ✨ What It Does

1. **Student uploads** PDF, PPTX, DOCX files to Telegram Bot
2. **Bot organizes** files by Course → Exam Type → Category
3. **Student connects** ChatGPT or Gemini in 1 click (Telegram Approve)
4. **AI reads original files** and helps with exam prep, summaries, and more

---

## 🏗️ System Architecture

```
daffo-buddy/
├── bot/                    # Telegram Bot (aiogram 3.x)
│   ├── handlers/           # Message & callback handlers
│   │   ├── start.py        # /start → auto-register + Knowledge ID
│   │   ├── upload.py       # File upload → metadata wizard
│   │   ├── connect.py      # /connect → show MCP server URL
│   │   ├── share.py        # /share, /unshare, /visibility
│   │   └── devices.py      # /devices, /logout
│   ├── keyboards/          # Inline keyboard builders
│   │   └── menus.py        # Course / Exam / Category menus
│   ├── states.py           # FSM states for upload wizard
│   └── main.py             # Bot entry point
│
├── server/                 # FastAPI MCP + OAuth + REST server
│   ├── mcp/                # MCP protocol layer
│   │   ├── tools.py        # 7 MCP tools
│   │   └── resources.py    # MCP BlobResource / file delivery
│   ├── oauth/              # OAuth 2.1 + PKCE + Telegram Approve
│   │   ├── provider.py     # Authorization server endpoints
│   │   └── middleware.py   # Bearer token validation middleware
│   ├── api/                # REST API (OpenAPI / ChatGPT Actions)
│   │   └── routes/
│   │       ├── files.py    # File metadata + signed download URLs
│   │       └── health.py   # Health check
│   ├── services/           # Business logic
│   │   ├── telegram.py     # Telegram file fetch + proxy stream
│   │   ├── file_preview.py # PDF page → PNG (pypdfium2)
│   │   ├── text_extract.py # PPTX/DOCX → full text (no chunking)
│   │   └── signed_url.py   # HMAC signed short-lived URLs
│   └── main.py             # FastAPI app entry point
│
├── database/               # Supabase integration
│   ├── migrations/         # SQL migration files
│   │   └── 001_init.sql    # Initial schema
│   ├── models.py           # Pydantic models
│   └── repository.py       # DB query functions (supabase-py)
│
├── config.py               # All settings (env vars)
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variable template
├── Procfile                # Render/Railway deployment
├── render.yaml             # Render.com deployment config
└── docs/
    ├── ARCHITECTURE.md     # Full system design
    ├── API.md              # MCP tools & REST API reference
    └── DEPLOYMENT.md       # Free-tier deployment guide
```

---

## 🛠️ Tech Stack

| Component        | Technology                                |
|-----------------|-------------------------------------------|
| Telegram Bot     | Python + aiogram 3.x                     |
| Backend / MCP    | Python + FastAPI + mcp SDK 2.3+          |
| Database         | Supabase PostgreSQL (supabase-py)         |
| File Storage     | Telegram Private Channel (≤ 10 MB/file)  |
| PDF Rendering    | pypdfium2 (page → PNG for AI vision)      |
| PPTX/DOCX Text  | python-pptx + python-docx (full text)    |
| Auth             | OAuth 2.1 + PKCE + Telegram Approve      |
| File Delivery    | HMAC Signed Proxy URLs (3–5 min TTL)     |
| Hosting          | Render.com Free Tier / Self-hosted        |
| Version Control  | GitHub                                    |

---

## 🚀 Quick Start

```bash
git clone https://github.com/your-username/daffo-buddy.git
cd daffo-buddy
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate  # Linux/Mac

pip install -r requirements.txt
cp .env.example .env
# → Fill in your keys in .env

# Run Telegram Bot
python bot/main.py

# Run MCP + REST Server (separate terminal)
python server/main.py
```

---

## 🔗 AI Client Integration

| AI Client        | Method                        | Auth               |
|-----------------|-------------------------------|--------------------|
| ChatGPT         | Custom MCP Plugin (`/mcp`)   | OAuth 2.1 (PKCE)   |
| ChatGPT         | Custom GPT Actions (`/openapi.json`) | OAuth 2.1   |
| Gemini Web App  | Connected Apps (`/mcp`)      | OAuth 2.1 (PKCE)   |
| Claude Desktop  | Config file (`/mcp` or stdio)| Bearer Token (PAT) |
| Cursor / VS Code| Config file                  | Bearer Token (PAT) |
| Gemini CLI      | Config file                  | Bearer Token (PAT) |

---

## 📄 License
MIT — Free and Open Source

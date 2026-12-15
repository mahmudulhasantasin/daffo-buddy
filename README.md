# 🤖 Daffo Buddy — UniPilot File MCP

> **Upload Once. Organize Automatically. Study Interactively Through Any AI.**  
> *A 100% Free, Telegram-Powered Academic Knowledge Base & AI Tutor for University Students.*

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg?logo=fastapi)](https://fastapi.tiangolo.com)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-3776AB.svg?logo=python)](https://www.python.org/)
[![Model Context Protocol](https://img.shields.io/badge/MCP-2025--03-blue.svg)](https://modelcontextprotocol.io/)
[![Hosted on Render](https://img.shields.io/badge/Render-Live-success.svg?logo=render)](https://daffo-buddy.onrender.com)

---

## 🌟 Why Daffo Buddy?

Studying with lecture slides and notes by uploading them directly into ChatGPT or other AI chats has four major pain points:

1. **Strict File Upload Limits:** Free and Plus tiers block you after just 3–5 attachments (*"You've reached your file upload limit"*).
2. **Missed Diagrams & Circuits:** Plain text extraction misses engineering circuit diagrams, graphs, plots, and handwritten equations.
3. **Context & Token Waste:** Dumping a 50-slide deck into a chat burns 20,000–30,000+ context tokens and slows down responses.
4. **Constant Re-uploading:** Every time you open a new chat, you have to dig through your drive and re-upload the same files.

**Daffo Buddy solves all of these permanently:**
- 📁 **Unlimited Free Cloud Storage:** Files live in Telegram's cloud storage. You never attach files in chat, so **your ChatGPT file upload limit never runs out**.
- 👁️ **Slide-by-Slide AI Vision Tutoring:** ChatGPT and Gemini inspect PDF page renders and PPTX slide images on demand—reading circuit diagrams, graphs, and equations just like a private tutor.
- ⚡ **Smart Token Optimization:** Instead of loading 50 slides at once, the AI fetches only the specific slide or page you are studying, keeping chats fast and accurate.

---

## 🚀 Live Services

- **Telegram Bot:** [@daffobuddybot](https://t.me/daffobuddybot)
- **Production Server:** `https://daffo-buddy.onrender.com`
- **Streamable HTTP MCP URL:** `https://daffo-buddy.onrender.com/mcp`
- **SSE MCP URL:** `https://daffo-buddy.onrender.com/sse`
- **OpenAPI Schema (ChatGPT Actions / Gemini):** `https://daffo-buddy.onrender.com/openapi.json`
- **Interactive Swagger Docs:** `https://daffo-buddy.onrender.com/docs`
- **Temporary Screenshots (REST):** `GET /api/screenshots` and `GET /api/screenshots/{code}` (e.g. `SHOT-A3K9`) — also exposed to MCP AI clients as `list_screenshots` / `get_screenshot`

---

## 📖 User Manual

### Step 1: Get Started on Telegram
1. Open [@daffobuddybot](https://t.me/daffobuddybot) on Telegram and send `/start`.
2. The bot will welcome you and generate your unique **Knowledge ID** (e.g., `UNI-ICM9V`).
3. Any compatible AI assistant can use this Knowledge ID to discover and read your organized study materials.

---

### Step 2: Upload Your Study Materials

#### Option A: Single File or Photo Upload
1. Send or forward any **PDF**, **PPTX**, or **DOCX** file (up to 10 MB) — or send a **photo** or **image file (PNG/JPG/WebP)** of whiteboard/handwritten notes (auto-converted to PDF) — to the bot.
2. Tap through 3 quick inline prompts (and use **✏️ Edit** anytime before confirming):
   - **Course Code & Name** (e.g., `CSE215 — EDC`)
   - **Exam Type:** Midterm / Final / Both / Quiz / Other
   - **Category:** Lecture Slide / Class Note / Previous Question / Assignment / Lab Report / Book
3. Confirm, and your file is stored safely and indexed in your Knowledge Base.

#### Option B: Batch Upload Mode (`/batch`) — Multiple Files at Once
1. Send `/batch` to the bot.
2. Select the Course, Exam Type, and Category **once**.
3. Send or forward **10, 20, or more files/photos** straight from your class/CR Telegram groups—the bot saves every file automatically with zero extra prompts until you tap **✅ Done Uploading** or send `/done`.

#### Option C: Quick Screenshot Mode (`/shot`) — Temporary, With an ID
1. Send `/shot`, then send a photo **or an image file (PNG/JPG)** — no course/category tagging.
2. Pick how long to keep it: **1h / 6h / 24h / Permanent**.
3. The bot replies with a short ID like **`SHOT-A3K9`**. In your MCP-connected ChatGPT/Gemini, say *"SHOT-A3K9 screenshot ta dekhe bujhao"* and the AI fetches exactly that screenshot — or just say *"my latest screenshot"* to get the newest active one.
4. Expired screenshots disappear automatically; use `/shots` to list active IDs. After saving you can also tap **📌 Permanent rakho** or **🗑 Delete now**.

---

### Step 3: Connect Your AI Assistant (ChatGPT, Gemini, Claude)

#### Option 1: ChatGPT Custom MCP Connector (Developer Mode)
1. Go to ChatGPT **Settings → Connectors / Developer Mode → Add Custom MCP**.
2. Enter the Server URL:
   ```text
   https://daffo-buddy.onrender.com/mcp
   ```
   *(If your client requires SSE, use `https://daffo-buddy.onrender.com/sse`)*
3. During connection, an authorization page will open in your browser—enter your **Knowledge ID** (e.g., `UNI-ICM9V`) and click **"Send Telegram Approval →"**.
4. A confirmation message will appear in Telegram—tap **✅ Allow Access** and your AI assistant is connected!

#### Option 2: ChatGPT Custom GPT Actions (Web & Mobile)
1. Open [ChatGPT GPT Editor](https://chatgpt.com/gpts/editor).
2. Go to **Configure → Actions → Import from URL** and enter:
   ```text
   https://daffo-buddy.onrender.com/openapi.json
   ```
3. Set Authentication to **OAuth** and save.
4. On your first query, sign in using your **Knowledge ID** in the browser and tap **✅ Allow Access** in Telegram.

#### Option 3: Google Gemini (Gemini CLI / AI Studio)
1. **Gemini CLI:** Add Daffo Buddy to your MCP configuration:
   ```json
   {
     "mcpServers": {
       "daffo-buddy": {
         "url": "https://daffo-buddy.onrender.com/mcp"
       }
     }
   }
   ```
2. **Google AI Studio / Custom Gemini Apps:** Import `https://daffo-buddy.onrender.com/openapi.json` as an OpenAPI Tool.

#### Option 4: Claude Desktop & Cursor IDE
Add to your `claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "daffo-buddy": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-sse", "https://daffo-buddy.onrender.com/sse"]
    }
  }
}
```

---

### Step 4: Smart Study Prompts

Once connected, try prompts like these:

#### 1. Exam Crash Revision
> *"Use Daffo Buddy to check all my CSE 215 slides. My final exam is tomorrow—list the highest-priority topics and build a concise crash revision guide."*

#### 2. Step-by-Step Vision Tutoring (Diagrams & Circuits)
> *"Open slide 1 of `CSE_215-L14.pptx` from Daffo Buddy and teach me the diagram step-by-step like a tutor. Wait for me to say 'Next' before moving to slide 2."*

#### 3. Circuit & Math Problem Solving
> *"Look at the circuit diagram on slide 3 of `CSE_215-L14.pptx`, derive the KVL/KCL equations, and walk me through a numerical example."*

#### 4. Mock Viva & Quiz Mode
> *"Act as my course instructor. Using my CSE 215 files in Daffo Buddy, ask me one viva or conceptual question at a time, wait for my answer, and grade/explain it."*

#### 5. Concept & Intuition Building
> *"Explain the diode knee voltage and breakdown region shown on slide 10 using a simple real-world analogy."*

#### 6. Quick Screenshot (by ID — best when you sent many)
> *"SHOT-A3K9 screenshot ta dekhe bujhao ki lekha ache, step-by-step solve koro."* (Omit the ID — *"my latest screenshot dekho"* — to get the newest active screenshot instead.)

#### 7. Studying with Friends (Knowledge Sharing)
> First share via `/share @friend` or set `/visibility` to **Public** in Telegram. Then your classmate can ask their own AI chat:  
> *"My friend's Knowledge ID is UNI-ICM9V. Show me their CSE 215 lecture slides and notes."*

---

## 🎮 Telegram Bot Commands

| Command | Description |
| :--- | :--- |
| `/start` | Start the bot and get your unique Knowledge ID |
| `/shot` | Quick temporary screenshot — photo/PNG/JPG file, gets a `SHOT-XXXX` ID |
| `/shots` | List active temporary screenshots with IDs and time left |
| `/batch` | Upload or forward multiple files for a course at once |
| `/done` | Finish an active batch upload session |
| `/cancel` | Cancel an active upload wizard |
| `/courses` | List all your saved courses |
| `/files` | Browse your uploaded files |
| `/delete` | Delete an uploaded file or course |
| `/connect` | Get MCP Server URLs and connection instructions |
| `/share` | Share your Knowledge Base with a classmate (`@username` or ID) |
| `/unshare` | Revoke a classmate's access |
| `/visibility` | Switch between Private, Shared, or Public access |
| `/devices` | View active connected AI clients |
| `/logout` | Revoke all active AI client tokens |
| `/help` | Show upload guide and supported formats |

---

## 🛠️ System Architecture

Daffo Buddy uses a **zero-cost hybrid architecture** combining Telegram's unlimited cloud storage, Supabase PostgreSQL indexing, and a dual-protocol FastAPI engine (MCP + OpenAPI REST):

<p align="center">
  <img src="docs/architecture.svg" alt="Daffo Buddy System Architecture" width="100%" />
</p>

<details>
<summary>🔄 <b>How OAuth + On-Demand Slide Streaming Works (Step-by-Step Flow)</b></summary>

1. **One-Click Authorization (`OAuth 2.1 + PKCE`)**
   - AI assistant connects to `/mcp` or `/openapi.json` and opens the Daffo Buddy auth page.
   - Student enters their **Knowledge ID** (e.g., `UNI-ICM9V`).
   - Bot sends an inline **✅ Allow Access** prompt in Telegram.
   - Student taps Approve → server issues JWT access & refresh tokens automatically.

2. **Zero-Limit On-Demand Study Flow**
   - Student asks: *"Teach me slide 1 of `CSE_215-L14.pptx`"*
   - AI calls `preview_file_page(file_id, page=1)` via MCP or OpenAPI.
   - FastAPI verifies access in Supabase, fetches the original file from Telegram Cloud, and returns that page/slide as an image (PDF pages are rendered to PNG; PPTX slides return their embedded images).
   - AI inspects the circuit/diagram via Vision and explains it step-by-step without hitting chat file upload limits.

</details>

### 🧩 Core Components

| Component | Responsibility | Technology |
| :--- | :--- | :--- |
| **Telegram Bot** | File/photo ingestion, `/batch` forwarding, `/delete`, OAuth buttons, sharing controls | `aiogram 3.x` (Webhook + Polling) |
| **MCP Server** | Exposes 9 async-isolated tools (`list_courses`, `list_files`, `preview_file_page`, `list_screenshots`, `get_screenshot`, etc.) | Official `mcp` SDK (`/mcp` & `/sse`) |
| **OpenAPI REST API** | Mirrors all tools as REST endpoints for Custom GPT Actions & Web apps | `FastAPI` + `OpenAPI 3.1` |
| **Vision & Text Engine** | Extracts PPTX/DOCX text, tables, & notes; detects mixed-slide diagrams; renders PDF pages to PNG and extracts PPTX embedded slide images, with 5-min RAM cache | `pypdfium2`, `python-pptx`, `python-docx`, `Pillow` |
| **Security & Storage** | PKCE OAuth 2.1 with rate limiting, strict KB visibility isolation, HMAC-signed URLs (5-min TTL) | `Supabase PostgreSQL` + `python-jose` |

---

## 🧰 Local Development Setup

### Prerequisites
- Python 3.10+
- A Telegram Bot Token from [@BotFather](https://t.me/BotFather)
- A [Supabase](https://supabase.com) project (run `database/migrations/001_init.sql`)
- A private Telegram channel for file storage

### Installation
```bash
git clone https://github.com/mahmudulhasantasin/daffo-buddy.git
cd daffo-buddy

python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/Mac:
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```
*(Fill in your own credentials in `.env` based on `.env.example`.)*

### Run Locally
```bash
# Starts both the FastAPI server and Telegram bot polling:
uvicorn server.main:app --reload --port 8000
```

---

## 📄 License

This project is open-source under the [MIT License](LICENSE).

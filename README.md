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
- 👁️ **Slide-by-Slide AI Vision Tutoring:** ChatGPT and Gemini inspect high-resolution slide images and PDF pages on demand—reading circuit diagrams, graphs, and equations just like a private tutor.
- ⚡ **Smart Token Optimization:** Instead of loading 50 slides at once, the AI fetches only the specific slide or page you are studying, keeping chats fast and accurate.

---

## 🚀 Live Services

- **Telegram Bot:** [@daffobuddybot](https://t.me/daffobuddybot)
- **Production Server:** `https://daffo-buddy.onrender.com`
- **Streamable HTTP MCP URL:** `https://daffo-buddy.onrender.com/mcp`
- **SSE MCP URL:** `https://daffo-buddy.onrender.com/sse`
- **OpenAPI Schema (ChatGPT Actions / Gemini):** `https://daffo-buddy.onrender.com/openapi.json`
- **Interactive Swagger Docs:** `https://daffo-buddy.onrender.com/docs`

---

## 📖 User Manual

### Step 1: Get Started on Telegram
1. Open [@daffobuddybot](https://t.me/daffobuddybot) on Telegram and send `/start`.
2. The bot will welcome you and generate your unique **Knowledge ID** (e.g., `UNI-ICM9V`).
3. Any compatible AI assistant can use this Knowledge ID to discover and read your organized study materials.

---

### Step 2: Upload Your Study Materials

#### Option A: Single File Upload
1. Send or forward any **PDF**, **PPTX**, or **DOCX** file (up to 10 MB) to the bot.
2. Tap through 3 quick inline prompts:
   - **Course Code & Name** (e.g., `CSE215 — EDC`)
   - **Exam Type:** Midterm / Final / Both / Quiz / Other
   - **Category:** Lecture Slide / Class Note / Previous Question / Assignment / Lab Report / Book
3. Confirm, and your file is stored safely and indexed in your Knowledge Base.

#### Option B: Batch Upload Mode (`/batch`) — Multiple Files at Once
1. Send `/batch` to the bot.
2. Select the Course, Exam Type, and Category **once**.
3. Send or forward **10, 20, or more files** straight from your class/CR Telegram groups—the bot saves every file automatically with zero extra prompts until you tap **✅ Done Uploading** or send `/done`.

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

#### 6. Studying with Friends (Knowledge Sharing)
> Your classmate can ask their own AI chat:  
> *"My friend's Knowledge ID is UNI-ICM9V. Show me their CSE 215 lecture slides and notes."*

---

## 🎮 Telegram Bot Commands

| Command | Description |
| :--- | :--- |
| `/start` | Start the bot and get your unique Knowledge ID |
| `/batch` | Upload or forward multiple files for a course at once |
| `/done` | Finish an active batch upload session |
| `/cancel` | Cancel an active upload wizard |
| `/courses` | List all your saved courses |
| `/files` | Browse your uploaded files |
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

```mermaid
flowchart TB
    subgraph ClientLayer["1. Student & Ingestion Layer"]
        Student["🎓 Student / CR Group"]
        Bot["🤖 Telegram Bot (@daffobuddybot)"]
        Webhook["⚡ Telegram Webhook (/telegram/webhook)"]
    end

    subgraph StorageLayer["2. Unlimited Storage & Metadata"]
        TGCloud[("☁️ Telegram Cloud Storage<br/>Unlimited PDF · PPTX · DOCX")]
        DB[("🗄️ Supabase PostgreSQL<br/>Users · Knowledge IDs · Courses · Files · OAuth")]
    end

    subgraph BackendLayer["3. FastAPI Hybrid Engine (Render)"]
        Core["⚙️ Core API & Knowledge Resolver"]
        OAuth["🔐 OAuth 2.1 + PKCE<br/>Telegram 1-Tap Approve"]
        MCP["🔌 MCP Server<br/>/mcp (Streamable) & /sse"]
        REST["🌐 OpenAPI REST<br/>/api/courses · /api/files · /api/search"]
        Vision["🖼️ Slide & Page Renderer<br/>pypdfium2 + python-pptx Extractor"]
        Proxy["🔒 HMAC Signed Proxy<br/>/api/files/{id}/download"]
    end

    subgraph AILayer["4. Compatible AI Assistants"]
        ChatGPT["💬 ChatGPT<br/>Custom MCP & GPT Actions"]
        Gemini["✨ Google Gemini<br/>Gemini CLI & AI Studio"]
        Claude["🧠 Claude Desktop & Cursor IDE"]
    end

    Student -->|"Upload or Forward Files (/batch)"| Bot
    Bot <-->|"Auto-Wake & Updates"| Webhook
    Bot -->|"Store Original Binary"| TGCloud
    Bot -->|"Index Metadata"| DB

    Webhook --> Core
    Core <-->|"Verify Knowledge ID & Query Files"| DB
    Core --> Vision
    Core --> Proxy
    Core --> MCP
    Core --> REST
    Core <--> OAuth

    Vision <-->|"Fetch On-Demand Bytes"| TGCloud
    Proxy -->|"Stream File (No Token Leak)"| TGCloud
    OAuth -.->|"Send Approve Button"| Bot

    MCP <-->|"7 Tools + Vision Slides"| ChatGPT
    MCP <-->|"7 Tools + Vision Slides"| Gemini
    MCP <-->|"7 Tools + Vision Slides"| Claude
    REST <-->|"OpenAPI Actions"| ChatGPT
    REST <-->|"OpenAPI Tools"| Gemini
```

<details>
<summary>🔄 <b>How OAuth + On-Demand Slide Streaming Works (Sequence Diagram)</b></summary>

```mermaid
sequenceDiagram
    autonumber
    actor Student
    participant AI as ChatGPT / Gemini
    participant Server as FastAPI Server (Render)
    participant DB as Supabase DB
    participant Bot as Telegram Bot

    Note over Student,AI: 1. One-Click Authorization (OAuth 2.1 + PKCE)
    AI->>Server: Connect to /mcp or /openapi.json
    Server-->>Student: Open Browser Auth Form
    Student->>Server: Enter Knowledge ID (e.g., UNI-ICM9V)
    Server->>Bot: Send "Allow Access?" prompt to Student
    Student->>Bot: Tap "✅ Allow Access"
    Bot->>DB: Mark OAuth session approved
    Server-->>AI: Issue JWT Access & Refresh Tokens

    Note over Student,AI: 2. Zero-Limit On-Demand Study Flow
    Student->>AI: "Teach me slide 1 of CSE_215-L14.pptx"
    AI->>Server: Call preview_file_page(file_id, page=1)
    Server->>DB: Verify access & fetch telegram_file_id
    Server->>Bot: Fetch original file bytes from Telegram Cloud
    Server-->>AI: Return high-res Slide 1 PNG Image
    AI-->>Student: Explain diagram & equations step-by-step
```

</details>

### 🧩 Core Components

| Component | Responsibility | Technology |
| :--- | :--- | :--- |
| **Telegram Bot** | File ingestion, `/batch` forwarding, OAuth approval buttons, sharing controls | `aiogram 3.x` (Webhook + Polling) |
| **MCP Server** | Exposes 7 tools (`list_courses`, `list_files`, `preview_file_page`, etc.) | Official `mcp` SDK (`/mcp` & `/sse`) |
| **OpenAPI REST API** | Mirrors all tools as REST endpoints for Custom GPT Actions & Web apps | `FastAPI` + `OpenAPI 3.1` |
| **Vision & Text Engine** | Extracts full PPTX/DOCX text or renders PDF/PPTX slides as crisp PNGs | `pypdfium2`, `python-pptx`, `python-docx` |
| **Security & Storage** | PKCE OAuth 2.1, HMAC-signed download URLs (5-min TTL), zero token leaks | `Supabase PostgreSQL` + `python-jose` |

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

# 🤖 Daffo Buddy — UniPilot File MCP

> **Upload Once. Organize Automatically. Study Interactively Through Any AI.**
> *A 100% Free, Telegram-Powered Academic Knowledge Base & AI Tutor for University Students.*

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg?logo=fastapi)](https://fastapi.tiangolo.com)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-3776AB.svg?logo=python)](https://www.python.org/)
[![Model Context Protocol](https://img.shields.io/badge/MCP-2025--03-blue.svg)](https://modelcontextprotocol.io/)
[![Hosted on Render](https://img.shields.io/badge/Render-Live-success.svg?logo=render)](https://daffo-buddy.onrender.com)

---

## 🌟 কেন Daffo Buddy? (Why Daffo Buddy?)

সাধারণত ChatGPT বা অন্যান্য এআই-তে স্লাইড বা শিট আপলোড করে পড়াশোনা করতে গেলে ৩টি প্রধান সমস্যা হয়:

1. **কড়া ফাইল আপলোড লিমিট (File Upload Limit):** ChatGPT Free বা Plus-এ সরাসরি ৩–৫টি ফাইল অ্যাটাচ করলেই *"You've reached your file upload limit"* ওয়ার্নিং দিয়ে আটকে দেয়।
2. **সার্কিট ও ডায়াগ্রাম মিস হওয়া:** সাধারণ টেক্সট দিয়ে স্লাইড পড়তে গেলে ইঞ্জিনিয়ারিং সার্কিট ডায়াগ্রাম, গ্রাফ, সমীকরণ ও ফর্মুলা মিস হয়ে যায়।
3. **কনটেক্সট ও চ্যাট টোকেন অপচয় (Context Choking):** বড় ফাইল বা ৫০ পাতার স্লাইড একবারে চ্যাটে ঢুকিয়ে দিলে ২০,০০০–৩০,০০০ টোকেন অপচয় হয় এবং চ্যাট স্লো হয়ে যায়।
4. **বারবার খোঁজাখুঁজি ও আপলোড:** প্রতিবার নতুন চ্যাট ওপেন করলেই আবার ড্রাইভ ঘেঁটে ফাইল আপলোড করতে হয়।

**Daffo Buddy এই সব সমস্যার স্থায়ী সমাধান করে:**
- 📁 **টেলিগ্রামে আনলিমিটেড স্টোরেজ:** ফাইল থাকে টেলিগ্রামের ক্লাউডে। চ্যাটে কোনো ফাইল আপলোড করতে হয় না, তাই **ChatGPT-এর ফাইল আপলোড লিমিট কখনোই শেষ হয় না**।
- 👁️ **স্লাইড-বাই-স্লাইড AI Vision Tutoring:** স্লাইডের সার্কিট ও ডায়াগ্রামের ছবি দেখে দেখে ChatGPT ও Gemini আপনাকে ধাপে ধাপে প্রাইভেট টিউটরের মতো পড়াতে পারে।
- ⚡ **স্মার্ট টোকেন অপটিমাইজেশন:** পুরো ৫০ পাতা একসাথে না পাঠিয়ে প্রয়োজন অনুযায়ী শুধু নির্দিষ্ট স্লাইডের ইমেজ দেওয়া হয়, ফলে খুব অল্প টোকেনেই ঘণ্টার পর ঘণ্টা নিখুঁতভাবে পড়াশোনা করা যায়।

---

## 🚀 লাইভ সার্ভিস লিংক (Live Services)

- **টেলিগ্রাম বট:** [@daffobuddybot](https://t.me/daffobuddybot)
- **প্রোডাকশন সার্ভার:** `https://daffo-buddy.onrender.com`
- **Streamable HTTP MCP URL:** `https://daffo-buddy.onrender.com/mcp`
- **SSE MCP URL:** `https://daffo-buddy.onrender.com/sse`
- **OpenAPI Schema (ChatGPT Actions / Gemini):** `https://daffo-buddy.onrender.com/openapi.json`
- **ইন্টারেক্টিভ সোয়েগার ডক্স:** `https://daffo-buddy.onrender.com/docs`

---

## 📖 সম্পূর্ণ ব্যবহারকারী ম্যানুয়াল (User Manual)

### ধাপ ১: টেলিগ্রাম বটে শুরু করা
1. টেলিগ্রামে [@daffobuddybot](https://t.me/daffobuddybot)-এ যান এবং `/start` চাপুন।
2. বট আপনাকে স্বাগতম জানাবে এবং আপনার জন্য একটি ইউনিক **Knowledge ID** তৈরি করে দেবে (যেমন: `UNI-ICM9V`)।
3. আপনার এই Knowledge ID দিয়ে যেকোনো এআই আপনার আপলোড করা ফাইল খুঁজে নিতে পারবে।

---

### ধাপ ২: ফাইল আপলোড করা

#### পদ্ধতি ক: সাধারণ একক ফাইল আপলোড
1. বটে যেকোনো PDF, PPTX বা DOCX ফাইল সরাসরি সেন্ড করুন বা ফরোয়ার্ড করুন।
2. বট আপনাকে ইনলাইন বাটনে ৩টি সহজ প্রশ্ন করবে:
   - **কোর্স কোড ও নাম:** (যেমন: `CSE 215 - EDC`)
   - **পরীক্ষার ক্যাটাগরি:** Midterm / Final / Quiz / Other
   - **ফাইল টাইপ:** Lecture Slide / Note / Question Paper / Assignment / Book
3. কনফার্ম করলেই ফাইলটি নিরাপদে এনক্রিপ্টেড ক্লাউডে স্টোর হয়ে যাবে এবং মেটাডাটা ডাটাবেজে যুক্ত হবে।

#### পদ্ধতি খ: ব্যাচ আপলোড মোড (`/batch`) — একসঙ্গে অনেক ফাইল
1. বটে `/batch` লিখে পাঠান।
2. কোর্স এবং পরীক্ষার তথ্য একবার সিলেক্ট করুন।
3. এরপর আপনার ক্লাস গ্রুপ বা চ্যানেল থেকে একসঙ্গে ১০টি বা ২০টি স্লাইড/নোটস নির্দ্বিধায় ফরওয়ার্ড করে দিন। বট কোনো বাড়তি প্রম্পট ছাড়াই সবগুলো ফাইল সুন্দরভাবে গুছিয়ে সংরক্ষণ করবে।

---

### ধাপ ৩: AI অ্যাসিস্ট্যান্টের সাথে কানেক্ট করা (ChatGPT, Gemini, Claude)

#### অপশন ১: ChatGPT Custom MCP Connector (Developer Mode)
1. ChatGPT Settings -> **Developer / Connected Apps** -> **Add MCP Server**-এ যান।
2. সার্ভার URL হিসেবে দিন:
   ```text
   https://daffo-buddy.onrender.com/mcp
   ```
   *(যদি ক্লায়েন্ট SSE চায়, তবে `https://daffo-buddy.onrender.com/sse` দিন)*
3. কানেক্ট করার সময় একটি ব্রাউজার পেজ ওপেন হবে—সেখানে আপনার **Knowledge ID** (যেমন: `UNI-ICM9V`) লিখে **"Send Telegram Approval →"** বাটনে ক্লিক করুন।
4. সাথে সাথে Telegram বটে একটি নোটিফিকেশন আসবে—সেখানে **✅ Allow Access** বাটনে ক্লিক করলেই এক্সেস কনফার্ম হয়ে যাবে এবং ChatGPT-র সাথে কানেক্ট হয়ে যাবে।

#### অপশন ২: ChatGPT Custom GPT Actions (Web & Mobile)
1. [ChatGPT GPT Editor](https://chatgpt.com/gpts/editor)-এ যান।
2. **Configure** ট্যাবে গিয়ে নিচে **Actions** সেকশনে যান।
3. **"Import from URL"** বাটনে ক্লিক করুন এবং দিন:
   ```text
   https://daffo-buddy.onrender.com/openapi.json
   ```
4. Authentication টাইপ **OAuth** সিলেক্ট করুন এবং সেভ করুন।
5. প্রথমবার ব্যবহারের সময় চ্যাটে লগইন করতে বললে ব্রাউজারে আপনার **Knowledge ID** (যেমন: `UNI-ICM9V`) দিয়ে Telegram-এ **Approve** করে নিলেই সারা জীবনের জন্য কানেক্টেড থাকবে।

#### অপশন ৩: Google Gemini (Gemini CLI / AI Studio / Extensions)
1. **Gemini CLI**-এর ক্ষেত্রে আপনার কনফিগারেশন ফাইলে MCP সার্ভার হিসেবে যোগ করুন:
   ```json
   {
     "mcpServers": {
       "daffo-buddy": {
         "url": "https://daffo-buddy.onrender.com/mcp"
       }
     }
   }
   ```
2. **Google AI Studio / Custom Gemini App**-এর ক্ষেত্রে Tools -> OpenAPI Spec হিসেবে সরাসরি `https://daffo-buddy.onrender.com/openapi.json` ইমপোর্ট করলেই Gemini আপনার ফাইল এক্সেস করতে পারবে।

#### অপশন ৪: Claude Desktop & Cursor IDE
`claude_desktop_config.json` ফাইলে যোগ করুন:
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

### ধাপ ৪: AI দিয়ে পড়াশোনা করার স্মার্ট প্রম্পট (Smart Study Prompts)

একবার কানেক্ট করার পর আপনার এআই-কে যেভাবে সর্বোচ্চ কার্যকরভাবে ব্যবহার করবেন:

#### ১. পরীক্ষার জন্য ক্র্যাশ রিভিশন (Exam Crash Prep):
> *"Daffo Buddy দিয়ে আমার CSE 215 কোর্সের স্লাইডগুলো এনালাইসিস করো। কালকে ফাইনাল পরীক্ষা, কোন কোন টপিক থেকে প্রশ্ন আসার সম্ভাবনা সবচেয়ে বেশি? একটি হাই-ইমপ্যাক্ট রিভিশন গাইড বানিয়ে দাও।"*

#### ২. সার্কিট ও ডায়াগ্রাম ধরে ধাপে ধাপে পড়া (Step-by-Step Vision Tutoring):
> *"Daffo Buddy দিয়ে CSE_215-L14.pptx এর স্লাইড ১-এর ডায়াগ্রাম দেখে আমাকে ক্লাসের মতো সহজ বাংলায় পড়ানো শুরু করো। আমার পড়া শেষ হলে আমি 'Next' বলব, তখন তুমি স্লাইড ২-তে যাবে।"*

#### ৩. গাণিতিক সমাধান ও সমীকরণ ব্যাখ্যা (Math & Formula Solving):
> *"স্লাইড ৩-এর সার্কিট ডায়াগ্রামটি দেখে KVL এবং KCL সমীকরণগুলো বের করে দেখাও এবং নিউমেরিক্যাল ভ্যালু দিয়ে সল্ভ করে বুঝিয়ে দাও।"*

#### ৪. মক টেস্ট ও ভাইভা প্রিপারেশন (Mock Viva / Quiz Mode):
> *"তুমি এখন আমার কোর্স ইনস্ট্রাক্টর। Daffo Buddy থেকে এই কোর্সের ফাইনাল টপিকগুলো থেকে আমাকে ১টি ১টি করে ভাইভার প্রশ্ন বা কঠিন এমসিকিউ ধরো। আমি উত্তর দেব, তুমি যাচাই করে সঠিক ব্যাখ্যা দেবে।"*

#### ৫. বাস্তব জীবনের উদাহরণ দিয়ে জটিল কনসেপ্ট ক্লিয়ারিং (Doubt Clearing):
> *"স্লাইড ১০-এ ডায়োডের যে কার্ভ আছে, সেখানে নী-ভোল্টেজ (Knee Voltage) এবং ব্রেকডাউন রিজিয়ন সহজ বাংলায় বাস্তব জীবনের অ্যানালজি দিয়ে বুঝিয়ে দাও।"*

#### ৬. বন্ধুদের সাথে ফাইল শেয়ার করা (Knowledge Sharing):
> আপনার বন্ধু তার নিজস্ব AI চ্যাটে বলবে:  
> *"My friend's Knowledge ID is UNI-ICM9V. Show me his CSE 215 notes and question papers."*

---

## 🎮 টেলিগ্রাম কমান্ড রেফারেন্স (Commands)

| কমান্ড | কাজ |
| :--- | :--- |
| `/start` | বট চালু করা ও নিজের Knowledge ID দেখা |
| `/batch` | একসঙ্গে অনেকগুলো স্লাইড/নোটস এক ক্লিকে আপলোড করা |
| `/connect` | এআই কানেক্ট করার জন্য MCP URL ও গাইড পাওয়া |
| `/share <tg_id>` | কোনো নির্দিষ্ট সহপাঠীকে নিজের ফাইল এক্সেস করার অনুমতি দেওয়া |
| `/unshare <tg_id>` | শেয়ার করা অনুমতি বাতিল করা |
| `/visibility` | নিজের নলেজ বেস পাবলিক অথবা প্রাইভেট করা |
| `/devices` | কোন কোন এআই বা ক্লায়েন্ট আপনার ফাইল এক্সেস করছে তা দেখা |
| `/logout` | কোনো এআই সেশনের এক্সেস রিমুভ বা রিভোক করা |

---

## 🛠️ সিস্টেম আর্কিটেকচার (System Architecture)

```
[Student in Telegram] 
       │ (Uploads PPTX/PDF/DOCX)
       ▼
[Telegram Bot (@daffobuddybot)] ──► [Telegram Cloud Storage]
       │ (Saves File Metadata)
       ▼
[Supabase PostgreSQL DB] (Users, Knowledge Bases, Courses, Files, OAuth Sessions)
       ▲
       │ (Resolves Knowledge ID & Fetches Metadata)
[FastAPI Backend Engine] (https://daffo-buddy.onrender.com)
  ├── 🔌 MCP Layer (/mcp & /sse) ──► ChatGPT / Gemini / Claude Desktop / Cursor
  ├── 🌐 OpenAPI REST Layer (/api/files, /api/courses) ──► Custom GPT Actions / Web Clients
  ├── 🖼️ Slide & Page Renderer (pypdfium2 + python-pptx Image Extractor)
  └── 🔒 HMAC Signed Proxy (/api/files/{id}/download - Secure File Streaming)
```

---

## 🧰 ডেভলপার সেটআপ (Local Development)

### রিকোয়ারমেন্টস
- Python 3.10+
- Telegram Bot Token ([@BotFather](https://t.me/BotFather))
- Supabase Project ([supabase.com](https://supabase.com))
- Telegram Storage Channel

### ইন্সটলেশন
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
*( `.env.example` ফাইলটি দেখে আপনার নিজস্ব সিক্রেট কী-গুলো `.env` ফাইলে কনফিগার করুন)*

### সার্ভার রান করা
```bash
# FastAPI Web Server + Telegram Polling (এক কমান্ডে দুটোই রান হবে):
uvicorn server.main:app --reload --port 8000
```

---

## 📄 লাইসেন্স (License)

এই প্রজেক্টটি **MIT License**-এর আওতায় সম্পূর্ণ উন্মুক্ত ও ফ্রি। যে কেউ এটি নিজের ক্লাসের বা ইউনিভার্সিটির জন্য ব্যবহার ও কাইনাস্টমাইজ করতে পারেন।

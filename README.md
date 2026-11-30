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

সাধারণত ChatGPT বা ক্লাউড এআই-তে স্লাইড বা শিট আপলোড করে পড়াশোনা করতে গেলে ৩টি প্রধান সমস্যা হয়:
1. **কড়া ফাইল আপলোড লিমিট:** ChatGPT Free বা Plus-এ ৩–৫টি ফাইল ড্রপ করলেই *"You've reached your file upload limit"* ওয়ার্নিং দিয়ে আটকে দেয়।
2. **সার্কিট ও ডায়াগ্রাম মিস হওয়া:** সাধারণ টেক্সট দিয়ে স্লাইড পড়তে গেলে ইঞ্জিনিয়ারিং সার্কিট ডায়াগ্রাম, গ্রাফ, সমীকরণ ও ফর্মুলা মিস হয়ে যায়।
3. **বারবার খোঁজাখুঁজি ও আপলোড:** প্রতিবার নতুন চ্যাট ওপেন করলেই আবার ড্রাইভ ঘেঁটে ২০-৩০ মেগাবাইটের ফাইল আপলোড করতে হয়।

**Daffo Buddy এই সব সমস্যার স্থায়ী সমাধান করে:**
- 📁 **টেলিগ্রামে আনলিমিটেড ফ্রি স্টোরেজ:** আপনার ক্লাস গ্রুপ বা সিআরের মেসেজ সরাসরি বটে ফরোয়ার্ড করলেই স্লাইড সেভ হয়ে যায়।
- 👁️ **স্লাইড-বাই-স্লাইড AI Vision Tutoring:** স্লাইডের সার্কিট, ছবি ও ডায়াগ্রাম দেখে দেখে ChatGPT আপনাকে ধাপে ধাপে প্রাইভেট টিউটরের মতো পড়াতে পারে।
- ⚡ **জিরো টোকেন অপচয় ও নো আপলোড লিমিট:** ফাইল সরাসরি চ্যাটে আপলোড হয় না; এআই মডেল কাস্টম MCP ও REST API দিয়ে অন-ডিমান্ড স্লাইড পড়ে নেয়।

---

## 🚀 লাইভ সার্ভিস লিংক (Live Services)

- **টেলিগ্রাম বট:** [@daffobuddybot](https://t.me/daffobuddybot)
- **প্রোডাকশন সার্ভার:** `https://daffo-buddy.onrender.com`
- **Streamable HTTP MCP URL:** `https://daffo-buddy.onrender.com/mcp`
- **SSE MCP URL:** `https://daffo-buddy.onrender.com/sse`
- **OpenAPI Schema (ChatGPT Actions):** `https://daffo-buddy.onrender.com/openapi.json`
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
3. কনফার্ম করলেই ফাইলটি নিরাপদে এনক্রিপ্টেড চ্যানেলে স্টোর হয়ে যাবে এবং মেটাডাটা ডাটাবেজে যুক্ত হবে।

#### পদ্ধতি খ: ব্যাচ আপলোড মোড (`/batch`) — একসঙ্গে অনেক ফাইল
1. বটে `/batch` লিখে পাঠান।
2. কোর্স এবং পরীক্ষার তথ্য একবার সিলেক্ট করুন।
3. এরপর আপনার ক্লাস গ্রুপ বা চ্যানেল থেকে একসঙ্গে ১০টি বা ২০টি স্লাইড/নোটস নির্দ্বিধায় ফরওয়ার্ড করে দিন। বট কোনো বাড়তি প্রম্পট ছাড়াই সবগুলো ফাইল সুন্দরভাবে গুছিয়ে সংরক্ষণ করবে।

---

### ধাপ ৩: ChatGPT বা এআই-এর সাথে কানেক্ট করা

#### অপশন ১: Custom MCP Server (ChatGPT Developer Mode / Claude Desktop / Cursor)
1. আপনার এআই ক্লায়েন্টের MCP Settings-এ যান।
2. সার্ভার URL হিসেবে দিন:
   ```text
   https://daffo-buddy.onrender.com/mcp
   ```
   *(যদি ক্লায়েন্ট SSE চায়, তবে `https://daffo-buddy.onrender.com/sse` দিন)*
3. কানেক্ট করার সময় Telegram-এ একটি নোটিফিকেশন আসবে—সেখানে **Approve** বাটনে ক্লিক করলেই এআই এক্সেস পেয়ে যাবে।

#### অপশন ২: Custom GPT Actions (ChatGPT Web & Mobile)
1. [ChatGPT GPT Editor](https://chatgpt.com/gpts/editor)-এ যান।
2. **Configure** ট্যাবে গিয়ে নিচে **Actions** সেকশনে যান।
3. **"Import from URL"** বাটনে ক্লিক করুন এবং দিন:
   ```text
   https://daffo-buddy.onrender.com/openapi.json
   ```
4. এটি স্বয়ংক্রিয়ভাবে `list_files`, `list_courses`, `search_files`, `preview_file_page` ইত্যাদি অ্যাকশন যুক্ত করে নেবে।
5. Authentication টাইপ `OAuth` সিলেক্ট করুন এবং সেভ করুন।

---

### ধাপ ৪: এআই দিয়ে পড়াশোনা করা (Example Prompts)

একবার কানেক্ট করার পর আপনি যেভাবে প্রম্পট দিতে পারেন:

#### ১. আপনার কোর্স ও ফাইল দেখতে:
> *"My Knowledge ID is UNI-ICM9V. Amar kon kon course er file ache?"*  
> *"CSE 215 er final er ki ki slide ache dekhao."*

#### ২. স্লাইড থেকে সার্কিট ও ডায়াগ্রামসহ পড়া শুরু করতে:
> *"Daffo Buddy দিয়ে CSE 215 এর CSE_215-L14.pptx এর slide 1 পড়ে আমাকে বুঝিয়ে দাও।"*  
> *(ChatGPT সরাসরি ১ নম্বর স্লাইডের সার্কিট ডায়াগ্রাম ইমেজ আকারে দেখে নিয়ে বাংলায় ক্লাসের মতো বুঝিয়ে দেবে)*

#### ৩. ইন্টারেক্টিভ টিউটরিং (ধাপে ধাপে):
> *"১ নম্বর স্লাইডের সূত্রগুলো ক্লিয়ার। এবার স্লাইড ২-এর ডায়াগ্রামটা বুঝাও।"*  
> *"স্লাইড ৫-এ কি কোনো সার্কিট বা ম্যাথ আছে? দেখে সলভ করে দাও।"*

#### ৪. নির্দিষ্ট টপিক বা প্রশ্ন খুঁজতে:
> *"EDC এর Diode নিয়ে কোন কোন ফাইলে আলোচনা আছে?"*

#### ৫. বন্ধুদের সাথে ফাইল শেয়ার করতে:
> বন্ধু তার নিজস্ব ChatGPT চ্যাটে বলবে:  
> *"My friend's Knowledge ID is UNI-ICM9V. Show me his CSE 215 notes."*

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
[Telegram Bot (@daffobuddybot)] ──► [Telegram Storage Channel (-1006055945268)]
       │ (Stores File Metadata)
       ▼
[Supabase PostgreSQL DB] (Users, Knowledge Bases, Courses, Files, OAuth Sessions)
       ▲
       │ (Queries Metadata & Resolves Knowledge ID)
[FastAPI Backend Engine] (https://daffo-buddy.onrender.com)
  ├── 🔌 MCP Layer (/mcp & /sse) ──► Claude Desktop / Cursor / Gemini
  ├── 🌐 OpenAPI REST Layer (/api/files, /api/courses) ──► ChatGPT Custom GPT Actions
  ├── 🖼️ Slide & Page Renderer (pypdfium2 + python-pptx Image Extractor)
  └── 🔒 HMAC Signed Proxy (/api/files/{id}/download - No Telegram Bot Token Leak)
```

---

## 🧰 ডেভলপার সেটআপ (Local Development)

### রিকোয়ারমেন্টস
- Python 3.10+
- Telegram Bot Token ([@BotFather](https://t.me/BotFather))
- Supabase Project ([supabase.com](https://supabase.com))
- Telegram Storage Channel ID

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

`.env` ফাইলে প্রয়োজনীয় কি-গুলো দিন:
```env
BOT_TOKEN=your_telegram_bot_token
STORAGE_CHANNEL_ID=-100xxxxxxxxxx
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your_supabase_anon_key
SUPABASE_SERVICE_ROLE_KEY=your_supabase_service_role_key
JWT_SECRET=your_secret_key
SIGNED_URL_SECRET=your_url_signature_secret
PUBLIC_BASE_URL=http://localhost:8000
```

### সার্ভার রান করা
```bash
# FastAPI Web Server + Telegram Polling (এক কমান্ডে দুটোই রান হবে):
uvicorn server.main:app --reload --port 8000
```

---

## 📄 লাইসেন্স (License)

এই প্রজেক্টটি **MIT License**-এর আওতায় সম্পূর্ণ উন্মুক্ত ও ফ্রি। যে কেউ এটি নিজের ক্লাসের বা ইউনিভার্সিটির জন্য ব্যবহার ও কাস্টমাইজ করতে পারেন।

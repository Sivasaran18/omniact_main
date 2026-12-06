# OMNIACT — Intelligence Beyond Answers.

**OMNIACT** is a premier, autonomous **Agentic AI Workspace** running locally on macOS with **Ollama** (`qwen3:8b`), **FastAPI**, **LangChain/LangGraph**, **React 18**, **TypeScript**, **Tailwind CSS**, and verified system tools.

Unlike basic chatbots that merely simulate responses or return text descriptions, OMNIACT **plans and executes genuine tasks**:
- Authoring complete deliverables and generating verified PDF / DOCX files in restricted local workspaces.
- Reading, drafting, and sending real emails through the Google Gmail API with OAuth verification.
- Managing persistent tasks, schedules, and workflows in an isolated SQLite database.
- Maintaining durable AI memory across conversations with strict credential guardrails.
- Performing live web research and reading permitted URLs.
- Queuing approvals for sensitive actions before execution.
- Emitting real-time execution steps and downloadable file artifacts.
- Delivering a signature **cinematic 7-letter animated splash screen** (`O → M → N → I → A → C → T`) that transitions smoothly into a calm, spacious, premium light-themed AI workspace.

---

## ⚡ Quick Start (macOS)

### 1. Prerequisites
- **Python**: 3.11 or 3.12 (virtual environment configured in `.venv`)
- **Ollama**: Running locally with `qwen3:8b` installed (`ollama pull qwen3:8b`)
- **Node.js**: v18+ and `npm`

### 2. Launch the Application

Run the all-in-one launcher script:

```bash
./start_omniact.sh
```

*(For backward compatibility, `./start_taskpilot.sh` also works and launches the identical services)*

This single command:
1. Activates the Python virtual environment (`.venv`).
2. Verifies local Ollama server connectivity (`http://localhost:11434`).
3. Starts the **Python FastAPI Backend** on `http://127.0.0.1:8000`.
4. Starts the **React TypeScript Frontend** on `http://localhost:3000`.
5. Gracefully handles shutdown on `Ctrl+C`.

Open your browser at:
👉 **[http://localhost:3000](http://localhost:3000)**

*(Alternatively, the production bundle is also hosted directly by FastAPI at `http://127.0.0.1:8000`)*

---

## 🎨 Visual Identity & Signature Splash Screen

### 1. Signature Cinematic Splash Sequence
On first launch (or when clicking **Replay Intro** in the top navigation):
- **Deep Obsidian Canvas** with subtle radial lighting and ambient blue halo.
- **Center-Out Emergence**: The 7 glyphs `O → M → N → I → A → C → T` emerge sequentially from the exact center with 3D perspective, scale, and staggered delay.
- **Architectural Vector Frame**: Clean hairline boundary with 4 corner crosshairs and a central diamond accent (`OmniactLogo`).
- **Tagline Reveal**: The official tagline *"Intelligence Beyond Answers."* breathes in with letter-spaced typography.
- **Smooth Transition**: Frame scales subtly and dissolves upward, smoothly revealing the warm alabaster workspace without abrupt cuts.
- Keyboard accessible: press `Escape` or `Space` to skip immediately; honors `prefers-reduced-motion`.

### 2. Premium Light Theme Design Philosophy
- **Canvas**: Warm alabaster background (`#fbfbfa` / `#f4f4f0`) designed to minimize eye strain.
- **Surfaces**: Crisp white panels (`#ffffff`) with hairline borders (`#e5e4de`) and subtle elevation shadows (`shadow-card`).
- **Typography**: Clean, professional layout with `Plus Jakarta Sans` for UI text and `JetBrains Mono` for code and telemetry data.
- **Accents**: Deep royal cobalt (`#2563eb`) and subtle emerald verification indicators.
- **No Clutter**: Zero oversaturated neon borders, zero fake AI indicators, and zero generic chatbot patterns.

---

## 🌟 Application Capabilities & Workflows

### 1. Agentic AI Chat & Workflows
- **Natural Language in English, Tamil, and Tanglish**: Ask in informal, mixed, or standard phrases (e.g. `"Plan an 8-week USA itinerary and generate a PDF"`, `"mail anupu"`, `"rn 7 day study plan ready panni save pannu"`).
- **Live Real-Time Stepper**: Shows actual execution phases as they happen (*Analyzing intent → Planning workflow → Executing tool → Verifying document integrity → Finished*).
- **Embedded Downloadable Artifacts**: Generated PDFs and Markdown files appear directly within the conversation stream with file size badges, one-click preview, and download buttons.
- **Persistent Conversation Management**: Multiple chat threads stored in SQLite with search, rename, and deletion.

### 2. Verified Document & PDF Generation
- Creates actual `.pdf` and `.docx` files inside `taskpilot_workspace/<user_id>/generated/`.
- Verifies document structure using `pypdf` and `reportlab`: ensures real PDF magic bytes (`%PDF-`), valid pages, and readable text extraction before confirming success.
- Live in-app document viewer: Preview PDFs inside an embedded sandbox iframe or inspect Markdown/code text before downloading.

### 3. Real Gmail & Google Calendar Integration
- Powered by Google OAuth credentials in `.taskpilot_private/`.
- **Search & Read**: View recent inbox messages with snippets, dates, and senders.
- **Direct Send**: Explicit user commands (`"Send an email to user@example.com saying meeting is tomorrow"`) send real emails with API verification and message IDs.
- **PDF Email Attachments**: Multi-step workflows (`"Research an AI topic, create a PDF, and email it to my colleague"`) generate the PDF, verify its bytes, and attach it to the Gmail message.
- **Calendar**: View agenda events and schedule new meetings with ISO timezone offset validation.

### 4. Autonomous Task Management
- SQLite-backed tasks (`tasks` table) isolated per user.
- Add tasks, view pending/completed items, check due dates, and mark complete.
- Real agent tools (`save_task`, `save_many_tasks`, `list_tasks`, `complete_task`).

### 5. Durable AI Memory
- Stored in SQLite (`agent_memory` table).
- Remembers preferences and facts across conversation resets (e.g. `"Remember that my work hours are 9 AM - 6 PM"`).
- Prohibits storage of credentials, API keys, or payment secrets.

### 6. Web Intelligence & Research
- Live public web searches using DuckDuckGo (`ddgs`).
- Public webpage reader through Playwright browser session bounded by hostname allowlists.

### 7. Action Security & Approvals
- Consequential actions proposed by LangGraph agents are queued into `pending_actions`.
- The **Approvals Center** displays exact payloads and allows trusted single-click execution or rejection.

---

## 🏗️ Architecture & Technology Stack

```
┌─────────────────────────────────────────────────────────────┐
│                    OMNIACT Frontend                         │
│             (Vite @ localhost:3000 / Tailwind CSS)          │
│   • Conversational Chat   • Gmail Workspace • Tasks Manager │
│   • Files & PDF Preview   • AI Memory       • Research      │
│   • Cinematic Splash      • Approvals Center                │
└──────────────────────────────┬──────────────────────────────┘
                               │ SSE / REST API
┌──────────────────────────────▼──────────────────────────────┐
│                    FastAPI Backend Layer                    │
│                     (127.0.0.1:8000)                        │
│   • api.py                 • web_storage.py                 │
│   • Event streaming        • Safe workspace file server     │
└──────────────────────────────┬──────────────────────────────┘
                               │
        ┌───────────────────────┼───────────────────────┐
        ▼                       ▼                       ▼
 ┌──────────────┐      ┌─────────────────┐     ┌────────────────┐
 │ Qwen 3 (8B)  │      │ LangGraph /     │     │ Real Ecosystem │
 │ Local Ollama │      │ Natural Router  │     │ Tools          │
 │ Port 11434   │      │ v8/v9 Workflows │     │ • Gmail & GCal │
 └──────────────┘      └─────────────────┘     │ • SQLite DB    │
                                               │ • PDF Creator  │
                                               │ • Web Search   │
                                               └────────────────┘
```

---

## 🧪 Automated Testing

Run the comprehensive unit test suite:

```bash
source .venv/bin/activate
python -m unittest discover tests -v
```

### Verified Test Coverage:
- `tests/test_storage.py`: SQLite task isolation, user history, duplicate message prevention.
- `tests/test_ecosystem.py`: Memory isolation, credential blocking, one-shot approvals, DOCX/PDF generation, path traversal blocking, Docker command hardening.
- `tests/test_api.py`: FastAPI endpoints, status diagnostics, conversation CRUD, tasks CRUD, memory CRUD, file preview & directory traversal security, artifact extraction logic.

---

## 🔒 Security & Localhost Boundaries

- **Single-User Localhost**: Bound strictly to `127.0.0.1` and `localhost:3000`.
- **Directory Traversal Protection**: Filesystem access strictly verified with `Path.is_relative_to(user_workspace)`.
- **Secret Redaction**: Credentials in `.env` and `.taskpilot_private/` are never exposed to the frontend.
- **Idempotency & Verifiable Results**: Emails and external side-effects are never automatically retried; tool results reflect genuine API outcomes rather than simulated text.

---

## 💻 Terminal CLI Still Available

The existing CLI remains fully functional and backward-compatible:

```bash
source .venv/bin/activate
python cli.py
```

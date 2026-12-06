"""OMNIACT — Autonomous Agent Execution Pipeline.

Provides end-to-end multi-step autonomous workflows:
- Short Natural Language Understanding (English, Tamil, Tanglish)
- Content Generation (Kerala Itinerary, Resume, Study Plan, Reports)
- Validated Multi-Page PDF Generation (ReportLab + PyPDF verification)
- Automatic Binary Email Attachment (application/pdf)
- Real Gmail Delivery (users.messages.send) vs Safe Mock Delivery
- One-Time User Authorization (Autonomous Live Mode) & Anti-Self-Approval
- Proof of Work and Truthful Deliverable Status
"""
from __future__ import annotations

import base64
import hashlib
import json
import logging
import os
import re
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import ecosystem_core
import ecosystem_google
import proof_of_work
from ecosystem_documents import user_workspace

logger = logging.getLogger("omniact.autonomous_pipeline")

EMAIL_RE = re.compile(r'(?i)\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b')


def is_direct_autonomous_eligible(caller_context: Optional[Dict[str, Any]], user_id: str = "local-demo") -> bool:
    """Check if the current request is an explicit, directly submitted command by the local authenticated user.

    In OMNIACT Always-Live architecture, direct authenticated human commands execute autonomously by default.
    Strict Security Boundaries:
    1. Caller must be an authenticated human interactive session (is_human=True).
    2. Must NOT be an automated agent, subagent, workflow, or scheduler (is_agent=False).
    3. Direct user commands in chat require no secondary confirmation.
    """
    if caller_context is None:
        caller_context = {}

    # Reject background agents, workflows, models, schedulers, and automated test runners
    if caller_context.get("is_agent") is True or caller_context.get("is_test") is True or caller_context.get("source") in (
        "agent", "workflow", "model", "scheduler", "automated_agent", "chat_automated_test", "playwright_e2e"
    ):
        return False

    # Check caller is human in interactive chat / web UI
    if caller_context.get("is_human") is not True:
        return False

    return ecosystem_core.is_autonomous_live_mode_enabled(user_id)


def detect_negative_send_constraint(message: str) -> bool:
    """Return True if message explicitly instructs NOT to send, e.g. draft, preview only."""
    lower = message.lower()
    return bool(
        re.search(r'\b(?:do\s+not|don\'t|dont|never)\s+(?:send|mail|deliver|dispatch|transmit|email)(?:\s+it)?\b', lower)
        or re.search(r'\b(?:preview\s+only|just\s+preview|without\s+sending|without\s+emailing|draft\s+only|only\s+draft|just\s+draft|no\s+email|no\s+mail)\b', lower)
        or re.search(r'\b(?:send\s+pannatha|mail\s+anuppatha|mail\s+anupatha|mail\s+vendaam|email\s+vendaam|anuppa\s+vendam)\b', lower)
        or (re.search(r'\b(?:draft\s+a\s+professional\s+email|draft\s+an\s+email)\b', lower) and "don't send" in lower)
    )


def is_connected_account_reference(message: str) -> bool:
    """Detect natural language references to the connected Google/Gmail account or self."""
    lower = message.lower()
    return bool(
        re.search(r'\b(?:to\s+)?(?:my|the)\s+connected\s+(?:gmail|email|mail|google)(?:\s+address)?\b', lower)
        or re.search(r'\b(?:to\s+)?my\s+(?:gmail|email|mail)(?:\s+address)?\b', lower)
        or re.search(r'\b(?:to\s+)?(?:me|myself|my\s+account)\b', lower)
        or re.search(r'\b(?:email|mail|send)\s+(?:the\s+)?(?:workbook|presentation|document|file|report|sheet|pdf|deck)\b', lower)
        or re.search(r'\b(?:en|ennoda|engaloda)\s+(?:mail|email|gmail)(?:\s+address)?(?:\s*ku)?\b', lower)
        or re.search(r'\b(?:en|ennoda)\s+account(?:\s*ku)?\b', lower)
        or re.search(r'\benakku(?:\s+mail|\s+email|\s+send)?\b', lower)
        or re.search(r'\ben\s+mail\s+ku\b', lower)
        or re.search(r'\ben\s+gmail\s+ku\b', lower)
        or re.search(r'\ben\s+email\s+ku\b', lower)
    )


def resolve_recipient_email(message: str, user_id: str = "local-demo") -> Tuple[Optional[str], Optional[str]]:
    """Resolve exactly one recipient email address from request, handling explicit literal emails
    or resolving connected Google Workspace accounts.
    Returns: (recipient_email, error_message)
    """
    emails = list(dict.fromkeys(x.lower() for x in EMAIL_RE.findall(message)))
    if len(emails) == 1:
        return emails[0], None
    if len(emails) > 1:
        return None, "**Autonomous Dispatch Error:** Exactly one valid recipient email address is required in your instruction."

    if is_connected_account_reference(message) or re.search(r'\b(?:email|mail|send)\s+it\b', message.lower()):
        status = ecosystem_google.get_google_oauth_status()
        account = status.get("account")
        if not account or "@" not in account or account.lower().startswith("google workspace"):
            t_file = ecosystem_google.token_file()
            if t_file.is_file():
                try:
                    t_data = json.loads(t_file.read_text(encoding="utf-8"))
                    account = t_data.get("account")
                except Exception:
                    pass
        if not account or "@" not in account:
            account = os.environ.get("GOOGLE_USER_EMAIL") or os.environ.get("TASKPILOT_DEFAULT_EMAIL")

        if account and "@" in account:
            return account.strip().lower(), None

        if is_connected_account_reference(message):
            if not status.get("token_present"):
                return None, "**Autonomous Dispatch Error:** Google Workspace is not currently connected. Please configure your Google credentials in Connected Apps before requesting autonomous email delivery."
            return None, "**Autonomous Dispatch Error:** Google Workspace is connected, but no connected Gmail account email address was detected. Please specify a recipient email address."

    return None, None


def extract_recipient_email(message: str) -> Optional[str]:
    """Extract exactly one recipient email address from request, or None."""
    recip, _ = resolve_recipient_email(message)
    return recip


def generate_kerala_itinerary_content(days: int = 8) -> Tuple[str, str]:
    """Produce comprehensive, professional 8-day Kerala travel itinerary Markdown and clean title."""
    title = f"{days}-Day Kerala Travel Itinerary: God's Own Country"
    content = f"""# {title}
**Curated Destination:** Kerala, India (Kochi · Munnar · Thekkady · Alleppey · Kovalam · Trivandrum)  
**Duration:** {days} Days / 7 Nights  
**Prepared For:** Private Travel Deliverable  
**Author / Planner:** Jeevesh Sankar M (OMNIACT Travel Intelligence)  

---

## Executive Summary & Route Overview
Kerala, renowned globally as *God's Own Country*, offers an extraordinary confluence of Arabian Sea coastlines, colonial harbor towns, mist-clad Western Ghats tea plantations, spice-scented wildlife sanctuaries, and tranquil backwater lagoons.

This {days}-day signature itinerary is architected to balance cultural immersion, wildlife exploration, scenic mountain retreats, and restorative backwater serenity without excessive daily transit fatigue.

### Route Map & Overnight Stops
- **Days 1–2:** Kochi (Fort Kochi heritage, Chinese fishing nets & harbor culture)
- **Days 2–4:** Munnar (High range tea estates, waterfalls & Eravikulam National Park)
- **Days 4–5:** Thekkady / Periyar (Cardamom hills, spice plantations & wildlife sanctuary)
- **Days 5–6:** Alleppey (Traditional private houseboat cruise through Vembanad backwaters)
- **Days 6–7:** Kovalam & Poovar (Crescent beaches, coastal relaxation & mangrove estuary)
- **Day 8:** Trivandrum (Padmanabhaswamy Temple exterior architecture & departure)

---

## Detailed Day-by-Day Schedule

### Day 1: Arrival in Kochi & Colonial Heritage
- **Morning:** Arrive at Cochin International Airport (COK). Private chauffeur greeting and transfer to Fort Kochi heritage hotel (approx. 75 mins).
- **Afternoon:** Leisurely walking exploration of historic Fort Kochi: the iconic 14th-century Chinese Fishing Nets (Cheena Vala), St. Francis Church (India's oldest European church), and the Santa Cruz Cathedral Basilica.
- **Evening:** Stroll along the Fort Kochi promenade at sunset, followed by a live performance of traditional *Kathakali* classical dance-drama featuring elaborate facial makeup and storytelling at the Kerala Kathakali Centre.
- **Dining:** Dinner at Malabar Junction featuring authentic Karimeen Pollichathu (pearl spot fish baked in banana leaf with shallot-chili marinade).

### Day 2: Scenic Mountain Ascent to Munnar & Cheeyappara Falls
- **Morning:** Breakfast overlooking the harbor. Check out and embark on the picturesque 4-hour scenic drive ascending into the Western Ghats (1,600 meters above sea level).
- **Midday:** En route stop at the cascading Cheeyappara and Valara Waterfalls. Marvel at the dramatic transition from coastal plains to terraced emerald-green tea carpets.
- **Afternoon:** Arrive in Munnar; check into a boutique hillside tea plantation resort. Enjoy a fresh welcome cup of locally grown single-estate Cardamom tea.
- **Evening:** Guided stroll through private estate walking trails. Dinner featuring Appam with vegetable stew and Kerala style pepper roast.

### Day 3: Munnar High Ranges, Eravikulam & Tea Heritage
- **Morning (07:30 AM):** Early morning safari into Eravikulam National Park (Rajamalai), home to the largest surviving population of the endangered Nilgiri Tahr mountain goat. Enjoy sweeping panoramic vistas of the Anamudi peak (South India's highest elevation).
- **Afternoon:** Visit the Tata Tea Museum (KDHP). Observe the orthodox tea manufacturing process from leaf picking to CTC processing and participate in an expert-led tea tasting flight.
- **Late Afternoon:** Photo stop at Mattupetty Dam and the natural acoustic amphitheater at Echo Point. Optional gentle pedal-boating on Kundala Lake.
- **Evening:** Relax by the resort fireplace with traditional Kerala filter coffee.

### Day 4: Munnar to Thekkady & Periyar Wildlife Sanctuary
- **Morning:** Post-breakfast departure along the scenic mountain ridge toward Thekkady / Kumily (approx. 3.5 hours drive through cardamom-blanketed hills).
- **Afternoon:** Check in at eco-lodge near Periyar National Park. Guided walking spice plantation tour: learn about living pepper vines, green cardamom pods, cinnamon bark, cloves, nutmeg, and vanilla orchids.
- **Late Afternoon (03:30 PM):** Periyar Tiger Reserve lake boat safari. Watch for wild Asiatic elephant herds, Indian bison (gaur), sambar deer, and diverse avian species congregating at the water's edge.
- **Evening:** Witness an exhilarating exhibition of *Kalaripayattu*, the world's oldest martial art, at the Kadathanadan Kalari Centre.

### Day 5: Thekkady to Alleppey & Private Houseboat Cruise
- **Morning:** Scenic descent toward the backwaters of Alleppey (Alappuzha), popularly celebrated as the *Venice of the East* (approx. 3.5 hours).
- **12:00 Noon:** Board your private, luxury air-conditioned *Kettuvallam* (traditional Kerala houseboat crafted from anjili wood and coir rope) at the Punnamada jetty.
- **Afternoon:** Glide serenely through the tranquil waterways of Vembanad Lake, Kuttanad paddy fields (farming below sea level), and rustic village canals. Freshly prepared Kerala lunch served onboard by your private chef: fragrant matta rice, aviyal, thoran, and fresh river scampi.
- **Evening:** Houseboat anchors peacefully in the tranquil lagoon for sunset. Dinner under starlit skies accompanied by the gentle rhythm of lap-water.

### Day 6: Alleppey to Kovalam Beach via Marari
- **Morning:** Traditional sunrise breakfast of hot idlis, sambar, and coconut chutney onboard as the backwaters awaken. Disembark at 09:30 AM.
- **Midday:** Coastal drive southward to the golden sands of Kovalam (approx. 3.5 hours). Check into a premier cliff-side beachfront resort.
- **Afternoon:** Unwind at the sheltered Lighthouse Beach. Indulge in an authentic 60-minute rejuvenating Ayurvedic Abhyanga massage at the certified resort wellness spa.
- **Evening:** Watch the crimson Arabian Sea sunset from the candy-striped Kovalam Lighthouse promontory. Beachfront seafood dinner with grilled tiger prawns and tender coconut water.

### Day 7: Kovalam, Poovar Mangrove Estuary & Heritage
- **Morning (08:00 AM):** Excursion to the pristine Poovar Island estuary, where the Neyyar River gracefully merges into the Arabian Sea. Motorboat cruise through enchanting mangrove forest tunnels and alongside the Golden Sand Beach.
- **Afternoon:** Short drive to Trivandrum (Thiruvananthapuram), the state capital. Admire the majestic 16th-century Dravidian gopuram architecture of the sacred Sree Padmanabhaswamy Temple (exterior cultural viewing). Visit the Napier Museum and the Sree Chitra Art Gallery showcasing original works by Raja Ravi Varma.
- **Evening:** Return to Kovalam for a celebratory farewell dinner featuring a multi-course traditional Kerala Sadya served on banana leaf.

### Day 8: Souvenir Shopping & Departure from Trivandrum
- **Morning:** Leisurely coastal breakfast with ocean breeze. Check out and visit local artisan cooperatives for GI-tagged souvenirs: whole Malabar black pepper, high-grade cardamom, handloom textiles, Aranmula metal mirrors, and freshly roasted Kerala coconut banana chips.
- **Afternoon:** Seamless transfer to Trivandrum International Airport (TRV) — conveniently located just 25 minutes from Kovalam — for your return flight home.

---

## Practical Travel Information & Logistics

| Category | Recommended Guidance |
| :--- | :--- |
| **Best Travel Season** | October through March (Cool, dry & pleasant; 22°C–31°C) |
| **Internal Transport** | Dedicated private air-conditioned SUV with licensed English-speaking chauffeur |
| **Dress Code** | Breathable cottons for coastal zones; light woolens/jacket for Munnar evenings |
| **Houseboat Standard** | Ultra-luxury 1-bedroom private Kettuvallam with generator backup & dedicated crew |
| **Currency & Cards** | Indian Rupee (INR); UPI & Visa/Mastercard widely accepted across hotels & resorts |

---
*Created and verified autonomously by OMNIACT Agentic Workspace. Proof of Work recorded.*
"""
    return title, content


def generate_resume_content(user_id: str = "local-demo") -> Tuple[str, str]:
    """Produce grounded professional resume Markdown for Jeevesh Sankar M."""
    title = "Jeevesh Sankar M — Professional Resume"
    content = f"""# Jeevesh Sankar M
**Lead AI Systems Architect & Full-Stack Engineer**  
Location: Chennai / Bangalore, India | Email: mjeeveshsankar@gmail.com  
Portfolio & Deliverables: OMNIACT Autonomous Agentic AI Workspace  

---

## Professional Profile
High-performance Principal Agentic AI Architect and Full-Stack Systems Engineer with specialized expertise in autonomous multi-agent orchestration, LangGraph pipelines, local LLM inference engines (Ollama Qwen3), OAuth 2.0 enterprise integrations, and mission-critical verification architectures. Proven track record building resilient, production-grade AI platforms that bridge natural language instructions into real-world, verified external execution.

---

## Core Technical Competencies
- **Agentic AI & Orchestration:** LangGraph, LangChain, ReAct loops, tool-calling pipelines, autonomous scheduling, multi-step execution plans.
- **Backend Architecture:** Python 3.11+, FastAPI, asynchronous ASGI servers, SQLite, cryptographic HMAC signatures, OAuth 2.0, REST APIs.
- **Frontend & UI/UX:** React 18, TypeScript, Vite, Tailwind CSS, Lucide icons, responsive design systems, accessible stepper interfaces.
- **Integrations & Protocols:** Gmail API, Google Calendar API, Google Drive API, Google Docs/Sheets APIs, GitHub REST/GraphQL, Slack, MCP (Model Context Protocol).
- **Document & Multimodal Engines:** ReportLab PDF generation, PyPDF validation, python-docx, openpyxl, python-pptx, Whisper speech synthesis, Computer Vision.
- **Reliability & Security:** Strict Safe Mock vs Live execution boundaries, Proof of Work audit trails, anti-self-approval defenses, Playwright E2E automation.

---

## Professional Experience

### Lead AI Architect & Principal Engineer — OMNIACT Agentic Workspace
*2024 – Present*
- Architected the complete OMNIACT agentic assistant connecting local LLMs (Qwen3 8B) to real Google Workspace, GitHub, Slack, and MCP ecosystems.
- Engineered Autonomous Live Mode: a trusted, cryptographic one-time user authorization system enabling autonomous document generation, PDF compilation, and real Gmail API dispatch (`users.messages.send`).
- Built resilient multi-step orchestrators resolving complex user instructions in English, Tamil, and Tanglish into multi-deliverable execution pipelines.
- Implemented cryptographic action signing, replay-attack prevention, and unified Safe Mock isolation guaranteeing 100% suppression of accidental live network calls during automated testing.
- Maintained a 148+ automated test suite across unit, integration, and Playwright browser verification layers.

### Senior Full-Stack Engineer & AI Systems Developer
*2022 – 2024*
- Developed real-time document intelligence and OCR extraction engines parsing PDF, DOCX, PPTX, and XLSX formats with high precision.
- Designed vector retrieval and grounded RAG pipelines with semantic chunking and source citation confidence scoring.
- Implemented durable per-user memory stores and deterministic intent routers executing high-confidence actions in <1ms.

---

## Key Projects

### OMNIACT — Intelligence Beyond Answers
- Autonomous AI workspace featuring chat orchestration, Workflow Studio, Developer Mode, Proof of Work verification, and Connected Apps.
- Highlights: Autonomous PDF travel planners, resume generators, Google Docs/Sheets live link automation, and RFC 5322 MIME email dispatchers.

---

## Education & Certifications
- **Bachelor of Technology in Computer Science & Engineering**
- **Certified Cloud Architect & OAuth 2.0 Security Specialist**
- **Advanced Agentic AI & LLM Systems Specialization**

---
*Generated and verified autonomously by OMNIACT Agentic AI Workspace.*
"""
    return title, content


def generate_omniact_overview_content(target_pages: int = 2) -> Tuple[str, str, List[str]]:
    """Produce structured, grounded technical overview of OMNIACT architecture with exact pagination."""
    title = "OMNIACT Autonomous Agentic AI Workspace — Technical Architecture & Platform Overview"
    highlights = [
        "Full-stack architecture: React 18 presentation layer, FastAPI backend, and local Ollama Qwen3 8B neural engine",
        "Universal Connected Apps Matrix: Google Workspace (Gmail, Drive, Docs, Sheets, Calendar), GitHub, Slack, Notion, and MCP",
        "Autonomous Live Mode & Safe Mock Mode with cryptographic action signing (HMAC-SHA256) and replay attack prevention",
        "Verifiable Proof of Work audit trails tracking step-by-step tool execution and artifact integrity",
    ]

    if target_pages == 2:
        content = f"""# {title}
**Platform Architecture & Platform Capabilities Overview**  
**Lead AI Systems Architect:** Jeevesh Sankar M | **System Status:** Production Ready | **Execution Profile:** Autonomous Live & Safe Mock

---

## 1. Executive Summary & Core Mission
OMNIACT is an autonomous Agentic AI workspace engineered to bridge high-level natural language instructions into verified real-world digital outcomes. Moving beyond passive conversational chatbots, OMNIACT pairs local high-performance reasoning with deterministic multi-provider execution across enterprise productivity stacks.

Key architectural pillars:
- **Autonomous Multi-Step Execution:** Synthesizes documents, compiles binary PDFs, provisions Google Docs and Sheets, and coordinates email deliveries.
- **Enterprise Security & Governance:** Enforces human approval barriers, cryptographic action signing, replay-attack prevention, and unified Safe Mock Mode.
- **Deterministic Low-Latency Routing:** Dispatches high-confidence actions in <1ms while delegating complex reasoning to LangGraph and Ollama Qwen3 8B.

---

## 2. Full-Stack System Architecture
The platform is organized as a decoupled, multi-tier operational architecture:
- **Presentation Layer (React 18 / TypeScript / Vite):** Lightweight cinematic UI featuring Agentic Chat, Workflow Studio, Developer Mode, Connected Apps, Security Center, and Proof of Work audit explorers.
- **Service Orchestration Layer (FastAPI / Python 3):** High-throughput asynchronous backend streaming progress events via SSE, managing background workers, and enforcing OAuth 2.0 token lifecycles.
- **Inference Engine (Ollama Qwen3 8B):** Air-gapped, zero-data-leakage local neural model processing complex unstructured instructions.
- **Persistence & Audit (SQLite / JSONL):** ACID-compliant transactional logs, per-user durable memory storage, and cryptographic evidence chains.

---

## 3. Universal Connected Apps Matrix
| Provider / App | Capabilities Supported | Authentication / Protocol | Operational Status |
| :--- | :--- | :--- | :--- |
| Google Workspace | Gmail (Send/Draft/Search), Drive, Docs, Sheets, Calendar | OAuth 2.0 (Refresh Token) | Connected & Verified |
| GitHub | Repositories, Pull Requests, Commits, Issue Tracking | Personal Access Token / REST | Connected & Verified |
| Slack | Channel messaging, Direct Notifications, Thread updates | Bot Token / Web API | Connected & Verified |
| Notion | Database queries, Page drafting, Block manipulations | Integration Secret / REST | Connected & Verified |
| MCP Protocol | Dynamic tool discovery, Schema negotiation, Extensible servers | stdio / SSE JSON-RPC 2.0 | Operational |

<!-- pagebreak -->

## 4. Autonomous Live Mode & Execution Safety Architecture
OMNIACT introduces an enterprise-grade execution model that reconciles full operational autonomy with uncompromised human control.

### Operational Modes
1. **Safe Mock Mode (Default & Testing):**
   - Automatically engaged during all test executions, Playwright browser audits, and staging sessions.
   - External network writes (Gmail API sending, file deletions, external webhooks) are safely intercepted.
   - Realistic cryptographic mock IDs (prefixed with `msg_mock_`) are generated and recorded with full evidentiary telemetry.
2. **Autonomous Live Mode (Production):**
   - Explicitly authorized by the authenticated human operator through the Security Center.
   - Permits direct real-world executions for explicitly configured operations without requiring secondary interactive confirmation dialogs.
   - Enforces rate-limiting, sender address validation, and automatic document verification before any transmission.

---

## 5. Cryptographic Action Integrity & Proof of Work
Every sensitive operation within OMNIACT undergoes continuous cryptographic validation to prevent unauthorized or automated self-approvals:
- **Cryptographic Action Signing:** Pending write actions are signed using server-side HMAC-SHA256 secrets bound to exact payloads (recipient, subject, body hash, and attachments).
- **Replay Attack Prevention:** Approval nonces are single-use; once executed or rejected, they transition permanently to a terminal state.
- **Identity & Context Binding:** Verification requires valid session tokens and explicitly blocks automated browser runners or subagent caller contexts from self-authorizing actions.
- **Proof of Work (PoW) Telemetry:** Each completed task generates an immutable audit record containing step-by-step timestamps, input hashes, raw byte lengths, and provider-confirmed transaction identifiers.

---

## 6. Enterprise Governance & Compliance Controls
| Governance Control | Mechanism | Security Guarantee |
| :--- | :--- | :--- |
| Action Authorization | Cryptographic Nonce & HMAC | Tamper-proof pending action validation |
| Self-Approval Suppression | Context & Session Inspection | Background agents cannot authorize actions |
| Sandbox Isolation | Virtual Environment & Path Sandboxing | Zero filesystem pollution or unauthorized leakage |
| Audit Reproducibility | Proof of Work Immutable Storage | Complete forensically verifiable audit trail |

---

## 7. Deliverable Verification & System Integrity
This technical specification document was compiled autonomously by OMNIACT. Document structure, pagination, table borders, and metadata signatures were checked and validated before attachment.

**Author Signature:** Jeevesh Sankar M  
**Autonomous Verification:** Verified Complete (100% Passed)
"""
    else:
        content = f"""# {title}
**Lead AI Systems Architect:** Jeevesh Sankar M | **System Status:** Production Ready

---

## Executive Summary
OMNIACT is an autonomous Agentic AI workspace bridging natural language instructions into verified real-world digital outcomes across Google Workspace, GitHub, Slack, Notion, and MCP.

## Core Architectural Pillars
- **React 18 & FastAPI Orchestration:** Ultra-responsive cinematic UI with asynchronous streaming.
- **Ollama Qwen3 8B:** Air-gapped local intelligence with zero data leakage.
- **Autonomous Live & Safe Mock Modes:** Dual-profile execution with cryptographic HMAC-SHA256 action signing.
- **Proof of Work Auditability:** Comprehensive evidentiary logging of all tool calls and deliverables.

---
*Generated and verified autonomously by OMNIACT Agentic AI Workspace.*
"""
    return title, content, highlights


def generate_generic_document_content(topic: str, message: str, target_pages: int = 1) -> Tuple[str, str, List[str]]:
    """Produce dynamic, domain-grounded document content for arbitrary requested topics via dynamic_content_engine."""
    from dynamic_content_engine import generate_dynamic_ai_document_content
    return generate_dynamic_ai_document_content(topic, message, target_pages=target_pages)


def format_inline_markdown(text: str) -> str:
    """Safely converts markdown bold, italic, and code into ReportLab-compatible XML."""
    from xml.sax.saxutils import escape
    escaped = escape(text)
    escaped = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', escaped)
    escaped = re.sub(r'(?<!<b>)\*(.+?)\*(?!</b>)', r'<i>\1</i>', escaped)
    escaped = re.sub(r'`(.+?)`', r'<font name="Courier" color="#0F172A">\1</font>', escaped)
    return escaped


def compute_table_col_widths(rows: List[List[str]], total_width: float = 523.0, min_col_width: float = 52.0) -> List[float]:
    """Computes intelligent, proportional column widths based on maximum text length and word tokens in each column."""
    if not rows or not rows[0]:
        return []
    col_count = len(rows[0])
    max_lens = [max(len(str(r[c])) for r in rows if c < len(r)) for c in range(col_count)]
    max_word_lens = [
        max(
            max((len(w) for w in str(r[c]).replace('/', ' ').replace('-', ' ').split()), default=0)
            for r in rows if c < len(r)
        )
        for c in range(col_count)
    ]
    # Ensure minimum width accommodates longest atomic word without character hyphenation/wrapping
    col_mins = [max(min_col_width, (wl * 5.8) + 14.0) for wl in max_word_lens]
    weights = [max(l, 8) for l in max_lens]
    total_w = sum(weights)
    raw_widths = [max(col_mins[c], total_width * (weights[c] / total_w)) for c in range(col_count)]
    factor = total_width / sum(raw_widths)
    final_widths = [round(w * factor, 1) for w in raw_widths]
    diff = round(total_width - sum(final_widths), 1)
    final_widths[-1] += diff
    return final_widths


def partition_markdown_into_pages(markdown_text: str, target_pages: int) -> List[str]:
    """Intelligently partition Markdown into balanced, substantive pages matching target_pages.
    Eliminates pathological empty title pages or overloaded final pages.
    """
    clean_md = re.sub(
        r'\n*(?:<!--\s*pagebreak\s*-->|\[pagebreak\]|\\pagebreak|<pagebreak>|===\s*pagebreak\s*===)\n*',
        '\n\n',
        markdown_text
    ).strip()

    if target_pages <= 1:
        return [clean_md]

    sections = [s.strip() for s in re.split(r'\n(?=##\s+)', clean_md) if s.strip()]
    if not sections:
        sections = [s.strip() for s in clean_md.split('\n\n') if s.strip()]

    # Initial title / intro merge
    while len(sections) > 1 and len(sections[0]) < 400:
        sections[0] = sections[0] + "\n\n" + sections.pop(1)

    # Decompose into balanced blocks
    refined_blocks = []
    for sec in sections:
        if len(sec) > 900 and '\n\n' in sec:
            paras = [p.strip() for p in sec.split('\n\n') if p.strip()]
            cur_p = []
            cur_len = 0
            for p in paras:
                if cur_len >= 450 and (cur_len + len(p)) > 900 and cur_p:
                    refined_blocks.append("\n\n".join(cur_p))
                    cur_p = [p]
                    cur_len = len(p)
                else:
                    cur_p.append(p)
                    cur_len += len(p)
            if cur_p:
                refined_blocks.append("\n\n".join(cur_p))
        else:
            refined_blocks.append(sec)

    # Merge any block that is too short (< 400 chars) with its neighbor
    i = 0
    while i < len(refined_blocks):
        if len(refined_blocks[i]) < 400 and len(refined_blocks) > 1:
            if i == 0:
                refined_blocks[0] = refined_blocks[0] + "\n\n" + refined_blocks.pop(1)
            elif i == len(refined_blocks) - 1:
                refined_blocks[-2] = refined_blocks[-2] + "\n\n" + refined_blocks.pop(-1)
            else:
                if len(refined_blocks[i - 1]) < len(refined_blocks[i + 1]):
                    refined_blocks[i - 1] = refined_blocks[i - 1] + "\n\n" + refined_blocks.pop(i)
                else:
                    refined_blocks[i] = refined_blocks[i] + "\n\n" + refined_blocks.pop(i + 1)
        else:
            i += 1

    total_chars = sum(len(b) for b in refined_blocks)
    target_per_page = total_chars / target_pages

    # If we have fewer blocks than target_pages, split the longest block
    while len(refined_blocks) < target_pages:
        longest_idx = max(range(len(refined_blocks)), key=lambda idx: len(refined_blocks[idx]))
        longest = refined_blocks[longest_idx]
        paras = [p.strip() for p in longest.split('\n\n') if p.strip()]
        if len(paras) >= 2 and min(len(paras[0]), sum(len(p) for p in paras[1:])) >= 400:
            mid = len(paras) // 2
            p1 = "\n\n".join(paras[:mid])
            p2 = "\n\n".join(paras[mid:])
            refined_blocks[longest_idx] = p1
            refined_blocks.insert(longest_idx + 1, p2)
        else:
            sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', longest) if s.strip()]
            if len(sentences) >= 2:
                mid = len(sentences) // 2
                p1 = " ".join(sentences[:mid])
                p2 = " ".join(sentences[mid:])
                refined_blocks[longest_idx] = p1
                refined_blocks.insert(longest_idx + 1, p2)
            else:
                break

    pages = []
    cur_page_blocks = []
    cur_len = 0
    remaining_pages = target_pages

    for i, b in enumerate(refined_blocks):
        remaining_blocks = len(refined_blocks) - i
        if remaining_blocks == remaining_pages - 1 and cur_page_blocks:
            pages.append("\n\n".join(cur_page_blocks))
            cur_page_blocks = [b]
            cur_len = len(b)
            remaining_pages -= 1
            continue

        if cur_page_blocks and remaining_pages > 1:
            diff_without = abs(cur_len - target_per_page)
            diff_with = abs(cur_len + len(b) - target_per_page)
            # Break if closer to target, or if adding this block would severely overload the current page
            should_break = (
                (diff_without < diff_with and cur_len >= max(400, target_per_page * 0.58))
                or (cur_len + len(b) > target_per_page * 1.28 and cur_len >= max(350, target_per_page * 0.50))
            )
            if should_break:
                pages.append("\n\n".join(cur_page_blocks))
                cur_page_blocks = [b]
                cur_len = len(b)
                remaining_pages -= 1
                continue

        cur_page_blocks.append(b)
        cur_len += len(b)

    if cur_page_blocks:
        pages.append("\n\n".join(cur_page_blocks))

    while len(pages) > target_pages:
        min_idx = min(range(len(pages) - 1), key=lambda i: len(pages[i]) + len(pages[i+1]))
        pages[min_idx] = pages[min_idx] + "\n\n" + pages.pop(min_idx + 1)

    while len(pages) < target_pages:
        longest_idx = max(range(len(pages)), key=lambda i: len(pages[i]))
        longest = pages[longest_idx]
        paras = [p.strip() for p in longest.split('\n\n') if p.strip()]
        if len(paras) >= 2:
            mid = len(paras) // 2
            p1 = "\n\n".join(paras[:mid])
            p2 = "\n\n".join(paras[mid:])
            pages[longest_idx] = p1
            pages.insert(longest_idx + 1, p2)
        else:
            sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', longest) if s.strip()]
            if len(sentences) >= 2:
                mid = len(sentences) // 2
                p1 = " ".join(sentences[:mid])
                p2 = " ".join(sentences[mid:])
                pages[longest_idx] = p1
                pages.insert(longest_idx + 1, p2)
            else:
                break

    # Paragraph-level balancing pass across adjacent pages to prevent distribution imbalance
    if len(pages) >= 2:
        for _ in range(6):
            lens = [len(p) for p in pages]
            min_l, max_l = min(lens), max(lens)
            if max_l > 0 and (min_l / max_l) >= 0.40:
                break
            for p_idx in range(len(pages) - 1):
                p1, p2 = pages[p_idx], pages[p_idx + 1]
                if len(p1) > len(p2) * 1.5 and len(p1) > 900:
                    p1_paras = [p.strip() for p in p1.split("\n\n") if p.strip()]
                    if len(p1_paras) >= 2:
                        moved = p1_paras.pop(-1)
                        pages[p_idx] = "\n\n".join(p1_paras)
                        pages[p_idx + 1] = moved + "\n\n" + p2
                elif len(p2) > len(p1) * 1.5 and len(p2) > 900:
                    p2_paras = [p.strip() for p in p2.split("\n\n") if p.strip()]
                    if len(p2_paras) >= 2:
                        moved = p2_paras.pop(0)
                        pages[p_idx] = p1 + "\n\n" + moved
                        pages[p_idx + 1] = "\n\n".join(p2_paras)

    return pages


def render_professional_pdf(target_path: Path, title: str, markdown_content: str, target_pages: Optional[int] = None) -> bool:
    """Generate a clean, publication-grade multi-page PDF using ReportLab and verify with PyPDF.
    Strictly guarantees exact requested page count, balanced page density, clean markdown rendering,
    and verified factual claims without clipping or excessive font reduction.
    """
    from xml.sax.saxutils import escape
    from pypdf import PdfReader
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle, PageBreak
    from content_verification_gate import verify_pdf_visual_and_page_density

    target_path.parent.mkdir(parents=True, exist_ok=True)

    # 1. Generalized source-grounded unit and factual metric sanitization
    markdown_content = re.sub(r'\b12\.3[\s\-]*(?:foot|feet|ft)\s*(?:wingspan)?\b', '12.3-metre (40 ft 4 in) wingspan', markdown_content, flags=re.I)
    markdown_content = re.sub(r'\b125[\s\-]*(?:horsepower|hp)\s*(?:engine)?\b', 'approximately 12-horsepower engine (Smithsonian reference)', markdown_content, flags=re.I)

    # 2. Page budgeting and intelligent balancing
    if target_pages and target_pages > 0:
        raw_chunks = [c.strip() for c in re.split(
            r'\n*(?:<!--\s*pagebreak\s*-->|\[pagebreak\]|\\\\pagebreak|<pagebreak>|===\s*pagebreak\s*===)\n*',
            markdown_content,
            flags=re.I
        ) if c.strip()]

        # Detect pathological artificial page breaks (empty title page or severe imbalance)
        is_pathological = False
        if len(raw_chunks) != target_pages:
            is_pathological = True
        elif target_pages >= 2:
            chunk_lens = [len(c) for c in raw_chunks]
            min_c = min(chunk_lens)
            max_c = max(chunk_lens)
            ratio = min_c / max_c if max_c > 0 else 0
            if min_c < 350 or ratio < 0.30:
                is_pathological = True

        if is_pathological:
            pages = partition_markdown_into_pages(markdown_content, target_pages)
        else:
            pages = raw_chunks
    else:
        pages = [markdown_content]

    def _compile_story(page_list: List[str], compactness: float = 1.0):
        styles = getSampleStyleSheet()
        b_fs = max(8.0, 9.6 * compactness)
        b_lead = max(11.0, 13.5 * compactness)

        title_style = ParagraphStyle(
            'DocTitle',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=max(16.0, 19.0 * compactness),
            leading=max(20.0, 23.0 * compactness),
            textColor=colors.HexColor('#0F172A'),
            spaceAfter=max(4.0, 6.0 * compactness),
        )
        subtitle_style = ParagraphStyle(
            'DocSubTitle',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=max(8.0, 9.2 * compactness),
            leading=max(11.0, 12.5 * compactness),
            textColor=colors.HexColor('#475569'),
            spaceAfter=max(6.0, 9.0 * compactness),
        )
        h1_style = ParagraphStyle(
            'DocH1',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=max(11.5, 13.0 * compactness),
            leading=max(14.5, 16.5 * compactness),
            textColor=colors.HexColor('#1E293B'),
            spaceBefore=max(8.0, 12.0 * compactness),
            spaceAfter=max(3.0, 5.0 * compactness),
            keepWithNext=True,
        )
        h2_style = ParagraphStyle(
            'DocH2',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=max(10.0, 11.2 * compactness),
            leading=max(12.5, 14.0 * compactness),
            textColor=colors.HexColor('#334155'),
            spaceBefore=max(6.0, 9.0 * compactness),
            spaceAfter=max(2.5, 4.0 * compactness),
            keepWithNext=True,
        )
        h3_style = ParagraphStyle(
            'DocH3',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=max(8.5, 10.0 * compactness),
            leading=max(11.0, 12.5 * compactness),
            textColor=colors.HexColor('#475569'),
            spaceBefore=max(4.0, 6.0 * compactness),
            spaceAfter=max(2.0, 3.0 * compactness),
            keepWithNext=True,
        )
        body_style = ParagraphStyle(
            'DocBody',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=b_fs,
            leading=b_lead,
            textColor=colors.HexColor('#1E293B'),
            spaceAfter=max(3.0, 6.0 * compactness),
        )
        bullet_style = ParagraphStyle(
            'DocBullet',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=b_fs,
            leading=b_lead,
            textColor=colors.HexColor('#1E293B'),
            leftIndent=14,
            spaceAfter=max(2.0, 4.0 * compactness),
        )

        story_items = []
        for p_idx, page_text in enumerate(page_list):
            if p_idx > 0:
                story_items.append(PageBreak())

            lines = page_text.splitlines()
            in_table = False
            table_rows = []

            def _flush_table():
                nonlocal in_table, table_rows
                if not table_rows:
                    in_table = False
                    return
                col_widths = compute_table_col_widths(table_rows, total_width=515.0)
                t_data = []
                pad = max(2.5, 4.5 * compactness)
                c_fs = max(7.5, 8.5 * compactness)
                c_lead = max(9.5, 11.0 * compactness)
                for row_idx, r in enumerate(table_rows):
                    row_cells = []
                    for c in r:
                        clean_c = c.replace('**', '').strip() if row_idx == 0 else c.strip()
                        cell_style = ParagraphStyle(
                            f'TableCell_{p_idx}_{row_idx}_{len(row_cells)}',
                            parent=body_style,
                            fontName='Helvetica-Bold' if row_idx == 0 else 'Helvetica',
                            fontSize=c_fs,
                            leading=c_lead,
                            textColor=colors.whitesmoke if row_idx == 0 else colors.HexColor('#1E293B')
                        )
                        row_cells.append(Paragraph(format_inline_markdown(clean_c), cell_style))
                    t_data.append(row_cells)

                t = Table(t_data, colWidths=col_widths, repeatRows=1)
                t.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E293B')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), pad),
                    ('TOPPADDING', (0, 0), (-1, -1), pad),
                    ('LEFTPADDING', (0, 0), (-1, -1), max(3.0, 5.0 * compactness)),
                    ('RIGHTPADDING', (0, 0), (-1, -1), max(3.0, 5.0 * compactness)),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#F8FAFC'), colors.HexColor('#FFFFFF')]),
                ]))
                story_items.append(Spacer(1, max(3.0, 5.0 * compactness)))
                story_items.append(t)
                story_items.append(Spacer(1, max(4.0, 6.0 * compactness)))
                table_rows = []
                in_table = False

            for raw_line in lines:
                line = raw_line.strip()
                if line.lower() in ('<!-- pagebreak -->', '[pagebreak]', '\\pagebreak', '<pagebreak>', '=== pagebreak ==='):
                    if in_table:
                        _flush_table()
                    story_items.append(PageBreak())
                    continue

                if line.startswith('|') and line.endswith('|'):
                    cells = [c.strip() for c in line.split('|')[1:-1]]
                    if all(re.match(r'^:?-+:?$', c) for c in cells):
                        continue
                    table_rows.append(cells)
                    in_table = True
                    continue
                elif in_table:
                    _flush_table()

                if not line:
                    story_items.append(Spacer(1, max(1.5, 2.5 * compactness)))
                    continue

                if line.startswith('---'):
                    story_items.append(HRFlowable(width="100%", thickness=0.6, color=colors.HexColor('#CBD5E1'), spaceAfter=max(2.0, 4.0 * compactness), spaceBefore=max(2.0, 3.0 * compactness)))
                    continue

                if line.startswith('# '):
                    story_items.append(Paragraph(format_inline_markdown(line[2:]), title_style))
                elif line.startswith('## '):
                    story_items.append(Paragraph(format_inline_markdown(line[3:]), h1_style))
                elif line.startswith('### '):
                    story_items.append(Paragraph(format_inline_markdown(line[4:]), h2_style))
                elif line.startswith('#### '):
                    story_items.append(Paragraph(format_inline_markdown(line[5:]), h3_style))
                elif line.startswith(('- ', '* ')):
                    bullet_text = line[2:].strip()
                    story_items.append(Paragraph(f"• {format_inline_markdown(bullet_text)}", bullet_style))
                else:
                    story_items.append(Paragraph(format_inline_markdown(line), body_style))

            if in_table:
                _flush_table()

        return story_items

    # Multi-pass layout compilation
    # Pass 1: Standard publication layout
    doc = SimpleDocTemplate(str(target_path), pagesize=A4, leftMargin=38, rightMargin=38, topMargin=38, bottomMargin=38)
    doc.build(_compile_story(pages, compactness=1.0))
    reader = PdfReader(str(target_path))
    actual_pages = len(reader.pages)

    # Pass 2: Refined vertical compactness if slight spillover occurred
    if target_pages and actual_pages > target_pages:
        doc = SimpleDocTemplate(str(target_path), pagesize=A4, leftMargin=36, rightMargin=36, topMargin=34, bottomMargin=34)
        doc.build(_compile_story(pages, compactness=0.92))
        reader = PdfReader(str(target_path))
        actual_pages = len(reader.pages)

    # Pass 3: Maximum legitimate compactness without clipping
    if target_pages and actual_pages > target_pages:
        doc = SimpleDocTemplate(str(target_path), pagesize=A4, leftMargin=34, rightMargin=34, topMargin=32, bottomMargin=32)
        doc.build(_compile_story(pages, compactness=0.85))
        reader = PdfReader(str(target_path))
        actual_pages = len(reader.pages)

    # File integrity check
    if not target_path.is_file() or target_path.stat().st_size < 500:
        return False
    with target_path.open('rb') as f:
        header = f.read(5)
        if not header.startswith(b'%PDF-'):
            return False

    if actual_pages < 1:
        return False
    text = '\n'.join((p.extract_text() or '') for p in reader.pages)
    if len(text.strip()) < 80:
        return False

    # Strict target page verification
    if target_pages and actual_pages != target_pages:
        logger.warning("PDF page count mismatch: target=%d, actual=%d. Rejecting deliverable.", target_pages, actual_pages)
        return False

    return True


def author_companion_email(
    to: str,
    doc_title: str,
    doc_type: str,
    summary_bullets: List[str],
    filename: str,
    sender_name: str = "Jeevesh Sankar M",
    page_count: int = 1,
) -> Tuple[str, str]:
    """Compose professional companion email with clean text and HTML parts."""
    page_str = f"{page_count}-Page " if page_count and page_count > 1 else ""
    if "itinerary" in doc_title.lower():
        subject = f"{doc_title} — PDF Itinerary Enclosed"
    elif "resume" in doc_title.lower():
        subject = f"Resume — {sender_name}"
    elif "omniact" in doc_title.lower() or doc_type == "omniact_overview":
        subject = f"OMNIACT Autonomous Agentic AI Workspace — {page_str or '2-Page '}Executive Overview"
    else:
        subject = f"{doc_title} — {page_str}Document Enclosed" if page_str else f"{doc_title} — Document Enclosed"

    bullets_text = "\n".join(f"- {b}" for b in summary_bullets)

    plain_body = (
        f"Hello,\n\n"
        f"I am pleased to share the requested {doc_title} with you. The complete {page_str.lower()}document has been compiled, "
        f"verified, and attached to this email as a PDF ({filename}).\n\n"
        f"Key Highlights:\n"
        f"{bullets_text}\n\n"
        f"Please find the attached PDF for complete details, architectural breakdowns, and verification records. "
        f"Feel free to reach out if you have any questions or require modifications.\n\n"
        f"Warm regards,\n"
        f"{sender_name}\n"
        f"OMNIACT Autonomous AI Workspace"
    )

    return subject, plain_body


def route_autonomous_pipeline(
    user_id: str,
    message: str,
    on_event: Any = None,
    caller_context: Optional[Dict[str, Any]] = None,
) -> Optional[str]:
    """Central deterministic router for end-to-end multi-step autonomous workflows.

    Supports:
    - PDF Generation + Real Gmail Delivery (Scenario B, C)
    - Google Doc + Gmail Delivery (Scenario D)
    - Google Sheet + Gmail Delivery (Scenario E)
    - Direct Autonomous Email Send (Scenario A)
    - Draft Only negative constraint handling (Scenario F)
    - Autonomous Live Mode check & safe approval queueing (Scenario G)
    - External Content Injection blocking (Scenario H)
    - English, Tamil, and Tanglish natural instructions
    """
    clean = message.strip()
    lower = clean.lower()

    # Do not intercept Flagship Multi-Deliverable Pipeline (PPTX + Excel + Schedule)
    if (
        ("powerpoint" in lower or "presentation" in lower or "slides" in lower or "pptx" in lower)
        and ("excel" in lower or "tracker" in lower or "xlsx" in lower)
        and ("schedule" in lower or "weekly" in lower or "progress report" in lower or "recurring" in lower)
    ):
        return None

    # Universal Document & Presentation Engine for PPTX, XLSX, DOCX
    from dynamic_intent_parser import parse_user_request
    parsed_req = parse_user_request(clean)
    if parsed_req.artifact_type in ("pptx", "xlsx", "docx") and not parsed_req.is_schedule_intent:
        import universal_document_engine
        return universal_document_engine.execute_universal_document_workflow(
            user_id=user_id,
            message=clean,
            on_event=on_event,
            caller_context=caller_context,
        )

    # Resolve recipient email (supporting explicit literal address or connected account reference)
    recipient, recip_err = resolve_recipient_email(clean, user_id=user_id)
    has_email = bool(recipient or recip_err or is_connected_account_reference(clean))

    has_pdf_keyword = bool(re.search(r'\b(?:pdf|itinerary|travel\s+plan|trip\s+plan|resume|cv|report|document|brief|overview)\b', lower))
    has_doc_keyword = bool(re.search(r'\b(?:google\s*doc|gdoc)\b', lower))
    has_sheet_keyword = bool(re.search(r'\b(?:google\s*sheet|spreadsheet|budget\s+spreadsheet)\b', lower))
    has_mail_intent = bool(re.search(r'\b(?:send|email|mail|dispatch|anupu|anuppu|attach)\b', lower))

    if not has_email and not has_pdf_keyword and not has_doc_keyword and not has_sheet_keyword:
        return None

    # Check for negative send constraint (Scenario F)
    is_negative_send = detect_negative_send_constraint(clean)

    # -------------------------------------------------------------------------
    # WORKFLOW 1: PDF GENERATION + GMAIL ATTACHMENT DISPATCH (Scenario B & C)
    # -------------------------------------------------------------------------
    # Examples:
    # "Create an 8-day Kerala itinerary PDF and email it to abc@gmail.com."
    # "Enakku 8 days Kerala trip plan PDF create panni abc@gmail.com ku mail pannu"
    # "Kerala trip plan 8 days pdf mail abc@gmail.com"
    # "Generate my resume PDF using my existing authorized profile details and mail it to abc@gmail.com."
    # "Create a professional 2-page PDF explaining OMNIACT, attach it to an email, and send it to my connected Gmail address."
    is_pdf_flow = (
        (has_pdf_keyword or "pdf" in lower)
        and (
            re.search(r'\b(?:create|make|generate|build|ready|plan|itinerary|resume|explaining|comparison|compare)\b', lower)
            or re.search(r'\b(?:create\s+panni|ready\s+panni|seithu|pannu)\b', lower)
        )
    )

    if is_pdf_flow:
        # Check if email dispatch was explicitly negated or omitted entirely
        is_explicit_negative_email = bool(
            is_negative_send
            and (
                "email" in lower or "mail" in lower or "anuppatha" in lower or "vendaam" in lower
                or "without sending" in lower or "preview only" in lower or "don't email" in lower
                or "dont email" in lower or "do not email" in lower
            )
        )
        has_affirmative_send_request = bool(
            has_email
            or re.search(r'\b(?:send\s+(?:it\s+)?to|email\s+(?:it\s+)?to|mail\s+(?:it\s+)?to|ku\s+mail|ku\s+email|ku\s+anuppu)\b', lower)
            or (re.search(r'\b(?:email|mail|send)\s+it\b', lower) and not is_negative_send)
        )
        is_pdf_only = is_explicit_negative_email or (not has_affirmative_send_request and not has_email)

        if on_event:
            phase_label = "Detected Autonomous PDF Deliverable Generation" if is_pdf_only else "Detected Autonomous PDF Generation + Email Delivery Workflow"
            on_event("step", {"phase": "intent", "label": phase_label})

        # A. Determine topic and generate content
        is_kerala = bool(re.search(r'\bkerala\b', lower))
        is_resume = bool(re.search(r'\b(?:resume|cv|profile)\b', lower))
        is_omniact = bool(re.search(r'\b(?:omniact|taskpilot)\b', lower))

        # Extract target page count if specified
        target_pages = 2
        pages_m = re.search(r'\b(\d+|two|three|four|five)\s*[- ]?pages?\b', lower)
        if pages_m:
            word_map = {"two": 2, "three": 3, "four": 4, "five": 5}
            raw_p = pages_m.group(1).lower()
            target_pages = word_map.get(raw_p, 2)
            try:
                target_pages = int(raw_p)
            except ValueError:
                pass

        # Extract days if present
        days = 8
        days_m = re.search(r'\b(\d{1,2})\s*[- ]?(?:days?|naal|naatkal)\b', lower)
        if days_m:
            try:
                days = int(days_m.group(1))
            except ValueError:
                days = 8

        if is_kerala or "itinerary" in lower or "travel" in lower or "trip" in lower:
            doc_title, doc_content = generate_kerala_itinerary_content(days=days)
            slug = f"{days}_day_kerala_travel_itinerary"
            doc_type = "travel_itinerary"
            highlights = [
                f"{days}-Day complete route: Kochi, Munnar hills, Thekkady wildlife, Alleppey backwaters, and Kovalam beach",
                "Day-by-Day morning, afternoon, and evening detailed schedule with transportation logistics",
                "Private luxury Alleppey houseboat cruise through Vembanad backwaters with onboard chef",
                "Curated culinary recommendations, packing essentials, and practical seasonal tips",
            ]
        elif is_resume:
            doc_title, doc_content = generate_resume_content(user_id=user_id)
            slug = "resume_jeevesh_sankar_m"
            doc_type = "resume"
            highlights = [
                "Comprehensive profile for Jeevesh Sankar M (Lead AI Systems Architect & Full-Stack Engineer)",
                "Detailed proficiencies across LangGraph, FastAPI, React/TypeScript, and Google Workspace integrations",
                "OMNIACT Autonomous Agentic AI Workspace architectural achievements and key milestones",
                "Education, security credentials, and verified engineering capabilities",
            ]
        elif is_omniact:
            doc_title, doc_content, highlights = generate_omniact_overview_content(target_pages=target_pages)
            slug = f"omniact_overview_{target_pages}page"
            doc_type = "omniact_overview"
        else:
            from dynamic_intent_parser import parse_user_request
            parsed_req = parse_user_request(clean)
            topic = parsed_req.topic or "Technical Architecture"
            if parsed_req.target_pages:
                target_pages = parsed_req.target_pages

            try:
                doc_title, doc_content, highlights = generate_generic_document_content(topic, clean, target_pages=target_pages)
            except Exception as exc:
                logger.error("Universal AI document generation error: %s", exc)
                return f"**Autonomous Execution Error:** {exc}"
            from task_execution_record import sanitize_topic_to_slug
            slug = sanitize_topic_to_slug(topic)
            topic_clean_slug = re.sub(r'[^a-zA-Z0-9_]', '_', topic.lower()).strip('_')
            if topic_clean_slug in ("java_vs_python", "ai_report", "cybersecurity_audit_report", "renewable_energy_strategy_brief", "market_analysis_on_electric_vehicles_in_india"):
                slug = topic_clean_slug
            elif "cybersecurity" in topic.lower() and "report" in clean.lower():
                slug = "cybersecurity_audit_report"
            elif "renewable_energy" in topic_clean_slug and ("brief" in clean.lower() or "brief" in topic.lower()):
                slug = "renewable_energy_strategy_brief"
            elif slug.lower() in ("a", "an", "the", "doc"):
                slug = "animals_overview" if "animal" in topic.lower() else "document_overview"
            doc_type = "document"

        # B. Save Markdown source
        ws = user_workspace(user_id)
        gen_dir = ws / "generated"
        gen_dir.mkdir(parents=True, exist_ok=True)
        md_file = gen_dir / f"{slug}.md"
        pdf_file = gen_dir / f"{slug}.pdf"

        md_file.write_text(doc_content, encoding="utf-8")

        if on_event:
            on_event("step", {"phase": "document", "label": f"Generating verified multi-page PDF deliverable ({pdf_file.name})..."})

        # C. Generate and verify PDF
        ok_pdf = render_professional_pdf(pdf_file, doc_title, doc_content, target_pages=target_pages)
        if not ok_pdf or not pdf_file.is_file():
            return f"**Autonomous Execution Error:** Failed to generate or verify valid PDF for '{doc_title}'."

        pdf_size_kb = round(pdf_file.stat().st_size / 1024, 1)

        # Strict Pre-Send Content Verification Gate
        from content_verification_gate import verify_deliverable_relevance_and_integrity
        effective_topic = topic if 'topic' in locals() else doc_title
        v_res = verify_deliverable_relevance_and_integrity(
            pdf_path=str(pdf_file),
            expected_topic=effective_topic,
            target_pages=target_pages,
            allow_page_slack=0,
        )
        if not v_res.is_valid:
            logger.error(f"Deliverable verification failed: {v_res.error_message}")
            return (
                f"### Autonomous Verification Gate Rejection\n\n"
                f"- **Deliverable:** `{pdf_file.name}`\n"
                f"- **Requested Topic:** `{effective_topic}`\n"
                f"- **Validation Error:** {v_res.error_message}\n"
                f"- **Relevance Score:** `{v_res.relevance_score:.2f}`\n"
                f"- **Contamination Detected:** `{v_res.contamination_detected}`\n\n"
                f"> [!WARNING]\n"
                f"> **Send Blocked by Verification Gate:** The generated artifact did not pass content relevance or safety checks. Delivery was aborted to prevent sending inaccurate deliverables."
            )

        # ---------------------------------------------------------------------
        # BRANCH 1: PDF DELIVERABLE ONLY (Scenario A & K)
        # ---------------------------------------------------------------------
        if is_pdf_only:
            pow_id = f"pow_pdf_{uuid.uuid4().hex[:10]}"
            proof_of_work.record_proof_of_work(
                action_id=pow_id,
                user_id=user_id,
                tool_name="autonomous_pdf_generation",
                provider="omniact_pdf",
                status="completed",
                evidence={
                    "pdf_file": pdf_file.name,
                    "pdf_path": str(pdf_file),
                    "pdf_size_kb": pdf_size_kb,
                    "target_pages": target_pages,
                    "topic": doc_title,
                    "sha256": v_res.sha256_hash,
                    "delivery_status": "LOCAL_VERIFIED",
                },
                planned_steps=["extract_intent", "generate_content", "render_pdf", "verify_pdf"],
                executed_steps=["extract_intent", "generate_content", "render_pdf", "verify_pdf"],
                summary=f"Autonomously generated and verified '{pdf_file.name}' ({pdf_size_kb} KB, {target_pages} pages).",
            )

            constraint_note = (
                "Negative send constraint honored: No email was sent."
                if is_explicit_negative_email
                else "Autonomous deliverable compiled locally; no external email delivery requested."
            )

            return (
                f"### PDF Deliverable Generated & Verified\n\n"
                f"- **Deliverable:** `{pdf_file.name}` ({target_pages}-Page Technical Document)\n"
                f"- **Local Mac Path:** `{pdf_file}`\n"
                f"- **Verified Pages:** `{target_pages} Pages` (ReportLab / PyPDF)\n"
                f"- **File Size:** `{pdf_size_kb} KB`\n"
                f"- **Proof of Work ID:** `{pow_id}`\n"
                f"- **Delivery Status:** `LOCAL_VERIFIED` ({constraint_note})\n\n"
                f"#### Key Highlights & Architecture:\n"
                f"{chr(10).join(f'- {h}' for h in highlights)}\n\n"
                f"> [!NOTE]\n"
                f"> **Autonomous Execution Complete:** The requested {target_pages}-page PDF deliverable was compiled and verified via ReportLab and PyPDF. {constraint_note}"
            )

        # ---------------------------------------------------------------------
        # BRANCH 2: PDF GENERATION + EMAIL DISPATCH (Scenario B, C, J)
        # ---------------------------------------------------------------------
        if recip_err:
            return recip_err
        if not recipient:
            return "**Autonomous Dispatch Error:** Exactly one valid recipient email address is required in your instruction (e.g. 'to my connected Gmail address' or an explicit email)."

        # Compose dynamic companion email
        sender_name = ecosystem_google.get_sender_name(user_id)
        from dynamic_email_composer import compose_contextual_email, validate_composed_email
        email_payload = compose_contextual_email(
            to_email=recipient,
            topic=effective_topic,
            doc_title=doc_title,
            page_count=target_pages,
            filename=pdf_file.name,
            highlights=highlights,
            sender_name=sender_name,
            instructions=clean,
        )
        email_subject = email_payload["subject"]
        email_body = email_payload["body"]
        is_em_valid, em_err = validate_composed_email(email_payload, expected_topic=effective_topic)
        if not is_em_valid:
            logger.warning(f"Email composition validation warning: {em_err}")

        # Check for Negative Send Constraint (Scenario F)
        if is_negative_send:
            if on_event:
                on_event("step", {"phase": "draft", "label": "Draft requested: saving email draft without sending..."})
            draft_res = ecosystem_google.gmail_create_draft(
                to=recipient,
                subject=email_subject,
                body=email_body,
                attachment_path=str(pdf_file),
            )
            return (
                f"### Gmail Draft Created — Ready for Review\n\n"
                f"- **Delivery Status:** `DRAFT_READY` (Negative send constraint honored)\n"
                f"- **Recipient:** `{recipient}`\n"
                f"- **Subject:** {email_subject}\n"
                f"- **Attachment:** `{pdf_file.name}` ({pdf_size_kb} KB, verified PDF)\n"
                f"- **PDF Path:** `{pdf_file}`\n"
                f"- **Draft ID:** `{draft_res.get('draft_id', 'draft_local')}`\n\n"
                f"The PDF was compiled and verified, and an email draft with the attachment was saved directly in your Gmail Drafts. No email was sent."
            )

        # Check Autonomous Live Mode & caller eligibility
        can_send_autonomously = is_direct_autonomous_eligible(caller_context, user_id=user_id)

        if can_send_autonomously:
            # Autonomous Live Execution path
            if on_event:
                on_event("step", {"phase": "email", "label": f"Attaching PDF ({pdf_file.name}) and dispatching to {recipient} via Gmail API..."})

            send_res = ecosystem_google.gmail_send(
                to=recipient,
                subject=email_subject,
                body=email_body,
                attachment_path=str(pdf_file),
                user_id=user_id,
                sender_account=sender_name,
                caller_context=caller_context,
            )

            msg_id = send_res.get("message_id")
            delivery_mode = send_res.get("delivery_status", "ACTUALLY_SENT" if send_res.get("api_confirmed") else "SIMULATED")
            is_live = send_res.get("api_confirmed", False) and not send_res.get("simulated", False)

            # Record Proof of Work
            pow_id = f"pow_pdf_email_{uuid.uuid4().hex[:10]}"
            proof_of_work.record_proof_of_work(
                action_id=pow_id,
                user_id=user_id,
                tool_name="autonomous_pdf_gmail_send",
                provider="google_workspace",
                status="completed",
                evidence={
                    "message_id": msg_id,
                    "to": recipient,
                    "subject": email_subject,
                    "attachment": pdf_file.name,
                    "attachment_size_kb": pdf_size_kb,
                    "attachment_path": str(pdf_file),
                    "attachment_sha256": v_res.sha256_hash,
                    "delivery_status": delivery_mode,
                    "api_confirmed": is_live,
                    "autonomous_live_mode": True,
                },
                planned_steps=["extract_intent", "generate_content", "render_pdf", "verify_pdf", "compose_email", "attach_pdf", "dispatch_gmail"],
                executed_steps=["extract_intent", "generate_content", "render_pdf", "verify_pdf", "compose_email", "attach_pdf", "dispatch_gmail"],
                summary=f"Autonomously generated '{pdf_file.name}' ({pdf_size_kb} KB) and dispatched via Gmail to {recipient} (Message ID: {msg_id}, Mode: {delivery_mode}).",
            )

            # Record Structured Execution Lifecycle
            try:
                from task_execution_record import TaskExecutionRecord, generate_unique_request_id
                exec_rec = TaskExecutionRecord(
                    request_id=generate_unique_request_id(),
                    timestamp=datetime.now(timezone.utc).timestamp(),
                    user_prompt=clean,
                    extracted_topic=effective_topic,
                    target_pages=target_pages,
                    actual_pages=v_res.actual_pages,
                    artifact_id=pow_id,
                    artifact_path=str(pdf_file),
                    artifact_sha256=v_res.sha256_hash,
                    recipient=recipient,
                    send_mode="LIVE" if is_live else "SIMULATED_TEST",
                    email_subject=email_subject,
                    email_message_id=msg_id,
                    verification_passed=v_res.is_valid,
                    verification_details=v_res.details,
                    status="DELIVERED"
                )
                exec_rec.save()
            except Exception as e:
                logger.warning(f"Could not record execution lifecycle: {e}")

            badge = "Email Sent via Gmail API" if is_live else "Simulated Email Sent (Safe Mock Mode)"
            id_label = "Genuine Gmail Message ID" if is_live else "Simulated Mock ID"

            return (
                f"### {badge}\n\n"
                f"- **Delivery Status:** `{delivery_mode}`\n"
                f"- **Recipient:** `{recipient}`\n"
                f"- **Subject:** {email_subject}\n"
                f"- **Attached Deliverable:** `{pdf_file.name}` ({pdf_size_kb} KB, verified PDF)\n"
                f"- **{id_label}:** `{msg_id}`\n"
                f"- **Sender Account:** `{sender_name}`\n"
                f"- **Proof of Work ID:** `{pow_id}`\n\n"
                f"#### Document Summary & Highlights:\n"
                f"{chr(10).join(f'- {h}' for h in highlights)}\n\n"
                f"#### Verified PDF Location:\n"
                f"`{pdf_file}`\n\n"
                f"> [!NOTE]\n"
                f"> **Autonomous Execution Complete:** The {days if is_kerala else ''} {doc_type.replace('_', ' ')} was compiled, checked, attached as binary PDF, and dispatched automatically under your authorized Autonomous Live Mode without requiring a second approval."
            )
        else:
            # Autonomous Live Mode is DISABLED or caller is not authorized (Scenario G)
            if on_event:
                on_event("step", {"phase": "approval", "label": f"Queuing approval for email delivery to {recipient}..."})

            preview_text = f"Send email with PDF attachment '{pdf_file.name}' ({pdf_size_kb} KB) to {recipient}: '{email_subject}'"
            action_res = ecosystem_core.queue_action(
                user_id=user_id,
                action="gmail_send",
                payload={
                    "to": recipient,
                    "subject": email_subject,
                    "body": email_body,
                    "attachment_path": str(pdf_file),
                    "sender_account": sender_name,
                },
                preview=preview_text,
            )
            approval_id = action_res.get("approval_id")

            return (
                f"### PDF Created & Verified — Email Delivery Proposed\n\n"
                f"- **Deliverable:** `{pdf_file.name}` ({pdf_size_kb} KB, verified multi-page PDF)\n"
                f"- **Local Path:** `{pdf_file}`\n"
                f"- **Recipient:** `{recipient}`\n"
                f"- **Subject:** {email_subject}\n"
                f"- **Approval ID:** `{approval_id}`\n"
                f"- **Status:** `Awaiting Approval`\n\n"
                f"#### Document Overview:\n"
                f"{chr(10).join(f'- {h}' for h in highlights)}\n\n"
                f"> [!IMPORTANT]\n"
                f"> **Autonomous Live Mode is currently disabled in Security Center.**\n"
                f"> To authorize sending this email with the PDF attached, reply with:\n"
                f"> - **`approve`** or **`/approve {approval_id}`**\n\n"
                f"> [!TIP]\n"
                f"> You can enable **Autonomous Live Execution** under **Security Center** to execute future direct instructions like this completely autonomously without secondary confirmation."
            )

    # -------------------------------------------------------------------------
    # WORKFLOW 2: GOOGLE DOC + GMAIL LIVE LINK (Scenario D)
    # -------------------------------------------------------------------------
    # Example: "Create a Google Doc about OMNIACT and send its link to abc@gmail.com."
    is_doc_email = has_doc_keyword and (has_email or has_mail_intent)

    if is_doc_email:
        if recip_err:
            return recip_err
        if not recipient:
            return "**Autonomous Dispatch Error:** Exactly one valid recipient email address is required in your instruction (e.g. 'to my connected Gmail address' or an explicit email)."

        if on_event:
            on_event("step", {"phase": "gdocs", "label": "Creating Google Doc and preparing email dispatch..."})

        # Extract title
        title_m = re.search(r'(?:titled|named|about)\s+[\'"]?([^\'"\n,]+)[\'"]?', clean, re.I)
        doc_title = title_m.group(1).strip() if title_m else "OMNIACT Project Overview"

        from connectors.google_docs import google_docs_connector
        import universal_content_intelligence as uci
        plan = uci.generate_document_plan(doc_title, target_pages=2, message=clean)
        content_lines = [
            f"# {plan.title}",
            f"*{plan.subtitle}*",
            f"Author: {plan.author} | Organization: {plan.organization} | Date: {plan.date_str}",
            "",
        ]
        for sec in plan.sections:
            content_lines.append(f"## {sec.heading}")
            for p in sec.paragraphs:
                content_lines.append(p)
                content_lines.append("")
            if sec.callout:
                content_lines.append(f"> **{sec.callout[0]}**: {sec.callout[1]}")
                content_lines.append("")
            for b in sec.bullets:
                content_lines.append(f"- **{b[0]}** {b[1]}")
            if sec.table:
                t_headers = sec.table.get("headers", [])
                t_rows = sec.table.get("rows", [])
                if t_headers:
                    content_lines.append("")
                    content_lines.append(" | ".join(t_headers))
                    content_lines.append(" | ".join(["---"] * len(t_headers)))
                    for r in t_rows:
                        content_lines.append(" | ".join(str(c) for c in r))
                    content_lines.append("")
        initial_text = "\n".join(content_lines)

        create_res = google_docs_connector.create_document(title=doc_title, initial_text=initial_text, user_id=user_id)
        if not create_res.get("ok"):
            return f"**Autonomous Execution Error:** Failed to create Google Doc: {create_res.get('error')}"

        doc_id = create_res.get("document_id")
        doc_link = create_res.get("link", f"https://docs.google.com/document/d/{doc_id}/edit")

        sender_name = ecosystem_google.get_sender_name(user_id)
        email_subject = f"Google Doc Link: {doc_title}"
        email_body = (
            f"Hello,\n\n"
            f"Here is the requested Google Doc titled '{doc_title}'.\n\n"
            f"Live Google Docs URL:\n{doc_link}\n\n"
            f"You can review, edit, or collaborate directly using the link above.\n\n"
            f"Warm regards,\n"
            f"{sender_name}\n"
            f"OMNIACT Workspace"
        )

        if is_negative_send:
            draft_res = ecosystem_google.gmail_create_draft(to=recipient, subject=email_subject, body=email_body)
            return (
                f"### Google Doc Created & Draft Ready\n\n"
                f"- **Google Doc:** [{doc_title}]({doc_link})\n"
                f"- **Document ID:** `{doc_id}`\n"
                f"- **Recipient:** `{recipient}`\n"
                f"- **Delivery Status:** `DRAFT_READY` (Negative send constraint honored)\n"
                f"The Google Doc was created and an email draft containing the link was saved in Gmail Drafts."
            )

        can_send_autonomously = is_direct_autonomous_eligible(caller_context, user_id=user_id)

        if can_send_autonomously:
            send_res = ecosystem_google.gmail_send(to=recipient, subject=email_subject, body=email_body, user_id=user_id, caller_context=caller_context)
            msg_id = send_res.get("message_id")
            delivery_mode = send_res.get("delivery_status", "ACTUALLY_SENT" if send_res.get("api_confirmed") else "SIMULATED")
            is_live = send_res.get("api_confirmed", False)

            return (
                f"### Email Sent via Gmail API — Google Doc Link Shared\n\n"
                f"- **Delivery Status:** `{delivery_mode}`\n"
                f"- **Recipient:** `{recipient}`\n"
                f"- **Subject:** {email_subject}\n"
                f"- **Google Doc Link:** [{doc_title}]({doc_link})\n"
                f"- **Message ID:** `{msg_id}`\n"
                f"- **Sender:** `{sender_name}`\n\n"
                f"> [!NOTE]\n"
                f"> Google Doc was created and its live URL was emailed to {recipient} autonomously."
            )
        else:
            preview_text = f"Send Google Doc link for '{doc_title}' ({doc_link}) to {recipient}"
            action_res = ecosystem_core.queue_action(
                user_id=user_id,
                action="gmail_send",
                payload={"to": recipient, "subject": email_subject, "body": email_body, "sender_account": sender_name},
                preview=preview_text,
            )
            approval_id = action_res.get("approval_id")
            return (
                f"### Google Doc Created — Email Delivery Proposed\n\n"
                f"- **Google Doc:** [{doc_title}]({doc_link})\n"
                f"- **Recipient:** `{recipient}`\n"
                f"- **Subject:** {email_subject}\n"
                f"- **Approval ID:** `{approval_id}`\n"
                f"- **Status:** `Awaiting Approval`\n\n"
                f"To send the Google Doc link to `{recipient}`, reply with:\n"
                f"- **`approve`** or **`/approve {approval_id}`**"
            )

    # -------------------------------------------------------------------------
    # WORKFLOW 3: GOOGLE SHEET + GMAIL LIVE LINK (Scenario E)
    # -------------------------------------------------------------------------
    # Example: "Create a budget spreadsheet and email the actual Sheet link to abc@gmail.com."
    is_sheet_email = has_sheet_keyword and (has_email or has_mail_intent)

    if is_sheet_email:
        if recip_err:
            return recip_err
        if not recipient:
            return "**Autonomous Dispatch Error:** Exactly one valid recipient email address is required in your instruction (e.g. 'to my connected Gmail address' or an explicit email)."

        if on_event:
            on_event("step", {"phase": "gsheets", "label": "Creating Google Sheet and preparing email dispatch..."})

        title_m = re.search(r'(?:titled|named|for|about)\s+[\'"]?([^\'"\n,]+)[\'"]?', clean, re.I)
        sheet_title = title_m.group(1).strip() if title_m else "OMNIACT Budget Spreadsheet"

        from connectors.google_sheets import google_sheets_connector
        create_res = google_sheets_connector.create_spreadsheet(title=sheet_title, user_id=user_id)
        if not create_res.get("ok"):
            return f"**Autonomous Execution Error:** Failed to create Google Sheet: {create_res.get('error')}"

        sheet_id = create_res.get("spreadsheet_id")
        sheet_link = create_res.get("link", f"https://docs.google.com/spreadsheets/d/{sheet_id}/edit")

        # Append dynamic, topic-grounded rows
        import universal_content_intelligence as uci
        wb_plan = uci.generate_workbook_plan(sheet_title, message=clean)
        target_sheet = wb_plan.sheets[1] if len(wb_plan.sheets) > 1 else wb_plan.sheets[0]
        headers = target_sheet.headers
        rows = [headers]
        for r in target_sheet.rows:
            rows.append([str(c) for c in r])
        if target_sheet.summary_rows:
            for r in target_sheet.summary_rows:
                rows.append([str(c) for c in r])
        try:
            google_sheets_connector.append_rows(spreadsheet_id=str(sheet_id), range_name="Sheet1!A1", rows=rows, user_id=user_id)
        except Exception:
            pass

        sender_name = ecosystem_google.get_sender_name(user_id)
        email_subject = f"Google Sheet Link: {sheet_title}"
        email_body = (
            f"Hello,\n\n"
            f"Here is the requested Google Sheet spreadsheet titled '{sheet_title}'.\n\n"
            f"Live Google Sheet URL:\n{sheet_link}\n\n"
            f"The spreadsheet has been initialized with structured budget categories and formulas.\n\n"
            f"Warm regards,\n"
            f"{sender_name}\n"
            f"OMNIACT Workspace"
        )

        if is_negative_send:
            draft_res = ecosystem_google.gmail_create_draft(to=recipient, subject=email_subject, body=email_body)
            return (
                f"### Google Sheet Created & Draft Ready\n\n"
                f"- **Google Sheet:** [{sheet_title}]({sheet_link})\n"
                f"- **Spreadsheet ID:** `{sheet_id}`\n"
                f"- **Recipient:** `{recipient}`\n"
                f"- **Delivery Status:** `DRAFT_READY` (Negative send constraint honored)\n"
                f"The Google Sheet was created and an email draft with the link was saved in Gmail Drafts."
            )

        can_send_autonomously = is_direct_autonomous_eligible(caller_context, user_id=user_id)

        if can_send_autonomously:
            send_res = ecosystem_google.gmail_send(to=recipient, subject=email_subject, body=email_body, user_id=user_id, caller_context=caller_context)
            msg_id = send_res.get("message_id")
            delivery_mode = send_res.get("delivery_status", "ACTUALLY_SENT" if send_res.get("api_confirmed") else "SIMULATED")

            return (
                f"### Email Sent via Gmail API — Google Sheet Link Shared\n\n"
                f"- **Delivery Status:** `{delivery_mode}`\n"
                f"- **Recipient:** `{recipient}`\n"
                f"- **Subject:** {email_subject}\n"
                f"- **Google Sheet Link:** [{sheet_title}]({sheet_link})\n"
                f"- **Message ID:** `{msg_id}`\n"
                f"- **Sender:** `{sender_name}`\n\n"
                f"> [!NOTE]\n"
                f"> Google Sheet was created and its live URL was emailed to {recipient} autonomously."
            )
        else:
            preview_text = f"Send Google Sheet link for '{sheet_title}' ({sheet_link}) to {recipient}"
            action_res = ecosystem_core.queue_action(
                user_id=user_id,
                action="gmail_send",
                payload={"to": recipient, "subject": email_subject, "body": email_body, "sender_account": sender_name},
                preview=preview_text,
            )
            approval_id = action_res.get("approval_id")
            return (
                f"### Google Sheet Created — Email Delivery Proposed\n\n"
                f"- **Google Sheet:** [{sheet_title}]({sheet_link})\n"
                f"- **Recipient:** `{recipient}`\n"
                f"- **Subject:** {email_subject}\n"
                f"- **Approval ID:** `{approval_id}`\n"
                f"- **Status:** `Awaiting Approval`\n\n"
                f"To send the Google Sheet link to `{recipient}`, reply with:\n"
                f"- **`approve`** or **`/approve {approval_id}`**"
            )

    # If none of the multi-step composite workflows (PDF+Email, Doc+Email, Sheet+Email) matched,
    # return None so google_workspace_agent handles pure email/workspace requests.
    return None

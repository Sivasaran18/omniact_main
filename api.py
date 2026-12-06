"""OMNIACT — High-Performance Localhost FastAPI Backend.

Connects the premium React web interface directly to the genuine OMNIACT Python AI engine,
Ollama, SQLite, Gmail, Google Calendar, and document tool ecosystems.
"""
from __future__ import annotations

import asyncio
import json
import logging
import mimetypes
import os
import re
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, AsyncGenerator, Dict, List, Optional, Tuple, Union

logger = logging.getLogger("omniact.api")

from dotenv import load_dotenv

# Ensure local loopback bypasses any environment HTTP proxy without clobbering external proxies
for _np_var in ("NO_PROXY", "no_proxy"):
    _cur = os.environ.get(_np_var, "")
    _entries = [p.strip() for p in _cur.split(",") if p.strip()]
    for _bypass in ("127.0.0.1", "localhost", "::1"):
        if _bypass not in _entries:
            _entries.append(_bypass)
    os.environ[_np_var] = ",".join(_entries)

from fastapi import FastAPI, HTTPException, Query, Request, status, File, UploadFile, Form, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

# Core TaskPilot imports
import storage
import ecosystem_core
import ecosystem_actions
import ecosystem_google
import document_engine
import office_powerpoint
import office_excel
import rag_engine
import knowledge_projects
import voice_engine
import vision_engine
import ocr_engine
import tempfile
from ecosystem_documents import user_workspace
from ecosystem_google import (
    authorized_credentials,
    calendar_create,
    calendar_list,
    gmail_create_draft,
    gmail_find,
    gmail_send,
    token_file,
)
from taskpilot_natural_language import process_request
from execution_router import router, ExecutionPath
from agent_core import ask, available_tools, stream_fast_chat
import web_storage
import security_core
import scheduler_core
from connectors import registry, log_connector_action, get_audit_logs
import proof_of_work
import action_undo_engine
import workflow_time_machine
import interactive_outputs
import project_workspace
import proactive_intelligence
import developer_mode
import workflow_studio
import performance_intelligence
import team_collaboration

load_dotenv()

DEFAULT_USER = os.getenv("TASKPILOT_PRIVILEGED_USER", "local-demo")

app = FastAPI(
    title="OMNIACT Localhost API",
    version="10.0.0",
    description="OMNIACT Agentic AI Backend connecting local Qwen3 model, tools, and UI.",
)

# Enforce localhost origin security, host validation, and token checks
app.middleware("http")(security_core.security_middleware)

# CORS enabled for localhost frontend (e.g. Vite on port 3000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup_event():
    web_storage.init_web_db()
    rag_engine.init_rag_db()
    scheduler_core.scheduler.start()
    # Rehydrate persistent connector statuses (e.g. GitHub, Google Workspace, MCP)
    try:
        from connectors.registry import registry
        for c in registry.list_connectors():
            try:
                if c.is_connected():
                    c.get_status()
            except Exception:
                pass
    except Exception:
        pass


@app.on_event("shutdown")
def shutdown_event():
    scheduler_core.scheduler.stop()


@app.get("/api/auth/session")
def get_auth_session():
    """Seamless local session token handshake for localhost frontend."""
    return {
        "token": security_core.ACTIVE_SESSION_TOKEN,
        "status": "authenticated",
        "timezone": os.getenv("OMNIACT_TIMEZONE", "Asia/Kolkata"),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
class ChatRequest(BaseModel):
    conversation_id: str
    message: str = Field(..., min_length=1, max_length=3500)
    attached_files: Optional[List[str]] = None
    project_id: Optional[str] = None


class CreateConversationRequest(BaseModel):
    title: Optional[str] = "New Conversation"


class RenameConversationRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=100)


class CreateTaskRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    due_text: Optional[str] = ""


class CreateEmailDraftRequest(BaseModel):
    to: str
    subject: str
    body: str


class SendEmailRequest(BaseModel):
    to: str
    subject: str
    body: str
    attachment_path: Optional[str] = None


class CreateCalendarEventRequest(BaseModel):
    title: str
    start_iso: str
    end_iso: str
    description: Optional[str] = ""


class MemoryRequest(BaseModel):
    key: str = Field(..., min_length=1, max_length=80)
    value: str = Field(..., min_length=1, max_length=1000)


class WebSearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=250)


class BrowserReadRequest(BaseModel):
    url: str


class CreateJobRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    job_type: str = Field(..., pattern="^(reminder|email|workflow|task_trigger)$")
    schedule_type: str = Field(..., pattern="^(once|daily|weekly|interval)$")
    run_at_iso: Optional[str] = None
    time_of_day: Optional[str] = None
    day_of_week: Optional[int] = None
    interval_seconds: Optional[int] = None
    timezone_name: Optional[str] = "Asia/Kolkata"
    payload: Optional[dict[str, Any]] = None
    recovery_policy: Optional[str] = "coalesce"


class CreateProjectRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = ""


class KnowledgeQueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    project_id: Optional[str] = None
    top_k: Optional[int] = 4


class SpeakRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)
    voice: Optional[str] = "Samantha"
    speed: Optional[int] = 175


class VisionAnalyzeRequest(BaseModel):
    path: Optional[str] = None
    prompt: Optional[str] = None
    mode: Optional[str] = "general"


class ConnectorConnectRequest(BaseModel):
    token: Optional[str] = None
    username: Optional[str] = None
    server_name: Optional[str] = None
    url: Optional[str] = None
    transport: Optional[str] = "stdio"
    command: Optional[str] = None
    args: Optional[List[str]] = None
    allowed_tools: Optional[List[str]] = None
    scopes: Optional[List[str]] = None


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def format_bytes(size: int) -> str:
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size < 1024.0:
            return f"{size:.1f} {unit}" if unit != 'B' else f"{size} {unit}"
        size /= 1024.0
    return f"{size:.1f} TB"


def extract_artifacts(user_id: str, reply: str) -> list[dict[str, Any]]:
    workspace = user_workspace(user_id).resolve()
    artifacts: list[dict[str, Any]] = []
    seen: set[str] = set()

    # 1. Matches from "Full Mac path: <path>"
    for match in re.finditer(r'Full Mac path:\s*([^\n\r]+)', reply):
        raw_path = match.group(1).strip()
        path_obj = Path(raw_path).resolve()
        if path_obj.is_file() and path_obj.is_relative_to(workspace):
            rel = path_obj.relative_to(workspace).as_posix()
            if rel not in seen:
                seen.add(rel)
                ext = path_obj.suffix.lower()
                artifacts.append({
                    "name": path_obj.name,
                    "relative_path": rel,
                    "extension": ext,
                    "size_bytes": path_obj.stat().st_size,
                    "size_formatted": format_bytes(path_obj.stat().st_size),
                    "type": "pdf" if ext == ".pdf" else ext.lstrip("."),
                    "download_url": f"/api/files/download?path={urllib.parse.quote(rel)}",
                    "preview_url": f"/api/files/preview?path={urllib.parse.quote(rel)}",
                })

    # 2. Matches from "generated/<name>.<ext>"
    for match in re.finditer(r'(generated/[A-Za-z0-9_/-]+\.(?:pdf|docx|pptx|xlsx|csv|md|txt|py|json))', reply, re.I):
        rel = match.group(1).strip()
        path_obj = (workspace / rel).resolve()
        if path_obj.is_file() and path_obj.is_relative_to(workspace) and rel not in seen:
            seen.add(rel)
            ext = path_obj.suffix.lower()
            artifacts.append({
                "name": path_obj.name,
                "relative_path": rel,
                "extension": ext,
                "size_bytes": path_obj.stat().st_size,
                "size_formatted": format_bytes(path_obj.stat().st_size),
                "type": "pdf" if ext == ".pdf" else ext.lstrip("."),
                "download_url": f"/api/files/download?path={urllib.parse.quote(rel)}",
                "preview_url": f"/api/files/preview?path={urllib.parse.quote(rel)}",
            })

    return artifacts


# ---------------------------------------------------------------------------
# System Status & Health
# ---------------------------------------------------------------------------
@app.get("/api/health")
@app.get("/health")
def get_health_check():
    return {"status": "ok", "service": "OMNIACT API", "port": 8000}


@app.get("/api/status")
def get_system_status():
    user_id = DEFAULT_USER
    
    # 1. Ollama status
    ollama_ok = False
    ollama_version = "offline"
    ollama_model = os.getenv("OLLAMA_MODEL", "qwen3:8b")
    ollama_base = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    try:
        import httpx
        with httpx.Client(trust_env=False, timeout=2.0) as client:
            r = client.get(f"{ollama_base.rstrip('/')}/api/tags")
            if r.status_code == 200:
                ollama_ok = True
                models = [m.get("name") for m in r.json().get("models", [])]
                if any(ollama_model in m for m in models):
                    ollama_version = "model ready"
                else:
                    ollama_version = "connected (check model)"
            elif r.status_code == 403:
                ollama_version = "proxy blocked (HTTP 403)"
            else:
                ollama_version = f"error (HTTP {r.status_code})"
    except Exception as exc:
        ollama_ok = False
        if "403" in str(exc):
            ollama_version = "proxy blocked (HTTP 403)"
        else:
            ollama_version = "offline"

    # 2. Google OAuth status
    google_connected = False
    google_error = ""
    try:
        creds = authorized_credentials(interactive=False)
        google_connected = bool(creds and creds.valid)
    except Exception as exc:
        google_error = str(exc)[:120]

    # 3. Available tools
    tool_names = []
    try:
        t_objs = available_tools(user_id)
        tool_names = [t.name for t in t_objs]
    except Exception:
        pass

    # 4. Pending approvals
    pending = ecosystem_core.list_pending(user_id)

    ws = user_workspace(user_id).resolve()

    # 5. Persistent Scheduler status
    sched_info = scheduler_core.get_status()

    # 6. Multimodal Vision, Voice & OCR status
    multimodal_info = {
        "voice_stt": {
            "available": True,
            "engine": "faster-whisper",
            "model": os.getenv("OMNIACT_WHISPER_MODEL", "tiny"),
            "languages": ["en", "ta", "tanglish"],
        },
        "voice_tts": {
            "available": True,
            "engine": "macOS say",
            "default_voice": os.getenv("OMNIACT_TTS_VOICE", "Samantha"),
            "voices": ["Samantha", "Rishi", "Daniel", "Vani"],
        },
        "vision": {
            "available": vision_engine.is_vision_available(),
            "model": os.getenv("OMNIACT_VISION_MODEL", "moondream"),
            "modes": ["general", "troubleshoot", "ocr", "diagram"],
        },
        "ocr": {
            "available": True,
            "engine": "multimodal-vision-ocr",
            "scanned_detection": True,
        },
    }

    # 7. Connected Applications status
    conn_statuses = registry.get_all_statuses()
    connected_apps = [c["provider_id"] for c in conn_statuses if c.get("connected")]
    connectors_info = {
        "total_count": len(conn_statuses),
        "connected_count": len(connected_apps),
        "connected_providers": connected_apps,
    }

    return {
        "status": "online",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "user_id": user_id,
        "ollama": {
            "connected": ollama_ok,
            "model": ollama_model,
            "state": ollama_version,
            "base_url": os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
        },
        "google": {
            "connected": google_connected,
            "error": google_error,
        },
        "tools": {
            "count": len(tool_names),
            "available": tool_names,
        },
        "workspace": {
            "path": str(ws),
        },
        "pending_approvals_count": len(pending),
        "scheduler": sched_info,
        "multimodal": multimodal_info,
        "connectors": connectors_info,
        "autonomous_intelligence": {
            "proof_of_work": True,
            "time_machine": True,
            "proactive": True,
            "developer_mode": True,
            "workflow_studio": True,
            "performance_intelligence": True,
            "team_collaboration": True,
        },
    }


# ---------------------------------------------------------------------------
# Backup & Data Safety
# ---------------------------------------------------------------------------
@app.post("/api/system/backup")
def trigger_system_backup():
    import backup_manager
    res = backup_manager.create_backup()
    return res


@app.get("/api/system/backups")
def list_system_backups():
    import backup_manager
    b_dir = backup_manager.BACKUP_DIR
    if not b_dir.is_dir():
        return {"ok": True, "backups": []}
    backups = []
    for f in sorted(b_dir.glob("*.tar.gz"), key=lambda x: x.stat().st_mtime, reverse=True):
        ver = backup_manager.verify_backup(str(f))
        backups.append({
            "name": f.name,
            "size_bytes": f.stat().st_size,
            "created_at": datetime.fromtimestamp(f.stat().st_mtime, timezone.utc).isoformat(),
            "sha256": ver.get("sha256"),
            "verified": ver.get("verified", False),
        })
    return {"ok": True, "backups": backups}


# ---------------------------------------------------------------------------
# Conversations & Chat
# ---------------------------------------------------------------------------
@app.get("/api/conversations")
def get_conversations():
    return {"conversations": web_storage.list_conversations(DEFAULT_USER)}


@app.post("/api/conversations")
def create_new_conversation(req: CreateConversationRequest):
    cid = web_storage.create_conversation(DEFAULT_USER, req.title or "New Conversation")
    return {"id": cid, "title": req.title or "New Conversation"}


@app.get("/api/conversations/{conv_id}")
def get_conversation_details(conv_id: str):
    messages = web_storage.get_conversation_messages(DEFAULT_USER, conv_id)
    return {"conversation_id": conv_id, "messages": messages}


@app.patch("/api/conversations/{conv_id}")
def update_conversation(conv_id: str, req: RenameConversationRequest):
    ok = web_storage.rename_conversation(DEFAULT_USER, conv_id, req.title)
    if not ok:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"ok": True, "title": req.title}


@app.delete("/api/conversations/{conv_id}")
def delete_conversation_route(conv_id: str):
    ok = web_storage.delete_conversation(DEFAULT_USER, conv_id)
    return {"ok": ok}


def is_automated_or_test_request(request: Request) -> bool:
    """Detect whether an incoming request originates from an automated test runner,
    Playwright / Puppeteer / Selenium browser, WebDriver, or test environment.
    """
    import sys
    # 1. Environment variables on server
    if (
        os.getenv("TASKPILOT_TEST_MODE", "").strip().lower() in ("1", "true")
        or os.getenv("PLAYWRIGHT_TEST", "").strip().lower() in ("1", "true")
        or os.getenv("OMNIACT_MOCK_EXTERNAL_WRITES", "").strip().lower() in ("1", "true")
        or "PYTEST_CURRENT_TEST" in os.environ
        or any("unittest" in arg or "pytest" in arg for arg in sys.argv)
    ):
        return True

    # 2. Automated test request headers injected by test scripts or client.ts
    test_headers = [
        "x-omniact-automated-test",
        "x-playwright-test",
        "x-test-mode",
        "x-browser-automated",
    ]
    for h in test_headers:
        val = request.headers.get(h, "").strip().lower()
        if val in ("1", "true", "yes"):
            return True

    # 3. User-Agent inspection for headless / automation tools
    ua = request.headers.get("user-agent", "").lower()
    if any(agent in ua for agent in ("headlesschrome", "playwright", "puppeteer", "selenium", "phantomjs")):
        return True

    # 4. Sec-CH-UA check
    sec_ch = request.headers.get("sec-ch-ua", "").lower()
    if "headless" in sec_ch:
        return True

    return False


@app.post("/api/chat")
async def chat_stream_endpoint(req: ChatRequest, request: Request):
    user_id = DEFAULT_USER
    conv_id = req.conversation_id
    message = req.message.strip()

    # Prepend attached files context if present
    file_context_parts = []
    if req.attached_files:
        ws = user_workspace(user_id).resolve()
        for rel_f in req.attached_files:
            f_path = (ws / rel_f).resolve()
            if f_path.is_file() and f_path.is_relative_to(ws):
                ext = f_path.suffix.lower()
                if ext in (".png", ".jpg", ".jpeg", ".webp", ".gif"):
                    v_res = vision_engine.analyze_image(str(f_path), mode="general")
                    if v_res.get("ok"):
                        file_context_parts.append(
                            f"--- Attached Visual / Screenshot: {f_path.name} ---\n"
                            f"{v_res.get('safe_analysis')}"
                        )
                else:
                    summary_info = document_engine.summarize_document(str(f_path), max_summary_chars=1200)
                    file_context_parts.append(
                        f"--- Attached Document: {f_path.name} ({summary_info.get('type')}) ---\n"
                        f"{summary_info.get('summary', '')}"
                    )

    # Prepend project knowledge context if project_id is provided
    if req.project_id:
        try:
            proj_context = rag_engine.answer_with_grounded_rag(user_id, message, project_id=req.project_id, top_k=3)
            if proj_context.get("citations"):
                citation_texts = [f"[{c['index']}] {c['source_file']} ({c['section_label']}): {c['text']}" for c in proj_context.get("citations", [])]
                file_context_parts.append(
                    f"--- Project Knowledge Context (Project ID: {req.project_id}) ---\n"
                    + "\n\n".join(citation_texts)
                )
        except Exception:
            pass

    if file_context_parts:
        augmented_prompt = (
            "Context from attached documents and project knowledge:\n\n"
            + "\n\n".join(file_context_parts)
            + f"\n\nUser Instruction: {message}"
        )
    else:
        augmented_prompt = message

    # Save user message immediately to db
    web_storage.add_chat_message(user_id, conv_id, "user", message)

    async def event_generator() -> AsyncGenerator[str, None]:
        import time
        import performance_intelligence

        t_start = time.perf_counter()
        ttft_recorded: Optional[float] = None
        tokens_emitted = 0
        steps: list[dict[str, Any]] = []
        event_queue: asyncio.Queue = asyncio.Queue()

        def on_event(event_type: str, payload: dict[str, Any]):
            step_record = {
                "id": len(steps) + 1,
                "type": event_type,
                "phase": payload.get("phase", "process"),
                "label": payload.get("label", ""),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            steps.append(step_record)
            nonlocal event_queue
            event_queue.put_nowait({"type": "step", "step": step_record})

        def on_token(token: str):
            nonlocal ttft_recorded, tokens_emitted, event_queue
            if ttft_recorded is None:
                ttft_recorded = (time.perf_counter() - t_start) * 1000
            tokens_emitted += 1
            event_queue.put_nowait({"type": "token", "token": token})

        # Run the agent in a worker thread so the async event loop stays responsive
        async def run_agent_task():
            def execute():
                try:
                    is_test = is_automated_or_test_request(request)
                    caller_ctx = {
                        "source": "chat_automated_test" if is_test else "chat_interactive",
                        "is_human": not is_test,
                        "is_agent": is_test,
                        "is_test": is_test,
                        "client_host": request.client.host if request.client else "127.0.0.1",
                    }
                    decision, reply = router.route(user_id, augmented_prompt, on_event=on_event, caller_context=caller_ctx)
                    if reply is not None:
                        storage.save_turn(user_id, message, reply)
                        # For instant responses or short results, stream tokens so UI reflects immediately
                        if len(reply) < 600 and not reply.startswith("PDF CREATED"):
                            for chunk in reply.split(" "):
                                on_token(chunk + " ")
                        return reply

                    # Standard AI Path: Fast token streaming with lightweight model
                    on_event("step", {"phase": "agent", "label": "Generating response..."})
                    return stream_fast_chat(user_id, augmented_prompt, on_token=on_token)
                except Exception as exc:
                    err_msg = f"Execution error: {type(exc).__name__}: {str(exc)}"
                    on_token(err_msg)
                    return err_msg

            loop = asyncio.get_event_loop()
            res = await loop.run_in_executor(None, execute)
            return res

        agent_future = asyncio.create_task(run_agent_task())

        # Stream real-time progress steps and tokens while the agent executes with keepalive heartbeats
        last_ping = time.perf_counter()
        while not agent_future.done() or not event_queue.empty():
            while not event_queue.empty():
                evt = event_queue.get_nowait()
                yield f"data: {json.dumps(evt)}\n\n"
            now = time.perf_counter()
            if now - last_ping >= 2.5:
                yield ": keepalive\n\n"
                last_ping = now
            if not agent_future.done():
                await asyncio.sleep(0.05)

        # Flush any remaining events
        while not event_queue.empty():
            evt = event_queue.get_nowait()
            yield f"data: {json.dumps(evt)}\n\n"

        final_reply = await agent_future
        artifacts = extract_artifacts(user_id, final_reply)

        # Determine truthful execution status
        execution_status = "completed"
        content_lower = (final_reply or "").lower()
        if any(block_word in content_lower for block_word in [
            "not connected to omniact", "open connected apps", "not currently connected",
            "is not connected", "connection required", "cannot directly access",
            "do not have access to your account", "token expired", "unauthorized",
            "please configure your", "missing required permission", "permission required:"
        ]):
            execution_status = "blocked"
        elif any(appr_word in content_lower for appr_word in [
            "queued approval", "awaiting approval", "awaiting user approval",
            "please review and /approve", "proposal queued", "approval id:"
        ]):
            execution_status = "awaiting_approval"
        elif any(sim_word in content_lower for sim_word in [
            "simulated mock delivery", "simulated execution", "simulated mock id",
            "safe mock mode — no live external email sent", "delivery status:** `simulated`"
        ]):
            execution_status = "simulated"
        elif any(sent_word in content_lower for sent_word in [
            "real email dispatched", "actually sent", "delivery status:** `actually_sent`",
            "genuine gmail message id"
        ]):
            execution_status = "actually_sent"
        elif any(draft_word in content_lower for draft_word in [
            "draft ready", "saved as draft", "saved directly in your gmail drafts",
            "email draft prepared", "gmail draft created", "draft email preview"
        ]):
            execution_status = "draft_ready"
        elif any(sched_word in content_lower for sched_word in [
            "autonomous schedule registered", "registered autonomous scheduled", "scheduled email delivery"
        ]):
            execution_status = "scheduled"
        elif any(fail_word in content_lower for fail_word in [
            "execution error", "tool failed", "creation failed", "failed to read",
            "not sent:", "no action executed:", "no email sent:", "could not interpret",
            "schedule conflict detected", "failed to commit", "failed to open pull request",
            "security violation:", "deliverable verification failed", "deliverable verification error",
            "verification failed", "verification error", "mandatory verification failed",
            "content verification failed", "verification_failed", "email delivery failed",
            "delivery failed", "failed to deliver",
            "research failed", "research incomplete", "could not verify current information",
            "live search providers are currently unreachable", "verification unavailable",
            "web search unavailable", "unable to verify",
        ]):
            execution_status = "failed"
        elif any(part_word in content_lower for part_word in [
            "partially completed", "partially", "limited live coverage", "limited research coverage"
        ]):
            execution_status = "partially_completed"

        # Check if a Proof of Work record was generated in this turn
        pow_id = None
        pow_record = None
        pow_m = re.search(r'Proof of Work ID:\s*`([^`]+)`', final_reply or '')
        if pow_m:
            pow_id = pow_m.group(1).strip()
            try:
                import proof_of_work
                pow_record = proof_of_work.get_proof_of_work(pow_id)
            except Exception:
                pass

        # Record Telemetry Metrics for Performance Dashboard
        total_dur_ms = (time.perf_counter() - t_start) * 1000
        tps = (tokens_emitted / (total_dur_ms / 1000.0)) if total_dur_ms > 0 else 0.0
        try:
            performance_intelligence.record_metric(
                user_id=user_id,
                metric_type="request",
                identifier="/api/chat",
                duration_ms=total_dur_ms,
                status=execution_status if execution_status in ("completed", "success") else "error",
                tokens_count=tokens_emitted,
                tokens_per_sec=round(tps, 2),
                metadata={"ttft_ms": round(ttft_recorded, 2) if ttft_recorded else None}
            )
        except Exception:
            pass

        # Save assistant message to persistent db
        web_storage.add_chat_message(user_id, conv_id, "assistant", final_reply, steps=steps, artifacts=artifacts)

        # Yield final answer and completion event
        yield f"data: {json.dumps({'type': 'response', 'content': final_reply, 'steps': steps, 'artifacts': artifacts, 'execution_status': execution_status, 'proof_of_work': pow_record, 'proof_of_work_id': pow_id})}\n\n"
        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


# ---------------------------------------------------------------------------
# Tasks
# ---------------------------------------------------------------------------
@app.get("/api/tasks")
def get_tasks(status: str = Query("all", pattern="^(pending|completed|all)$")):
    tasks = storage.list_tasks(DEFAULT_USER, status)
    return {"tasks": tasks}


@app.post("/api/tasks")
def create_task(req: CreateTaskRequest):
    res = storage.add_task(DEFAULT_USER, req.title, req.due_text or "")
    if not res.get("saved"):
        raise HTTPException(status_code=400, detail=res.get("error", "Failed to save task"))
    return res


@app.post("/api/tasks/{task_id}/complete")
def mark_task_complete(task_id: int):
    res = storage.complete_task(DEFAULT_USER, task_id)
    return res


@app.delete("/api/tasks/{task_id}")
def delete_task_route(task_id: int):
    ok = web_storage.delete_task_db(DEFAULT_USER, task_id)
    return {"ok": ok, "task_id": task_id}


# ---------------------------------------------------------------------------
# Email & Gmail
# ---------------------------------------------------------------------------
@app.get("/api/emails")
def search_emails(q: str = Query("", max_length=200), limit: int = Query(10, ge=1, le=25)):
    try:
        res = gmail_find(query=q, limit=limit)
        return res
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Gmail API error: {str(exc)}")


@app.post("/api/emails/draft")
def draft_email_route(req: CreateEmailDraftRequest):
    try:
        res = gmail_create_draft(to=req.to, subject=req.subject, body=req.body)
        return res
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/emails/send")
def send_email_route(req: SendEmailRequest):
    try:
        # Validate attachment path if provided
        att = None
        if req.attachment_path:
            ws = user_workspace(DEFAULT_USER).resolve()
            p = (ws / req.attachment_path).resolve()
            if p.is_file() and p.is_relative_to(ws):
                att = str(p)
        res = gmail_send(to=req.to, subject=req.subject, body=req.body, attachment_path=att)
        return res
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# ---------------------------------------------------------------------------
# Calendar
# ---------------------------------------------------------------------------
@app.get("/api/calendar")
def get_calendar_events(limit: int = Query(10, ge=1, le=25)):
    try:
        res = calendar_list(limit=limit)
        return res
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Google Calendar API error: {str(exc)}")


@app.post("/api/calendar")
def create_event(req: CreateCalendarEventRequest):
    try:
        res = calendar_create(
            title=req.title,
            start_iso=req.start_iso,
            end_iso=req.end_iso,
            description=req.description or ""
        )
        return res
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# ---------------------------------------------------------------------------
# Files & Documents
# ---------------------------------------------------------------------------
SUPPORTED_UPLOAD_EXTENSIONS = {
    ".pdf", ".docx", ".pptx", ".xlsx", ".xls", ".csv", ".tsv",
    ".txt", ".md", ".markdown", ".png", ".jpg", ".jpeg", ".webp", ".gif"
}


@app.get("/api/files")
def list_workspace_files():
    user_id = DEFAULT_USER
    ws = user_workspace(user_id).resolve()
    files = []
    
    for item in ws.rglob("*"):
        if item.is_file() and not item.is_symlink() and item.is_relative_to(ws):
            rel = item.relative_to(ws).as_posix()
            if any(part.startswith(".") for part in item.parts):
                continue
            ext = item.suffix.lower()
            stat = item.stat()
            is_pdf = ext == ".pdf"
            is_docx = ext == ".docx"
            is_pptx = ext == ".pptx"
            is_xlsx = ext in (".xlsx", ".xls")
            is_csv = ext in (".csv", ".tsv")
            is_image = ext in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg")
            is_markdown = ext in (".md", ".markdown")

            file_type = "pdf" if is_pdf else (
                "docx" if is_docx else (
                    "pptx" if is_pptx else (
                        "xlsx" if is_xlsx else (
                            "csv" if is_csv else (
                                "image" if is_image else (
                                    "markdown" if is_markdown else "text"
                                )
                            )
                        )
                    )
                )
            )

            files.append({
                "name": item.name,
                "relative_path": rel,
                "extension": ext,
                "type": file_type,
                "size_bytes": stat.st_size,
                "size_formatted": format_bytes(stat.st_size),
                "mtime": stat.st_mtime,
                "mtime_formatted": datetime.fromtimestamp(stat.st_mtime, timezone.utc).strftime("%b %d, %Y %H:%M"),
                "is_pdf": is_pdf,
                "is_docx": is_docx,
                "is_pptx": is_pptx,
                "is_xlsx": is_xlsx,
                "is_csv": is_csv,
                "is_image": is_image,
                "is_markdown": is_markdown,
                "download_url": f"/api/files/download?path={urllib.parse.quote(rel)}",
                "preview_url": f"/api/files/preview?path={urllib.parse.quote(rel)}",
            })
            
    files.sort(key=lambda x: x["mtime"], reverse=True)
    return {"files": files, "workspace_root": str(ws)}


@app.post("/api/files/upload")
async def upload_workspace_files(
    files: List[UploadFile] = File(...),
    project_id: Optional[str] = Form(None)
):
    user_id = DEFAULT_USER
    ws = user_workspace(user_id).resolve()
    uploads_dir = ws / "uploads"
    uploads_dir.mkdir(parents=True, exist_ok=True)

    uploaded_results = []
    
    for upload in files:
        if not upload.filename:
            continue
        
        # Sanitize filename
        raw_name = Path(upload.filename).name
        clean_stem = re.sub(r'[^A-Za-z0-9_.-]', '_', Path(raw_name).stem).strip('._') or "document"
        clean_ext = Path(raw_name).suffix.lower()
        
        if clean_ext not in SUPPORTED_UPLOAD_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file format '{clean_ext}'. Supported: PDF, DOCX, PPTX, XLSX, CSV, TXT, MD, images."
            )
            
        safe_filename = f"{clean_stem}{clean_ext}"
        target_path = uploads_dir / safe_filename
        
        counter = 1
        while target_path.exists():
            target_path = uploads_dir / f"{clean_stem}_{counter}{clean_ext}"
            counter += 1
            
        # Write content with size limit check (25MB)
        bytes_written = 0
        max_bytes = 25 * 1024 * 1024
        with open(target_path, "wb") as buffer:
            while chunk := await upload.read(1024 * 64):
                bytes_written += len(chunk)
                if bytes_written > max_bytes:
                    buffer.close()
                    target_path.unlink(missing_ok=True)
                    raise HTTPException(status_code=400, detail=f"File '{safe_filename}' exceeds 25MB limit.")
                buffer.write(chunk)
                
        rel_path = target_path.relative_to(ws).as_posix()
        stat = target_path.stat()
        
        # Ingest into local vector RAG
        rag_info = {"ok": False, "chunks": 0}
        try:
            rag_info = rag_engine.ingest_document(user_id, rel_path, project_id=project_id)
        except Exception as exc:
            rag_info = {"ok": False, "error": str(exc)}
            
        uploaded_results.append({
            "name": target_path.name,
            "relative_path": rel_path,
            "extension": clean_ext,
            "size_bytes": stat.st_size,
            "size_formatted": format_bytes(stat.st_size),
            "download_url": f"/api/files/download?path={urllib.parse.quote(rel_path)}",
            "preview_url": f"/api/files/preview?path={urllib.parse.quote(rel_path)}",
            "indexed": rag_info.get("ok", False),
            "chunks_count": rag_info.get("chunks", 0),
            "project_id": project_id,
        })
        
    return {"uploaded": uploaded_results, "count": len(uploaded_results)}


@app.api_route("/api/files/download", methods=["GET", "HEAD"])
def download_workspace_file(path: str = Query(...)):
    user_id = DEFAULT_USER
    ws = user_workspace(user_id).resolve()
    target = (ws / path).resolve()
    
    if not target.is_relative_to(ws) or not target.is_file():
        raise HTTPException(status_code=404, detail="File not found or outside workspace boundary")
    
    mime_type, _ = mimetypes.guess_type(str(target))
    return FileResponse(
        path=str(target),
        filename=target.name,
        media_type=mime_type or "application/octet-stream",
    )


@app.api_route("/api/files/preview", methods=["GET", "HEAD"])
def preview_workspace_file(path: str = Query(...)):
    user_id = DEFAULT_USER
    ws = user_workspace(user_id).resolve()
    target = (ws / path).resolve()

    if not target.is_relative_to(ws) or not target.is_file():
        raise HTTPException(status_code=404, detail="File not found")

    ext = target.suffix.lower()
    stat = target.stat()

    # 1. PDF files
    if ext == ".pdf":
        return FileResponse(path=str(target), media_type="application/pdf", filename=target.name)

    # 2. Images
    if ext in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"):
        mime_type, _ = mimetypes.guess_type(str(target))
        return FileResponse(path=str(target), media_type=mime_type or "image/png", filename=target.name)

    # 3. PowerPoint presentations
    if ext == ".pptx":
        try:
            pptx_info = document_engine.read_pptx_content(str(target))
            return {
                "name": target.name,
                "relative_path": path,
                "extension": ext,
                "size_formatted": format_bytes(stat.st_size),
                "type": "pptx",
                "slide_count": pptx_info.get("slide_count", 0),
                "slides": pptx_info.get("slides", []),
                "content": pptx_info.get("content", ""),
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Could not parse PowerPoint file: {str(exc)}")

    # 4. Excel spreadsheets
    if ext in (".xlsx", ".xls"):
        try:
            xlsx_info = document_engine.read_xlsx_content(str(target))
            return {
                "name": target.name,
                "relative_path": path,
                "extension": ext,
                "size_formatted": format_bytes(stat.st_size),
                "type": "xlsx",
                "sheet_count": xlsx_info.get("sheet_count", 0),
                "sheets": xlsx_info.get("sheets", []),
                "content": xlsx_info.get("content", ""),
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Could not parse Excel file: {str(exc)}")

    # 5. CSV / TSV datasets
    if ext in (".csv", ".tsv"):
        try:
            csv_info = document_engine.read_csv_content(str(target))
            return {
                "name": target.name,
                "relative_path": path,
                "extension": ext,
                "size_formatted": format_bytes(stat.st_size),
                "type": "csv",
                "row_count": csv_info.get("row_count", 0),
                "headers": csv_info.get("headers", []),
                "sample_rows": csv_info.get("sample_rows", []),
                "content": csv_info.get("content", ""),
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Could not parse CSV file: {str(exc)}")

    # 6. DOCX documents
    if ext == ".docx":
        try:
            docx_info = document_engine.read_docx_content(str(target))
            return {
                "name": target.name,
                "relative_path": path,
                "extension": ext,
                "size_formatted": format_bytes(stat.st_size),
                "type": "docx",
                "content": docx_info.get("content", ""),
                "word_count": docx_info.get("word_count", 0),
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Could not parse DOCX file: {str(exc)}")

    # 7. Text, Markdown, Python, JSON, code
    if ext in (".md", ".markdown", ".txt", ".py", ".json", ".html", ".css", ".yaml", ".yml"):
        if stat.st_size > 200_000:
            raise HTTPException(status_code=400, detail="File too large for live preview")
        try:
            content = target.read_text(encoding="utf-8")
            return {
                "name": target.name,
                "relative_path": path,
                "extension": ext,
                "type": "text",
                "size_formatted": format_bytes(stat.st_size),
                "content": content,
            }
        except UnicodeDecodeError:
            raise HTTPException(status_code=400, detail="Binary or non-UTF8 content")

    return {"name": target.name, "message": "Binary file preview not available", "download_url": f"/api/files/download?path={urllib.parse.quote(path)}"}


# ---------------------------------------------------------------------------
# AI Memory
# ---------------------------------------------------------------------------
@app.get("/api/memory")
def get_memory(q: str = Query("")):
    memories = ecosystem_core.recall(DEFAULT_USER, q)
    return {"memories": memories}


@app.post("/api/memory")
def remember_memory(req: MemoryRequest):
    res = ecosystem_core.remember(DEFAULT_USER, req.key, req.value)
    if not res.get("ok"):
        raise HTTPException(status_code=400, detail=res.get("error", "Could not save memory"))
    return res


@app.delete("/api/memory/{key}")
def forget_memory(key: str):
    res = ecosystem_core.forget(DEFAULT_USER, key)
    return res


# ---------------------------------------------------------------------------
# Action Approvals
# ---------------------------------------------------------------------------
@app.get("/api/approvals")
def get_pending_approvals():
    approvals = ecosystem_core.list_pending(DEFAULT_USER)
    return {"approvals": approvals}


@app.post("/api/approvals/{approval_id}/approve")
def approve_action(approval_id: str, request: Request):
    is_test_runner = is_automated_or_test_request(request)
    caller_ctx = {
        "source": "web_ui_automated_test" if is_test_runner else "web_ui",
        "is_human": not is_test_runner,
        "is_agent": is_test_runner,
        "is_test": is_test_runner,
        "approval_mode": "automated_simulated" if is_test_runner else "verified_human",
        "client_host": request.client.host if request.client else "127.0.0.1",
    }
    res = ecosystem_core.execute_approved(DEFAULT_USER, approval_id, ecosystem_actions.execute, caller_context=caller_ctx)
    return res


@app.post("/api/approvals/{approval_id}/reject")
def reject_action_route(approval_id: str):
    ok = ecosystem_core.reject_action(DEFAULT_USER, approval_id)
    return {"ok": ok, "approval_id": approval_id}


# ---------------------------------------------------------------------------
# Autonomous Live Execution (Security Center)
# ---------------------------------------------------------------------------
class AutonomousLiveModeRequest(BaseModel):
    enabled: bool


@app.get("/api/security/autonomous-live-mode")
def get_autonomous_live_mode_route():
    """Retrieve Autonomous Live Execution status, connected account, and prerequisites."""
    return ecosystem_core.get_autonomous_live_mode_status(DEFAULT_USER)


@app.post("/api/security/autonomous-live-mode")
def set_autonomous_live_mode_route(req: AutonomousLiveModeRequest, request: Request):
    """Toggle Autonomous Live Execution mode after validating session and prerequisites."""
    is_auto = is_automated_or_test_request(request)
    if is_auto:
        logger.warning("FORCED SAFE MOCK ISOLATION: Automated test runner or browser driver attempted to toggle live mode.")
    return ecosystem_core.set_autonomous_live_mode(DEFAULT_USER, req.enabled, allow_env_mutation=not is_auto)


# ---------------------------------------------------------------------------
# Research & Web Tools
# ---------------------------------------------------------------------------
@app.post("/api/research/search")
def search_web_route(req: WebSearchRequest):
    try:
        import universal_web_researcher as uwr
        report = uwr.execute_universal_web_research(req.query, max_results=8)
        return {
            "query": req.query,
            "state": report.state.value,
            "results": [s.to_dict() for s in report.sources],
            "executive_summary": report.executive_summary,
            "disclosure": report.disclosure_notes,
        }
    except Exception as exc:
        return {"query": req.query, "state": "FAILED", "results": [], "error": str(exc)}


@app.post("/api/research/browse")
def browse_page_route(req: BrowserReadRequest):
    try:
        from ecosystem_browser import browser_session
        res = browser_session(req.url)
        return res
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# ---------------------------------------------------------------------------
# Autonomous Persistent Scheduler & Reminders
# ---------------------------------------------------------------------------
@app.get("/api/scheduler/status")
def get_scheduler_status_route():
    return scheduler_core.get_status()


@app.get("/api/scheduler/jobs")
def list_jobs_route(status: str = Query("all", pattern="^(all|active|paused)$")):
    jobs = scheduler_core.list_jobs(DEFAULT_USER, status_filter=status)
    return {"jobs": jobs}


@app.post("/api/scheduler/jobs")
def create_job_route(req: CreateJobRequest):
    try:
        job = scheduler_core.create_job(
            user_id=DEFAULT_USER,
            title=req.title,
            job_type=req.job_type,
            schedule_type=req.schedule_type,
            run_at_iso=req.run_at_iso,
            time_of_day=req.time_of_day,
            day_of_week=req.day_of_week,
            interval_seconds=req.interval_seconds,
            timezone_name=req.timezone_name or "Asia/Kolkata",
            payload=req.payload or {},
            recovery_policy=req.recovery_policy or "coalesce",
        )
        return {"ok": True, "job": job}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/scheduler/jobs/{job_id}")
def get_job_route(job_id: str):
    job = scheduler_core.get_job(job_id)
    if not job or job.get("user_id") != DEFAULT_USER:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"job": job}


@app.post("/api/scheduler/jobs/{job_id}/pause")
def pause_job_route(job_id: str):
    ok = scheduler_core.pause_job(DEFAULT_USER, job_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Job not found or could not be paused")
    return {"ok": True, "job_id": job_id, "action": "paused"}


@app.post("/api/scheduler/jobs/{job_id}/resume")
def resume_job_route(job_id: str):
    ok = scheduler_core.resume_job(DEFAULT_USER, job_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Job not found or could not be resumed")
    return {"ok": True, "job_id": job_id, "action": "resumed"}


@app.delete("/api/scheduler/jobs/{job_id}")
def delete_job_route(job_id: str):
    ok = scheduler_core.delete_job(DEFAULT_USER, job_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"ok": True, "job_id": job_id, "action": "deleted"}


@app.post("/api/scheduler/jobs/{job_id}/run")
def run_job_now_route(job_id: str):
    try:
        res = scheduler_core.run_job_now(DEFAULT_USER, job_id)
        return res
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/scheduler/executions")
def list_executions_route(job_id: Optional[str] = Query(None), limit: int = Query(50, ge=1, le=100)):
    executions = scheduler_core.list_executions(DEFAULT_USER, job_id=job_id, limit=limit)
    return {"executions": executions}


# ---------------------------------------------------------------------------
# Project Knowledge & Semantic Local RAG
# ---------------------------------------------------------------------------
class AddDocumentToProjectRequest(BaseModel):
    doc_id: str


@app.get("/api/knowledge/projects")
def list_knowledge_projects_route():
    projects = knowledge_projects.list_projects(DEFAULT_USER)
    return {"projects": projects}


@app.post("/api/knowledge/projects")
def create_knowledge_project_route(req: CreateProjectRequest):
    proj = knowledge_projects.create_project(DEFAULT_USER, req.name, req.description or "")
    return {"ok": True, "project": proj}


@app.get("/api/knowledge/projects/{project_id}")
def get_knowledge_project_details_route(project_id: str):
    proj = knowledge_projects.get_project_details(DEFAULT_USER, project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Knowledge project not found")
    return {"project": proj}


@app.delete("/api/knowledge/projects/{project_id}")
def delete_knowledge_project_route(project_id: str):
    ok = knowledge_projects.delete_project(DEFAULT_USER, project_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Knowledge project not found")
    return {"ok": True, "project_id": project_id}


@app.post("/api/knowledge/projects/{project_id}/documents")
def add_doc_to_project_route(project_id: str, req: AddDocumentToProjectRequest):
    ok = knowledge_projects.add_document_to_project(DEFAULT_USER, project_id, req.doc_id)
    if not ok:
        raise HTTPException(status_code=400, detail="Could not link document to project")
    return {"ok": True, "project_id": project_id, "doc_id": req.doc_id}


@app.delete("/api/knowledge/projects/{project_id}/documents/{doc_id}")
def remove_doc_from_project_route(project_id: str, doc_id: str):
    ok = knowledge_projects.remove_document_from_project(DEFAULT_USER, project_id, doc_id)
    return {"ok": ok, "project_id": project_id, "doc_id": doc_id}


@app.get("/api/knowledge/documents")
def list_knowledge_documents_route(project_id: Optional[str] = Query(None)):
    docs = rag_engine.list_indexed_documents(DEFAULT_USER, project_id=project_id)
    return {"documents": docs}


@app.delete("/api/knowledge/documents/{doc_id}")
def delete_knowledge_document_route(doc_id: str):
    ok = rag_engine.delete_document_index(DEFAULT_USER, doc_id)
    return {"ok": ok, "doc_id": doc_id}


@app.post("/api/knowledge/query")
def query_knowledge_route(req: KnowledgeQueryRequest):
    try:
        res = rag_engine.answer_with_grounded_rag(
            DEFAULT_USER,
            query=req.query,
            project_id=req.project_id or None,
            top_k=req.top_k or 4,
        )
        return res
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# ---------------------------------------------------------------------------
# Voice & Multimodal Endpoints (Milestone 3)
# ---------------------------------------------------------------------------
@app.get("/api/voice/voices")
def get_voice_list():
    """List available voices for speech synthesis."""
    voices = voice_engine.get_available_voices()
    return {"voices": voices}


@app.post("/api/voice/transcribe")
async def transcribe_audio_route(
    audio_file: UploadFile = File(...),
    language: Optional[str] = Form(None)
):
    """Transcribe speech audio into text using local faster-whisper.

    Supports English, Tamil, and Tanglish.
    """
    try:
        content = await audio_file.read()
        if not content:
            raise HTTPException(status_code=400, detail="Empty audio file provided.")
        res = voice_engine.transcribe_audio(content, language=language)
        return res
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/voice/speak")
def speak_text_route(req: SpeakRequest):
    """Synthesize text into natural WAV audio stream using macOS native speech."""
    try:
        res = voice_engine.synthesize_speech(req.text, voice=req.voice, rate_wpm=req.speed)
        if not res.get("ok"):
            raise HTTPException(status_code=500, detail=res.get("error", "TTS failed"))
        audio_bytes = res.get("audio_bytes", b"")
        return Response(
            content=audio_bytes,
            media_type="audio/wav",
            headers={"Content-Disposition": "inline; filename=\"speech.wav\""}
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/vision/analyze")
async def analyze_vision_route(
    image_file: Optional[UploadFile] = File(None),
    path: Optional[str] = Form(None),
    prompt: Optional[str] = Form(None),
    mode: Optional[str] = Form("general")
):
    """Analyze image/screenshot using local vision model (moondream) with injection defense."""
    try:
        if image_file:
            img_bytes = await image_file.read()
            res = vision_engine.analyze_image(img_bytes, prompt=prompt, mode=mode or "general")
            return res
        elif path:
            ws = user_workspace(DEFAULT_USER).resolve()
            target = (ws / path).resolve()
            if not target.is_relative_to(ws) or not target.is_file():
                raise HTTPException(status_code=404, detail="Image file not found in workspace.")
            res = vision_engine.analyze_image(str(target), prompt=prompt, mode=mode or "general")
            return res
        else:
            raise HTTPException(status_code=400, detail="Either image_file or path must be supplied.")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/ocr/scan")
async def scan_ocr_route(
    file: Optional[UploadFile] = File(None),
    path: Optional[str] = Form(None)
):
    """Perform local OCR on scanned PDF or image, outputting grounded page extractions."""
    try:
        if file:
            content = await file.read()
            suffix = Path(file.filename or "doc.png").suffix or ".png"
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tf:
                tf.write(content)
                temp_path = tf.name
            try:
                res = ocr_engine.ocr_document_or_image(temp_path)
                return res
            finally:
                if os.path.exists(temp_path):
                    os.remove(temp_path)
        elif path:
            ws = user_workspace(DEFAULT_USER).resolve()
            target = (ws / path).resolve()
            if not target.is_relative_to(ws) or not target.is_file():
                raise HTTPException(status_code=404, detail="Document file not found in workspace.")
            res = ocr_engine.ocr_document_or_image(str(target))
            return res
        else:
            raise HTTPException(status_code=400, detail="Either file or path must be supplied.")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# ---------------------------------------------------------------------------
# Connected Applications & Universal Connectors (Milestone 4)
# ---------------------------------------------------------------------------
@app.get("/api/connectors")
def list_connectors_route():
    """List all registered third-party application connectors with live connection status."""
    statuses = registry.get_all_statuses()
    return {"ok": True, "connectors": statuses, "count": len(statuses)}


@app.get("/api/connectors/audit")
def get_connector_audit_route(provider: Optional[str] = Query(None), limit: int = Query(50)):
    """Retrieve audit logs of connector activities."""
    return {"logs": get_audit_logs(DEFAULT_USER, provider=provider, limit=limit)}


@app.get("/api/connectors/{provider_id}")
def get_connector_detail_route(provider_id: str):
    conn = registry.get_connector(provider_id)
    if not conn:
        raise HTTPException(status_code=404, detail=f"Connector '{provider_id}' not found.")
    return {"connector": conn.get_status().model_dump()}


@app.get("/api/connectors/google/oauth_status")
def google_oauth_status_route():
    """Inspect Google OAuth client, token, granted scopes, and prerequisites."""
    return ecosystem_google.get_google_oauth_status()


class GoogleAuthorizeRequest(BaseModel):
    open_browser: bool = True
    timeout_seconds: int = 180


@app.post("/api/connectors/google/authorize")
async def google_authorize_route(req: GoogleAuthorizeRequest = GoogleAuthorizeRequest()):
    """Execute loopback Desktop OAuth consent flow requesting combined scopes with transactional rollback."""
    import asyncio
    try:
        res = await asyncio.to_thread(
            ecosystem_google.reauthorize_google_workspace,
            open_browser=req.open_browser,
            timeout_seconds=req.timeout_seconds,
        )
        return res
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/connectors/{provider_id}/connect")
async def connect_connector_route(provider_id: str, req: ConnectorConnectRequest):
    """Authenticate and connect a third-party application."""
    conn = registry.get_connector(provider_id)
    if not conn:
        raise HTTPException(status_code=404, detail=f"Connector '{provider_id}' not found.")

    if provider_id == "github":
        if not req.token:
            raise HTTPException(status_code=400, detail="GitHub Personal Access Token is required.")
        res = conn.connect_with_token(req.token, username=req.username)
        if not res.get("ok"):
            raise HTTPException(status_code=400, detail=res.get("error", "GitHub validation failed."))
        return res
    elif provider_id == "notion":
        if not req.token:
            raise HTTPException(status_code=400, detail="Notion Integration Token is required.")
        res = conn.connect_with_token(req.token)
        if not res.get("ok"):
            raise HTTPException(status_code=400, detail=res.get("error", "Notion validation failed."))
        return res
    elif provider_id == "slack":
        if not req.token:
            raise HTTPException(status_code=400, detail="Slack Bot User Token is required.")
        res = conn.connect_with_token(req.token)
        if not res.get("ok"):
            raise HTTPException(status_code=400, detail=res.get("error", "Slack validation failed."))
        return res
    elif provider_id == "mcp":
        server_name = req.server_name or "reference-mcp"
        transport = req.transport or ("stdio" if req.command else "http")
        if transport == "stdio":
            cmd = req.command or "python3"
            res = conn.register_server(
                server_name,
                transport="stdio",
                command=cmd,
                args=req.args or [],
                allowed_tools=req.allowed_tools or [],
                user_id=DEFAULT_USER,
            )
            return res
        else:
            if not req.url:
                raise HTTPException(status_code=400, detail="url is required for remote MCP connection.")
            res = conn.register_server(
                server_name,
                transport="http",
                url=req.url,
                allowed_tools=req.allowed_tools or [],
                user_id=DEFAULT_USER,
            )
            return res
    elif provider_id in ("google_drive", "google_docs", "google_sheets", "gmail", "google_calendar"):
        if req.token:
            res = conn.connect_with_token(req.token)
            return res
        # Trigger Google OAuth loopback flow
        import asyncio
        try:
            res = await asyncio.to_thread(ecosystem_google.reauthorize_google_workspace, open_browser=True)
            return res
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc))
    else:
        raise HTTPException(status_code=400, detail=f"Connect flow for '{provider_id}' not supported.")


@app.post("/api/connectors/{provider_id}/test")
def test_connector_route(provider_id: str):
    """Test live connectivity for an authorized provider."""
    conn = registry.get_connector(provider_id)
    if not conn:
        raise HTTPException(status_code=404, detail=f"Connector '{provider_id}' not found.")
    return conn.test_connection()


@app.post("/api/connectors/{provider_id}/disconnect")
def disconnect_connector_route(provider_id: str):
    """Safely revoke or disconnect an application."""
    conn = registry.get_connector(provider_id)
    if not conn:
        raise HTTPException(status_code=404, detail=f"Connector '{provider_id}' not found.")
    ok = conn.disconnect()
    log_connector_action(DEFAULT_USER, provider_id, "disconnect", status="success")
    return {"ok": ok, "provider": provider_id}


# ---------------------------------------------------------------------------
# Milestone 5: Advanced Autonomous Intelligence & Enterprise Workspace Routes
# ---------------------------------------------------------------------------

# 1. Proof of Work (Feature 4)
@app.get("/api/pow")
def get_proof_of_work_records_route(provider: Optional[str] = Query(None), limit: int = Query(50)):
    records = proof_of_work.get_proof_of_work_records(DEFAULT_USER, limit=limit, provider=provider)
    return {"ok": True, "records": records, "count": len(records)}


@app.get("/api/pow/{action_id}")
def get_proof_of_work_detail_route(action_id: str):
    rec = proof_of_work.get_proof_of_work(action_id)
    if not rec:
        raise HTTPException(status_code=404, detail=f"Proof of Work record '{action_id}' not found.")
    return {"ok": True, "record": rec}


# 2. Safe Action Preview & Undo (Feature 6)
class ProposalResolutionRequest(BaseModel):
    action: Optional[str] = "approve"


@app.get("/api/actions/proposals")
def list_action_proposals_route(status: Optional[str] = Query(None), limit: int = Query(50)):
    proposals = action_undo_engine.list_proposals(DEFAULT_USER, status_filter=status, limit=limit)
    return {"ok": True, "proposals": proposals, "count": len(proposals)}


@app.post("/api/actions/proposals/{proposal_id}/approve")
def approve_proposal_route(proposal_id: str):
    res = action_undo_engine.resolve_proposal(proposal_id, "approved")
    return res


@app.post("/api/actions/proposals/{proposal_id}/reject")
def reject_proposal_route(proposal_id: str):
    res = action_undo_engine.resolve_proposal(proposal_id, "rejected")
    return res


@app.post("/api/actions/undo/{proposal_id}")
def undo_action_route(proposal_id: str):
    res = action_undo_engine.undo_action(proposal_id)
    if not res.get("ok"):
        raise HTTPException(status_code=400, detail=res.get("error", "Undo failed."))
    return res


# 3. Workflow Time Machine (Feature 5)
class WorkflowBranchRequest(BaseModel):
    from_step_index: int
    new_title: str


@app.get("/api/workflows/history")
def get_workflow_runs_route(limit: int = Query(50)):
    runs = workflow_time_machine.get_workflow_runs(DEFAULT_USER, limit=limit)
    return {"ok": True, "runs": runs, "count": len(runs)}


@app.get("/api/workflows/{run_id}/checkpoints")
def get_workflow_checkpoints_route(run_id: str):
    checkpoints = workflow_time_machine.get_workflow_checkpoints(run_id)
    return {"ok": True, "run_id": run_id, "checkpoints": checkpoints}


@app.post("/api/workflows/{run_id}/resume")
def resume_workflow_route(run_id: str):
    res = workflow_time_machine.resume_workflow(run_id)
    if not res.get("ok"):
        raise HTTPException(status_code=400, detail=res.get("error", "Resume failed."))
    return res


@app.post("/api/workflows/{run_id}/branch")
def branch_workflow_route(run_id: str, req: WorkflowBranchRequest):
    res = workflow_time_machine.branch_workflow(run_id, req.from_step_index, req.new_title)
    if not res.get("ok"):
        raise HTTPException(status_code=400, detail=res.get("error", "Branch failed."))
    return res


# 4. Interactive AI-Generated Outputs (Feature 2)
class InteractiveExportRequest(BaseModel):
    output_type: str
    data: Dict[str, Any]
    filename: Optional[str] = None


@app.post("/api/interactive/validate")
def validate_interactive_output_route(req: InteractiveExportRequest):
    return interactive_outputs.validate_interactive_output(req.output_type, req.data)


@app.post("/api/interactive/export/xlsx")
def export_interactive_xlsx_route(req: InteractiveExportRequest):
    res = interactive_outputs.export_interactive_output_to_xlsx(DEFAULT_USER, req.output_type, req.data, req.filename)
    if not res.get("ok"):
        raise HTTPException(status_code=400, detail=res.get("error", "XLSX Export failed."))
    return res


@app.post("/api/interactive/export/pdf")
def export_interactive_pdf_route(req: InteractiveExportRequest):
    res = interactive_outputs.export_interactive_output_to_pdf(DEFAULT_USER, req.output_type, req.data, req.filename)
    if not res.get("ok"):
        raise HTTPException(status_code=400, detail=res.get("error", "PDF Export failed."))
    return res


# 5. Unified Project Workspace (Feature 3)
class ProjectLinkRequest(BaseModel):
    item_type: str
    item_id: str
    metadata: Optional[Dict[str, Any]] = None


class ProjectMemoryRequest(BaseModel):
    key: str
    value: Any


class ProjectQueryRequest(BaseModel):
    query: str
    top_k: Optional[int] = 4


@app.get("/api/workspace/projects/{project_id}/unified")
def get_unified_project_route(project_id: str):
    p = project_workspace.get_unified_project_workspace(DEFAULT_USER, project_id)
    if not p:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found.")
    return {"ok": True, "project": p}


@app.post("/api/workspace/projects/{project_id}/link")
def link_project_item_route(project_id: str, req: ProjectLinkRequest):
    try:
        res = project_workspace.link_item_to_project(DEFAULT_USER, project_id, req.item_type, req.item_id, req.metadata)
        return res
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/workspace/projects/{project_id}/memory")
def set_project_memory_route(project_id: str, req: ProjectMemoryRequest):
    try:
        res = project_workspace.set_project_memory(DEFAULT_USER, project_id, req.key, req.value)
        return res
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/workspace/projects/{project_id}/query")
def query_project_workspace_route(project_id: str, req: ProjectQueryRequest):
    res = project_workspace.query_project_context(DEFAULT_USER, project_id, req.query, top_k=req.top_k or 4)
    return res


# 6. Proactive Intelligence (Feature 1)
class SnoozeRequest(BaseModel):
    hours: Optional[int] = 4


@app.get("/api/proactive/recommendations")
def get_proactive_recommendations_route(limit: int = Query(20)):
    recs = proactive_intelligence.analyze_proactive_insights(DEFAULT_USER)
    return {"ok": True, "recommendations": recs[:limit], "count": len(recs[:limit])}


@app.get("/api/proactive/briefing")
def get_daily_briefing_route():
    briefing = proactive_intelligence.generate_daily_briefing(DEFAULT_USER)
    return briefing


@app.post("/api/proactive/recommendations/{rec_id}/dismiss")
def dismiss_recommendation_route(rec_id: str):
    ok = proactive_intelligence.dismiss_recommendation(rec_id)
    return {"ok": ok, "id": rec_id}


@app.post("/api/proactive/recommendations/{rec_id}/snooze")
def snooze_recommendation_route(rec_id: str, req: SnoozeRequest):
    ok = proactive_intelligence.snooze_recommendation(rec_id, hours=req.hours or 4)
    return {"ok": ok, "id": rec_id}


# 7. AI Developer Mode (Feature 7)
class DevInspectRequest(BaseModel):
    repo_path: str
    max_depth: Optional[int] = 3


class DevSearchRequest(BaseModel):
    repo_path: str
    query: str
    extensions: Optional[List[str]] = None


class DevPatchRequest(BaseModel):
    file_path: str
    new_content: str
    summary: str


class DevTestRequest(BaseModel):
    repo_path: str
    command: Optional[str] = None
    timeout_seconds: Optional[int] = 30


class DevPreparePrRequest(BaseModel):
    repo_path: str
    branch_name: Optional[str] = None
    title: str
    body: Optional[str] = ""
    base_branch: Optional[str] = "main"


@app.post("/api/dev/inspect")
def dev_inspect_route(req: DevInspectRequest):
    res = developer_mode.inspect_repository_structure(req.repo_path, max_depth=req.max_depth or 3)
    if not res.get("ok"):
        raise HTTPException(status_code=400, detail=res.get("error", "Inspection failed."))
    return res


@app.post("/api/dev/search")
def dev_search_route(req: DevSearchRequest):
    res = developer_mode.search_codebase(req.repo_path, req.query, file_extensions=req.extensions)
    if not res.get("ok"):
        raise HTTPException(status_code=400, detail=res.get("error", "Search failed."))
    return res


@app.post("/api/dev/propose_patch")
def dev_propose_patch_route(req: DevPatchRequest):
    res = developer_mode.propose_code_patch(DEFAULT_USER, req.file_path, req.new_content, req.summary)
    return res


@app.post("/api/dev/run_tests")
def dev_run_tests_route(req: DevTestRequest):
    res = developer_mode.execute_test_suite(req.repo_path, test_command=req.command, timeout_seconds=req.timeout_seconds or 30)
    return res


@app.post("/api/dev/prepare_pr")
def dev_prepare_pr_route(req: DevPreparePrRequest):
    res = developer_mode.prepare_github_pr_on_isolated_branch(
        req.repo_path,
        branch_name=req.branch_name,
        pr_title=req.title,
        pr_body=req.body or "",
        base_branch=req.base_branch or "main",
    )
    return res


# 8. Workflow Studio (Feature 8)
class WorkflowStudioSaveRequest(BaseModel):
    title: str
    description: Optional[str] = ""
    trigger_type: Optional[str] = "manual"
    trigger_config: Optional[Dict[str, Any]] = None
    nodes: List[Dict[str, Any]]
    variables: Optional[List[str]] = None


class WorkflowStudioExecuteRequest(BaseModel):
    inputs: Optional[Dict[str, Any]] = None


@app.get("/api/studio/templates")
def list_studio_templates_route():
    tmpls = workflow_studio.list_templates(DEFAULT_USER)
    return {"ok": True, "templates": tmpls, "count": len(tmpls)}


@app.post("/api/studio/templates")
def save_studio_template_route(req: WorkflowStudioSaveRequest):
    try:
        tmpl_schema = workflow_studio.WorkflowTemplateSchema(
            title=req.title,
            description=req.description,
            trigger_type=req.trigger_type or "manual",
            trigger_config=req.trigger_config or {},
            nodes=req.nodes,
            variables=req.variables or [],
        )
        res = workflow_studio.save_template(DEFAULT_USER, tmpl_schema)
        return res
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/studio/templates/{template_id}")
def get_studio_template_route(template_id: str):
    tmpl = workflow_studio.get_template(template_id)
    if not tmpl:
        raise HTTPException(status_code=404, detail=f"Template '{template_id}' not found.")
    return {"ok": True, "template": tmpl}


@app.delete("/api/studio/templates/{template_id}")
def delete_studio_template_route(template_id: str):
    ok = workflow_studio.delete_template(template_id)
    return {"ok": ok, "template_id": template_id}


@app.post("/api/studio/templates/{template_id}/execute")
def execute_studio_template_route(template_id: str, req: WorkflowStudioExecuteRequest):
    res = workflow_studio.execute_workflow_template(DEFAULT_USER, template_id, runtime_inputs=req.inputs)
    if not res.get("ok"):
        raise HTTPException(status_code=400, detail=res.get("error", "Template execution failed."))
    return res


class WorkflowStudioResumeRequest(BaseModel):
    approved: bool = True


@app.post("/api/studio/workflows/{run_id}/resume")
def resume_studio_workflow_route(run_id: str, req: WorkflowStudioResumeRequest):
    res = workflow_studio.resume_workflow_run(DEFAULT_USER, run_id, approved=req.approved)
    if not res.get("ok"):
        raise HTTPException(status_code=400, detail=res.get("error", "Workflow resume failed."))
    return res


# 9. Performance Intelligence (Feature 10)
@app.get("/api/performance/summary")
def get_performance_summary_route():
    summary = performance_intelligence.get_performance_summary(DEFAULT_USER)
    return summary


@app.get("/api/performance/export")
def export_performance_route():
    bundle = performance_intelligence.export_performance_diagnostics(DEFAULT_USER)
    return bundle


# 10. Team Collaboration (Feature 9)
@app.get("/api/team/status")
def get_team_status_route():
    return team_collaboration.get_collaboration_status()


@app.get("/api/team/projects/{project_id}/members")
def get_project_members_route(project_id: str):
    members = team_collaboration.get_project_members(project_id)
    return {"ok": True, "project_id": project_id, "members": members}


# ---------------------------------------------------------------------------
# SPA Static Hosting (if frontend/dist exists)
# ---------------------------------------------------------------------------
dist_dir = Path(__file__).parent / "frontend" / "dist"
if dist_dir.is_dir():
    from fastapi.staticfiles import StaticFiles

    app.mount("/assets", StaticFiles(directory=str(dist_dir / "assets")), name="assets")

    @app.api_route("/{full_path:path}", methods=["GET", "HEAD"])
    def serve_spa(full_path: str):
        if full_path.startswith("api/") or full_path == "api":
            raise HTTPException(status_code=404, detail="API route not found")
        target_file = dist_dir / full_path
        if target_file.is_file():
            return FileResponse(target_file)
        return FileResponse(dist_dir / "index.html")

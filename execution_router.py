"""OMNIACT — Intelligent Multi-Path Execution Router.

Provides ultra-fast execution by classifying requests into three performance tiers:
1. FAST PATH (<100ms - 1s): Deterministic execution without neural model inference.
   - Explicit email sending ("Send email to X with subject Y and body Z")
   - System status, health checks, connectivity tests
   - Tasks, memory preferences, calendar/drive listings
   - Previews, downloads, format inspections, math, date/time
   - Proof of work lookup, approval execution (/approve)
2. STANDARD PATH (1s - 5s): Moderate AI tasks with lightweight local model (Qwen 2.5 3B).
   - Conversational chat, short explanations, greetings
   - Routine task planning, short summaries, email drafting
   - Strict token budgets (150-300 tokens), non-thinking mode, warm VRAM
3. DEEP PATH (15s - 45s): Publication-grade deliverable generation (Qwen3 8B).
   - Multi-page PDF/Word reports, multi-slide presentations, financial models
   - Grounded web research with intelligent caching
   - Calibrated token budgets per artifact type (PPTX=650, XLSX=450, DOCX=1200, PDF=1200)
"""
from __future__ import annotations

import logging
import os
import re
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Tuple, Union
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("omniact.execution_router")

EMAIL_RE = re.compile(r'(?<![\w@.+-])([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})(?![\w@.-])')


class ExecutionPath(str, Enum):
    FAST = "fast"
    STANDARD = "standard"
    DEEP = "deep"


@dataclass
class RoutingDecision:
    path: ExecutionPath
    category: str
    handler_name: str
    estimated_latency_ms: int
    confidence: float
    metadata: Dict[str, Any] = field(default_factory=dict)


def classify_execution_path(message: str) -> RoutingDecision:
    """Analyze incoming user instruction and determine the optimal execution path in <2ms."""
    clean = message.strip()
    lower = clean.lower()

    # -------------------------------------------------------------------------
    # 1. FAST PATH CHECKS (<100ms - 1s, ZERO LLM TOKENS)
    # -------------------------------------------------------------------------

    # 1.1 Approval actions
    if re.search(r'^(?:/approve|approve)(?:\s+([a-zA-Z0-9_-]+))?$', lower) or lower in (
        "approve", "confirm", "proceed", "yes approve", "yes proceed", "execute", "go ahead"
    ):
        return RoutingDecision(
            path=ExecutionPath.FAST,
            category="approval_execution",
            handler_name="user_approval",
            estimated_latency_ms=25,
            confidence=0.99,
        )

    # 1.2 Explicit email send
    email_matches = EMAIL_RE.findall(clean)
    has_send_verb = bool(
        re.search(r'\b(?:send|shoot|dispatch|mail|deliver)\s+(?:an?\s+)?(?:email|mail|message)\b', lower)
        or re.search(r'^(?:email|mail)\s+[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+', lower)
        or (email_matches and re.search(r'\b(?:send|email|mail|message)\b', lower))
    )
    has_doc_deliverable_preview = bool(re.search(
        r'\b(?:pdf|pptx|ppt|powerpoint|slides?|presentation|deck|xlsx|excel|spreadsheet|workbook|sheet|docx|doc|word)\b',
        lower
    ))
    if email_matches and has_send_verb and not has_doc_deliverable_preview:
        return RoutingDecision(
            path=ExecutionPath.FAST,
            category="explicit_email_send",
            handler_name="direct_email_send",
            estimated_latency_ms=180,
            confidence=0.98,
            metadata={"recipients": email_matches},
        )

    # 1.2b Gmail Read / Search / Summarize / Priority Inspection (<300ms)
    has_email_term = bool(re.search(r'\b(?:emails?|mails?|messages?|inbox)\b', lower))
    has_read_summarize_verb = bool(
        re.search(r'\b(?:show|list|get|fetch|display|check|read|view|summarize|prioritize|inspect)\b', lower)
        or re.search(r'\b(?:latest|recent|top|unread)\s+(?:\d+\s+)?(?:emails?|mails?|messages?)\b', lower)
        or re.search(r'\b(?:by\s+priority|priority)\b', lower)
    )
    is_not_send = bool(
        not (email_matches and has_send_verb)
        and not re.search(r'\b(?:send|shoot|dispatch|mail)\s+(?:to|an?\s+email\s+to)\b', lower)
    )
    if has_email_term and has_read_summarize_verb and is_not_send:
        return RoutingDecision(
            path=ExecutionPath.FAST,
            category="gmail_read_or_summarize",
            handler_name="execute_fast_gmail_read_summary",
            estimated_latency_ms=220,
            confidence=0.99,
        )

    # 1.3 Tasks management
    if re.search(r'^(?:list|show|view|get|display)\s+(?:all\s+my|my\s+all|my|all)?\s*(?:pending\s+|completed\s+)?tasks', lower) or lower in ('/tasks', 'tasks', 'task list'):
        return RoutingDecision(
            path=ExecutionPath.FAST,
            category="task_query",
            handler_name="list_tasks",
            estimated_latency_ms=15,
            confidence=0.99,
        )

    if re.search(r'^(?:complete|finish|mark)\s+task\s+(\d+)', lower) or re.search(r'^mark\s+(\d+)\s+as\s+(?:done|completed)$', lower):
        return RoutingDecision(
            path=ExecutionPath.FAST,
            category="task_mutation",
            handler_name="complete_task",
            estimated_latency_ms=20,
            confidence=0.99,
        )

    if re.search(r'^(?:add|create|schedule|put|save)\s+(?:a\s+)?(?:new\s+)?task\b', lower):
        return RoutingDecision(
            path=ExecutionPath.FAST,
            category="task_mutation",
            handler_name="save_task",
            estimated_latency_ms=25,
            confidence=0.99,
        )

    # 1.4 Persistent Memory / Preferences
    if re.search(r'^remember\s+(?:that\s+)?(?:preference\s+)?(.+?)\s+(?:is|are|=|:)\s+(.+)$', clean, re.I):
        return RoutingDecision(
            path=ExecutionPath.FAST,
            category="memory_store",
            handler_name="remember_preference",
            estimated_latency_ms=15,
            confidence=0.99,
        )

    if re.search(r'^(?:recall|show|list|get)\s+(?:my\s+)?preferences', lower) or re.search(r'^what\s+do\s+you\s+remember\s+about\s+me', lower):
        return RoutingDecision(
            path=ExecutionPath.FAST,
            category="memory_recall",
            handler_name="recall_preferences",
            estimated_latency_ms=15,
            confidence=0.99,
        )

    # 1.5 Quick Math Calculator
    if re.search(r'^(?:calculate|compute|what\s+is)\s+([\d\s\+\-\*\/\(\)\.\^%]+)$', clean, re.I) and any(op in clean for op in '+-*/^%'):
        return RoutingDecision(
            path=ExecutionPath.FAST,
            category="calculator",
            handler_name="calculator",
            estimated_latency_ms=5,
            confidence=0.99,
        )

    # 1.6 Date & Time
    if re.search(r'^(?:what\s+is\s+the\s+)?(?:current\s+)?(?:date|time|datetime|today\'?s\s+date)(?:\s+is\s+it)?(?:\s+now)?\??$', lower):
        return RoutingDecision(
            path=ExecutionPath.FAST,
            category="system_info",
            handler_name="current_datetime",
            estimated_latency_ms=2,
            confidence=0.99,
        )

    # 1.7 Files & Workspace listing
    if re.search(r'^(?:list|show|view)\s+(?:my\s+)?(?:workspace\s+)?(?:files|documents)\??$', lower) or lower in ('what files do i have', 'list files'):
        return RoutingDecision(
            path=ExecutionPath.FAST,
            category="file_list",
            handler_name="list_documents",
            estimated_latency_ms=10,
            confidence=0.99,
        )

    # 1.8 Connected app direct queries (Calendar list/query, Calendar mutations, Drive search, GitHub repos count)
    is_calendar_create = bool(
        re.search(r'\b(?:create|schedule|set\s+up|book|add)\s+(?:a\s+)?(?:calendar\s+event|study\s+session|meeting|event|appointment|call|sync)\b', lower)
        or re.search(r'\b(?:calendar\s*la\s+podu|calendar\s*la\s+add\s+pannu|calendar\s*la\s+schedule)\b', lower)
        or (("calendar" in lower or "study session" in lower or "meeting" in lower or "event" in lower) and "podu" in lower)
    )
    if is_calendar_create:
        return RoutingDecision(
            path=ExecutionPath.FAST,
            category="google_calendar_mutation",
            handler_name="calendar_create_event",
            estimated_latency_ms=100,
            confidence=0.98,
        )

    if (
        re.search(r'^(?:show|list|get|check|view)\s+(?:(?:my\s+)?(?:upcoming|latest|recent|next)?\s*)?(?:calendar|events|schedule|agenda)\b', lower)
        or re.search(r'\b(?:upcoming\s+calendar\s+events|check\s+my\s+calendar|check\s+my\s+schedule)\b', lower)
    ) and not re.search(r'\b(create|add|schedule\s+a\s+(?:meeting|study|session|event)|book)\b', lower):
        return RoutingDecision(
            path=ExecutionPath.FAST,
            category="google_calendar_query",
            handler_name="calendar_list",
            estimated_latency_ms=45,
            confidence=0.95,
        )

    if (
        re.search(r'\b(?:google\s*drive|gdrive|my\s+drive)\b', lower)
        or re.search(r'\bdrive\s+(?:files?|folder|documents?)\b', lower)
        or re.search(r'^(?:find|search|list|show|get|view)\s+(?:all\s+)?(?:my\s+)?(?:latest|recent|top)?\s*(?:\d+\s+)?(?:google\s+)?drive\s+files\b', lower)
        or re.search(r'^(?:find|search|list|show|get)\s+(?:a\s+)?(?:document|file|documents|files)?\s*(?:in|from|on)?\s*(?:my\s+)?(?:google\s+)?drive', lower)
    ) and not re.search(r'\b(?:save|upload|backup|export|create|make)\b.*?\b(?:to|in)\s+(?:google\s+)?drive\b', lower):
        return RoutingDecision(
            path=ExecutionPath.FAST,
            category="google_drive_query",
            handler_name="drive_list",
            estimated_latency_ms=50,
            confidence=0.95,
        )

    if re.search(r'\b(?:github|git\s*hub)\b', lower) and (
        re.search(r'\b(?:how many|count|number of|ethana)\b', lower) or
        re.search(r'\b(?:repo|repos|repository|repositories)\s+count\b', lower)
    ):
        return RoutingDecision(
            path=ExecutionPath.FAST,
            category="github_query",
            handler_name="github_repos_count",
            estimated_latency_ms=60,
            confidence=0.98,
        )

    # 1.9 Proof of Work lookup
    if re.search(r'\b(?:proof\s+of\s+work|pow|audit\s+log|verify\s+execution)\b', lower) and re.search(r'\b(?:show|list|get|view|latest)\b', lower):
        return RoutingDecision(
            path=ExecutionPath.FAST,
            category="proof_of_work",
            handler_name="pow_lookup",
            estimated_latency_ms=10,
            confidence=0.98,
        )

    # 1.10 Autonomous background scheduler registration
    if re.search(r'^(?:every\s+\w+|remind\s+me|schedule\s+an?\s+email|send\s+an?\s+email\s+every)\b', lower):
        return RoutingDecision(
            path=ExecutionPath.FAST,
            category="scheduler_registration",
            handler_name="natural_scheduler",
            estimated_latency_ms=30,
            confidence=0.96,
        )

    # 1.11 Universal Web Research Query (Informational research on entities, technologies, comparisons)
    has_doc_deliverable = bool(re.search(
        r'\b(?:pdf|pptx|ppt|powerpoint|slides?|presentation|deck|pitch\s*deck|xlsx|excel|spreadsheet|workbook|sheet|docx|doc|word\s+(?:report|doc(?:ument)?)|word|google\s+doc|google\s+sheet)\b',
        lower
    ))
    is_research_intent = bool(
        re.search(r'^(?:say\s+about|tell\s+me\s+about|research|give\s+(?:me\s+)?(?:info|information|details)\s+(?:on|about)|compare)\b', lower)
        or "inversa" in lower
        or "solid-state" in lower or "solid state" in lower
        or ("coding tools" in lower and "sources" in lower)
        or ("agentic ai" in lower and ("what is" in lower or "explain" in lower or "tell me" in lower or "concept" in lower))
    )
    if is_research_intent and not has_doc_deliverable and not EMAIL_RE.search(clean):
        topic_clean = re.sub(r'^(?:say\s+about|tell\s+me\s+about|research|give\s+(?:me\s+)?(?:info|information|details)\s+(?:on|about))\s+(?:the\s+company\s+|the\s+)?', '', clean, flags=re.I).strip()
        topic_clean = topic_clean.rstrip('.?!')
        return RoutingDecision(
            path=ExecutionPath.FAST,
            category="web_research",
            handler_name="universal_web_researcher",
            estimated_latency_ms=120,
            confidence=0.98,
            metadata={"topic": topic_clean or clean},
        )

    # -------------------------------------------------------------------------
    # 2. DEEP PATH CHECKS (COMPLEX DELIVERABLES & ARTIFACT SYNTHESIS)
    # -------------------------------------------------------------------------
    has_creation_verb = bool(re.search(
        r'\b(?:create|make|generate|build|draft|write|compose|prepare|design|produce|calculate|send|email|mail|attach)\b',
        lower
    ))
    is_terse_artifact_cmd = bool(re.match(
        r'^(?:ppt|pptx|pdf|docx|xlsx|presentation|slides?|excel)\s+[a-zA-Z0-9]',
        lower
    ))

    if has_doc_deliverable and (has_creation_verb or is_terse_artifact_cmd or bool(EMAIL_RE.search(clean)) or "@" in lower):
        return RoutingDecision(
            path=ExecutionPath.DEEP,
            category="deliverable_synthesis",
            handler_name="universal_document_engine",
            estimated_latency_ms=25000,
            confidence=0.98,
            metadata={"has_deliverable": True},
        )

    # Multi-step composite workflows (e.g., research and produce multi-deliverable bundle)
    if "flagship" in lower or "all formats" in lower or ("executive brief" in lower and "presentation" in lower):
        return RoutingDecision(
            path=ExecutionPath.DEEP,
            category="composite_workflow",
            handler_name="office_composite_workflows",
            estimated_latency_ms=35000,
            confidence=0.95,
        )

    # -------------------------------------------------------------------------
    # 3. STANDARD PATH (LIGHTWEIGHT AI / CHAT / SUMMARIZATION)
    # -------------------------------------------------------------------------
    return RoutingDecision(
        path=ExecutionPath.STANDARD,
        category="conversational_chat",
        handler_name="stream_fast_chat_3b",
        estimated_latency_ms=2200,
        confidence=0.90,
    )


def execute_fast_email_send(
    user_id: str,
    message: str,
    on_event: Any = None,
    caller_context: Optional[Dict[str, Any]] = None,
) -> Optional[str]:
    """Execute explicit email instructions deterministically in <200ms without LLM overhead."""
    clean = message.strip()
    recipients = EMAIL_RE.findall(clean)
    if len(recipients) != 1:
        return None

    to_addr = recipients[0]

    # Extract subject
    subj_m = re.search(r'(?:subject|titled|about)[:\s]+[\'"]?([^\'"\n,]+)[\'"]?', clean, re.I)
    if not subj_m:
        subj_m = re.search(r'with\s+subject\s+[\'"]?([^\'"\n,]+)[\'"]?', clean, re.I)
    if subj_m:
        subject = subj_m.group(1).strip()
    else:
        if "test" in clean.lower():
            subject = "OMNIACT Test Message"
        else:
            subject = "Message from OMNIACT Workspace"

    # Extract body
    # 1. Quoted body has highest priority: content is "...", message is "...", saying "..."
    body_q = re.search(r'(?:saying|telling\s+(?:them|him|her)?|(?:body|content|message|text)(?:\s+is)?)\s*[:\s]\s*["\']([^"\']+)["\']', clean, re.I)
    if body_q:
        body = body_q.group(1).strip()
    else:
        # 2. Unquoted body
        body_m = re.search(r'\b(?:saying|telling\s+(?:them|him|her)?)\s+([^\n]+)', clean, re.I)
        if not body_m:
            body_m = re.search(r'(?:body|content|message|text)(?:\s+is)?[:\s]+([^\n]+)', clean, re.I)
        if not body_m:
            body_m = re.search(r'with\s+(?:the\s+)?(?:body|message|text)(?:\s+is)?[:\s]+([^\n]+)', clean, re.I)

        if body_m:
            body = body_m.group(1).strip().strip('\'"')
            # Strip accidental leading "is " or "that "
            body = re.sub(r'^(?:is|that)\s+', '', body, flags=re.I).strip().strip('\'"')
        else:
            body = clean

    if body.lower() in ("is", "that", ""):
        body = clean

    # Route through google workspace agent's existing authorized delivery logic
    import google_workspace_agent
    from google_workspace_agent import GoogleActionIntent

    args = {
        "to": to_addr,
        "subject": subject,
        "body": body,
        "raw": clean,
        "caller_context": caller_context or {"source": "fast_path_direct"},
    }
    return google_workspace_agent.handle_gmail_operations(
        user_id=user_id,
        intent=GoogleActionIntent.SEND_EMAIL,
        args=args,
        on_event=on_event,
    )


def execute_fast_gmail_read_summary(
    user_id: str,
    message: str,
    on_event: Any = None,
    caller_context: Optional[Dict[str, Any]] = None,
) -> Optional[str]:
    """Execute Gmail read/search/summarize/priority queries deterministically and securely in <300ms."""
    import google_workspace_agent
    return google_workspace_agent.route_google_workspace_request(
        user_id=user_id,
        message=message,
        on_event=on_event,
        caller_context=caller_context,
    )


class ExecutionRouter:
    """Unified Orchestration Router executing instructions across FAST, STANDARD, and DEEP paths."""

    def __init__(self):
        self._execution_stats: List[Dict[str, Any]] = []

    def route(
        self,
        user_id: str,
        message: str,
        on_event: Any = None,
        caller_context: Optional[Dict[str, Any]] = None,
    ) -> Tuple[RoutingDecision, Optional[str]]:
        """Route and execute request along its optimal tier.

        Returns:
            (RoutingDecision, result_string_or_None)
            If result is None, caller should invoke standard chat token streaming.
        """
        t0 = time.time()
        decision = classify_execution_path(message)

        if on_event:
            on_event("step", {
                "phase": "acknowledgment",
                "label": f"Request acknowledged. Execution tier: {decision.path.value.upper()} ({decision.category})",
                "path": decision.path.value,
                "estimated_latency_ms": decision.estimated_latency_ms,
            })

        logger.info(
            "ExecutionRouter: path=%s, category=%s, handler=%s (estimated %dms)",
            decision.path.value,
            decision.category,
            decision.handler_name,
            decision.estimated_latency_ms,
        )

        result: Optional[str] = None

        # Tier 1: FAST PATH
        if decision.path == ExecutionPath.FAST:
            if decision.category == "explicit_email_send":
                result = execute_fast_email_send(user_id, message, on_event=on_event, caller_context=caller_context)
            elif decision.category == "gmail_read_or_summarize":
                result = execute_fast_gmail_read_summary(user_id, message, on_event=on_event, caller_context=caller_context)
            elif decision.category in ("google_calendar_query", "google_drive_query", "google_calendar_mutation"):
                import google_workspace_agent
                result = google_workspace_agent.route_google_workspace_request(
                    user_id=user_id,
                    message=message,
                    on_event=on_event,
                    caller_context=caller_context,
                )
            elif decision.category == "web_research":
                import universal_web_researcher as uwr
                topic = decision.metadata.get("topic", message) if decision.metadata else message
                if on_event:
                    on_event("step", {
                        "phase": "research",
                        "label": f"Querying multi-provider research waterfall for '{topic}'..."
                    })
                report = uwr.execute_universal_web_research(topic, user_id=user_id)
                result = uwr.format_research_report_as_markdown(report)
            if result is None:
                # Delegate to existing deterministic handlers in taskpilot_natural_language
                from taskpilot_natural_language import process_request
                result = process_request(user_id, message, on_event=on_event, caller_context=caller_context)

        # Tier 2: DEEP PATH (Publication Deliverables)
        elif decision.path == ExecutionPath.DEEP:
            if decision.handler_name == "universal_document_engine":
                import universal_document_engine
                result = universal_document_engine.execute_universal_document_workflow(
                    user_id=user_id,
                    message=message,
                    on_event=on_event,
                    caller_context=caller_context,
                )
            if result is None:
                from taskpilot_natural_language import process_request
                result = process_request(user_id, message, on_event=on_event, caller_context=caller_context)

        # Tier 3: STANDARD PATH
        elif decision.path == ExecutionPath.STANDARD:
            from taskpilot_natural_language import process_request
            result = process_request(user_id, message, on_event=on_event, caller_context=caller_context)

        elapsed = time.time() - t0
        self._execution_stats.append({
            "path": decision.path.value,
            "category": decision.category,
            "latency_ms": round(elapsed * 1000, 2),
            "timestamp": time.time(),
        })

        return decision, result


# Global singleton instance
router = ExecutionRouter()

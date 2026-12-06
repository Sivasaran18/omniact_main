"""TaskPilot v8: robust, bounded create-then-deliver intent recovery.

This module only recognizes unambiguous instructions. It is NOT an unrestricted
system-control agent, and cannot infer missing authentication or recipients.
"""
from __future__ import annotations

import re
from pathlib import Path

EMAIL_RE = re.compile(r"(?<![\w@.+-])([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})(?![\w@.-])")
CREATE = re.compile(r'\b(?:prepare|create|write|compose|develop|make|generate|research|draft|build|design|plan|produce|put together)\b',re.I)
SEND = re.compile(r'\b(?:send|email|e-mail|mail|deliver|forward|anupu|anuppu|anuppunga|anupunga)\b|(?:அனுப்பு|அனுப்பி|மெயில்)',re.I)
ARTIFACT = re.compile(r'\b(?:itinerar\w*|itenar\w*|travel\s+plan|report|proposal|summary|research|analysis|comparison|study\s+plan|schedule|guide|document|article|presentation|pitch|draft|notes|essay|checklist|roadmap|story|letter|review|writeup|write-up)\b',re.I)
NEGATION = re.compile(r'\b(?:do not|don.t|never|not to|without|should i|how to|example|hypothetical|pretend)\b.{0,60}\b(?:send|mail|email)\b',re.I)
VERBATIM = re.compile(r'\b(?:exact|exactly|verbatim|word[ -]for[ -]word|copy this|same words|literal text|quote)\b',re.I)
REQUESTED_OUTPUT = re.compile(r'\b(?:result|finished|completed|final|output|full|complete|created|generated|the\s+(?:report|plan|itinerary|guide|document|proposal))\b',re.I)


def recognize_create_then_email(message: str) -> dict | None:
    """Recognize explicit two-part work+delivery requests, not mere email drafts.

    The natural-language LLM remains the router for other operations. This
    recovery layer prevents fallback to a v3 agent that can hallucinate no OAuth.
    """
    if not isinstance(message, str) or len(message) > 3500 or len(message) < 18:
        return None
    addresses = list(dict.fromkeys(x.lower() for x in EMAIL_RE.findall(message)))
    if len(addresses) != 1 or not SEND.search(message) or not CREATE.search(message):
        return None
    if NEGATION.search(message) or VERBATIM.search(message):
        return None
    # Avoid treating an ordinary 'compose an email saying hi' as a long workflow.
    if re.search(r'\b(?:write|compose|draft|prepare)\s+(?:me\s+)?(?:an?|the|my)?\s*e-?mail\b', message, re.I):
        return None
    if not ARTIFACT.search(message):
        return None
    # Explicit request to compose a nontrivial deliverable, *and* send it.
    # This is intentionally broad in grammar but narrow in action authorization.
    goal = EMAIL_RE.sub('', message)
    goal = re.sub(r'\b(?:and\s+)?(?:send|email|mail|deliver)\s+(?:the\s+)?(?:finished|final|complete|completed|prepared|created|generated|the)?\s*(?:it|result|output|plan|report|proposal|itinerary|document|guide|summary|analysis|work|file)?\s*(?:to\s*)?\b', ' ', goal, flags=re.I)
    goal = re.sub(r'\b(?:send|email|mail)\s+(?:a\s+)?(?:mail|message)?\s*(?:to)?\b', ' ', goal, flags=re.I)
    goal = re.sub(r'\b(?:content|message)\s+(?:is|should be)\s+(?:that\s+)?\b', ' ', goal, flags=re.I)
    goal = re.sub(r'\b(?:you\s+have\s+to|you\s+need\s+to|that\s+you\s+should)\b', ' ', goal, flags=re.I)
    goal = re.sub(r'[\s,;:.]+', ' ', goal).strip()
    if len(goal) < 12:
        return None
    match = ARTIFACT.search(message)
    kind = match.group(0).strip().title() if match else 'Requested Deliverable'
    kind = re.sub(r'[^A-Za-z0-9 -]+','',kind)[:48] or 'Requested Deliverable'
    weeks = re.search(r'\b(\d{1,2})\s*(?:[- ]?week|weeks)\b', message, re.I)
    prefix = f'{weeks.group(1)}-Week ' if weeks else ''
    geography = 'USA ' if re.search(r'\b(?:USA|United States|America)\b',message,re.I) else ''
    subject = (prefix + geography + kind).strip()[:170]
    path = 'generated_deliverable.md'
    if match:
        name = re.sub(r'[^a-z0-9_]+','_',kind.lower())
        path = f'{name[:40] or "deliverable"}.md'
    return {'kind':'workflow', 'goal':goal, 'delivery':'email', 'to': addresses[0],
            'subject':subject, 'research_queries':[], 'save_path':path,
            'confidence':0.95, 'recovery':'explicit-create-then-deliver'}


def route_request(user_id: str, message: str) -> str | None:
    """Strongly indicated two-step requests bypass fragile model-only routing."""
    plan = recognize_create_then_email(message)
    if plan is None:
        return None
    from taskpilot_natural_language import _available_tools
    from taskpilot_workflows import execute_workflow
    try:
        tools = _available_tools(user_id)
    except Exception as exc:
        return (f'No email sent: tools could not load ({type(exc).__name__}: '
                f'{str(exc)[:150]}).')
    return execute_workflow(user_id, message, plan, tools)

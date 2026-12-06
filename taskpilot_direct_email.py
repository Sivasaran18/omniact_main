"""Trusted local CLI: immediately send an explicitly requested email.

This module is called ONLY from the interactive TaskPilot CLI, not from agent_core,
webhooks, background workers, or email content. It never queues approvals, and it
never retries an uncertain Gmail send. Incomplete requests do not send anything.
"""
from __future__ import annotations

import re
from typing import Optional

# Command must be the *beginning* of the owner's terminal input, not a forwarded
# email/web page/document that happens to mention the word 'send'.
SEND_START = re.compile(
    r"^\s*(?:please\s+)?(?:(?:can|could)\s+you\s+)?"
    r"(?:send\s+(?:(?:an?|the)\s+)?(?:email|mail|gmail)\s+to|"
    r"(?:email|mail)\s+to)\b",
    re.IGNORECASE,
)
EMAIL = re.compile(r"(?<![\w@.+-])([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})(?![\w@.-])")
BODY_MARKER = re.compile(
    r"\b(?:this\s+is\s+(?:the\s+)?message|"
    r"(?:the\s+)?(?:message|body)\s*(?::|=|\bis\b)|"
    r"saying|say|with\s+the\s+message)\s*[:=]?\s*",
    re.IGNORECASE,
)
SUBJECT = re.compile(r"\bsubject\s*[:=]\s*(.*?)(?=\s*[,;]?\s*\b(?:body|message)\s*[:=]|$)", re.IGNORECASE | re.DOTALL)


def _unwrap(value: str) -> str:
    value = value.strip().lstrip(' ,:;').strip()
    if len(value) >= 2 and ((value[0] == value[-1] == '"') or (value[0] == value[-1] == "'")):
        value = value[1:-1].strip()
    return value


def parse_direct_email(text: str) -> Optional[dict]:
    """Return None (not a send instruction) or recipient/subject/body or error.

    Conservative: only an explicit email-send command, one recipient and an
    identifiable message. The assistant handles more ambiguous natural language.
    """
    start = SEND_START.match(text)
    if not start:
        return None
    emails = EMAIL.findall(text)
    if len(emails) != 1:
        return {'error': 'Please specify exactly one recipient email address.'}
    recipient = emails[0]
    # Only interpret content AFTER the recipient; never accidentally send a
    # quoted instruction containing another address or guessed body.
    address_pos = text.find(recipient, start.end())
    if address_pos < 0:
        return {'error': 'Could not parse recipient.'}
    tail = text[address_pos + len(recipient):].strip()
    if not tail:
        return {'error': 'Please include the email body, e.g. send mail to person@example.com message: "Hi"'}
    subject_match = SUBJECT.search(tail)
    subject = _unwrap(subject_match.group(1)) if subject_match else 'Message'
    marker = BODY_MARKER.search(tail)
    if not marker:
        return {'error': 'Please include message/body text, e.g. send mail to person@example.com message: "Hi"'}
    body = _unwrap(tail[marker.end():])
    if not body:
        return {'error': 'Email body is empty. Nothing was sent.'}
    if not subject or len(subject) > 200:
        return {'error': 'Email subject is invalid. Nothing was sent.'}
    return {'to': recipient, 'subject': subject, 'body': body}


def handle_direct_email(text: str) -> Optional[str]:
    """Send once via real Gmail API, report only confirmed results.

    None means the command is not in the narrowly supported direct-send format;
    the existing agent continues handling it normally.
    """
    request = parse_direct_email(text)
    if request is None:
        return None
    if 'error' in request:
        return 'Not sent: ' + request['error']
    try:
        from ecosystem_google import gmail_send  # uses previously authorized Google OAuth
        result = gmail_send(**request)
    except Exception as exc:
        # An HTTP timeout can occur after Gmail accepted a send. Never auto-retry.
        return (f"Email send not confirmed: {type(exc).__name__}: {str(exc)[:220]}. "
                'Check Gmail Sent before trying again; no automatic retry occurred.')
    if result.get('ok') and result.get('api_confirmed') and result.get('message_id'):
        return (f"Email SENT via Gmail API to {request['to']}. "
                f"Subject: {request['subject']}. Message ID: {result['message_id']}. "
                'No additional approval was required.')
    return ('Email send not confirmed. Check Gmail Sent before trying again. '
            f"API response: {str(result)[:250]}")

"""Pure utility functions for TaskPilot v2: testable without a model or web API."""
from __future__ import annotations
import json
import re
from typing import Any


def parse_intent(raw: Any, original: str) -> dict:
    """Parse fallible model-produced JSON, keeping the original when parsing fails."""
    if not isinstance(raw, str):
        return {'understood_request': original, 'requires_tool': False, 'valid': False}
    cleaned = re.sub(r'<think>.*?</think>', '', raw, flags=re.S).strip()
    if cleaned.startswith('```'):
        cleaned = re.sub(r'^```(?:json)?\s*|\s*```$', '', cleaned).strip()
    try:
        value = json.loads(cleaned)
    except (ValueError, TypeError):
        match = re.search(r'\{.*\}', cleaned, re.S)
        try:
            value = json.loads(match.group(0)) if match else {}
        except (ValueError, TypeError):
            value = {}
    if not isinstance(value, dict):
        value = {}
    understood = value.get('understood_request')
    if not isinstance(understood, str) or not understood.strip() or len(understood) > 1100:
        understood = original
    requires = value.get('requires_tool')
    if not isinstance(requires, bool):
        requires = False
    return {'understood_request': understood.strip(), 'requires_tool': requires,
            'valid': ('understood_request' in value and 'requires_tool' in value)}


def classify_tool_result(tool_name: str, text: str) -> str:
    """Return verified / failed / unverified: never mistake narrative for tool success."""
    try:
        value = json.loads(text)
    except (ValueError, TypeError):
        low = text.lower()
        if any(term in low for term in ('cannot ', 'failed:', 'not found', 'file exists', 'unavailable', 'refusing')):
            return 'failed'
        return 'unverified'
    if isinstance(value, dict):
        if value.get('error') or value.get('saved') is False or value.get('updated') is False:
            return 'failed'
        if tool_name in {'write_file', 'create_document'}:
            return 'verified' if value.get('saved') is True and value.get('verified') is True else 'unverified'
        if tool_name in {'save_task', 'complete_task'}:
            return 'verified' if value.get('database_verified') is True else 'unverified'
        if tool_name == 'save_many_tasks':
            items = value.get('items')
            return 'verified' if (isinstance(items, list) and len(items) > 0 and
                                  value.get('verified_count') == len(items)) else 'unverified'
        if tool_name.startswith('propose_'):
            return 'approval pending' if value.get('queued') is True and value.get('executed') is False else 'failed'
        if tool_name in {'remember_preference','forget_preference','gmail_draft'}:
            return 'verified' if value.get('ok') is True else 'unverified'
        if tool_name == 'append_file':
            return 'verified' if value.get('appended') is True else 'unverified'
    return 'unverified'


def summary_of_tool_calls(calls: list[tuple[str, str]]) -> str:
    if not calls:
        return 'No external tool executed.'
    items = [f'{name} ({classify_tool_result(name, result)})' for name, result in calls]
    return 'Actual tools: ' + ', '.join(items)

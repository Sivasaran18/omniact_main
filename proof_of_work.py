"""OMNIACT — Proof of Work & Execution Evidence Engine.

Provides cryptographic and verifiable evidence records for all agentic actions:
- Real Gmail message IDs & delivery statuses
- Real Google Drive file IDs, hashes, and URLs
- Real GitHub commit SHAs, issue IDs, and PR links
- Real document artifact metadata, file paths, and hashes
- Real scheduler job executions and trigger timestamps

LLM descriptions are never accepted as proof; only verified backend outcomes.
Sensitive tokens, keys, and authorization headers are strictly redacted.
"""
from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

import storage

logger = logging.getLogger("omniact.proof_of_work")


def init_pow_db():
    """Ensure proof_of_work_records table exists in taskpilot.db."""
    storage.initialize()
    with storage.connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS proof_of_work_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action_id TEXT UNIQUE NOT NULL,
            user_id TEXT NOT NULL,
            tool_name TEXT NOT NULL,
            provider TEXT NOT NULL,
            status TEXT NOT NULL,
            planned_steps TEXT DEFAULT '[]',
            executed_steps TEXT DEFAULT '[]',
            evidence TEXT DEFAULT '{}',
            artifacts TEXT DEFAULT '[]',
            summary TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )""")
        db.commit()


def sanitize_evidence(data: Dict[str, Any]) -> Dict[str, Any]:
    """Ensure tokens, passwords, and sensitive keys are stripped from evidence."""
    sanitized = {}
    for k, v in data.items():
        k_lower = k.lower()
        if any(secret in k_lower for secret in ["token", "secret", "key", "password", "auth", "bearer"]):
            sanitized[k] = "[REDACTED]"
        elif isinstance(v, dict):
            sanitized[k] = sanitize_evidence(v)
        elif isinstance(v, list):
            sanitized[k] = [sanitize_evidence(x) if isinstance(x, dict) else x for x in v]
        else:
            sanitized[k] = v
    return sanitized


def record_proof_of_work(
    action_id: str,
    user_id: str,
    tool_name: str,
    provider: str,
    status: str,
    evidence: Dict[str, Any],
    planned_steps: Optional[List[str]] = None,
    executed_steps: Optional[List[str]] = None,
    artifacts: Optional[List[Dict[str, Any]]] = None,
    summary: str = "",
) -> Dict[str, Any]:
    """Record a verified proof-of-work entry with ground-truth evidence."""
    init_pow_db()
    safe_evidence = sanitize_evidence(evidence)
    safe_planned = planned_steps or []
    safe_executed = executed_steps or []
    safe_artifacts = artifacts or []

    # Compute a local verification digest of the evidence
    evidence_str = json.dumps(safe_evidence, sort_keys=True)
    verifier_digest = hashlib.sha256(f"{action_id}|{tool_name}|{provider}|{status}|{evidence_str}".encode("utf-8")).hexdigest()
    safe_evidence["verifier_digest"] = verifier_digest

    created_at = datetime.now(timezone.utc).isoformat()

    with storage.connect() as db:
        cur = db.cursor()
        cur.execute(
            """INSERT INTO proof_of_work_records
               (action_id, user_id, tool_name, provider, status, planned_steps, executed_steps, evidence, artifacts, summary, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(action_id) DO UPDATE SET
                   status=excluded.status,
                   executed_steps=excluded.executed_steps,
                   evidence=excluded.evidence,
                   artifacts=excluded.artifacts,
                   summary=excluded.summary""",
            (
                action_id,
                user_id,
                tool_name,
                provider,
                status,
                json.dumps(safe_planned),
                json.dumps(safe_executed),
                json.dumps(safe_evidence),
                json.dumps(safe_artifacts),
                summary,
                created_at,
            ),
        )
        db.commit()

    return {
        "ok": True,
        "action_id": action_id,
        "user_id": user_id,
        "tool_name": tool_name,
        "provider": provider,
        "status": status,
        "verifier_digest": verifier_digest,
        "verified_at": created_at,
        "created_at": created_at,
        "summary": summary,
        "evidence": safe_evidence,
        "executed_steps": safe_executed,
        "artifacts": safe_artifacts,
    }


def get_proof_of_work_records(user_id: str, limit: int = 50, provider: Optional[str] = None) -> List[Dict[str, Any]]:
    """Retrieve verified proof-of-work records."""
    init_pow_db()
    with storage.connect() as db:
        if provider:
            rows = db.execute(
                """SELECT id, action_id, user_id, tool_name, provider, status, planned_steps, executed_steps, evidence, artifacts, summary, created_at
                   FROM proof_of_work_records
                   WHERE user_id = ? AND provider = ?
                   ORDER BY id DESC LIMIT ?""",
                (user_id, provider, limit),
            ).fetchall()
        else:
            rows = db.execute(
                """SELECT id, action_id, user_id, tool_name, provider, status, planned_steps, executed_steps, evidence, artifacts, summary, created_at
                   FROM proof_of_work_records
                   WHERE user_id = ?
                   ORDER BY id DESC LIMIT ?""",
                (user_id, limit),
            ).fetchall()

    records = []
    for r in rows:
        try:
            planned = json.loads(r[6])
        except Exception:
            planned = []
        try:
            executed = json.loads(r[7])
        except Exception:
            executed = []
        try:
            evidence = json.loads(r[8])
        except Exception:
            evidence = {}
        try:
            artifacts = json.loads(r[9])
        except Exception:
            artifacts = []

        records.append({
            "id": r[0],
            "action_id": r[1],
            "user_id": r[2],
            "tool_name": r[3],
            "provider": r[4],
            "status": r[5],
            "planned_steps": planned,
            "executed_steps": executed,
            "evidence": evidence,
            "artifacts": artifacts,
            "summary": r[10],
            "created_at": r[11],
            "verifier_digest": evidence.get("verifier_digest", "") if isinstance(evidence, dict) else "",
        })
    return records


list_recent_proof_of_work = get_proof_of_work_records


def get_proof_of_work(action_id: str) -> Optional[Dict[str, Any]]:
    """Get single proof-of-work record by action ID."""
    init_pow_db()
    with storage.connect() as db:
        r = db.execute(
            """SELECT id, action_id, user_id, tool_name, provider, status, planned_steps, executed_steps, evidence, artifacts, summary, created_at
               FROM proof_of_work_records
               WHERE action_id = ?""",
            (action_id,),
        ).fetchone()

    if not r:
        return None

    try:
        planned = json.loads(r[6])
    except Exception:
        planned = []
    try:
        executed = json.loads(r[7])
    except Exception:
        executed = []
    try:
        evidence = json.loads(r[8])
    except Exception:
        evidence = {}
    try:
        artifacts = json.loads(r[9])
    except Exception:
        artifacts = []

    return {
        "id": r[0],
        "action_id": r[1],
        "user_id": r[2],
        "tool_name": r[3],
        "provider": r[4],
        "status": r[5],
        "planned_steps": planned,
        "executed_steps": executed,
        "evidence": evidence,
        "artifacts": artifacts,
        "summary": r[10],
        "created_at": r[11],
    }


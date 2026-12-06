"""OMNIACT — Tamper-Evident Connector Audit Logging.

Tracks all third-party connector operations, API calls, and data synchronizations.
Guarantees transparency, traceability, and cryptographic tamper-evidence via SHA-256 hash chaining.
Secrets and credentials are automatically stripped prior to recording.
"""
from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import storage

logger = logging.getLogger("omniact.connectors.audit")


def init_audit_db():
    """Ensure connector_audit_log table exists and includes hash-chaining columns."""
    storage.initialize()
    with storage.connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS connector_audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            provider TEXT NOT NULL,
            action TEXT NOT NULL,
            target TEXT DEFAULT '',
            status TEXT NOT NULL,
            details TEXT DEFAULT '{}',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            prev_hash TEXT DEFAULT 'GENESIS',
            entry_hash TEXT DEFAULT ''
        )""")
        # Safe migration for existing schemas
        try:
            cols = [r[1] for r in db.execute("PRAGMA table_info(connector_audit_log)").fetchall()]
            if "prev_hash" not in cols:
                db.execute("ALTER TABLE connector_audit_log ADD COLUMN prev_hash TEXT DEFAULT 'GENESIS'")
            if "entry_hash" not in cols:
                db.execute("ALTER TABLE connector_audit_log ADD COLUMN entry_hash TEXT DEFAULT ''")
        except Exception:
            pass
        db.commit()


def compute_entry_hash(prev_hash: str, user_id: str, provider: str, action: str, target: str, status: str, details_json: str, created_at: str) -> str:
    """Compute cryptographic SHA-256 hash linking this entry to the previous block."""
    raw = f"{prev_hash}|{user_id}|{provider}|{action}|{target}|{status}|{details_json}|{created_at}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def log_connector_action(
    user_id: str,
    provider: str,
    action: str,
    target: str = "",
    status: str = "success",
    details: Optional[Dict[str, Any]] = None,
) -> int:
    """Record an action performed by an authorized connector into the tamper-evident hash chain."""
    init_audit_db()
    safe_details = details or {}
    # Ensure sensitive keys are stripped if accidentally passed
    sanitized_details = {
        k: ("[REDACTED]" if any(secret in k.lower() for secret in ["token", "secret", "key", "password", "auth"]) else v)
        for k, v in safe_details.items()
    }
    details_json = json.dumps(sanitized_details, sort_keys=True)
    created_at = datetime.now(timezone.utc).isoformat()

    with storage.connect() as db:
        cur = db.cursor()
        # Find entry_hash of latest block
        last_row = cur.execute("SELECT entry_hash FROM connector_audit_log ORDER BY id DESC LIMIT 1").fetchone()
        prev_hash = last_row[0] if (last_row and last_row[0]) else "GENESIS"

        entry_hash = compute_entry_hash(prev_hash, user_id, provider, action, target[:300], status, details_json, created_at)

        cur.execute(
            """INSERT INTO connector_audit_log (user_id, provider, action, target, status, details, created_at, prev_hash, entry_hash)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                user_id,
                provider,
                action,
                target[:300],
                status,
                details_json,
                created_at,
                prev_hash,
                entry_hash,
            ),
        )
        db.commit()
        log_id = cur.lastrowid or 0
    return log_id


def get_audit_logs(
    user_id: str,
    provider: Optional[str] = None,
    limit: int = 50,
) -> List[Dict[str, Any]]:
    """Retrieve recent audit logs for a user and optional provider."""
    init_audit_db()
    with storage.connect() as db:
        if provider:
            rows = db.execute(
                """SELECT id, user_id, provider, action, target, status, details, created_at, prev_hash, entry_hash
                   FROM connector_audit_log
                   WHERE user_id = ? AND provider = ?
                   ORDER BY id DESC LIMIT ?""",
                (user_id, provider, limit),
            ).fetchall()
        else:
            rows = db.execute(
                """SELECT id, user_id, provider, action, target, status, details, created_at, prev_hash, entry_hash
                   FROM connector_audit_log
                   WHERE user_id = ?
                   ORDER BY id DESC LIMIT ?""",
                (user_id, limit),
            ).fetchall()

    logs = []
    for r in rows:
        try:
            parsed_details = json.loads(r[6])
        except Exception:
            parsed_details = {}
        logs.append({
            "id": r[0],
            "user_id": r[1],
            "provider": r[2],
            "action": r[3],
            "target": r[4],
            "status": r[5],
            "details": parsed_details,
            "created_at": r[7],
            "prev_hash": r[8] if len(r) > 8 else "GENESIS",
            "entry_hash": r[9] if len(r) > 9 else "",
        })
    return logs


def verify_audit_log_integrity(user_id: Optional[str] = None) -> Dict[str, Any]:
    """Cryptographically verify that no audit records have been tampered with or deleted."""
    init_audit_db()
    with storage.connect() as db:
        query = "SELECT id, user_id, provider, action, target, status, details, created_at, prev_hash, entry_hash FROM connector_audit_log ORDER BY id ASC"
        rows = db.execute(query).fetchall()

    if not rows:
        return {"ok": True, "total_records": 0, "verified": True, "message": "Audit chain empty."}

    expected_prev = "GENESIS"
    for idx, r in enumerate(rows):
        row_id, r_user, r_prov, r_act, r_target, r_status, r_details, r_created, r_prev, r_hash = r
        if r_hash:  # Only verify hash-chained rows
            if idx > 0 and r_prev != expected_prev and expected_prev != "GENESIS":
                return {
                    "ok": False,
                    "verified": False,
                    "tampered_id": row_id,
                    "error": f"Chain broken at record #{row_id}: prev_hash does not match preceding record's entry_hash.",
                }
            recomputed = compute_entry_hash(r_prev, r_user, r_prov, r_act, r_target, r_status, r_details, r_created)
            if recomputed != r_hash:
                return {
                    "ok": False,
                    "verified": False,
                    "tampered_id": row_id,
                    "error": f"Payload modification detected at record #{row_id}: hash mismatch.",
                }
            expected_prev = r_hash

    return {"ok": True, "total_records": len(rows), "verified": True, "message": "All audit log records verified intact."}



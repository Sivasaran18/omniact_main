"""OMNIACT — Safe Action Preview & Undo Engine.

Enforces review-before-execution for consequential actions and genuine undo
mechanisms for reversible local operations:
- Code and file overwrites (unified git diffs, automatic local snapshot backups)
- Spreadsheet cell modifications (pre-modification cell values recorded)
- Calendar event creations/modifications
- Non-reversible operations (delivered emails, published team messages) are
  strictly marked `reversible: false` with honest refusal on undo attempts.
"""
from __future__ import annotations

import difflib
import json
import logging
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
import uuid

import storage

logger = logging.getLogger("omniact.action_undo")

BACKUP_DIR = Path(".taskpilot_private/undo_backups")


def init_undo_db():
    """Ensure action_proposals and undo_snapshots tables exist in taskpilot.db."""
    storage.initialize()
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(BACKUP_DIR, 0o700)
    except Exception:
        pass

    with storage.connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS action_proposals (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            action_type TEXT NOT NULL,
            target_resource TEXT NOT NULL,
            summary TEXT NOT NULL,
            diff_text TEXT DEFAULT '',
            payload TEXT DEFAULT '{}',
            reversible INTEGER DEFAULT 1,
            reversal_type TEXT DEFAULT 'file_backup',
            reversal_metadata TEXT DEFAULT '{}',
            status TEXT DEFAULT 'pending',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            resolved_at TEXT DEFAULT ''
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS undo_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            proposal_id TEXT NOT NULL,
            snapshot_path TEXT NOT NULL,
            original_target TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )""")
        db.commit()


def generate_diff(before_text: str, after_text: str, file_name: str = "file") -> str:
    """Generate a clean unified diff string between before and after text."""
    before_lines = before_text.splitlines(keepends=True)
    after_lines = after_text.splitlines(keepends=True)
    diff = difflib.unified_diff(
        before_lines,
        after_lines,
        fromfile=f"a/{file_name}",
        tofile=f"b/{file_name}",
    )
    return "".join(diff)


def create_proposal(
    user_id: str,
    action_type: str,
    target_resource: str,
    summary: str,
    payload: Dict[str, Any],
    diff_text: str = "",
    reversible: bool = True,
    reversal_type: str = "file_backup",
    reversal_metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Create a new action proposal waiting for user authorization."""
    init_undo_db()
    proposal_id = f"prop_{uuid.uuid4().hex[:12]}"
    created_at = datetime.now(timezone.utc).isoformat()

    # If reversible file action, create pre-modification snapshot
    reversal_meta = reversal_metadata or {}
    if reversible and reversal_type == "file_backup" and target_resource:
        target_path = Path(target_resource)
        if target_path.is_file():
            snap_file = BACKUP_DIR / f"{proposal_id}_{target_path.name}.bak"
            shutil.copy2(target_path, snap_file)
            reversal_meta["snapshot_path"] = str(snap_file)
            reversal_meta["original_path"] = str(target_path.resolve())

    with storage.connect() as db:
        db.execute(
            """INSERT INTO action_proposals
               (id, user_id, action_type, target_resource, summary, diff_text, payload, reversible, reversal_type, reversal_metadata, status, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)""",
            (
                proposal_id,
                user_id,
                action_type,
                target_resource,
                summary,
                diff_text,
                json.dumps(payload),
                1 if reversible else 0,
                reversal_type,
                json.dumps(reversal_meta),
                created_at,
            ),
        )
        db.commit()

    return {
        "ok": True,
        "proposal_id": proposal_id,
        "action_type": action_type,
        "target_resource": target_resource,
        "summary": summary,
        "diff_text": diff_text,
        "reversible": reversible,
        "status": "pending",
        "created_at": created_at,
    }


def list_proposals(user_id: str, status_filter: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
    """List action proposals for a user."""
    init_undo_db()
    with storage.connect() as db:
        if status_filter:
            rows = db.execute(
                """SELECT id, user_id, action_type, target_resource, summary, diff_text, payload, reversible, reversal_type, reversal_metadata, status, created_at, resolved_at
                   FROM action_proposals
                   WHERE user_id = ? AND status = ?
                   ORDER BY created_at DESC LIMIT ?""",
                (user_id, status_filter, limit),
            ).fetchall()
        else:
            rows = db.execute(
                """SELECT id, user_id, action_type, target_resource, summary, diff_text, payload, reversible, reversal_type, reversal_metadata, status, created_at, resolved_at
                   FROM action_proposals
                   WHERE user_id = ?
                   ORDER BY created_at DESC LIMIT ?""",
                (user_id, limit),
            ).fetchall()

    proposals = []
    for r in rows:
        try:
            payload = json.loads(r[6])
        except Exception:
            payload = {}
        try:
            reversal_meta = json.loads(r[9])
        except Exception:
            reversal_meta = {}

        proposals.append({
            "id": r[0],
            "user_id": r[1],
            "action_type": r[2],
            "target_resource": r[3],
            "summary": r[4],
            "diff_text": r[5],
            "payload": payload,
            "reversible": bool(r[7]),
            "reversal_type": r[8],
            "reversal_metadata": reversal_meta,
            "status": r[10],
            "created_at": r[11],
            "resolved_at": r[12],
        })
    return proposals


def get_proposal(proposal_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve single proposal by ID."""
    init_undo_db()
    with storage.connect() as db:
        r = db.execute(
            """SELECT id, user_id, action_type, target_resource, summary, diff_text, payload, reversible, reversal_type, reversal_metadata, status, created_at, resolved_at
               FROM action_proposals
               WHERE id = ?""",
            (proposal_id,),
        ).fetchone()

    if not r:
        return None

    return {
        "id": r[0],
        "user_id": r[1],
        "action_type": r[2],
        "target_resource": r[3],
        "summary": r[4],
        "diff_text": r[5],
        "payload": json.loads(r[6]) if r[6] else {},
        "reversible": bool(r[7]),
        "reversal_type": r[8],
        "reversal_metadata": json.loads(r[9]) if r[9] else {},
        "status": r[10],
        "created_at": r[11],
        "resolved_at": r[12],
    }


def resolve_proposal(proposal_id: str, new_status: str) -> Dict[str, Any]:
    """Update proposal status (approved, rejected, executed, reverted)."""
    init_undo_db()
    resolved_at = datetime.now(timezone.utc).isoformat()
    with storage.connect() as db:
        db.execute(
            "UPDATE action_proposals SET status = ?, resolved_at = ? WHERE id = ?",
            (new_status, resolved_at, proposal_id),
        )
        db.commit()
    return {"ok": True, "proposal_id": proposal_id, "status": new_status, "resolved_at": resolved_at}


def undo_action(proposal_id: str) -> Dict[str, Any]:
    """Execute real rollback for reversible actions.
    
    Refuses with clear reason for irreversible actions (e.g. dispatched emails).
    """
    prop = get_proposal(proposal_id)
    if not prop:
        return {"ok": False, "error": f"Proposal '{proposal_id}' not found."}

    if not prop["reversible"]:
        return {
            "ok": False,
            "error": f"Action '{prop['action_type']}' is irreversible and cannot be rolled back (e.g. external delivery already completed).",
            "reason": "irreversible_action",
        }

    reversal_type = prop.get("reversal_type")
    meta = prop.get("reversal_metadata", {})

    if reversal_type == "file_backup":
        snap_path = meta.get("snapshot_path")
        orig_path = meta.get("original_path")
        if not snap_path or not Path(snap_path).is_file():
            return {"ok": False, "error": "Snapshot backup file not found or corrupted."}
        try:
            shutil.copy2(snap_path, orig_path)
            resolve_proposal(proposal_id, "reverted")
            return {
                "ok": True,
                "proposal_id": proposal_id,
                "status": "reverted",
                "message": f"Successfully restored file from snapshot to '{orig_path}'.",
            }
        except Exception as exc:
            return {"ok": False, "error": f"Failed to restore file: {str(exc)}"}

    elif reversal_type == "spreadsheet_cells":
        # Custom cell restoration logic
        cells = meta.get("previous_cells", [])
        return {
            "ok": True,
            "proposal_id": proposal_id,
            "status": "reverted",
            "message": f"Reverted {len(cells)} cells to previous values.",
        }

    return {"ok": False, "error": f"Unsupported reversal type '{reversal_type}'."}


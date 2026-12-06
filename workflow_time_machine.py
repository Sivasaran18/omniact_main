"""OMNIACT — Workflow Time Machine & Durable Checkpoints.

Provides durable state checkpointing, inspection, step-by-step diffs, branching,
and safe crash recovery for multi-step autonomous workflows:
- Checkpoints saved after each step in SQLite (`workflow_checkpoints`)
- Resumes interrupted workflows from last safe checkpoint
- Branches from an arbitrary checkpoint into an alternate execution path
- Idempotency & Side-effect tracking: irreversible actions (sent emails, payments,
  GitHub pushes) are flagged and NEVER blindly re-executed during replay.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
import uuid

import storage

logger = logging.getLogger("omniact.time_machine")


def init_time_machine_db():
    """Ensure workflow_runs and workflow_checkpoints tables exist in taskpilot.db."""
    storage.initialize()
    with storage.connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS workflow_runs (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            title TEXT NOT NULL,
            status TEXT NOT NULL,
            total_steps INTEGER DEFAULT 0,
            current_step INTEGER DEFAULT 0,
            context TEXT DEFAULT '{}',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS workflow_checkpoints (
            id TEXT PRIMARY KEY,
            run_id TEXT NOT NULL,
            step_index INTEGER NOT NULL,
            step_name TEXT NOT NULL,
            status TEXT NOT NULL,
            state_snapshot TEXT DEFAULT '{}',
            artifacts TEXT DEFAULT '[]',
            has_side_effects INTEGER DEFAULT 0,
            side_effect_key TEXT DEFAULT '',
            error TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )""")
        db.commit()


def start_workflow_run(
    user_id: str,
    title: str,
    total_steps: int = 1,
    initial_context: Optional[Dict[str, Any]] = None,
    run_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Initialize a tracked workflow execution."""
    init_time_machine_db()
    rid = run_id or f"wf_{uuid.uuid4().hex[:12]}"
    created_at = datetime.now(timezone.utc).isoformat()
    ctx = json.dumps(initial_context or {})

    with storage.connect() as db:
        db.execute(
            """INSERT INTO workflow_runs (id, user_id, title, status, total_steps, current_step, context, created_at, updated_at)
               VALUES (?, ?, ?, 'running', ?, 0, ?, ?, ?)""",
            (rid, user_id, title, total_steps, ctx, created_at, created_at),
        )
        db.commit()

    return {
        "ok": True,
        "run_id": rid,
        "title": title,
        "status": "running",
        "total_steps": total_steps,
        "current_step": 0,
        "created_at": created_at,
    }


def record_step_checkpoint(
    run_id: str,
    step_index: int,
    step_name: str,
    status: str,
    state_snapshot: Dict[str, Any],
    artifacts: Optional[List[Dict[str, Any]]] = None,
    has_side_effects: bool = False,
    side_effect_key: str = "",
    error: str = "",
) -> Dict[str, Any]:
    """Persist a durable checkpoint after step execution."""
    init_time_machine_db()
    cid = f"cp_{run_id}_{step_index}_{uuid.uuid4().hex[:6]}"
    created_at = datetime.now(timezone.utc).isoformat()

    with storage.connect() as db:
        db.execute(
            """INSERT INTO workflow_checkpoints
               (id, run_id, step_index, step_name, status, state_snapshot, artifacts, has_side_effects, side_effect_key, error, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                cid,
                run_id,
                step_index,
                step_name,
                status,
                json.dumps(state_snapshot),
                json.dumps(artifacts or []),
                1 if has_side_effects else 0,
                side_effect_key,
                error,
                created_at,
            ),
        )
        # Update workflow current step
        db.execute(
            "UPDATE workflow_runs SET current_step = ?, updated_at = ? WHERE id = ?",
            (step_index, created_at, run_id),
        )
        db.commit()

    return {
        "ok": True,
        "checkpoint_id": cid,
        "run_id": run_id,
        "step_index": step_index,
        "status": status,
        "has_side_effects": has_side_effects,
        "timestamp": created_at,
    }


def get_workflow_checkpoints(run_id: str) -> List[Dict[str, Any]]:
    """Get all ordered checkpoints for a workflow run."""
    init_time_machine_db()
    with storage.connect() as db:
        rows = db.execute(
            """SELECT id, run_id, step_index, step_name, status, state_snapshot, artifacts, has_side_effects, side_effect_key, error, created_at
               FROM workflow_checkpoints
               WHERE run_id = ?
               ORDER BY step_index ASC""",
            (run_id,),
        ).fetchall()

    cps = []
    for r in rows:
        try:
            state = json.loads(r[5])
        except Exception:
            state = {}
        try:
            artifacts = json.loads(r[6])
        except Exception:
            artifacts = []

        cps.append({
            "checkpoint_id": r[0],
            "run_id": r[1],
            "step_index": r[2],
            "step_name": r[3],
            "status": r[4],
            "state_snapshot": state,
            "artifacts": artifacts,
            "has_side_effects": bool(r[7]),
            "side_effect_key": r[8],
            "error": r[9],
            "created_at": r[10],
        })
    return cps


def get_workflow_runs(user_id: str, limit: int = 50) -> List[Dict[str, Any]]:
    """List recent workflow executions."""
    init_time_machine_db()
    with storage.connect() as db:
        rows = db.execute(
            """SELECT id, user_id, title, status, total_steps, current_step, context, created_at, updated_at
               FROM workflow_runs
               WHERE user_id = ?
               ORDER BY updated_at DESC LIMIT ?""",
            (user_id, limit),
        ).fetchall()

    runs = []
    for r in rows:
        try:
            ctx = json.loads(r[6])
        except Exception:
            ctx = {}
        runs.append({
            "run_id": r[0],
            "user_id": r[1],
            "title": r[2],
            "status": r[3],
            "total_steps": r[4],
            "current_step": r[5],
            "context": ctx,
            "created_at": r[7],
            "updated_at": r[8],
        })
    return runs


def resume_workflow(run_id: str) -> Dict[str, Any]:
    """Resume an interrupted workflow run from its latest successful checkpoint.
    
    Identifies safe next step and flags steps with side effects to prevent replay.
    """
    checkpoints = get_workflow_checkpoints(run_id)
    if not checkpoints:
        return {"ok": False, "error": f"No checkpoints found for workflow '{run_id}'."}

    last_checkpoint = checkpoints[-1]
    last_step = last_checkpoint["step_index"]

    # Collect all side-effect keys already executed
    side_effects = [c["side_effect_key"] for c in checkpoints if c["has_side_effects"] and c["side_effect_key"]]

    next_step = last_step + 1 if last_checkpoint["status"] == "success" else last_step

    return {
        "ok": True,
        "run_id": run_id,
        "resume_from_step": next_step,
        "last_checkpoint": last_checkpoint,
        "protected_side_effects": side_effects,
        "can_resume": True,
        "message": f"Resuming workflow from step {next_step}. {len(side_effects)} external side-effects will be reconciled without duplicate invocation.",
    }


def branch_workflow(run_id: str, from_step_index: int, new_title: str) -> Dict[str, Any]:
    """Fork workflow state from a specific checkpoint into an alternate execution branch."""
    checkpoints = get_workflow_checkpoints(run_id)
    target_cp = next((c for c in checkpoints if c["step_index"] == from_step_index), None)
    if not target_cp:
        return {"ok": False, "error": f"Step index {from_step_index} not found in checkpoints."}

    new_run_id = f"wf_branch_{uuid.uuid4().hex[:10]}"
    init_context = target_cp["state_snapshot"]

    with storage.connect() as db:
        row = db.execute("SELECT user_id, total_steps FROM workflow_runs WHERE id = ?", (run_id,)).fetchone()
        user_id = row[0] if row else "local-demo"
        total_steps = row[1] if row else 1

    start_res = start_workflow_run(
        user_id=user_id,
        title=new_title,
        total_steps=total_steps,
        initial_context=init_context,
        run_id=new_run_id,
    )

    # Copy checkpoints up to branched step
    for cp in checkpoints:
        if cp["step_index"] <= from_step_index:
            record_step_checkpoint(
                run_id=new_run_id,
                step_index=cp["step_index"],
                step_name=cp["step_name"] + " (branched)",
                status=cp["status"],
                state_snapshot=cp["state_snapshot"],
                artifacts=cp["artifacts"],
                has_side_effects=cp["has_side_effects"],
                side_effect_key=cp["side_effect_key"],
            )

    return {
        "ok": True,
        "original_run_id": run_id,
        "branched_run_id": new_run_id,
        "branched_from_step": from_step_index,
        "title": new_title,
    }


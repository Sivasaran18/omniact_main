"""OMNIACT — Real Autonomous Background Scheduler Core.

Provides persistent, timezone-aware scheduling for one-time reminders, recurring workflows,
daily/weekly automations, scheduled email deliveries, and task triggers.
Persists all jobs and verified execution records across backend restarts in SQLite.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import sqlite3
import threading
import time
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
import zoneinfo

import storage

logger = logging.getLogger("omniact.scheduler")

DEFAULT_TIMEZONE = os.getenv("OMNIACT_TIMEZONE", "Asia/Kolkata")


def get_tz(tz_name: Optional[str] = None) -> zoneinfo.ZoneInfo:
    name = tz_name or DEFAULT_TIMEZONE
    try:
        return zoneinfo.ZoneInfo(name)
    except Exception:
        return zoneinfo.ZoneInfo("Asia/Kolkata")


def now_tz(tz_name: Optional[str] = None) -> datetime:
    return datetime.now(get_tz(tz_name))


def init_scheduler_db():
    storage.initialize()
    with storage.connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS scheduled_jobs (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            title TEXT NOT NULL,
            job_type TEXT NOT NULL,          -- 'reminder', 'email', 'workflow', 'task_trigger'
            schedule_type TEXT NOT NULL,     -- 'once', 'daily', 'weekly', 'interval'
            run_at_iso TEXT,                 -- for 'once'
            time_of_day TEXT,                -- 'HH:MM:SS' or 'HH:MM'
            day_of_week INTEGER,             -- 0=Monday ... 6=Sunday
            interval_seconds INTEGER,        -- for 'interval'
            timezone_name TEXT NOT NULL DEFAULT 'Asia/Kolkata',
            payload_json TEXT NOT NULL DEFAULT '{}',
            enabled INTEGER NOT NULL DEFAULT 1,
            next_run_iso TEXT,
            last_run_iso TEXT,
            total_runs INTEGER NOT NULL DEFAULT 0,
            recovery_policy TEXT NOT NULL DEFAULT 'coalesce', -- 'coalesce', 'run_once_on_recovery', 'skip_missed'
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS job_executions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id TEXT NOT NULL,
            user_id TEXT NOT NULL,
            status TEXT NOT NULL,            -- 'success', 'failed', 'running', 'missed', 'interrupted'
            scheduled_for_iso TEXT,
            started_at_iso TEXT,
            finished_at_iso TEXT,
            duration_ms INTEGER,
            result_summary TEXT,
            error_message TEXT,
            deliverables_json TEXT DEFAULT '[]',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (job_id) REFERENCES scheduled_jobs(id) ON DELETE CASCADE
        )""")
        db.commit()


def calculate_next_run(
    schedule_type: str,
    run_at_iso: Optional[str] = None,
    time_of_day: Optional[str] = None,
    day_of_week: Optional[int] = None,
    interval_seconds: Optional[int] = None,
    tz_name: str = "Asia/Kolkata",
    after: Optional[datetime] = None,
) -> Optional[str]:
    """Calculate the next ISO 8601 run time strictly in the specified timezone."""
    tz = get_tz(tz_name)
    current = after or datetime.now(tz)
    if current.tzinfo is None:
        current = current.replace(tzinfo=tz)

    if schedule_type == "once":
        if not run_at_iso:
            return None
        try:
            target = datetime.fromisoformat(run_at_iso)
            if target.tzinfo is None:
                target = target.replace(tzinfo=tz)
            else:
                target = target.astimezone(tz)
            if target > current:
                return target.isoformat()
            return None
        except Exception:
            return None

    elif schedule_type == "daily":
        if not time_of_day:
            return None
        parts = [int(p) for p in time_of_day.split(":")[:3]]
        hour = parts[0]
        minute = parts[1] if len(parts) > 1 else 0
        second = parts[2] if len(parts) > 2 else 0

        candidate = current.replace(hour=hour, minute=minute, second=second, microsecond=0)
        if candidate <= current:
            candidate += timedelta(days=1)
        return candidate.isoformat()

    elif schedule_type == "weekly":
        if not time_of_day or day_of_week is None:
            return None
        parts = [int(p) for p in time_of_day.split(":")[:3]]
        hour = parts[0]
        minute = parts[1] if len(parts) > 1 else 0
        second = parts[2] if len(parts) > 2 else 0

        target_dow = int(day_of_week) % 7
        days_ahead = (target_dow - current.weekday()) % 7
        candidate = (current + timedelta(days=days_ahead)).replace(
            hour=hour, minute=minute, second=second, microsecond=0
        )
        if candidate <= current:
            candidate += timedelta(days=7)
        return candidate.isoformat()

    elif schedule_type == "interval":
        secs = max(5, int(interval_seconds or 60))
        candidate = current + timedelta(seconds=secs)
        return candidate.isoformat()

    return None


class OmniactScheduler:
    """Production-grade persistent scheduler with SQLite durability and graceful recovery."""

    def __init__(self):
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._wake_event = threading.Event()

    def start(self):
        with self._lock:
            if self._running:
                return
            init_scheduler_db()
            self._recover_interrupted_jobs()
            self._running = True
            self._stop_event.clear()
            self._wake_event.clear()
            self._thread = threading.Thread(target=self._worker_loop, daemon=True, name="OmniactSchedulerWorker")
            self._thread.start()
            logger.info("OMNIACT Persistent Scheduler started.")

    def stop(self):
        with self._lock:
            if not self._running:
                return
            self._running = False
            self._stop_event.set()
            self._wake_event.set()
            if self._thread and self._thread.is_alive():
                self._thread.join(timeout=3)
            logger.info("OMNIACT Persistent Scheduler stopped.")

    def notify_change(self):
        """Wake up the worker immediately when a job is added, updated, or paused."""
        self._wake_event.set()

    def _recover_interrupted_jobs(self):
        """Clean up jobs from previous crashes or ungraceful terminations."""
        try:
            with storage.connect() as db:
                # 1. Any executions stuck in 'running' were interrupted by backend restart
                now_str = now_tz().isoformat()
                db.execute(
                    """UPDATE job_executions
                       SET status = 'interrupted',
                           finished_at_iso = ?,
                           error_message = 'Process terminated unexpectedly during execution; safely recovered on restart.'
                       WHERE status = 'running'""",
                    (now_str,),
                )

                # 2. Audit missed jobs while the backend was offline
                rows = db.execute(
                    """SELECT * FROM scheduled_jobs WHERE enabled = 1 AND next_run_iso IS NOT NULL"""
                ).fetchall()

                current_time = now_tz()
                for row in rows:
                    job = dict(row)
                    next_run_str = job.get("next_run_iso")
                    if not next_run_str:
                        continue
                    try:
                        tz = get_tz(job.get("timezone_name"))
                        target = datetime.fromisoformat(next_run_str)
                        if target.tzinfo is None:
                            target = target.replace(tzinfo=tz)
                        else:
                            target = target.astimezone(tz)
                    except Exception:
                        continue

                    if target < current_time:
                        # Job was due while offline
                        diff_sec = (current_time - target).total_seconds()
                        sched_type = job["schedule_type"]
                        policy = job.get("recovery_policy", "coalesce")

                        if sched_type == "once":
                            if diff_sec > 3600 and job["job_type"] == "email":
                                # Never silently send outdated emails hours later
                                db.execute(
                                    """INSERT INTO job_executions (job_id, user_id, status, scheduled_for_iso, started_at_iso, finished_at_iso, error_message, result_summary)
                                       VALUES (?, ?, 'missed', ?, ?, ?, 'Automated email send suppressed after backend offline window.', 'Missed execution window while server was offline.')""",
                                    (job["id"], job["user_id"], next_run_str, now_str, now_str),
                                )
                                db.execute("UPDATE scheduled_jobs SET enabled = 0, next_run_iso = NULL WHERE id = ?", (job["id"],))
                            else:
                                # Safe reminder or catch-up
                                if policy == "run_once_on_recovery":
                                    logger.info(f"Queuing catch-up execution for missed one-time job {job['id']}")
                                else:
                                    db.execute(
                                        """INSERT INTO job_executions (job_id, user_id, status, scheduled_for_iso, started_at_iso, finished_at_iso, result_summary)
                                           VALUES (?, ?, 'missed', ?, ?, ?, 'Job scheduled run passed while server was offline.')""",
                                        (job["id"], job["user_id"], next_run_str, now_str, now_str),
                                    )
                                    db.execute("UPDATE scheduled_jobs SET enabled = 0, next_run_iso = NULL WHERE id = ?", (job["id"],))
                        else:
                            # Recurring: calculate next future time and coalesce
                            next_calc = calculate_next_run(
                                schedule_type=sched_type,
                                time_of_day=job.get("time_of_day"),
                                day_of_week=job.get("day_of_week"),
                                interval_seconds=job.get("interval_seconds"),
                                tz_name=job.get("timezone_name", DEFAULT_TIMEZONE),
                                after=current_time,
                            )
                            db.execute(
                                """UPDATE scheduled_jobs SET next_run_iso = ? WHERE id = ?""",
                                (next_calc, job["id"]),
                            )
                            db.execute(
                                """INSERT INTO job_executions (job_id, user_id, status, scheduled_for_iso, started_at_iso, finished_at_iso, result_summary)
                                   VALUES (?, ?, 'missed', ?, ?, ?, 'Coalesced recurring schedule after system reboot.')""",
                                (job["id"], job["user_id"], next_run_str, now_str, now_str),
                            )
                db.commit()
        except Exception as exc:
            logger.error(f"Error during scheduler startup recovery: {exc}")

    def _worker_loop(self):
        """Continuously checks for due jobs and dispatches them safely."""
        while not self._stop_event.is_set():
            try:
                due_jobs = self._poll_due_jobs()
                for job in due_jobs:
                    if self._stop_event.is_set():
                        break
                    # Run each job in its own thread so the polling loop is never blocked
                    threading.Thread(
                        target=self._execute_job_wrapper,
                        args=(job,),
                        daemon=True,
                        name=f"JobRunner-{job['id']}",
                    ).start()

                # Sleep until next event or timeout (1 second max)
                self._wake_event.wait(timeout=1.0)
                self._wake_event.clear()
            except Exception as exc:
                logger.error(f"Scheduler worker iteration error: {exc}")
                time.sleep(1.0)

    def _poll_due_jobs(self) -> List[Dict[str, Any]]:
        """Fetch all enabled jobs whose next_run_iso <= now."""
        results = []
        try:
            with storage.connect() as db:
                rows = db.execute(
                    """SELECT * FROM scheduled_jobs WHERE enabled = 1 AND next_run_iso IS NOT NULL ORDER BY next_run_iso ASC"""
                ).fetchall()

                for row in rows:
                    job = dict(row)
                    tz = get_tz(job.get("timezone_name"))
                    now_val = datetime.now(tz)
                    next_str = job.get("next_run_iso")
                    if not next_str:
                        continue
                    try:
                        target = datetime.fromisoformat(next_str)
                        if target.tzinfo is None:
                            target = target.replace(tzinfo=tz)
                        else:
                            target = target.astimezone(tz)
                        if target <= now_val:
                            results.append(job)
                    except Exception:
                        continue
        except Exception as exc:
            logger.error(f"Error polling due jobs: {exc}")
        return results

    def _execute_job_wrapper(self, job: Dict[str, Any]):
        """Executes a single job with database locking and telemetry logging."""
        job_id = job["id"]
        user_id = job["user_id"]
        tz_name = job.get("timezone_name", DEFAULT_TIMEZONE)
        tz = get_tz(tz_name)
        now_dt = datetime.now(tz)
        started_iso = now_dt.isoformat()
        scheduled_for = job.get("next_run_iso", started_iso)

        # 1. Advance next_run immediately or disable to prevent duplicate pickups
        sched_type = job["schedule_type"]
        if sched_type == "once":
            next_iso = None
            enabled_val = 0
        else:
            next_iso = calculate_next_run(
                schedule_type=sched_type,
                time_of_day=job.get("time_of_day"),
                day_of_week=job.get("day_of_week"),
                interval_seconds=job.get("interval_seconds"),
                tz_name=tz_name,
                after=now_dt,
            )
            enabled_val = 1

        exec_id = None
        start_time = time.time()
        try:
            with storage.connect() as db:
                # Create running execution record
                cur = db.execute(
                    """INSERT INTO job_executions (job_id, user_id, status, scheduled_for_iso, started_at_iso)
                       VALUES (?, ?, 'running', ?, ?)""",
                    (job_id, user_id, scheduled_for, started_iso),
                )
                exec_id = cur.lastrowid

                # Update job definition
                db.execute(
                    """UPDATE scheduled_jobs
                       SET next_run_iso = ?,
                           last_run_iso = ?,
                           enabled = ?,
                           total_runs = total_runs + 1,
                           updated_at = CURRENT_TIMESTAMP
                       WHERE id = ?""",
                    (next_iso, started_iso, enabled_val, job_id),
                )
                db.commit()

            # 2. Execute actual job logic
            result_summary, deliverables = self._dispatch_action(job)
            duration_ms = int((time.time() - start_time) * 1000)
            finished_iso = now_tz(tz_name).isoformat()

            with storage.connect() as db:
                db.execute(
                    """UPDATE job_executions
                       SET status = 'success',
                           finished_at_iso = ?,
                           duration_ms = ?,
                           result_summary = ?,
                           deliverables_json = ?
                       WHERE id = ?""",
                    (finished_iso, duration_ms, result_summary, json.dumps(deliverables), exec_id),
                )
                db.commit()

            logger.info(f"Job {job_id} ('{job['title']}') completed successfully in {duration_ms}ms")
        except Exception as exc:
            duration_ms = int((time.time() - start_time) * 1000)
            finished_iso = now_tz(tz_name).isoformat()
            err_str = f"{type(exc).__name__}: {str(exc)}"
            logger.error(f"Job {job_id} failed: {err_str}")

            if exec_id:
                try:
                    with storage.connect() as db:
                        db.execute(
                            """UPDATE job_executions
                               SET status = 'failed',
                                   finished_at_iso = ?,
                                   duration_ms = ?,
                                   error_message = ?,
                                   result_summary = 'Execution encountered an unhandled exception.'
                               WHERE id = ?""",
                            (finished_iso, duration_ms, err_str, exec_id),
                        )
                        db.commit()
                except Exception:
                    pass

    def _dispatch_action(self, job: Dict[str, Any]) -> tuple[str, list[dict]]:
        """Dispatch real tools and agent workflows based on job_type."""
        user_id = job["user_id"]
        job_type = job["job_type"]
        title = job["title"]
        try:
            payload = json.loads(job.get("payload_json") or "{}")
        except Exception:
            payload = {}

        deliverables: list[dict] = []

        # -------------------------------------------------------------
        # 1. REMINDER JOB
        # -------------------------------------------------------------
        if job_type == "reminder":
            reminder_text = payload.get("message") or title
            # Add to user tasks
            storage.add_task(user_id, f"🔔 Reminder: {reminder_text}", due_text="Triggered Now")

            # Native macOS notification if on Mac (non-blocking)
            try:
                import platform
                if platform.system() == "Darwin":
                    clean_msg = reminder_text.replace('"', '\\"').replace("'", "\\'")[:140]
                    clean_title = title.replace('"', '\\"').replace("'", "\\'")[:80]
                    import subprocess
                    subprocess.run(
                        ["osascript", "-e", f'display notification "{clean_msg}" with title "OMNIACT" subtitle "{clean_title}"'],
                        capture_output=True,
                        timeout=1.0,
                    )
            except Exception:
                pass

            # Post to web chat if a conversation exists
            try:
                import web_storage
                convs = web_storage.list_conversations(user_id)
                target_conv = convs[0]["id"] if convs else web_storage.create_conversation(user_id, "Automations & Reminders")
                web_storage.add_chat_message(
                    user_id,
                    target_conv,
                    "assistant",
                    f"⏰ **SCHEDULED REMINDER FIRED**\n\n> {reminder_text}\n\n*Triggered autonomously by OMNIACT Persistent Scheduler (In-App & OS Alert).*",
                )
            except Exception:
                pass

            return f"Reminder posted: '{reminder_text}'", []

        # -------------------------------------------------------------
        # 2. TASK TRIGGER JOB
        # -------------------------------------------------------------
        elif job_type == "task_trigger":
            task_id = payload.get("task_id")
            instruction = payload.get("instruction") or f"Execute task: {title}"
            auto_complete = payload.get("auto_complete", False)
            from taskpilot_natural_language import process_request
            reply = process_request(user_id, instruction)
            if not reply:
                from agent_core import ask
                reply = ask(user_id, instruction)

            # Only mark task completed if execution succeeded AND auto_complete was explicitly requested
            completed_str = "left in progress for user verification"
            if task_id and auto_complete and reply and "error" not in reply.lower() and "failed" not in reply.lower():
                storage.complete_task(user_id, int(task_id))
                completed_str = "marked completed"

            return f"Task triggered ({completed_str}): {reply[:120]}...", []

        # -------------------------------------------------------------
        # 3. WORKFLOW JOB (e.g. Daily email summary, weekly report)
        # -------------------------------------------------------------
        elif job_type == "workflow":
            instruction = payload.get("instruction") or payload.get("goal") or title
            from taskpilot_natural_language import process_request
            reply = process_request(user_id, instruction)
            if not reply:
                from agent_core import ask
                reply = ask(user_id, instruction)

            # Record in conversation
            try:
                import web_storage
                from api import extract_artifacts
                convs = web_storage.list_conversations(user_id)
                target_conv = convs[0]["id"] if convs else web_storage.create_conversation(user_id, "Automations")
                artifacts = extract_artifacts(user_id, reply) if reply else []
                deliverables = artifacts
                web_storage.add_chat_message(
                    user_id,
                    target_conv,
                    "assistant",
                    f"⚙️ **AUTONOMOUS WORKFLOW EXECUTED**\n\n**Goal:** {title}\n\n{reply}",
                    artifacts=artifacts,
                )
            except Exception:
                pass

            return f"Workflow completed. Result: {str(reply)[:160]}", deliverables

        # -------------------------------------------------------------
        # 4. EMAIL DELIVERY JOB (Approval-Gated Safety)
        # -------------------------------------------------------------
        elif job_type == "email":
            to = payload.get("to")
            subject = payload.get("subject") or "Scheduled Delivery"
            body = payload.get("body") or title
            attachment_path = payload.get("attachment_path")

            if not to:
                raise ValueError("Missing recipient email in scheduled job payload.")

            att_full = None
            if attachment_path:
                from ecosystem_documents import user_workspace
                ws = user_workspace(user_id).resolve()
                cand = (ws / attachment_path).resolve()
                if cand.is_file() and cand.is_relative_to(ws):
                    att_full = str(cand)

            # External email sending must remain approval-gated when scheduled via natural scheduler or flagged
            requires_approval = payload.get("requires_approval", False) or payload.get("approval_required", False)
            if requires_approval:
                import ecosystem_core
                preview_text = f"Scheduled email to {to}: '{subject}'"
                act_res = ecosystem_core.queue_action(
                    user_id=user_id,
                    action="gmail_send",
                    payload={"to": to, "subject": subject, "body": body, "attachment_path": att_full},
                    preview=preview_text,
                )
                appr_id = act_res.get("approval_id")

                try:
                    import web_storage
                    convs = web_storage.list_chat_conversations(user_id)
                    target_conv = convs[0]["id"] if convs else "conv_default"
                    web_storage.add_chat_message(
                        user_id,
                        target_conv,
                        "assistant",
                        f"⏰ **SCHEDULED EMAIL TRIGGERED (Awaiting Human Approval)**\n\n"
                        f"- **Recipient:** {to}\n"
                        f"- **Subject:** {subject}\n"
                        f"- **Approval ID:** `{appr_id}`\n\n"
                        f"In accordance with OMNIACT safety policy, scheduled external emails require approval before delivery. "
                        f"Reply **`approve`** or **`/approve {appr_id}`** to deliver.",
                    )
                except Exception:
                    pass

                return f"Scheduled email for {to} triggered and safely queued for human approval (Approval ID: {appr_id}).", []

            from ecosystem_google import gmail_send
            res = gmail_send(to=to, subject=subject, body=body, attachment_path=att_full)
            if not res.get("ok"):
                raise RuntimeError(res.get("error", "Gmail API failed to confirm send."))

            msg_id = res.get("message_id", "verified")
            return f"Email sent via Gmail API to {to} (Message ID: {msg_id})", []

        else:
            raise ValueError(f"Unknown job_type: '{job_type}'")


# Singleton instance
scheduler = OmniactScheduler()


# ---------------------------------------------------------------------------
# High-Level Management API
# ---------------------------------------------------------------------------
def create_job(
    user_id: str,
    title: str,
    job_type: str,
    schedule_type: str,
    run_at_iso: Optional[str] = None,
    time_of_day: Optional[str] = None,
    day_of_week: Optional[int] = None,
    interval_seconds: Optional[int] = None,
    timezone_name: str = "Asia/Kolkata",
    payload: Optional[Dict[str, Any]] = None,
    recovery_policy: str = "coalesce",
) -> Dict[str, Any]:
    """Create and register a new persistent scheduled job."""
    init_scheduler_db()
    job_id = f"job_{uuid.uuid4().hex[:10]}"
    payload_str = json.dumps(payload or {})
    tz_name = timezone_name or DEFAULT_TIMEZONE

    next_run = calculate_next_run(
        schedule_type=schedule_type,
        run_at_iso=run_at_iso,
        time_of_day=time_of_day,
        day_of_week=day_of_week,
        interval_seconds=interval_seconds,
        tz_name=tz_name,
    )

    with storage.connect() as db:
        db.execute(
            """INSERT INTO scheduled_jobs (
                id, user_id, title, job_type, schedule_type,
                run_at_iso, time_of_day, day_of_week, interval_seconds,
                timezone_name, payload_json, enabled, next_run_iso, recovery_policy
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)""",
            (
                job_id,
                user_id,
                title.strip()[:200],
                job_type,
                schedule_type,
                run_at_iso,
                time_of_day,
                day_of_week,
                interval_seconds,
                tz_name,
                payload_str,
                next_run,
                recovery_policy,
            ),
        )
        db.commit()

    scheduler.notify_change()
    return get_job(job_id) or {"id": job_id, "title": title, "next_run_iso": next_run}


def list_jobs(user_id: str, status_filter: str = "all") -> List[Dict[str, Any]]:
    init_scheduler_db()
    with storage.connect() as db:
        query = "SELECT * FROM scheduled_jobs WHERE user_id = ?"
        params: list[Any] = [user_id]
        if status_filter == "active":
            query += " AND enabled = 1"
        elif status_filter == "paused":
            query += " AND enabled = 0"
        query += " ORDER BY enabled DESC, next_run_iso ASC"

        rows = db.execute(query, params).fetchall()
        jobs = []
        for r in rows:
            item = dict(r)
            try:
                item["payload"] = json.loads(item.get("payload_json") or "{}")
            except Exception:
                item["payload"] = {}
            jobs.append(item)
        return jobs


def get_job(job_id: str) -> Optional[Dict[str, Any]]:
    init_scheduler_db()
    with storage.connect() as db:
        row = db.execute("SELECT * FROM scheduled_jobs WHERE id = ?", (job_id,)).fetchone()
        if not row:
            return None
        item = dict(row)
        try:
            item["payload"] = json.loads(item.get("payload_json") or "{}")
        except Exception:
            item["payload"] = {}
        return item


def pause_job(user_id: str, job_id: str) -> bool:
    with storage.connect() as db:
        cur = db.execute("UPDATE scheduled_jobs SET enabled = 0 WHERE id = ? AND user_id = ?", (job_id, user_id))
        db.commit()
        scheduler.notify_change()
        return bool(cur.rowcount)


def resume_job(user_id: str, job_id: str) -> bool:
    job = get_job(job_id)
    if not job or job["user_id"] != user_id:
        return False

    next_calc = calculate_next_run(
        schedule_type=job["schedule_type"],
        run_at_iso=job.get("run_at_iso"),
        time_of_day=job.get("time_of_day"),
        day_of_week=job.get("day_of_week"),
        interval_seconds=job.get("interval_seconds"),
        tz_name=job.get("timezone_name", DEFAULT_TIMEZONE),
    )

    with storage.connect() as db:
        cur = db.execute(
            "UPDATE scheduled_jobs SET enabled = 1, next_run_iso = ? WHERE id = ? AND user_id = ?",
            (next_calc, job_id, user_id),
        )
        db.commit()
        scheduler.notify_change()
        return bool(cur.rowcount)


def delete_job(user_id: str, job_id: str) -> bool:
    with storage.connect() as db:
        db.execute("DELETE FROM job_executions WHERE job_id = ? AND user_id = ?", (job_id, user_id))
        cur = db.execute("DELETE FROM scheduled_jobs WHERE id = ? AND user_id = ?", (job_id, user_id))
        db.commit()
        scheduler.notify_change()
        return bool(cur.rowcount)


def run_job_now(user_id: str, job_id: str) -> Dict[str, Any]:
    """Manually trigger a job out of band."""
    job = get_job(job_id)
    if not job or job["user_id"] != user_id:
        raise ValueError("Job not found or access denied")

    scheduler._execute_job_wrapper(job)
    return {"ok": True, "job_id": job_id, "triggered_now": True}


def list_executions(user_id: str, job_id: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
    init_scheduler_db()
    with storage.connect() as db:
        query = "SELECT * FROM job_executions WHERE user_id = ?"
        params: list[Any] = [user_id]
        if job_id:
            query += " AND job_id = ?"
            params.append(job_id)
        query += " ORDER BY id DESC LIMIT ?"
        params.append(limit)

        rows = db.execute(query, params).fetchall()
        records = []
        for r in rows:
            item = dict(r)
            try:
                item["deliverables"] = json.loads(item.get("deliverables_json") or "[]")
            except Exception:
                item["deliverables"] = []
            records.append(item)
        return records


def get_status() -> Dict[str, Any]:
    init_scheduler_db()
    with storage.connect() as db:
        active_count = db.execute("SELECT COUNT(*) FROM scheduled_jobs WHERE enabled = 1").fetchone()[0]
        total_count = db.execute("SELECT COUNT(*) FROM scheduled_jobs").fetchone()[0]
        total_runs = db.execute("SELECT COUNT(*) FROM job_executions").fetchone()[0]
        next_job = db.execute(
            "SELECT title, next_run_iso FROM scheduled_jobs WHERE enabled = 1 AND next_run_iso IS NOT NULL ORDER BY next_run_iso ASC LIMIT 1"
        ).fetchone()

    return {
        "running": scheduler._running,
        "active_jobs": active_count,
        "total_jobs": total_count,
        "total_runs": total_runs,
        "timezone": DEFAULT_TIMEZONE,
        "current_time_iso": now_tz().isoformat(),
        "next_scheduled_run": dict(next_job) if next_job else None,
    }


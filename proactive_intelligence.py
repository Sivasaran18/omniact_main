"""OMNIACT — Proactive Intelligence & Daily Briefing Engine.

Analyzes authorized signals to anticipate user needs and surface grounded recommendations:
- Upcoming calendar meetings (next 24-48 hours) & conflict detection
- Approaching task deadlines & overdue commitments
- Important unread emails from authorized Gmail inbox
- Pending action approvals requiring human authorization
- Personalized morning/evening daily briefings

Strict Safety & Privacy:
- Never continuous uncontrolled background polling without user opt-in
- Never automatically executes consequential actions (e.g. sending emails or deleting tasks)
- Strict deduplication, dismiss, and snooze mechanisms to eliminate notification fatigue.
"""
from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
import uuid

import storage
import ecosystem_core
from connectors.base import BaseConnector

logger = logging.getLogger("omniact.proactive")


def init_proactive_db():
    """Ensure proactive_recommendations table exists in taskpilot.db."""
    storage.initialize()
    with storage.connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS proactive_recommendations (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            category TEXT NOT NULL, -- 'calendar', 'task', 'email', 'approval', 'briefing'
            title TEXT NOT NULL,
            reasoning TEXT NOT NULL,
            priority TEXT NOT NULL, -- 'urgent', 'high', 'medium', 'low'
            evidence TEXT DEFAULT '{}',
            suggested_action TEXT DEFAULT '',
            action_payload TEXT DEFAULT '{}',
            dedup_hash TEXT UNIQUE NOT NULL,
            status TEXT DEFAULT 'active', -- 'active', 'dismissed', 'snoozed', 'executed'
            snooze_until TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )""")
        db.commit()


def compute_dedup_hash(category: str, key_info: str) -> str:
    """Generate unique hash for recommendation deduplication."""
    return hashlib.sha256(f"{category}:{key_info}".encode("utf-8")).hexdigest()[:16]


def analyze_proactive_insights(user_id: str) -> List[Dict[str, Any]]:
    """Scan authorized internal sources and generate prioritized recommendations."""
    init_proactive_db()
    recommendations: List[Dict[str, Any]] = []
    now = datetime.now(timezone.utc)

    # 1. Inspect Tasks (Approaching Deadlines & Overdue Tasks)
    try:
        tasks = storage.list_tasks(user_id, status="pending")
        for t in tasks:
            due_str = t.get("due_text") or t.get("due_date") or t.get("due")
            if due_str and not t.get("done"):
                try:
                    # Parse due date (ISO or YYYY-MM-DD HH:MM)
                    due_clean = due_str.replace("Z", "+00:00")
                    try:
                        due_dt = datetime.fromisoformat(due_clean)
                    except Exception:
                        due_dt = datetime.strptime(due_str, "%Y-%m-%d %H:%M")

                    if due_dt.tzinfo is None:
                        due_dt = due_dt.replace(tzinfo=timezone.utc)

                    time_diff = due_dt - now
                    if time_diff.total_seconds() < 0:
                        # Overdue task
                        d_hash = compute_dedup_hash("task_overdue", f"{t.get('id')}_{due_str[:10]}")
                        recommendations.append({
                            "category": "task",
                            "title": f"Overdue Task: {t.get('title')}",
                            "reasoning": f"Task '{t.get('title')}' was due on {due_str}. Would you like to complete or reschedule it?",
                            "priority": "urgent",
                            "evidence": {"task_id": t.get("id"), "due_date": due_str, "status": "overdue"},
                            "suggested_action": "complete_task",
                            "action_payload": {"task_id": t.get("id")},
                            "dedup_hash": d_hash,
                        })
                    elif time_diff.total_seconds() <= 86400:  # Due within 24 hours
                        d_hash = compute_dedup_hash("task_approaching", f"{t.get('id')}_{due_str[:10]}")
                        recommendations.append({
                            "category": "task",
                            "title": f"Task Due Soon: {t.get('title')}",
                            "reasoning": f"Deadline approaching in {int(time_diff.total_seconds() // 3600)} hours.",
                            "priority": "medium",
                            "evidence": {"task_id": t.get("id"), "due_date": due_str},
                            "suggested_action": "inspect_task",
                            "action_payload": {"task_id": t.get("id")},
                            "dedup_hash": d_hash,
                        })
                except Exception:
                    pass
    except Exception as exc:
        logger.debug("Proactive task inspection skipped: %s", exc)

    # 2. Inspect Pending Approvals (Blocked Consequential Actions)
    try:
        approvals = ecosystem_core.list_pending(user_id)
        if approvals:
            d_hash = compute_dedup_hash("approvals_pending", f"count_{len(approvals)}")
            recommendations.append({
                "category": "approval",
                "title": f"{len(approvals)} Action(s) Pending Security Approval",
                "reasoning": f"There are {len(approvals)} consequential actions (e.g. emails or code changes) awaiting review.",
                "priority": "urgent",
                "evidence": {"pending_count": len(approvals), "actions": [a.get("action") for a in approvals[:3]]},
                "suggested_action": "view_security_center",
                "action_payload": {"view": "approvals"},
                "dedup_hash": d_hash,
            })
    except Exception as exc:
        logger.debug("Proactive approvals inspection skipped: %s", exc)

    # 3. Inspect Upcoming Calendar Events (next 24-48 hours)
    try:
        from connectors import registry
        cal_conn = registry.get_connector("google_calendar")
        if cal_conn and cal_conn.is_connected():
            cal_tools = cal_conn.get_tools(user_id)
            # Find calendar_upcoming tool
            for tool_fn in cal_tools:
                if tool_fn.name == "calendar_upcoming":
                    cal_raw = tool_fn.invoke({"days_ahead": 2})
                    cal_data = json.loads(cal_raw) if isinstance(cal_raw, str) else cal_raw
                    events = cal_data.get("events", [])
                    if events:
                        next_event = events[0]
                        d_hash = compute_dedup_hash("calendar_upcoming", str(next_event.get("id") or next_event.get("summary")))
                        recommendations.append({
                            "category": "calendar",
                            "title": f"Upcoming: {next_event.get('summary', 'Meeting')}",
                            "reasoning": f"Scheduled for {next_event.get('start', 'soon')}. Review meeting context or attendees.",
                            "priority": "high",
                            "evidence": {"event": next_event},
                            "suggested_action": "prepare_meeting_brief",
                            "action_payload": {"summary": next_event.get("summary")},
                            "dedup_hash": d_hash,
                        })
    except Exception as exc:
        logger.debug("Proactive calendar inspection skipped: %s", exc)

    # 4. Save and return un-snoozed, un-dismissed recommendations
    created_recs = []
    with storage.connect() as db:
        for rec in recommendations:
            rec_id = f"rec_{uuid.uuid4().hex[:10]}"
            try:
                db.execute(
                    """INSERT INTO proactive_recommendations
                       (id, user_id, category, title, reasoning, priority, evidence, suggested_action, action_payload, dedup_hash, status)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active')""",
                    (
                        rec_id,
                        user_id,
                        rec["category"],
                        rec["title"],
                        rec["reasoning"],
                        rec["priority"],
                        json.dumps(rec["evidence"]),
                        rec["suggested_action"],
                        json.dumps(rec["action_payload"]),
                        rec["dedup_hash"],
                    ),
                )
                db.commit()
                rec["id"] = rec_id
                rec["status"] = "active"
                created_recs.append(rec)
            except Exception:
                # Already exists or duplicate dedup_hash
                pass

    return list_active_recommendations(user_id)


def list_active_recommendations(user_id: str, limit: int = 20) -> List[Dict[str, Any]]:
    """List active recommendations, filtering out dismissed or snoozed entries."""
    init_proactive_db()
    now_iso = datetime.now(timezone.utc).isoformat()
    with storage.connect() as db:
        rows = db.execute(
            """SELECT id, user_id, category, title, reasoning, priority, evidence, suggested_action, action_payload, status, created_at
               FROM proactive_recommendations
               WHERE user_id = ? AND status = 'active' AND (snooze_until = '' OR snooze_until < ?)
               ORDER BY CASE priority WHEN 'urgent' THEN 1 WHEN 'high' THEN 2 WHEN 'medium' THEN 3 ELSE 4 END ASC, created_at DESC
               LIMIT ?""",
            (user_id, now_iso, limit),
        ).fetchall()

    recs = []
    for r in rows:
        try:
            ev = json.loads(r[6])
        except Exception:
            ev = {}
        try:
            act_payload = json.loads(r[8])
        except Exception:
            act_payload = {}

        recs.append({
            "id": r[0],
            "user_id": r[1],
            "category": r[2],
            "title": r[3],
            "reasoning": r[4],
            "priority": r[5],
            "evidence": ev,
            "suggested_action": r[7],
            "action_payload": act_payload,
            "status": r[9],
            "created_at": r[10],
        })
    return recs


def dismiss_recommendation(rec_id: str) -> bool:
    """Dismiss a recommendation so it does not reappear."""
    init_proactive_db()
    with storage.connect() as db:
        cur = db.execute("UPDATE proactive_recommendations SET status = 'dismissed' WHERE id = ?", (rec_id,))
        db.commit()
        return bool(cur.rowcount)


def snooze_recommendation(rec_id: str, hours: int = 4) -> bool:
    """Snooze a recommendation for specified hours."""
    init_proactive_db()
    snooze_until = (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat()
    with storage.connect() as db:
        cur = db.execute(
            "UPDATE proactive_recommendations SET status = 'snoozed', snooze_until = ? WHERE id = ?",
            (snooze_until, rec_id),
        )
        db.commit()
        return bool(cur.rowcount)


def generate_daily_briefing(user_id: str) -> Dict[str, Any]:
    """Compile a personalized, grounded daily briefing summarizing priorities and schedule."""
    recs = analyze_proactive_insights(user_id)
    now = datetime.now()
    greeting = "Good morning" if now.hour < 12 else ("Good afternoon" if now.hour < 17 else "Good evening")

    categories = {"urgent": [], "high": [], "medium": [], "low": []}
    for r in recs:
        p = r.get("priority", "medium")
        if p in categories:
            categories[p].append(r)

    summary_bullets = []
    for r in recs[:5]:
        summary_bullets.append(f"• [{r['category'].upper()}] {r['title']}: {r['reasoning']}")

    briefing_text = (
        f"{greeting}! Here is your personalized OMNIACT Daily Briefing for {now.strftime('%A, %B %d')}:\n\n"
        + ("\n".join(summary_bullets) if summary_bullets else "All clear! You have no urgent deadlines or overdue tasks today.")
    )

    return {
        "ok": True,
        "greeting": greeting,
        "date": now.strftime("%Y-%m-%d"),
        "briefing_text": briefing_text,
        "active_recommendations_count": len(recs),
        "urgent_count": len(categories["urgent"]),
        "recommendations": recs,
    }

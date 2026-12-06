"""OMNIACT — Natural-Language Scheduling & Automation Parser.

Interprets natural-language scheduling instructions in English, Tamil, and Tanglish:
- One-time reminders ("Remind me tomorrow at 9 AM to study Java")
- Recurring workflows ("Every morning at 8, summarize my unread emails")
- Scheduled email deliveries ("Send the completed report to friend@example.com tomorrow at 10 AM")
- Weekly automations ("Every Sunday, create a weekly task summary")
Guarantees timezone awareness (Asia/Kolkata default) and transparent user authorization.
"""
from __future__ import annotations

import os
import re
from datetime import datetime, timedelta
from typing import Any, Dict, Optional, Tuple
import zoneinfo

import scheduler_core

EMAIL_RE = re.compile(r"(?<![\w@.+-])([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})(?![\w@.-])")
DAY_MAP = {
    "monday": 0, "mon": 0, "thingal": 0,
    "tuesday": 1, "tue": 1, "sevvai": 1,
    "wednesday": 2, "wed": 2, "budhan": 2,
    "thursday": 3, "thu": 3, "vyazhan": 3,
    "friday": 4, "fri": 4, "velli": 4,
    "saturday": 5, "sat": 5, "sani": 5,
    "sunday": 6, "sun": 6, "gnyayiru": 6,
}


def parse_time_of_day(text: str) -> Optional[str]:
    """Extract HH:MM:SS from text like '8 AM', '9:30 pm', '14:00', 'morning at 8'."""
    lower = text.lower()
    m = re.search(r'\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b', lower)
    if m:
        hr = int(m.group(1))
        mn = int(m.group(2) or 0)
        ampm = m.group(3)
        if ampm == "pm" and hr < 12:
            hr += 12
        elif ampm == "am" and hr == 12:
            hr = 0
        return f"{hr:02d}:{mn:02d}:00"

    # 24-hour match 'at 18:00'
    m2 = re.search(r'\b(?:at\s+)?([01]?\d|2[0-3]):([0-5]\d)\b', lower)
    if m2:
        return f"{int(m2.group(1)):02d}:{int(m2.group(2)):02d}:00"

    # Colloquial morning/evening
    m3 = re.search(r'\b(?:morning|kaalaila)\s*(?:at\s*)?(\d{1,2})\b', lower)
    if m3:
        hr = int(m3.group(1))
        return f"{hr:02d}:00:00"
    m4 = re.search(r'\b(?:evening|maalaila)\s*(?:at\s*)?(\d{1,2})\b', lower)
    if m4:
        hr = int(m4.group(1))
        if hr < 12:
            hr += 12
        return f"{hr:02d}:00:00"

    return None


def parse_schedule_instruction(user_id: str, message: str) -> Optional[Dict[str, Any]]:
    """Parse instructions and return a structured plan dictionary if scheduling is detected."""
    clean = message.strip()
    lower = clean.lower()
    tz_name = "Asia/Kolkata"
    tz = zoneinfo.ZoneInfo(tz_name)
    now = datetime.now(tz)

    # -------------------------------------------------------------
    # 0. STRICT SCHEDULER INTENT GUARD
    # -------------------------------------------------------------
    # Prevent immediate commands (e.g., "send a mail to...", "draft an email...", "create a doc...")
    # from ever being hijacked by the background scheduler.
    has_schedule_word = bool(
        re.search(r'\b(?:schedule|scheduled|scheduling|remind|reminders?|recurring|every|dhinamum|automate|automation|send\s+later|deliver\s+later)\b', lower)
    )
    has_explicit_future_timing = bool(
        re.search(r'\b(?:tomorrow|nalaiku|next\s+(?:week|month|monday|tuesday|wednesday|thursday|friday|saturday|sunday))\s+at\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?\b', lower)
        or re.search(r'\bat\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?\s+(?:tomorrow|nalaiku)\b', lower)
        or re.search(r'\bin\s+\d+\s*(?:mins?|minutes?|hours?|hrs?)\b', lower)
    )
    m_cancel = re.search(r'\b(?:cancel|delete|remove|stop|pause)\s+(?:scheduled\s+)?(?:job|automation|task|schedule)?\s*([a-zA-Z0-9_]{6,20})\b', clean, re.I)
    if not m_cancel:
        m_cancel = re.search(r'^(?:/cancel|cancel)\s+([a-zA-Z0-9_]{6,20})$', clean, re.I)

    is_list_instruction = bool(
        re.search(r'^(?:list|show|view|check)\s+(?:all\s+)?(?:active\s+|scheduled\s+)?(?:jobs|automations|schedules)\b', lower)
    )

    if not (has_schedule_word or has_explicit_future_timing or m_cancel or is_list_instruction):
        return None

    # Handle cancellation requests
    if m_cancel:
        target_id = m_cancel.group(1).strip()
        return {
            "kind": "cancel_job",
            "job_id": target_id,
        }

    # Handle list scheduled jobs requests
    if is_list_instruction:
        return {
            "kind": "list_jobs",
        }

    # -------------------------------------------------------------
    # 1. REMINDERS ("Remind me tomorrow at 9 AM to study Java")
    # -------------------------------------------------------------
    m_remind = re.search(r'\bremind\s+(?:me\s+)?(?:to\s+|about\s+)?(.+)', clean, re.I)
    if (m_remind and ("tomorrow" in lower or "today" in lower or " at " in lower or "morning" in lower or "evening" in lower or "in " in lower)) or \
       ("remind pannu" in lower):

        # Extract timing
        target_dt: Optional[datetime] = None
        reminder_content = clean

        # Check relative "in X minutes/hours"
        m_rel = re.search(r'\bin\s+(\d+)\s*(mins?|minutes?|hours?|hrs?)\b', lower)
        if m_rel:
            amount = int(m_rel.group(1))
            unit = m_rel.group(2)
            if "min" in unit:
                target_dt = now + timedelta(minutes=amount)
            else:
                target_dt = now + timedelta(hours=amount)
            reminder_content = re.sub(r'\bin\s+\d+\s*(?:mins?|minutes?|hours?|hrs?)\b', '', reminder_content, flags=re.I)

        # Check "tomorrow at HH:MM AM/PM"
        if not target_dt and ("tomorrow" in lower or "nalaiku" in lower):
            tod = parse_time_of_day(lower) or "09:00:00"
            parts = [int(p) for p in tod.split(":")[:3]]
            target_dt = (now + timedelta(days=1)).replace(hour=parts[0], minute=parts[1], second=parts[2], microsecond=0)
            reminder_content = re.sub(r'\b(tomorrow|nalaiku)(?:\s+at\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?)?\b', '', reminder_content, flags=re.I)

        # Check "today at HH:MM AM/PM"
        if not target_dt and "today" in lower:
            parsed_tod = parse_time_of_day(lower)
            if parsed_tod:
                parts = [int(p) for p in parsed_tod.split(":")[:3]]
                candidate = now.replace(hour=parts[0], minute=parts[1], second=parts[2], microsecond=0)
                if candidate > now:
                    target_dt = candidate
                else:
                    target_dt = (now + timedelta(days=1)).replace(hour=parts[0], minute=parts[1], second=parts[2], microsecond=0)
                reminder_content = re.sub(r'\btoday(?:\s+at\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?)?\b', '', reminder_content, flags=re.I)

        # Clean reminder content
        reminder_content = re.sub(r'^(?:please\s+)?remind\s+(?:me\s+)?(?:to\s+|about\s+|that\s+)?', '', reminder_content, flags=re.I)
        reminder_content = re.sub(r'\s+remind\s+pannu$', '', reminder_content, flags=re.I)
        reminder_content = re.sub(r'\s+at\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?\b', '', reminder_content, flags=re.I).strip(" ,.")

        if target_dt:
            title = reminder_content.strip() or "Scheduled Reminder"
            return {
                "kind": "schedule_executed",
                "job_type": "reminder",
                "schedule_type": "once",
                "title": title,
                "run_at_iso": target_dt.isoformat(),
                "timezone_name": tz_name,
                "payload": {"message": title},
            }

    # -------------------------------------------------------------
    # 2. RECURRING AUTOMATIONS ("Every morning at 8, summarize my unread emails")
    # -------------------------------------------------------------
    if lower.startswith("every ") or " dhinamum " in lower or lower.startswith("dhinamum ") or " every " in lower:
        # Check weekly ("every Sunday at 6 PM")
        for day_name, dow_int in DAY_MAP.items():
            if f"every {day_name}" in lower or f"{day_name} thorum" in lower:
                tod = parse_time_of_day(lower) or "18:00:00"
                # Extract action description
                action = clean
                action = re.sub(r'\bevery\s+' + day_name + r'(?:\s+at\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?)?,?\s*', '', action, flags=re.I)
                action = action.strip(" ,.")
                return {
                    "kind": "schedule_executed",
                    "job_type": "workflow",
                    "schedule_type": "weekly",
                    "day_of_week": dow_int,
                    "time_of_day": tod,
                    "title": action or f"Weekly {day_name.capitalize()} Automation",
                    "timezone_name": tz_name,
                    "payload": {"instruction": action or f"Execute weekly automation for {day_name}"},
                }

        # Check daily ("every morning at 8", "every day at 9 AM", "every morning")
        if re.search(r'\bevery\s+(?:morning|day|kaalai)\b', lower) or "dhinamum" in lower:
            tod = parse_time_of_day(lower) or "08:00:00"
            action = clean
            action = re.sub(r'\bevery\s+(?:morning|day|kaalai)(?:\s+at\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?)?,?\s*', '', action, flags=re.I)
            action = re.sub(r'\bdhinamum\s*(?:kaalai(?:la)?)?\s*', '', action, flags=re.I)
            action = action.strip(" ,.")
            return {
                "kind": "schedule_executed",
                "job_type": "workflow",
                "schedule_type": "daily",
                "time_of_day": tod,
                "title": action or "Daily Morning Automation",
                "timezone_name": tz_name,
                "payload": {"instruction": action or "Summarize unread emails and tasks"},
            }

        # Check recurring interval ("every 2 hours", "every 30 minutes")
        m_int = re.search(r'\bevery\s+(\d+)\s*(minutes?|mins?|hours?|hrs?)\b', lower)
        if m_int:
            val = int(m_int.group(1))
            unit = m_int.group(2)
            secs = val * 60 if "min" in unit else val * 3600
            action = clean
            action = re.sub(r'\bevery\s+\d+\s*(?:minutes?|mins?|hours?|hrs?),?\s*', '', action, flags=re.I).strip(" ,.")
            return {
                "kind": "schedule_executed",
                "job_type": "workflow",
                "schedule_type": "interval",
                "interval_seconds": secs,
                "title": action or f"Recurring Automation (Every {val} {unit})",
                "timezone_name": tz_name,
                "payload": {"instruction": action or "Periodic check"},
            }

    # -------------------------------------------------------------
    # 3. SCHEDULED EMAIL DELIVERY ("Schedule an email to x@example.com tomorrow at 10 AM" or "Schedule this email for tomorrow at 10 AM")
    # -------------------------------------------------------------
    emails = EMAIL_RE.findall(clean)
    is_email_schedule_request = bool(
        ("schedule" in lower or "send later" in lower or "deliver later" in lower or "automate" in lower)
        and ("email" in lower or "mail" in lower or "message" in lower)
    ) or (
        len(emails) == 1 and ("send" in lower or "email" in lower or "mail" in lower or "deliver" in lower)
        and bool(
            re.search(r'\b(?:schedule|scheduled|send\s+later|deliver\s+later|automate)\b', lower)
            or re.search(r'\b(?:tomorrow|nalaiku|next\s+(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|week))\s+at\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?\b', lower)
            or re.search(r'\bat\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?\s+(?:tomorrow|nalaiku)\b', lower)
        )
    )

    if is_email_schedule_request:
        parsed_email_tod = parse_time_of_day(lower)
        if not parsed_email_tod:
            if "morning" in lower:
                email_tod = "09:00:00"
            elif "evening" in lower:
                email_tod = "18:00:00"
            elif "afternoon" in lower:
                email_tod = "14:00:00"
            else:
                email_tod = "10:00:00"
        else:
            email_tod = parsed_email_tod

        parts = [int(p) for p in email_tod.split(":")[:3]]
        target_dt = (now + timedelta(days=1)).replace(hour=parts[0], minute=parts[1], second=parts[2], microsecond=0)

        to_email = emails[0] if emails else ""
        if not to_email:
            try:
                import ecosystem_google
                oauth_status = ecosystem_google.get_google_oauth_status()
                acc = oauth_status.get("account")
                if acc and "@" in acc and not acc.lower().startswith("google workspace"):
                    to_email = acc
                else:
                    to_email = os.environ.get("GOOGLE_USER_EMAIL") or os.environ.get("TASKPILOT_DEFAULT_EMAIL", "recipient@organization.internal")
            except Exception:
                to_email = "recipient@organization.internal"

        subject = "Scheduled Communication"
        if "offer" in lower:
            subject = "Acceptance of Offer – Talent Acquisition Intern"
        elif "itinerary" in lower:
            subject = "Scheduled Travel Itinerary"

        att = None
        m_file = re.search(r'([A-Za-z0-9_-]+\.(?:pdf|docx|md|txt))', clean)
        if m_file:
            att = m_file.group(1)

        return {
            "kind": "schedule_executed",
            "job_type": "email",
            "schedule_type": "once",
            "title": f"Scheduled Email to {to_email} ({target_dt.strftime('%b %d, %H:%M')})",
            "run_at_iso": target_dt.isoformat(),
            "timezone_name": tz_name,
            "payload": {
                "to": to_email,
                "subject": subject,
                "body": f"Here is the scheduled delivery: {clean}",
                "attachment_path": att,
                "requires_approval": True,
            },
        }

    return None


def execute_schedule_plan(user_id: str, plan: Dict[str, Any]) -> str:
    """Register the plan in SQLite scheduler and return a clear, human-readable confirmation."""
    kind = plan.get("kind")
    if kind == "cancel_job":
        target_id = plan.get("job_id", "").strip()
        job = scheduler_core.get_job(target_id)
        if not job or job.get("user_id") != user_id:
            # Check if there is an active job matching part of the id or email
            all_jobs = scheduler_core.list_jobs(user_id)
            match = next((j for j in all_jobs if target_id in j["id"]), None)
            if match:
                job = match
                target_id = match["id"]
            else:
                return f"No scheduled automation found with ID `{target_id}`. Use `list automations` to view active jobs."

        deleted = scheduler_core.delete_job(user_id, target_id)
        if deleted:
            return (
                f"### Scheduled Automation Cancelled Successfully\n\n"
                f"- **Job ID:** `{target_id}`\n"
                f"- **Title:** {job.get('title')}\n"
                f"- **Job Type:** {job.get('job_type', '').title()}\n"
                f"- **Status:** Cancelled and permanently removed from scheduler.\n\n"
                f"The scheduled background task has been neutralized. It will not execute."
            )
        return f"Failed to cancel scheduled job `{target_id}`."

    if kind == "list_jobs":
        jobs = scheduler_core.list_jobs(user_id)
        if not jobs:
            return "### Scheduled Automations\n\nNo scheduled automations currently exist."
        lines = [f"### Scheduled Automations ({len(jobs)} total)\n"]
        for j in jobs:
            status_badge = "Active" if j.get("enabled") else "Paused"
            next_run = j.get("next_run_iso") or "None"
            lines.append(f"- **`{j.get('id')}`**: {j.get('title')} ({status_badge}) — Next run: `{next_run}`")
        return "\n".join(lines)

    job = scheduler_core.create_job(
        user_id=user_id,
        title=plan["title"],
        job_type=plan["job_type"],
        schedule_type=plan["schedule_type"],
        run_at_iso=plan.get("run_at_iso"),
        time_of_day=plan.get("time_of_day"),
        day_of_week=plan.get("day_of_week"),
        interval_seconds=plan.get("interval_seconds"),
        timezone_name=plan.get("timezone_name", "Asia/Kolkata"),
        payload=plan.get("payload", {}),
    )

    tz_str = plan.get("timezone_name", "Asia/Kolkata")
    next_run = job.get("next_run_iso") or "Active"
    job_type = plan["job_type"].capitalize()
    sched_type = plan["schedule_type"].capitalize()

    formatted_time = next_run
    try:
        dt = datetime.fromisoformat(next_run)
        formatted_time = dt.strftime("%A, %B %d, %Y at %I:%M %p") + f" ({tz_str})"
    except Exception:
        pass

    reply = (
        f"🗓️ **AUTONOMOUS SCHEDULE REGISTERED**\n\n"
        f"• **Action / Title:** {job['title']}\n"
        f"• **Type:** {job_type} ({sched_type})\n"
        f"• **Next Scheduled Run:** {formatted_time}\n"
        f"• **Job ID:** `{job['id']}`\n"
        f"• **Durability:** Persisted in SQLite. Survives backend restarts.\n"
        f"• **Autonomous Trigger:** OMNIACT will execute this automatically when the due time arrives.\n\n"
        f"*Note: Background execution requires your Mac and local services to remain active.*"
    )
    return reply


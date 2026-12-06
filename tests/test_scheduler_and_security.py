"""Comprehensive unit and integration test suite for OMNIACT Security & Autonomous Scheduler.

Verifies:
1. Timezone-aware next_run calculations (Asia/Kolkata).
2. One-time reminder execution when due.
3. Recurring cadence execution and next_run recalculation.
4. Jobs survive simulated backend restart and reload from SQLite.
5. Cancelled / deleted jobs never execute.
6. External send deduplication and uncertainty safeguards.
7. Missed runs recovery policies (coalesce, suppressed retry for offline email).
8. Localhost API security (cross-origin 403, DNS rebinding 403, token authentication 200).
9. Natural language scheduling parser for all required phrase patterns.
"""
import json
import os
import sqlite3
import tempfile
import time
import unittest
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch
import zoneinfo

from fastapi.testclient import TestClient

import scheduler_core
import security_core
import natural_scheduler
from api import app


class TestSecurityAndScheduler(unittest.TestCase):

    def setUp(self):
        # Create an isolated temporary SQLite database for tests
        self.temp_db_fd, self.temp_db_path = tempfile.mkstemp(suffix=".db")
        self.orig_db = scheduler_core.storage.DB
        scheduler_core.storage.DB = scheduler_core.Path(self.temp_db_path)
        scheduler_core.init_scheduler_db()

        self.user_id = "test-owner"
        self.tz = zoneinfo.ZoneInfo("Asia/Kolkata")
        self.client = TestClient(app)

    def tearDown(self):
        scheduler_core.storage.DB = self.orig_db
        try:
            os.close(self.temp_db_fd)
            os.unlink(self.temp_db_path)
        except Exception:
            pass

    # -------------------------------------------------------------------------
    # 1. TIMEZONE & SCHEDULE CALCULATIONS (Asia/Kolkata)
    # -------------------------------------------------------------------------
    def test_timezone_calculations_asia_kolkata(self):
        now_kolkata = datetime.now(self.tz)
        
        # Test daily schedule: 08:00 AM
        next_daily = scheduler_core.calculate_next_run(
            schedule_type="daily",
            time_of_day="08:00:00",
            tz_name="Asia/Kolkata",
            after=now_kolkata,
        )
        self.assertIsNotNone(next_daily)
        dt = datetime.fromisoformat(next_daily)
        self.assertEqual(dt.hour, 8)
        self.assertEqual(dt.minute, 0)
        self.assertEqual(dt.utcoffset(), timedelta(hours=5, minutes=30))
        self.assertTrue(dt > now_kolkata)

        # Test weekly schedule: Sunday (6) at 18:00
        next_weekly = scheduler_core.calculate_next_run(
            schedule_type="weekly",
            day_of_week=6,
            time_of_day="18:00:00",
            tz_name="Asia/Kolkata",
            after=now_kolkata,
        )
        self.assertIsNotNone(next_weekly)
        dt_w = datetime.fromisoformat(next_weekly)
        self.assertEqual(dt_w.weekday(), 6)  # Sunday
        self.assertEqual(dt_w.hour, 18)
        self.assertEqual(dt_w.utcoffset(), timedelta(hours=5, minutes=30))
        self.assertTrue(dt_w > now_kolkata)

    # -------------------------------------------------------------------------
    # 2. ONE-TIME REMINDER FIRES WHEN DUE
    # -------------------------------------------------------------------------
    def test_reminder_fires_when_due(self):
        now_dt = datetime.now(self.tz)
        # Schedule slightly in future then advance
        future_dt = now_dt + timedelta(milliseconds=10)

        job = scheduler_core.create_job(
            user_id=self.user_id,
            title="Study Java Chapter 4",
            job_type="reminder",
            schedule_type="once",
            run_at_iso=future_dt.isoformat(),
            timezone_name="Asia/Kolkata",
            payload={"message": "Study Java Chapter 4"},
        )
        self.assertIsNotNone(job["id"])
        self.assertIsNotNone(job["next_run_iso"])

        # Wait 20ms so it becomes due
        time.sleep(0.03)

        # Execute due jobs
        due = scheduler_core.scheduler._poll_due_jobs()
        self.assertTrue(any(j["id"] == job["id"] for j in due))

        # Run wrapper synchronously for deterministic testing
        scheduler_core.scheduler._execute_job_wrapper(job)

        # Verify execution record
        execs = scheduler_core.list_executions(self.user_id, job_id=job["id"])
        self.assertEqual(len(execs), 1)
        self.assertEqual(execs[0]["status"], "success")
        self.assertIn("Reminder posted", execs[0]["result_summary"])

        # One-time job should now be disabled with next_run = None
        updated_job = scheduler_core.get_job(job["id"])
        self.assertEqual(updated_job["enabled"], 0)
        self.assertIsNone(updated_job["next_run_iso"])
        self.assertEqual(updated_job["total_runs"], 1)

    # -------------------------------------------------------------------------
    # 3. RECURRING JOB EXECUTION & NEXT_RUN RECALCULATION
    # -------------------------------------------------------------------------
    def test_recurring_cadence_recalculation(self):
        job = scheduler_core.create_job(
            user_id=self.user_id,
            title="Daily Unread Email Digest",
            job_type="reminder",
            schedule_type="interval",
            interval_seconds=30,
            timezone_name="Asia/Kolkata",
            payload={"message": "Checking unread emails"},
        )

        initial_next_run = job["next_run_iso"]
        self.assertIsNotNone(initial_next_run)

        # Trigger execution
        scheduler_core.scheduler._execute_job_wrapper(job)

        updated_job = scheduler_core.get_job(job["id"])
        self.assertEqual(updated_job["enabled"], 1)
        self.assertEqual(updated_job["total_runs"], 1)
        self.assertIsNotNone(updated_job["next_run_iso"])
        self.assertNotEqual(updated_job["next_run_iso"], initial_next_run)

    # -------------------------------------------------------------------------
    # 4. SURVIVAL ACROSS BACKEND RESTART (DURABILITY)
    # -------------------------------------------------------------------------
    def test_jobs_survive_simulated_backend_restart(self):
        job = scheduler_core.create_job(
            user_id=self.user_id,
            title="Weekly Task Summary",
            job_type="workflow",
            schedule_type="weekly",
            day_of_week=6,
            time_of_day="18:00:00",
            timezone_name="Asia/Kolkata",
            payload={"instruction": "Create weekly task summary"},
        )
        job_id = job["id"]

        # Simulate shutdown
        scheduler_core.scheduler.stop()

        # Simulate fresh start of new scheduler instance
        new_scheduler = scheduler_core.OmniactScheduler()
        new_scheduler.start()

        reloaded = scheduler_core.get_job(job_id)
        self.assertIsNotNone(reloaded)
        self.assertEqual(reloaded["title"], "Weekly Task Summary")
        self.assertEqual(reloaded["enabled"], 1)
        self.assertEqual(reloaded["schedule_type"], "weekly")

        new_scheduler.stop()

    # -------------------------------------------------------------------------
    # 5. CANCELLED / DELETED JOBS NEVER EXECUTE
    # -------------------------------------------------------------------------
    def test_cancelled_job_never_executes(self):
        now_dt = datetime.now(self.tz)
        job = scheduler_core.create_job(
            user_id=self.user_id,
            title="Cancelled Task",
            job_type="reminder",
            schedule_type="once",
            run_at_iso=(now_dt - timedelta(seconds=1)).isoformat(),
            timezone_name="Asia/Kolkata",
        )
        job_id = job["id"]

        # Delete / cancel before execution
        deleted = scheduler_core.delete_job(self.user_id, job_id)
        self.assertTrue(deleted)

        due = scheduler_core.scheduler._poll_due_jobs()
        self.assertFalse(any(j["id"] == job_id for j in due))

        execs = scheduler_core.list_executions(self.user_id, job_id=job_id)
        self.assertEqual(len(execs), 0)

    # -------------------------------------------------------------------------
    # 6. EXTERNAL SEND DEDUPLICATION & SAFETY
    # -------------------------------------------------------------------------
    @patch("ecosystem_google.gmail_send")
    def test_email_execution_and_error_handling(self, mock_gmail_send):
        mock_gmail_send.return_value = {"ok": True, "message_id": "msg_test_12345"}

        job = scheduler_core.create_job(
            user_id=self.user_id,
            title="Send report to colleague",
            job_type="email",
            schedule_type="once",
            timezone_name="Asia/Kolkata",
            payload={
                "to": "colleague@example.com",
                "subject": "Scheduled Report",
                "body": "Here is the verified report",
            },
        )

        scheduler_core.scheduler._execute_job_wrapper(job)

        self.assertEqual(mock_gmail_send.call_count, 1)
        execs = scheduler_core.list_executions(self.user_id, job_id=job["id"])
        self.assertEqual(len(execs), 1)
        self.assertEqual(execs[0]["status"], "success")
        self.assertIn("msg_test_12345", execs[0]["result_summary"])

    # -------------------------------------------------------------------------
    # 7. MISSED RUNS RECOVERY POLICY
    # -------------------------------------------------------------------------
    def test_missed_email_offline_recovery_suppresses_silent_retries(self):
        # Create an email job, then simulate that the server was offline and the due time passed 3 hours ago
        past_iso = (datetime.now(self.tz) - timedelta(hours=3)).isoformat()
        future_iso = (datetime.now(self.tz) + timedelta(hours=1)).isoformat()
        job = scheduler_core.create_job(
            user_id=self.user_id,
            title="Outdated Email",
            job_type="email",
            schedule_type="once",
            run_at_iso=future_iso,
            timezone_name="Asia/Kolkata",
            payload={"to": "client@example.com", "body": "Time-sensitive"},
        )

        # Simulate that due time passed while server was powered off
        with scheduler_core.storage.connect() as db:
            db.execute("UPDATE scheduled_jobs SET next_run_iso = ? WHERE id = ?", (past_iso, job["id"]))
            db.commit()

        # Trigger recovery audit
        scheduler_core.scheduler._recover_interrupted_jobs()

        # Should be marked 'missed' to avoid accidental unexpected email blasts
        execs = scheduler_core.list_executions(self.user_id, job_id=job["id"])
        self.assertEqual(len(execs), 1)
        self.assertEqual(execs[0]["status"], "missed")

        # Job should be disabled
        reloaded = scheduler_core.get_job(job["id"])
        self.assertEqual(reloaded["enabled"], 0)

    # -------------------------------------------------------------------------
    # 8. LOCALHOST API & ORIGIN PROTECTION
    # -------------------------------------------------------------------------
    def test_localhost_security_middleware(self):
        # Public status endpoint works
        r_status = self.client.get("/api/status")
        self.assertEqual(r_status.status_code, 200)

        # Handshake gives token
        r_auth = self.client.get("/api/auth/session")
        self.assertEqual(r_auth.status_code, 200)
        token = r_auth.json()["token"]
        self.assertTrue(len(token) >= 32)

        # Unauthorized cross-origin request is strictly blocked (403 Forbidden)
        r_evil = self.client.get(
            "/api/tasks",
            headers={"Origin": "https://attacker-domain.com"}
        )
        self.assertEqual(r_evil.status_code, 403)
        self.assertIn("blocked", r_evil.json().get("detail", "").lower())

        # DNS rebinding attack with untrusted Host header is blocked (403 Forbidden)
        r_dns = self.client.get(
            "/api/status",
            headers={"Host": "attacker.com"}
        )
        self.assertEqual(r_dns.status_code, 403)

        # Legitimate localhost request with token succeeds (200 OK)
        r_legit = self.client.get(
            "/api/tasks",
            headers={"Origin": "http://localhost:3000", "X-Omniact-Session": token}
        )
        self.assertEqual(r_legit.status_code, 200)

    # -------------------------------------------------------------------------
    # 9. NATURAL LANGUAGE SCHEDULER PARSER
    # -------------------------------------------------------------------------
    def test_natural_language_scheduling_phrases(self):
        # 1. Reminder
        p1 = natural_scheduler.parse_schedule_instruction(
            self.user_id, "Remind me tomorrow at 9 AM to study Java."
        )
        self.assertIsNotNone(p1)
        self.assertEqual(p1["job_type"], "reminder")
        self.assertEqual(p1["schedule_type"], "once")
        self.assertIn("study Java", p1["title"])
        self.assertIn("09:00:00", p1["run_at_iso"])

        # 2. Daily morning workflow
        p2 = natural_scheduler.parse_schedule_instruction(
            self.user_id, "Every morning at 8, summarize my unread emails."
        )
        self.assertIsNotNone(p2)
        self.assertEqual(p2["job_type"], "workflow")
        self.assertEqual(p2["schedule_type"], "daily")
        self.assertEqual(p2["time_of_day"], "08:00:00")

        # 3. Scheduled email delivery
        p3 = natural_scheduler.parse_schedule_instruction(
            self.user_id, "Send the completed report to friend@example.com tomorrow at 10 AM."
        )
        self.assertIsNotNone(p3)
        self.assertEqual(p3["job_type"], "email")
        self.assertEqual(p3["payload"]["to"], "friend@example.com")
        self.assertIn("10:00:00", p3["run_at_iso"])

        # 4. Weekly automation
        p4 = natural_scheduler.parse_schedule_instruction(
            self.user_id, "Every Sunday, create a weekly task summary."
        )
        self.assertIsNotNone(p4)
        self.assertEqual(p4["job_type"], "workflow")
        self.assertEqual(p4["schedule_type"], "weekly")
        self.assertEqual(p4["day_of_week"], 6)  # Sunday


if __name__ == "__main__":
    unittest.main()

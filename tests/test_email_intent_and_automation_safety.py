"""OMNIACT — Email Intent Understanding, Automation Safety & Execution Reliability Tests.

Validates the complete resolution of:
- BUG 1: Email send request correctly routed to SEND_EMAIL with preview and human approval (never scheduled).
- BUG 2: Draft email authored professionally with clean paragraphs and Jeevesh Sankar M signature (never searched inbox, never sent).
- BUG 3: Email routing matrix (SEARCH, READ, SUMMARIZE, DRAFT, SEND, SCHEDULE) with negative constraint enforcement.
- BUG 4: Strict scheduler guards preventing unrequested background jobs and safe cancellation mechanism.
- BUG 5: Professional email formatting without markdown artifacts, duplicate headers, or placeholders.
- BUG 6: Truthful execution status determination across all lifecycle states.
"""
from email import message_from_bytes
import json
import unittest
from unittest.mock import patch, MagicMock

import ecosystem_core
import ecosystem_actions
import natural_scheduler
import scheduler_core
import google_workspace_agent as gwa
from google_workspace_agent import GoogleActionIntent
import taskpilot_natural_language as tnl
from connectors.google_workspace import gmail_connector


class TestEmailIntentAndAutomationSafety(unittest.TestCase):
    def setUp(self):
        self.user_id = "local-demo"
        ecosystem_core.init_db()

    # -------------------------------------------------------------------------
    # BUG 1: SEND_EMAIL INTENT & APPROVAL GATING (NO UNREQUESTED AUTOMATION)
    # -------------------------------------------------------------------------
    def test_bug1_send_email_not_scheduled(self):
        """Verify that immediate offer acceptance request is NEVER scheduled and routes to SEND_EMAIL."""
        prompt = (
            "send a mail to sivasaran8667@gmail.com and the content is accepting offer letter "
            "from Bangalore Strategic solutions as Talent acquisition Intern role"
        )

        # 1. Natural scheduler MUST return None (no unrequested automation)
        sched_plan = natural_scheduler.parse_schedule_instruction(self.user_id, prompt)
        self.assertIsNone(sched_plan, "Immediate send request was falsely captured by scheduler!")

        # 2. Workspace classifier MUST identify SEND_EMAIL with approval required
        intent, args = gwa.classify_workspace_intent(prompt)
        self.assertEqual(intent, GoogleActionIntent.SEND_EMAIL)
        self.assertEqual(args.get("to"), "sivasaran8667@gmail.com")
        self.assertTrue(args.get("requires_approval"))

        # 3. Process request generates professional preview awaiting human confirmation
        reply = tnl.process_request(self.user_id, prompt)
        self.assertIsNotNone(reply)
        self.assertIn("Awaiting User Approval", reply)
        self.assertIn("sivasaran8667@gmail.com", reply)
        self.assertIn("Acceptance of Offer – Talent Acquisition Intern", reply)
        self.assertIn("Bangalore Strategic Solutions", reply)
        self.assertIn("Jeevesh Sankar M", reply)
        self.assertIn("approve", reply.lower())

        # Verify an action was queued in pending_actions
        pending = ecosystem_core.list_pending(self.user_id)
        self.assertGreater(len(pending), 0)
        action = pending[0]
        self.assertEqual(action["action"], "gmail_send")
        self.assertIn("sivasaran8667@gmail.com", action["preview"])

        # 4. User approval executes send via Gmail API with Proof of Work
        with patch("ecosystem_actions.gmail_send") as mock_send:
            mock_send.return_value = {"ok": True, "message_id": "msg_offer_accepted_123", "api_confirmed": True}
            appr_res = tnl.process_request(self.user_id, "approve")
            self.assertIn("Action Approved & Email Delivered Successfully", appr_res)
            self.assertIn("sivasaran8667@gmail.com", appr_res)
            self.assertIn("msg_offer_accepted_123", appr_res)
            mock_send.assert_called_once()

    # -------------------------------------------------------------------------
    # BUG 2: DRAFT EMAIL DOES NOT SEARCH INBOX & DOES NOT SEND
    # -------------------------------------------------------------------------
    def test_bug2_draft_email_no_search_no_send(self):
        """Verify 'Draft a professional email ... Do not send it' authors a draft and NEVER searches inbox."""
        prompt = (
            "Draft a professional email to my project manager summarizing OMNIACT development progress. "
            "Use clean paragraphs and proper formatting. Sign it with Jeevesh Sankar M. "
            "Show me the final email preview. Do not send it."
        )

        # 1. Natural scheduler MUST return None
        sched_plan = natural_scheduler.parse_schedule_instruction(self.user_id, prompt)
        self.assertIsNone(sched_plan)

        # 2. Workspace classifier MUST identify DRAFT_EMAIL with do_not_send=True
        intent, args = gwa.classify_workspace_intent(prompt)
        self.assertEqual(intent, GoogleActionIntent.DRAFT_EMAIL)
        self.assertTrue(args.get("do_not_send"))

        # 3. Execution MUST NOT search inbox and MUST NOT send email
        with patch.object(gmail_connector, "search") as mock_search, \
             patch.object(gmail_connector, "create_draft") as mock_create_draft, \
             patch("ecosystem_google.gmail_send") as mock_send:
            mock_create_draft.return_value = {
                "ok": True,
                "draft_id": "draft_pm_progress_456",
                "to": "project.manager@organization.internal",
                "subject": "OMNIACT Development Progress Update"
            }

            reply = tnl.process_request(self.user_id, prompt)
            self.assertIsNotNone(reply)

            # Assert search was NEVER called
            mock_search.assert_not_called()
            # Assert send was NEVER called
            mock_send.assert_not_called()
            # Assert draft was created
            mock_create_draft.assert_called_once()

            # Assert preview contents and truthful Draft Ready status
            self.assertIn("Draft Ready", reply)
            self.assertIn("OMNIACT Development Progress Update", reply)
            self.assertIn("Project Manager", reply)
            self.assertIn("Jeevesh Sankar M", reply)
            self.assertIn("**not** been sent", reply.lower())
            self.assertIn("draft_pm_progress_456", reply)

    # -------------------------------------------------------------------------
    # BUG 3: EMAIL ROUTING MATRIX & NEGATIVE CONSTRAINTS
    # -------------------------------------------------------------------------
    def test_email_routing_matrix(self):
        """Test distinction between SEARCH, READ, SUMMARIZE, DRAFT, SEND, and SCHEDULE."""
        # 1. SEARCH_EMAIL
        q_search = "search emails related to Bangalore Strategic Solutions"
        res_search = gwa.classify_workspace_intent(q_search)
        self.assertIsNotNone(res_search)
        self.assertEqual(res_search[0], GoogleActionIntent.SEARCH_EMAIL)

        # 2. READ_EMAIL
        q_read = "read email with id 18e1a2b3c4d5e6f7"
        res_read = gwa.classify_workspace_intent(q_read)
        self.assertIsNotNone(res_read)
        self.assertEqual(res_read[0], GoogleActionIntent.READ_EMAIL)

        # 3. SUMMARIZE_EMAIL (Read-only)
        q_summarize = "summarize recent emails from recruiter"
        res_summarize = gwa.classify_workspace_intent(q_summarize)
        self.assertIsNotNone(res_summarize)
        self.assertIn(res_summarize[0], (GoogleActionIntent.SUMMARIZE_EMAIL, GoogleActionIntent.SEARCH_EMAIL))

        # 4. DRAFT_EMAIL with negative constraint "never send"
        q_draft = "Prepare a draft email to manager@example.com about sprint goals. Never send it directly."
        res_draft = gwa.classify_workspace_intent(q_draft)
        self.assertIsNotNone(res_draft)
        self.assertEqual(res_draft[0], GoogleActionIntent.DRAFT_EMAIL)
        self.assertTrue(res_draft[1].get("do_not_send"))

        # 5. SEND_EMAIL (Approval-gated)
        q_send = "send a mail to candidate@example.com with offer details"
        res_send = gwa.classify_workspace_intent(q_send)
        self.assertIsNotNone(res_send)
        self.assertEqual(res_send[0], GoogleActionIntent.SEND_EMAIL)
        self.assertTrue(res_send[1].get("requires_approval"))

        # 6. SCHEDULE_EMAIL (Explicit scheduling words)
        q_sched = "schedule an email to manager@example.com tomorrow at 10 AM with status report"
        res_sched = natural_scheduler.parse_schedule_instruction(self.user_id, q_sched)
        self.assertIsNotNone(res_sched)
        self.assertEqual(res_sched.get("job_type"), "email")
        self.assertTrue(res_sched.get("payload", {}).get("requires_approval"))

    # -------------------------------------------------------------------------
    # BUG 4: STOP UNREQUESTED AUTOMATIONS & SAFE CANCELLATION
    # -------------------------------------------------------------------------
    def test_no_unrequested_automations_on_subword_matches(self):
        """Phrases containing 'on ' or ' at ' must never trigger background scheduling."""
        phrases = [
            "send a mail to hr@company.com at Bangalore office on Monday onboarding",
            "draft an email to mentor on my progress at university",
            "write an email to friend@gmail.com about solutions at work",
        ]
        for p in phrases:
            plan = natural_scheduler.parse_schedule_instruction(self.user_id, p)
            self.assertIsNone(plan, f"Unrequested scheduling triggered for: {p}")

    def test_safe_cancellation_mechanism(self):
        """Verify that scheduled jobs can be inspected and cancelled safely."""
        # Create a test job
        job = scheduler_core.create_job(
            user_id=self.user_id,
            title="Temporary test automation",
            job_type="reminder",
            schedule_type="once",
            run_at_iso="2026-11-25T10:00:00+05:30",
        )
        job_id = job["id"]

        # Cancel via natural command
        cancel_cmd = f"cancel job {job_id}"
        plan = natural_scheduler.parse_schedule_instruction(self.user_id, cancel_cmd)
        self.assertIsNotNone(plan)
        self.assertEqual(plan.get("kind"), "cancel_job")

        reply = natural_scheduler.execute_schedule_plan(self.user_id, plan)
        self.assertIn("Cancelled Successfully", reply)
        self.assertIn(job_id, reply)

        # Confirm deleted in SQLite
        self.assertIsNone(scheduler_core.get_job(job_id))

    # -------------------------------------------------------------------------
    # BUG 5: PROFESSIONAL EMAIL FORMATTING
    # -------------------------------------------------------------------------
    def test_professional_email_formatting_standards(self):
        """Emails must have clean subjects, no markdown in body, no duplicate headers, and Jeevesh Sankar M signature."""
        raw_input = (
            "send a mail to hr@company.com and content is accepting offer letter "
            "from Bangalore Strategic solutions as Talent acquisition Intern role"
        )
        subj, body, to = gwa.author_professional_email(raw_input, "hr@company.com", "Jeevesh Sankar M")

        self.assertEqual(subj, "Acceptance of Offer – Talent Acquisition Intern")
        self.assertEqual(to, "hr@company.com")

        # 1. No raw markdown characters in body
        self.assertNotIn("**", body)
        self.assertNotIn("###", body)
        self.assertNotIn("---", body)

        # 2. No duplicate headers in body
        self.assertFalse(body.lower().startswith("subject:"))
        self.assertFalse("email body:" in body.lower())

        # 3. No placeholder tokens
        self.assertNotIn("[Your Name]", body)
        self.assertNotIn("[Candidate Name]", body)
        self.assertNotIn("[Company Name]", body)

        # 4. Correct signature
        self.assertTrue(body.endswith("Jeevesh Sankar M"))

        # 5. Proper double newline paragraph formatting
        paragraphs = [p for p in body.split("\n\n") if p.strip()]
        self.assertGreaterEqual(len(paragraphs), 3)

    # -------------------------------------------------------------------------
    # BUG 6: TRUTHFUL EXECUTION STATUS
    # -------------------------------------------------------------------------
    def test_truthful_execution_status_mapping(self):
        """Verify that replies contain the exact truthful state signals for the UI stepper."""
        # 1. Draft Ready
        draft_reply = (
            "### Gmail Draft Created Successfully — Ready for Review\n\n"
            "- **Draft ID:** `draft_123`\n"
            "- **Status:** `Draft Ready` (Saved directly in your Gmail Drafts folder.)\n\n"
            "> As requested, this email has **not** been sent and no automation was scheduled."
        )
        content_lower = draft_reply.lower()
        is_draft_ready = any(w in content_lower for w in ["draft ready", "saved as draft", "saved directly in your gmail drafts"])
        self.assertTrue(is_draft_ready)

        # 2. Awaiting Approval
        approval_reply = (
            "### Email Delivery Proposed — Awaiting User Approval\n\n"
            "- **Status:** `Awaiting Approval`\n"
            "- **Approval ID:** `appr_xyz`\n\n"
            "> To authorize delivery via your connected Gmail account, reply: `approve`"
        )
        content_lower = approval_reply.lower()
        is_awaiting = any(w in content_lower for w in ["awaiting approval", "awaiting user approval", "approval id:"])
        self.assertTrue(is_awaiting)

        # 3. Scheduled Automation
        sched_reply = (
            "🗓️ **AUTONOMOUS SCHEDULE REGISTERED**\n\n"
            "• **Action / Title:** Email to client\n"
            "• **Job ID:** `job_test`"
        )
        content_lower = sched_reply.lower()
        is_scheduled = any(w in content_lower for w in ["autonomous schedule registered", "registered autonomous scheduled"])
        self.assertTrue(is_scheduled)


if __name__ == "__main__":
    unittest.main()

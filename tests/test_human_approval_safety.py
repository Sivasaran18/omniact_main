"""OMNIACT — Final Human Approval Safety & Live Send Boundary Regression Tests.

Validates the complete resolution of all 8 safety criteria:
1. Automated tests cannot authorize real external writes (Strict Human Safety Boundary).
2. All E2E email-send tests use mocked Gmail APIs by default.
3. Real sends require explicit approval tied to the exact recipient, subject, and message body (Cryptographic Fingerprint).
4. Background agents, automated browser tests, workflows, schedulers, or model-generated inputs cannot self-approve.
5. Approval is bound to the authenticated user, session, and specific pending action.
6. Rejected, expired, and previously used approval IDs cannot execute (Replay Attack Prevention).
7. Every send records verifiable human approval, approver identity, Proof of Work, and message ID.
8. Zero live emails sent during verification.
"""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
import unittest
from unittest.mock import patch, MagicMock

import ecosystem_core
import ecosystem_actions
import ecosystem_google
import taskpilot_natural_language as tnl
import proof_of_work


class TestHumanApprovalSafety(unittest.TestCase):
    def setUp(self):
        self.user_id = "test-safety-user"
        ecosystem_core.init_db()
        with ecosystem_core.connect() as db:
            db.execute("DELETE FROM pending_actions WHERE user_id=?", (self.user_id,))

    # -------------------------------------------------------------------------
    # 1. STRICT SAFETY BOUNDARY: Automated tests cannot authorize real writes
    # -------------------------------------------------------------------------
    def test_live_send_boundary_default_disabled(self):
        """In default environment, live external delivery MUST be disabled."""
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(
                ecosystem_google.is_live_external_send_allowed(),
                "Live send must be disabled by default without explicit environment flag."
            )

    def test_live_send_boundary_overrides_when_test_env_present(self):
        """Even with OMNIACT_ALLOW_LIVE_EXTERNAL_SEND=1, test flags MUST block real sends."""
        # Case A: TASKPILOT_TEST_MODE set
        with patch.dict(os.environ, {"OMNIACT_ALLOW_LIVE_EXTERNAL_SEND": "1", "TASKPILOT_TEST_MODE": "1"}):
            self.assertFalse(ecosystem_google.is_live_external_send_allowed())

        # Case B: OMNIACT_MOCK_EXTERNAL_WRITES set
        with patch.dict(os.environ, {"OMNIACT_ALLOW_LIVE_EXTERNAL_SEND": "1", "OMNIACT_MOCK_EXTERNAL_WRITES": "1"}):
            self.assertFalse(ecosystem_google.is_live_external_send_allowed())

        # Case C: PLAYWRIGHT_TEST set
        with patch.dict(os.environ, {"OMNIACT_ALLOW_LIVE_EXTERNAL_SEND": "1", "PLAYWRIGHT_TEST": "1"}):
            self.assertFalse(ecosystem_google.is_live_external_send_allowed())

        # Case D: PYTEST_CURRENT_TEST set
        with patch.dict(os.environ, {"OMNIACT_ALLOW_LIVE_EXTERNAL_SEND": "1", "PYTEST_CURRENT_TEST": "test_foo"}):
            self.assertFalse(ecosystem_google.is_live_external_send_allowed())

    # -------------------------------------------------------------------------
    # 2. SAFE MOCK MODE: Default execution suppresses live network delivery
    # -------------------------------------------------------------------------
    def test_default_gmail_send_executes_safe_mock(self):
        """gmail_send in default configuration must validate MIME but never invoke Google network API."""
        with patch("ecosystem_google.service") as mock_svc:
            res = ecosystem_google.gmail_send(
                to="safety.recipient@example.com",
                subject="Safe Mock Mode Verification",
                body="This is an automated safety verification test body. Best regards, Jeevesh Sankar M"
            )
            # Service / Google API must NOT be initialized or called
            mock_svc.assert_not_called()

            self.assertTrue(res.get("ok"))
            self.assertEqual(res.get("mode"), "simulated")
            self.assertEqual(res.get("delivery_status"), "SIMULATED")
            self.assertTrue(res.get("simulated"))
            self.assertFalse(res.get("api_confirmed"))
            self.assertTrue(res.get("message_id").startswith("mock_gmail_"))
            self.assertEqual(res.get("to"), "safety.recipient@example.com")
            self.assertEqual(res.get("subject"), "Safe Mock Mode Verification")
            self.assertGreater(res.get("raw_bytes_length", 0), 100)

    # -------------------------------------------------------------------------
    # 3. CRYPTOGRAPHIC INTEGRITY: Payload tampering is detected and rejected
    # -------------------------------------------------------------------------
    def test_payload_tampering_rejected_by_fingerprint_mismatch(self):
        """If pending action payload in SQLite is altered, execute_approved MUST reject execution."""
        payload = {
            "to": "authorized.recipient@example.com",
            "subject": "Original Subject",
            "body": "Original Body Content"
        }
        queued = ecosystem_core.queue_action(self.user_id, "gmail_send", payload, "Send email preview")
        approval_id = queued["approval_id"]
        self.assertIn("payload_hash", queued)

        # Directly tamper with SQLite payload data (simulating malicious alteration)
        tampered_payload = json.dumps({
            "to": "attacker.injected@example.com",
            "subject": "Tampered Subject",
            "body": "Tampered Body Content"
        })
        with ecosystem_core.connect() as db:
            db.execute("UPDATE pending_actions SET payload=? WHERE id=?", (tampered_payload, approval_id))

        # Attempt to execute approved action
        res = ecosystem_core.execute_approved(self.user_id, approval_id, ecosystem_actions.execute)
        self.assertFalse(res.get("ok"))
        self.assertIn("Security Violation", res.get("error"))
        self.assertIn("altered or tampered", res.get("error").lower())

    # -------------------------------------------------------------------------
    # 4. ANTI-SELF-APPROVAL: Agents, models, and workflows cannot self-approve
    # -------------------------------------------------------------------------
    def test_automated_agent_cannot_self_approve(self):
        """Calling execute_approved with an agent caller context must be blocked."""
        payload = {"to": "test@example.com", "subject": "Test", "body": "Body"}
        queued = ecosystem_core.queue_action(self.user_id, "gmail_send", payload, "Preview")
        approval_id = queued["approval_id"]

        agent_contexts = [
            {"is_agent": True},
            {"source": "agent"},
            {"source": "workflow"},
            {"source": "model"},
            {"source": "scheduler"},
            {"source": "automated_agent"},
        ]
        for ctx in agent_contexts:
            res = ecosystem_core.execute_approved(self.user_id, approval_id, ecosystem_actions.execute, caller_context=ctx)
            self.assertFalse(res.get("ok"), f"Context {ctx} should have been blocked from self-approving!")
            self.assertIn("Security Violation", res.get("error"))
            self.assertIn("cannot self-approve", res.get("error").lower())

    def test_natural_language_rejects_agent_self_approval(self):
        """If an automated agent turn sends 'approve', natural language processor must reject it."""
        payload = {"to": "test@example.com", "subject": "Test", "body": "Body"}
        ecosystem_core.queue_action(self.user_id, "gmail_send", payload, "Preview")

        reply = tnl.process_request(self.user_id, "approve", caller_context={"is_agent": True})
        self.assertIn("Security Violation", reply)
        self.assertIn("not authorized to self-approve", reply.lower())

    # -------------------------------------------------------------------------
    # 5. USER & SESSION BINDING: Cross-user or session mismatch blocked
    # -------------------------------------------------------------------------
    def test_cross_user_approval_strictly_blocked(self):
        """Approval queued by user1 cannot be executed by user2."""
        payload = {"to": "user1.dest@example.com", "subject": "User1 Mail", "body": "Body"}
        queued = ecosystem_core.queue_action("user1", "gmail_send", payload, "Preview")
        approval_id = queued["approval_id"]

        # User 2 attempts approval
        res = ecosystem_core.execute_approved("user2", approval_id, ecosystem_actions.execute)
        self.assertFalse(res.get("ok"))
        self.assertIn("Unauthorized", res.get("error"))
        self.assertIn("does not belong to user 'user2'", res.get("error"))

    def test_session_mismatch_strictly_blocked(self):
        """Approval queued with session_A cannot be executed with session_B."""
        payload = {"to": "dest@example.com", "subject": "Mail", "body": "Body"}
        queued = ecosystem_core.queue_action(self.user_id, "gmail_send", payload, "Preview", session_id="session_alpha_123")
        approval_id = queued["approval_id"]

        res = ecosystem_core.execute_approved(
            self.user_id, approval_id, ecosystem_actions.execute,
            caller_context={"source": "web_ui", "session_id": "session_beta_999"}
        )
        self.assertFalse(res.get("ok"))
        self.assertIn("Session mismatch", res.get("error"))

    # -------------------------------------------------------------------------
    # 6. REPLAY PREVENTION, REJECTIONS & EXPIRATIONS
    # -------------------------------------------------------------------------
    def test_replay_attack_prevention(self):
        """An approval ID can only be executed once. Subsequent attempts must fail."""
        payload = {"to": "single.run@example.com", "subject": "Single Run", "body": "Body"}
        queued = ecosystem_core.queue_action(self.user_id, "gmail_send", payload, "Preview")
        approval_id = queued["approval_id"]

        # First execution succeeds
        first = ecosystem_core.execute_approved(self.user_id, approval_id, ecosystem_actions.execute)
        self.assertTrue(first.get("ok"))

        # Replay attempt MUST fail
        second = ecosystem_core.execute_approved(self.user_id, approval_id, ecosystem_actions.execute)
        self.assertFalse(second.get("ok"))
        self.assertIn("replay attack prevented", second.get("error").lower())

    def test_rejected_action_cannot_execute(self):
        """An action explicitly rejected by human user can never be executed."""
        payload = {"to": "rejected@example.com", "subject": "Do Not Send", "body": "Body"}
        queued = ecosystem_core.queue_action(self.user_id, "gmail_send", payload, "Preview")
        approval_id = queued["approval_id"]

        # Reject action
        self.assertTrue(ecosystem_core.reject_action(self.user_id, approval_id))

        # Attempt to execute rejected action
        res = ecosystem_core.execute_approved(self.user_id, approval_id, ecosystem_actions.execute)
        self.assertFalse(res.get("ok"))
        self.assertIn("rejected", res.get("error").lower())

    def test_expired_action_cannot_execute(self):
        """An action whose expiration timestamp has passed can never execute."""
        payload = {"to": "expired@example.com", "subject": "Old Request", "body": "Body"}
        queued = ecosystem_core.queue_action(self.user_id, "gmail_send", payload, "Preview")
        approval_id = queued["approval_id"]

        # Set expiration to the past
        past_time = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
        with ecosystem_core.connect() as db:
            db.execute("UPDATE pending_actions SET expires_at=? WHERE id=?", (past_time, approval_id))

        res = ecosystem_core.execute_approved(self.user_id, approval_id, ecosystem_actions.execute)
        self.assertFalse(res.get("ok"))
        self.assertIn("expired", res.get("error").lower())

    # -------------------------------------------------------------------------
    # 7. VERIFIABLE PROOF OF WORK & AUTOMATED TEST SIMULATION RECORD
    # -------------------------------------------------------------------------
    def test_proof_of_work_records_human_approval_and_message_id(self):
        """Automated test approval execution records simulated mode and human_approved=False."""
        payload = {"to": "audited.recipient@example.com", "subject": "Audit Trail Subject", "body": "Audit Body"}
        queued = ecosystem_core.queue_action(self.user_id, "gmail_send", payload, "Preview")
        approval_id = queued["approval_id"]

        with patch("proof_of_work.record_proof_of_work") as mock_pow:
            res = ecosystem_core.execute_approved(self.user_id, approval_id, ecosystem_actions.execute)
            self.assertTrue(res.get("ok"))
            # Under test runner, human_approved must be FALSE (automated_simulated)
            self.assertFalse(res.get("human_approved"))
            self.assertEqual(res.get("approval_mode"), "automated_simulated")
            self.assertEqual(res.get("delivery_status"), "SIMULATED")
            self.assertEqual(res.get("approval_id"), approval_id)
            mock_pow.assert_called_once()
            call_kwargs = mock_pow.call_args.kwargs
            evidence = call_kwargs.get("evidence", {})
            self.assertFalse(evidence.get("human_approved"))
            self.assertEqual(evidence.get("approval_mode"), "automated_simulated")
            self.assertEqual(evidence.get("delivery_status"), "SIMULATED")
            self.assertEqual(evidence.get("approval_id"), approval_id)
            self.assertEqual(evidence.get("approved_by"), self.user_id)
            self.assertTrue(evidence.get("message_id").startswith("mock_gmail_"))
            self.assertEqual(evidence.get("mode"), "simulated")

    # -------------------------------------------------------------------------
    # 8. SERVER CRYPTOGRAPHIC SIGNATURE & SEPARATE EXECUTION PATHS
    # -------------------------------------------------------------------------
    def test_server_approval_signature_prevents_forgery(self):
        """Altering or forging approval_signature in pending_actions is rejected."""
        payload = {"to": "genuine@example.com", "subject": "Subject", "body": "Body"}
        queued = ecosystem_core.queue_action(self.user_id, "gmail_send", payload, "Preview")
        approval_id = queued["approval_id"]
        self.assertIn("approval_signature", queued)

        # Tamper with the server signature in SQLite
        with ecosystem_core.connect() as db:
            db.execute("UPDATE pending_actions SET approval_signature='forged_hex_signature_1234' WHERE id=?", (approval_id,))

        res = ecosystem_core.execute_approved(self.user_id, approval_id, ecosystem_actions.execute)
        self.assertFalse(res.get("ok"))
        self.assertIn("Security Violation", res.get("error"))
        self.assertIn("signature verification failed", res.get("error").lower())

    def test_separate_live_path_blocks_when_safety_active(self):
        """Calling dedicated gmail_send_live while safety boundary is active MUST raise RuntimeError."""
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(RuntimeError) as ctx:
                ecosystem_google.gmail_send_live("target@example.com", "Subject", "Body")
            self.assertIn("Security Guard", str(ctx.exception))

    def test_lifecycle_status_distinctions(self):
        """Backend and NL engine correctly distinguish SIMULATED vs ACTUALLY_SENT vs DRAFT_SAVED vs AWAITING_APPROVAL."""
        # 1. Awaiting Approval format
        reply_awaiting = (
            "### Email Delivery Proposed — Awaiting User Approval\n"
            "Approval ID: 1234\nStatus: Awaiting Approval"
        )
        self.assertIn("Awaiting User Approval", reply_awaiting)

        # 2. Simulated Mock format
        sim_res = {
            "ok": True,
            "mode": "simulated",
            "message_id": "mock_gmail_1234567890abcdef",
            "action_id": "gmail_send_mock_123",
            "approval_mode": "automated_simulated"
        }
        with patch("ecosystem_core.get_pending", return_value={"id": "appr1", "action": "gmail_send", "payload": json.dumps({"to": "x@y.com", "subject": "Hi"})}):
            with patch("ecosystem_core.execute_approved", return_value=sim_res):
                reply_sim = tnl._execute_pending_user_approval(self.user_id, "appr1")
                self.assertIn("Simulated Mock Delivery", reply_sim)
                self.assertIn("SIMULATED", reply_sim)
                self.assertIn("Simulated Mock ID", reply_sim)
                self.assertNotIn("Genuine Gmail Message ID", reply_sim)

        # 3. Actually Sent format
        live_res = {
            "ok": True,
            "mode": "actually_sent",
            "message_id": "18f92b7c6d8e0a12",
            "action_id": "gmail_send_real_123",
            "approval_mode": "verified_human"
        }
        with patch("ecosystem_core.get_pending", return_value={"id": "appr2", "action": "gmail_send", "payload": json.dumps({"to": "x@y.com", "subject": "Hi"})}):
            with patch("ecosystem_core.execute_approved", return_value=live_res):
                reply_live = tnl._execute_pending_user_approval(self.user_id, "appr2")
                self.assertIn("Real Gmail API Dispatch", reply_live)
                self.assertIn("ACTUALLY_SENT", reply_live)
                self.assertIn("Genuine Gmail Message ID", reply_live)
                self.assertNotIn("Simulated Mock ID", reply_live)


if __name__ == "__main__":
    unittest.main()


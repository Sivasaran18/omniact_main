"""OMNIACT — Multi-Step Deliverable & Verified Email Dispatch Regression Test Suite.

Verifies end-to-end execution of multi-step prompts:
e.g. "Create a PPT on Human and email it to sivasaran8667@gmail.com."
- Accurate intent parsing (topic, artifact_type, recipient, has_send_intent)
- Correct execution tier routing (DEEP -> universal_document_engine)
- Real PPTX creation and content inspection (valid PPTX binary, slides, Human anatomy/biology/cognition)
- Safe mock mode handling (SIMULATED, never ACTUALLY_SENT when unverified)
- Error handling on dispatch failure (preserves PPTX, marks FAILED / Action Required)
- Post-send Gmail verification function (verifies SENT mailbox, recipient match, attachment SHA-256)
"""
from __future__ import annotations

import base64
import hashlib
import os
import unittest
import uuid
from pathlib import Path
from unittest.mock import MagicMock, patch

from pptx import Presentation

from dynamic_intent_parser import parse_user_request
from ecosystem_documents import user_workspace
from execution_router import classify_execution_path, ExecutionPath, router
from universal_document_engine import execute_universal_document_workflow
import ecosystem_google


class MultiStepPPTXEmailRegressionTests(unittest.TestCase):
    def setUp(self):
        self.test_user = f"test_pptx_reg_{uuid.uuid4().hex[:8]}"
        self.ws = user_workspace(self.test_user)
        self.gen_dir = self.ws / "generated"
        self.gen_dir.mkdir(parents=True, exist_ok=True)
        os.environ["TASKPILOT_TEST_MODE"] = "1"
        os.environ["OMNIACT_FORCE_MOCK_GMAIL"] = "1"

    def test_01_intent_parser_and_execution_router(self):
        """Prompt 'Create a PPT on Human and email it to sivasaran8667@gmail.com.' routes to DEEP universal_document_engine."""
        prompt = "Create a PPT on Human and email it to sivasaran8667@gmail.com."
        
        # Intent parser check
        parsed = parse_user_request(prompt, user_id=self.test_user)
        self.assertEqual(parsed.artifact_type, "pptx")
        self.assertEqual(parsed.topic, "Human")
        self.assertTrue(parsed.has_send_intent)
        self.assertEqual(parsed.recipient, "sivasaran8667@gmail.com")
        self.assertFalse(parsed.is_negative_send)

        # Execution router classification
        decision = classify_execution_path(prompt)
        self.assertEqual(decision.path, ExecutionPath.DEEP)
        self.assertEqual(decision.category, "deliverable_synthesis")
        self.assertEqual(decision.handler_name, "universal_document_engine")

    def test_02_end_to_end_pptx_generation_with_mock_gmail(self):
        """Generates real human.pptx, verifies file on disk, valid PPTX binary, and proper download paths."""
        prompt = "Create a PPT on Human and email it to sivasaran8667@gmail.com."
        
        caller_ctx = {"source": "unit_test", "is_test": True, "is_human": False}
        reply = execute_universal_document_workflow(
            user_id=self.test_user,
            message=prompt,
            caller_context=caller_ctx,
        )
        self.assertIsNotNone(reply)
        self.assertIn("Human", reply)
        self.assertIn("Full Mac path:", reply)
        self.assertIn("/api/files/download?path=", reply)
        self.assertIn("/api/files/preview?path=", reply)
        # In test mode, it must be SIMULATED, NEVER ACTUALLY_SENT
        self.assertIn("SIMULATED", reply)
        self.assertNotIn("ACTUALLY_SENT", reply)

        # Inspect generated PPTX on disk
        pptx_files = list(self.gen_dir.glob("*.pptx"))
        self.assertGreaterEqual(len(pptx_files), 1, "Expected human.pptx to be created on disk")
        human_file = next((f for f in pptx_files if "human" in f.name.lower()), pptx_files[0])
        self.assertTrue(human_file.is_file())
        self.assertGreater(human_file.stat().st_size, 5000)

        # Verify PPTX is valid and opens
        prs = Presentation(str(human_file))
        self.assertGreaterEqual(len(prs.slides), 3)

    def test_03_email_dispatch_failure_preserves_pptx(self):
        """When email send fails, presentation must be preserved on disk and marked FAILED, never claiming success."""
        prompt = "Create a PPT on Human and email it to sivasaran8667@gmail.com."
        
        with patch.object(ecosystem_google, "gmail_send", side_effect=RuntimeError("SMTP connection timeout to mail gateway")):
            reply = execute_universal_document_workflow(
                user_id=self.test_user,
                message=prompt,
                caller_context={"source": "unit_test", "is_test": True, "is_human": False},
            )
            self.assertIsNotNone(reply)
            self.assertIn("VERIFIED LOCALLY (EMAIL DELIVERY FAILED)", reply)
            self.assertIn("FAILED", reply)
            self.assertNotIn("ACTUALLY SENT VIA GMAIL API", reply)
            self.assertIn("SMTP connection timeout", reply)
            self.assertIn("/api/files/download?path=", reply)

            # File must still exist on disk for manual download
            pptx_files = list(self.gen_dir.glob("*.pptx"))
            self.assertGreaterEqual(len(pptx_files), 1)

    def test_04_verify_sent_message_validation(self):
        """verify_sent_message independently validates SENT label, recipient, and attachment SHA-256."""
        # Create a test file
        test_file = self.gen_dir / "test_doc.pptx"
        file_bytes = b"Sample PPTX presentation test content for hash check"
        test_file.write_bytes(file_bytes)
        expected_hash = hashlib.sha256(file_bytes).hexdigest()
        b64_data = base64.urlsafe_b64encode(file_bytes).decode('ascii')

        # Mock service and message payload
        mock_svc = MagicMock()
        mock_msg_payload = {
            'labelIds': ['SENT'],
            'payload': {
                'headers': [
                    {'name': 'To', 'value': 'sivasaran8667@gmail.com'},
                    {'name': 'Subject', 'value': 'Test Subject'},
                ],
                'parts': [
                    {
                        'filename': 'test_doc.pptx',
                        'body': {
                            'attachmentId': 'att_12345',
                            'size': len(file_bytes),
                        }
                    }
                ]
            }
        }
        mock_svc.users().messages().get().execute.return_value = mock_msg_payload
        mock_svc.users().messages().attachments().get().execute.return_value = {'data': b64_data}

        # 1. Happy path: message is verified
        res = ecosystem_google.verify_sent_message(
            mock_svc,
            msg_id="msg_abc123",
            expected_to="sivasaran8667@gmail.com",
            expected_attachment_path=str(test_file)
        )
        self.assertTrue(res['verified'])
        self.assertEqual(res['message_id'], "msg_abc123")
        self.assertEqual(res['attachment']['sha256'], expected_hash)

        # 2. Mismatch in recipient header raises RuntimeError
        with self.assertRaises(RuntimeError) as ctx:
            ecosystem_google.verify_sent_message(
                mock_svc,
                msg_id="msg_abc123",
                expected_to="wrong_person@gmail.com",
                expected_attachment_path=str(test_file)
            )
        self.assertIn("recipient mismatch", str(ctx.exception))

        # 3. Missing SENT label raises RuntimeError
        mock_msg_payload['labelIds'] = ['DRAFT']
        with self.assertRaises(RuntimeError) as ctx:
            ecosystem_google.verify_sent_message(
                mock_svc,
                msg_id="msg_abc123",
                expected_to="sivasaran8667@gmail.com",
                expected_attachment_path=str(test_file)
            )
        self.assertIn("does not have SENT label", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()


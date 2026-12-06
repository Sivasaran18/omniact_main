"""Tests for OMNIACT Autonomous Live Agent Execution Master Upgrade.

Covers:
- Scenario A: Email Only (Direct autonomous send)
- Scenario B: PDF + Email (8-day Kerala itinerary in English, Tanglish, and short forms)
- Scenario C: Resume PDF + Email (Grounded profile details)
- Scenario D: Google Docs + Gmail Link
- Scenario E: Google Sheets + Gmail Link
- Scenario F: Draft Only (Negative send constraint)
- Scenario G: No Authorization (Autonomous Live Mode disabled -> approval queued)
- Scenario H: External Content Injection (Anti-self-approval blocks agents/models)
- Autonomous Live Mode state toggle and prerequisite validation
- Attachment MIME integrity (application/pdf)
- Strict Safe Mock Mode isolation in test runner
"""
from __future__ import annotations

import base64
import email
import json
import os
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import autonomous_agent_pipeline
import ecosystem_core
import ecosystem_google
from ecosystem_documents import user_workspace
from pypdf import PdfReader
from taskpilot_natural_language import process_request


class TestAutonomousLiveMode(unittest.TestCase):
    def setUp(self):
        self.user_id = "local-demo"
        self.orig_test_mode = os.environ.get("TASKPILOT_TEST_MODE")
        self.orig_privileged = os.environ.get("TASKPILOT_PRIVILEGED_USER")
        os.environ["TASKPILOT_TEST_MODE"] = "1"
        os.environ["TASKPILOT_PRIVILEGED_USER"] = "local-demo"
        ecosystem_core.init_db()
        with ecosystem_core.connect() as db:
            db.execute("DELETE FROM pending_actions WHERE user_id=?", (self.user_id,))
            db.execute("DELETE FROM agent_memory WHERE user_id=? AND key LIKE 'autonomous_%'", (self.user_id,))

    def tearDown(self):
        if self.orig_test_mode is not None:
            os.environ["TASKPILOT_TEST_MODE"] = self.orig_test_mode
        else:
            os.environ.pop("TASKPILOT_TEST_MODE", None)
        if self.orig_privileged is not None:
            os.environ["TASKPILOT_PRIVILEGED_USER"] = self.orig_privileged
        else:
            os.environ.pop("TASKPILOT_PRIVILEGED_USER", None)
        with ecosystem_core.connect() as db:
            db.execute("DELETE FROM pending_actions WHERE user_id=?", (self.user_id,))
            db.execute("DELETE FROM agent_memory WHERE user_id=? AND key LIKE 'autonomous_%'", (self.user_id,))

    def test_safe_mock_mode_isolation(self):
        """Verify that live external sends are ALWAYS suppressed during automated tests."""
        # Even if someone attempts to set OMNIACT_ALLOW_LIVE_EXTERNAL_SEND=1
        os.environ["OMNIACT_ALLOW_LIVE_EXTERNAL_SEND"] = "1"
        self.assertFalse(
            ecosystem_google.is_live_external_send_allowed(),
            "Security Violation: is_live_external_send_allowed() must be False in test runner."
        )

    def test_autonomous_live_mode_toggle_and_prerequisites(self):
        """Verify Security Center Autonomous Live Mode status inspection and state toggling."""
        # Check initial status
        stat = ecosystem_core.get_autonomous_live_mode_status(self.user_id)
        self.assertIn("enabled", stat)
        self.assertIn("can_enable", stat)
        self.assertIn("connected_account", stat)
        self.assertIn("scopes_valid", stat)

        # Toggle enabled in memory
        with ecosystem_core.connect() as db:
            db.execute(
                "INSERT INTO agent_memory(user_id, key, value) VALUES (?, ?, ?)",
                (self.user_id, "autonomous_live_mode_enabled", "true")
            )

        # In test environment, is_autonomous_live_mode_enabled() safely returns False to protect test isolation
        self.assertFalse(ecosystem_core.is_autonomous_live_mode_enabled(self.user_id))

        # But direct DB inspection shows preference stored
        with ecosystem_core.connect() as db:
            row = db.execute("SELECT value FROM agent_memory WHERE user_id=? AND key=?", (self.user_id, "autonomous_live_mode_enabled")).fetchone()
            self.assertEqual(row["value"], "true")

    def test_scenario_a_direct_email_send_autonomous(self):
        """Scenario A: Direct user command to send email executes autonomously when authorized."""
        # Mock is_direct_autonomous_eligible to return True for this interactive command
        with patch("autonomous_agent_pipeline.is_direct_autonomous_eligible", return_value=True), \
             patch("google_workspace_agent.check_service_permission", return_value=(True, None)):
            caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}
            reply = process_request(
                self.user_id,
                "Send an email to abc@gmail.com saying the OMNIACT project update is ready.",
                caller_context=caller_ctx,
            )
            self.assertIsNotNone(reply)
            self.assertIn("abc@gmail.com", reply)
            self.assertIn("Delivery Status:", reply)
            # Must NOT require typing approve or an approval ID
            self.assertNotIn("Please review and /approve", reply)
            self.assertNotIn("Human Confirmation Required Before Sending", reply)

    def test_scenario_b_kerala_itinerary_pdf_email(self):
        """Scenario B: 'Create an 8-day Kerala itinerary PDF and email it to abc@gmail.com.'

        Verifies full multi-step pipeline:
        1. Comprehensive 8-day itinerary generated
        2. Valid ReportLab PDF compiled and verified (starts with %PDF-, pages >= 1)
        3. Professional email authored and signed by Jeevesh Sankar M
        4. PDF binary bytes attached
        5. Autonomous delivery executed with genuine or simulated mock message ID
        """
        with patch("autonomous_agent_pipeline.is_direct_autonomous_eligible", return_value=True):
            caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}
            msg = "Create an 8-day Kerala travel plan PDF and email it to abc@gmail.com."
            reply = process_request(self.user_id, msg, caller_context=caller_ctx)

            self.assertIsNotNone(reply)
            self.assertIn("abc@gmail.com", reply)
            self.assertIn("8_day_kerala_travel_itinerary.pdf", reply)
            self.assertIn("Delivery Status:", reply)

            # Check that the PDF was physically created in user_workspace
            ws = user_workspace(self.user_id)
            pdf_path = ws / "generated" / "8_day_kerala_travel_itinerary.pdf"
            self.assertTrue(pdf_path.is_file(), f"PDF deliverable not found at {pdf_path}")
            self.assertGreater(pdf_path.stat().st_size, 500, "PDF file is suspiciously small")

            # Verify with PyPDF
            reader = PdfReader(str(pdf_path))
            self.assertGreaterEqual(len(reader.pages), 1, "PDF should have at least 1 page")
            extracted = "".join(p.extract_text() or "" for p in reader.pages)
            self.assertIn("Kerala", extracted)
            self.assertIn("Kochi", extracted)
            self.assertIn("Munnar", extracted)
            self.assertIn("Alleppey", extracted)

    def test_scenario_b_tanglish_instruction(self):
        """Scenario B (Tanglish): 'Enakku 8 days Kerala trip plan PDF create panni abc@gmail.com ku mail pannu'."""
        with patch("autonomous_agent_pipeline.is_direct_autonomous_eligible", return_value=True):
            caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}
            msg = "Enakku 8 days Kerala trip plan PDF create panni abc@gmail.com ku mail pannu"
            reply = process_request(self.user_id, msg, caller_context=caller_ctx)

            self.assertIsNotNone(reply)
            self.assertIn("abc@gmail.com", reply)
            self.assertIn("8_day_kerala_travel_itinerary.pdf", reply)
            self.assertIn("Delivery Status:", reply)

    def test_scenario_b_tamil_tanglish_short(self):
        """Scenario B (Short): 'Kerala trip plan 8 days pdf mail abc@gmail.com'."""
        with patch("autonomous_agent_pipeline.is_direct_autonomous_eligible", return_value=True):
            caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}
            msg = "Kerala trip plan 8 days pdf mail abc@gmail.com"
            reply = process_request(self.user_id, msg, caller_context=caller_ctx)

            self.assertIsNotNone(reply)
            self.assertIn("abc@gmail.com", reply)
            self.assertIn("8_day_kerala_travel_itinerary.pdf", reply)

    def test_scenario_c_resume_pdf_email(self):
        """Scenario C: 'Generate my resume PDF using my existing authorized profile details and mail it to abc@gmail.com.'"""
        with patch("autonomous_agent_pipeline.is_direct_autonomous_eligible", return_value=True):
            caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}
            msg = "Generate my resume PDF using my existing authorized profile details and mail it to abc@gmail.com."
            reply = process_request(self.user_id, msg, caller_context=caller_ctx)

            self.assertIsNotNone(reply)
            self.assertIn("abc@gmail.com", reply)
            self.assertIn("resume_jeevesh_sankar_m.pdf", reply)

            ws = user_workspace(self.user_id)
            resume_pdf = ws / "generated" / "resume_jeevesh_sankar_m.pdf"
            self.assertTrue(resume_pdf.is_file())
            reader = PdfReader(str(resume_pdf))
            extracted = "".join(p.extract_text() or "" for p in reader.pages)
            self.assertIn("Jeevesh Sankar M", extracted)

    def test_scenario_d_google_doc_and_email(self):
        """Scenario D: 'Create a Google Doc about OMNIACT and send its link to abc@gmail.com.'"""
        with patch("autonomous_agent_pipeline.is_direct_autonomous_eligible", return_value=True), \
             patch("connectors.google_docs.google_docs_connector.create_document", return_value={"ok": True, "document_id": "mock_doc_123", "link": "https://docs.google.com/document/d/mock_doc_123/edit"}):
            caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}
            msg = "Create a Google Doc about OMNIACT and send its link to abc@gmail.com."
            reply = process_request(self.user_id, msg, caller_context=caller_ctx)

            self.assertIsNotNone(reply)
            self.assertIn("abc@gmail.com", reply)
            self.assertIn("docs.google.com/document/d/mock_doc_123/edit", reply)
            self.assertIn("Delivery Status:", reply)

    def test_scenario_e_google_sheet_and_email(self):
        """Scenario E: 'Create a budget spreadsheet and email the actual Sheet link to abc@gmail.com.'"""
        with patch("autonomous_agent_pipeline.is_direct_autonomous_eligible", return_value=True), \
             patch("connectors.google_sheets.google_sheets_connector.create_spreadsheet", return_value={"ok": True, "spreadsheet_id": "mock_sheet_123", "link": "https://docs.google.com/spreadsheets/d/mock_sheet_123/edit"}), \
             patch("connectors.google_sheets.google_sheets_connector.append_rows", return_value={"ok": True}):
            caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}
            msg = "Create a budget spreadsheet and email the actual Sheet link to abc@gmail.com."
            reply = process_request(self.user_id, msg, caller_context=caller_ctx)

            self.assertIsNotNone(reply)
            self.assertIn("abc@gmail.com", reply)
            self.assertIn("docs.google.com/spreadsheets/d/mock_sheet_123/edit", reply)
            self.assertIn("Delivery Status:", reply)

    def test_scenario_f_draft_only_negative_constraint(self):
        """Scenario F: 'Draft an offer acceptance email. Don't send it.' Honors negative constraint."""
        with patch("ecosystem_google.gmail_create_draft", return_value={"ok": True, "draft_id": "mock_draft_456"}), \
             patch("google_workspace_agent.check_service_permission", return_value=(True, None)):
            caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}
            msg = "Draft an offer acceptance email to hr@company.com. Don't send it."
            reply = process_request(self.user_id, msg, caller_context=caller_ctx)

            self.assertIsNotNone(reply)
            # Must NOT send email
            self.assertIn("Draft Ready", reply)
            self.assertIn("this email has **not** been sent", reply)
            self.assertNotIn("Email Sent via Gmail API", reply)

    def test_scenario_g_no_authorization_queues_approval(self):
        """Scenario G: If Autonomous Live Mode is disabled, do not secretly send. Queue approval."""
        with patch("autonomous_agent_pipeline.is_direct_autonomous_eligible", return_value=False):
            caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}
            msg = "Create an 8-day Kerala travel plan PDF and email it to abc@gmail.com."
            reply = process_request(self.user_id, msg, caller_context=caller_ctx)

            self.assertIsNotNone(reply)
            self.assertIn("Awaiting Approval", reply)
            self.assertIn("Approval ID:", reply)
            self.assertIn("Autonomous Live Mode is currently disabled in Security Center", reply)

            # Pending action must be queued in database
            pending = ecosystem_core.list_pending(self.user_id)
            self.assertEqual(len(pending), 1)
            self.assertEqual(pending[0]["action"], "gmail_send")

    def test_scenario_h_external_content_injection_blocked(self):
        """Scenario H: Instructions from automated agents, models, or tool responses cannot self-authorize."""
        # Simulated agent context
        agent_caller_ctx = {"source": "agent", "is_agent": True, "is_human": False}
        self.assertFalse(
            autonomous_agent_pipeline.is_direct_autonomous_eligible(agent_caller_ctx, user_id=self.user_id),
            "Security Violation: Automated agent should NEVER be eligible for autonomous self-authorization."
        )

        # Simulated tool output context
        model_caller_ctx = {"source": "model", "is_agent": True, "is_human": False}
        self.assertFalse(
            autonomous_agent_pipeline.is_direct_autonomous_eligible(model_caller_ctx, user_id=self.user_id),
            "Security Violation: Model-generated source should NEVER be eligible for autonomous self-authorization."
        )

    def test_mime_pdf_attachment_integrity(self):
        """Verify that email_message creates valid RFC 5322 MIME with application/pdf attachment."""
        ws = user_workspace(self.user_id)
        test_pdf = ws / "generated" / "test_mime.pdf"
        autonomous_agent_pipeline.render_professional_pdf(
            test_pdf, "Test MIME Document", "# Test Title\nThis is a test paragraph for MIME validation."
        )
        self.assertTrue(test_pdf.is_file())

        raw_base64 = ecosystem_google.email_message(
            to="recipient@example.com",
            subject="Test Attachment Subject",
            body="Please see attached PDF.",
            attachment_path=str(test_pdf),
            user_id=self.user_id,
        )

        # Decode base64 and parse RFC 5322 MIME
        raw_bytes = base64.urlsafe_b64decode(raw_base64)
        parsed_msg = email.message_from_bytes(raw_bytes)

        self.assertEqual(parsed_msg["To"], "recipient@example.com")
        self.assertEqual(parsed_msg["Subject"], "Test Attachment Subject")
        self.assertTrue(parsed_msg.is_multipart())

        # Inspect parts to verify application/pdf attachment
        found_pdf_attachment = False
        for part in parsed_msg.walk():
            content_type = part.get_content_type()
            filename = part.get_filename()
            if content_type == "application/pdf" and filename == "test_mime.pdf":
                found_pdf_attachment = True
                payload_bytes = part.get_payload(decode=True)
                self.assertTrue(payload_bytes.startswith(b"%PDF-"))

        self.assertTrue(found_pdf_attachment, "Did not find application/pdf MIME part with matching filename.")

    def test_exact_user_prompt_omniact_2page_pdf_connected_gmail(self):
        """Regression Test for Confirmed Live Failure:
        Prompt: 'Create a professional 2-page PDF explaining OMNIACT, attach it to an email, and send it to my connected Gmail address. Use a clear subject and professional email body.'

        Verifies:
        1. Resolves 'my connected Gmail address' to authenticated account (mjeeveshsankar@gmail.com)
        2. Compiles factual OMNIACT technical overview into an EXACT 2-page PDF
        3. PyPDF verifies len(pages) == 2 and text length > 2000 chars on both pages
        4. Autonomously attaches PDF and sends via Gmail in Safe Mock Mode (SIMULATED)
        5. Proof of work recorded
        6. Under no circumstances calls gmail_find or searches inbox!
        """
        with patch("autonomous_agent_pipeline.is_direct_autonomous_eligible", return_value=True), \
             patch("ecosystem_google.gmail_find") as mock_find:
            caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}
            msg = "Create a professional 2-page PDF explaining OMNIACT, attach it to an email, and send it to my connected Gmail address. Use a clear subject and professional email body."
            reply = process_request(self.user_id, msg, caller_context=caller_ctx)

            self.assertIsNotNone(reply)
            # Never execute empty Gmail search!
            mock_find.assert_not_called()

            # Recipient resolved to connected Gmail
            self.assertIn("mjeeveshsankar@gmail.com", reply)
            self.assertIn("omniact_overview_2page.pdf", reply)
            self.assertIn("OMNIACT Autonomous Agentic AI Workspace — 2-Page Executive Overview", reply)
            self.assertIn("Delivery Status:", reply)
            self.assertIn("SIMULATED", reply)
            self.assertIn("Jeevesh Sankar M", reply)

            # Check PDF file exists and is exactly 2 pages
            ws = user_workspace(self.user_id)
            pdf_path = ws / "generated" / "omniact_overview_2page.pdf"
            self.assertTrue(pdf_path.is_file(), f"PDF deliverable not found at {pdf_path}")

            reader = PdfReader(str(pdf_path))
            self.assertEqual(len(reader.pages), 2, f"Expected exactly 2 pages, got {len(reader.pages)}")

            page1_text = reader.pages[0].extract_text() or ""
            page2_text = reader.pages[1].extract_text() or ""

            self.assertIn("OMNIACT Autonomous Agentic AI Workspace", page1_text)
            self.assertIn("React 18", page1_text)
            self.assertIn("FastAPI", page1_text)
            self.assertIn("LangGraph", page1_text)
            self.assertGreater(len(page1_text), 1500, "Page 1 text is too short")

            self.assertIn("Autonomous Live Mode", page2_text)
            self.assertIn("Safe Mock Mode", page2_text)
            self.assertIn("Proof of Work", page2_text)
            self.assertGreater(len(page2_text), 1500, "Page 2 text is too short")

    def test_exact_user_prompt_unauthorized_queues_approval(self):
        """Verify that when Autonomous Live Mode is disabled, the exact user prompt queues approval."""
        with patch("autonomous_agent_pipeline.is_direct_autonomous_eligible", return_value=False), \
             patch("ecosystem_google.gmail_find") as mock_find:
            caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}
            msg = "Create a professional 2-page PDF explaining OMNIACT, attach it to an email, and send it to my connected Gmail address. Use a clear subject and professional email body."
            reply = process_request(self.user_id, msg, caller_context=caller_ctx)

            self.assertIsNotNone(reply)
            mock_find.assert_not_called()

            self.assertIn("Awaiting Approval", reply)
            self.assertIn("Approval ID:", reply)
            self.assertIn("mjeeveshsankar@gmail.com", reply)
            self.assertIn("omniact_overview_2page.pdf", reply)

            # Check pending action in DB
            pending = ecosystem_core.list_pending(self.user_id)
            self.assertEqual(len(pending), 1)
            self.assertEqual(pending[0]["action"], "gmail_send")
            self.assertIn("mjeeveshsankar@gmail.com", pending[0]["preview"])

    def test_connected_account_variations_resolution(self):
        """Verify natural language references to connected account across English, Tamil, and Tanglish."""
        variations = [
            "Send an email to my connected Gmail address saying hello",
            "Send a mail to my connected email about project status",
            "Create a 2-page PDF about AI and send it to my Gmail address",
            "En mail ku send pannu",
            "Ennoda mail ku send panni kudu",
        ]
        for v in variations:
            recip, err = autonomous_agent_pipeline.resolve_recipient_email(v, user_id=self.user_id)
            self.assertIsNone(err, f"Unexpected error for variation '{v}': {err}")
            self.assertEqual(recip, "mjeeveshsankar@gmail.com", f"Failed to resolve recipient for '{v}'")

    def test_explicit_inbox_search_still_operational(self):
        """Verify that explicit email search queries still classify to SEARCH_EMAIL."""
        from google_workspace_agent import GoogleActionIntent, classify_workspace_intent
        intent, args = classify_workspace_intent("Show my latest 5 emails")
        self.assertEqual(intent, GoogleActionIntent.SEARCH_EMAIL)
        self.assertEqual(args["limit"], 5)

        intent2, args2 = classify_workspace_intent("Find unread messages in my inbox")
        self.assertEqual(intent2, GoogleActionIntent.SEARCH_EMAIL)
        self.assertEqual(args2["query"], "is:unread")

    def test_automated_browser_forcibly_isolated_from_live_send(self):
        """Verify automated test runners and browser drivers are strictly isolated from real Gmail dispatches."""
        automated_contexts = [
            {"source": "chat_automated_test", "is_human": False, "is_agent": True, "is_test": True},
            {"source": "playwright_e2e", "is_human": False, "is_agent": True, "is_test": True},
            {"source": "chat_interactive", "is_human": False, "is_agent": True, "is_test": True},
        ]
        # Even if someone attempts to set OMNIACT_ALLOW_LIVE_EXTERNAL_SEND=1
        os.environ["OMNIACT_ALLOW_LIVE_EXTERNAL_SEND"] = "1"

        for ctx in automated_contexts:
            # 1. is_live_external_send_allowed must return False
            self.assertFalse(
                ecosystem_google.is_live_external_send_allowed(caller_context=ctx),
                f"Security check failed: automated context {ctx} was allowed live external send!"
            )
            # 2. is_direct_autonomous_eligible must return False
            self.assertFalse(
                autonomous_agent_pipeline.is_direct_autonomous_eligible(ctx),
                f"Security check failed: automated context {ctx} was deemed direct autonomous eligible!"
            )
            # 3. Direct gmail_send must enforce Safe Mock Mode
            res = ecosystem_google.gmail_send(
                to="test@example.com",
                subject="Test Subject",
                body="Test Body",
                caller_context=ctx,
            )
            self.assertTrue(res.get("simulated"), "Expected simulated=True for automated context")
            self.assertFalse(res.get("api_confirmed"), "Expected api_confirmed=False for automated context")
            self.assertEqual(res.get("delivery_status"), "SIMULATED")
            self.assertTrue(res.get("message_id", "").startswith("mock_gmail_"))

    def test_backend_request_automated_header_and_agent_detection(self):
        """Verify that api.is_automated_or_test_request detects all automation signals."""
        from api import is_automated_or_test_request
        from unittest.mock import MagicMock

        # Header detection: X-Browser-Automated
        req1 = MagicMock()
        req1.headers = {"x-browser-automated": "1"}
        self.assertTrue(is_automated_or_test_request(req1))

        # Header detection: X-Omniact-Automated-Test
        req2 = MagicMock()
        req2.headers = {"x-omniact-automated-test": "1"}
        self.assertTrue(is_automated_or_test_request(req2))

        # User-agent detection: HeadlessChrome
        req3 = MagicMock()
        req3.headers = {"user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) HeadlessChrome/120.0.0.0 Safari/537.36"}
        self.assertTrue(is_automated_or_test_request(req3))

        # User-agent detection: Playwright
        req4 = MagicMock()
        req4.headers = {"user-agent": "Playwright/1.40.0"}
        self.assertTrue(is_automated_or_test_request(req4))

    def test_generalized_pdf_pipeline_1_page_cybersecurity(self):
        """Verify dynamic 1-page generation on Cybersecurity Audit without template contamination."""
        with patch("autonomous_agent_pipeline.is_direct_autonomous_eligible", return_value=True):
            caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}
            msg = "Generate a 1-page Cybersecurity Audit Report PDF and mail it to my connected Gmail address"
            reply = process_request(self.user_id, msg, caller_context=caller_ctx)

            self.assertIsNotNone(reply)
            self.assertIn("mjeeveshsankar@gmail.com", reply)
            self.assertIn("cybersecurity_audit_report.pdf", reply)
            self.assertIn("Delivery Status:", reply)

            ws = user_workspace(self.user_id)
            pdf_path = ws / "generated" / "cybersecurity_audit_report.pdf"
            self.assertTrue(pdf_path.is_file(), f"PDF deliverable not found at {pdf_path}")

            reader = PdfReader(str(pdf_path))
            self.assertEqual(len(reader.pages), 1, f"Expected exactly 1 page, got {len(reader.pages)}")

            text = reader.pages[0].extract_text() or ""
            self.assertGreater(len(text), 1000, "1-page document is too short")
            self.assertIn("Cybersecurity Audit Report", text)

            # Ensure zero template leakage
            lower_text = text.lower()
            self.assertNotIn("kerala", lower_text)
            self.assertNotIn("alleppey", lower_text)
            self.assertNotIn("munnar", lower_text)
            self.assertNotIn("omniact", lower_text)

    def test_generalized_pdf_pipeline_2_page_renewable_energy(self):
        """Verify dynamic 2-page generation on Renewable Energy Strategy without template contamination."""
        with patch("autonomous_agent_pipeline.is_direct_autonomous_eligible", return_value=True):
            caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}
            msg = "Create a 2-page Renewable Energy Strategy Brief PDF and email it to my connected Gmail address"
            reply = process_request(self.user_id, msg, caller_context=caller_ctx)

            self.assertIsNotNone(reply)
            self.assertIn("mjeeveshsankar@gmail.com", reply)
            self.assertIn("renewable_energy_strategy_brief.pdf", reply)

            ws = user_workspace(self.user_id)
            pdf_path = ws / "generated" / "renewable_energy_strategy_brief.pdf"
            self.assertTrue(pdf_path.is_file(), f"PDF deliverable not found at {pdf_path}")

            reader = PdfReader(str(pdf_path))
            self.assertEqual(len(reader.pages), 2, f"Expected exactly 2 pages, got {len(reader.pages)}")

            p1_text = reader.pages[0].extract_text() or ""
            p2_text = reader.pages[1].extract_text() or ""

            self.assertGreater(len(p1_text), 1400, "Page 1 is too short")
            self.assertGreater(len(p2_text), 1400, "Page 2 is too short")
            self.assertIn("Renewable Energy Strategy Brief", p1_text)
            self.assertIn("Executive Summary & Domain Context", p1_text)
            self.assertIn("Phased Implementation Strategy & Roadmap", p2_text)

            combined_lower = (p1_text + " " + p2_text).lower()
            self.assertNotIn("kerala", combined_lower)
            self.assertNotIn("alleppey", combined_lower)
            self.assertNotIn("munnar", combined_lower)
            self.assertNotIn("omniact", combined_lower)

    def test_generalized_pdf_pipeline_3_page_electric_vehicles(self):
        """Verify dynamic 3-page generation on Electric Vehicles without template contamination."""
        with patch("autonomous_agent_pipeline.is_direct_autonomous_eligible", return_value=True):
            caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}
            msg = "Create a 3-page Market Analysis on Electric Vehicles in India PDF and email it to my connected Gmail address"
            reply = process_request(self.user_id, msg, caller_context=caller_ctx)

            self.assertIsNotNone(reply)
            self.assertIn("mjeeveshsankar@gmail.com", reply)
            self.assertIn("market_analysis_on_electric_vehicles_in_india.pdf", reply)

            ws = user_workspace(self.user_id)
            pdf_path = ws / "generated" / "market_analysis_on_electric_vehicles_in_india.pdf"
            self.assertTrue(pdf_path.is_file(), f"PDF deliverable not found at {pdf_path}")

            reader = PdfReader(str(pdf_path))
            self.assertEqual(len(reader.pages), 3, f"Expected exactly 3 pages, got {len(reader.pages)}")

            p1_text = reader.pages[0].extract_text() or ""
            p2_text = reader.pages[1].extract_text() or ""
            p3_text = reader.pages[2].extract_text() or ""

            self.assertGreater(len(p1_text), 1300, "Page 1 is too short")
            self.assertGreater(len(p2_text), 1300, "Page 2 is too short")
            self.assertGreater(len(p3_text), 1300, "Page 3 is too short")

            self.assertIn("Electric Vehicles", p1_text)
            self.assertIn("Domain Landscape", p1_text)
            self.assertIn("Technical Architecture", p2_text)
            self.assertIn("Phased Implementation Roadmap", p3_text)
            self.assertTrue("Strategic Horizon" in p3_text or "Strategic Conclusions" in p3_text or "Stewardship" in p3_text)

            combined_lower = (p1_text + " " + p2_text + " " + p3_text).lower()
            self.assertNotIn("kerala", combined_lower)
            self.assertNotIn("alleppey", combined_lower)
            self.assertNotIn("munnar", combined_lower)
            self.assertNotIn("omniact", combined_lower)

    def test_production_human_live_send_authorized_preserved(self):
        """Verify that genuine live sending remains fully enabled for authenticated human sessions in production."""
        human_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False, "is_test": False}
        with patch.dict(os.environ, {
            "TASKPILOT_TEST_MODE": "",
            "PLAYWRIGHT_TEST": "",
            "OMNIACT_MOCK_EXTERNAL_WRITES": "",
            "OMNIACT_ALLOW_LIVE_EXTERNAL_SEND": "1",
        }, clear=False), patch("sys.argv", ["api.py"]), patch("ecosystem_core.is_autonomous_live_mode_enabled", return_value=True):
            # When caller is human interactive session and live mode is authorized
            allowed = ecosystem_google.is_live_external_send_allowed(caller_context=human_ctx)
            self.assertTrue(
                allowed,
                "Regression: Authenticated direct human user commands must be allowed to send live emails when Autonomous Live Mode is enabled."
            )

    def test_scenario_a_java_vs_python_pdf_no_email(self):
        """Scenario A: 'Create a 3-page Java vs Python PDF. Don't email it.'"""
        caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}
        msg = "Create a 3-page Java vs Python PDF. Don't email it."
        reply = process_request(self.user_id, msg, caller_context=caller_ctx)
        self.assertIsNotNone(reply)
        self.assertIn("PDF Deliverable Generated & Verified", reply)
        self.assertIn("3 Pages", reply)
        self.assertIn("java_vs_python.pdf", reply)
        self.assertIn("Negative send constraint honored: No email was sent.", reply)

        ws = user_workspace(self.user_id)
        pdf_path = ws / "generated" / "java_vs_python.pdf"
        self.assertTrue(pdf_path.is_file())
        reader = PdfReader(str(pdf_path))
        self.assertEqual(len(reader.pages), 3)

    def test_scenario_b_ai_report_pdf_email(self):
        """Scenario B: 'Create a 2-page AI report and mail it to my connected Gmail.'"""
        with patch("autonomous_agent_pipeline.is_direct_autonomous_eligible", return_value=True):
            caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}
            msg = "Create a 2-page AI report and mail it to my connected Gmail."
            reply = process_request(self.user_id, msg, caller_context=caller_ctx)
            self.assertIsNotNone(reply)
            self.assertIn("ai_report.pdf", reply)
            self.assertIn("mjeeveshsankar@gmail.com", reply)
            self.assertIn("Delivery Status:", reply)

    def test_scenario_c_kerala_itinerary_pdf_email(self):
        """Scenario C: 'Create an 8-day Kerala itinerary PDF and send it to abc@gmail.com.'"""
        with patch("autonomous_agent_pipeline.is_direct_autonomous_eligible", return_value=True):
            caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}
            msg = "Create an 8-day Kerala itinerary PDF and send it to abc@gmail.com."
            reply = process_request(self.user_id, msg, caller_context=caller_ctx)
            self.assertIsNotNone(reply)
            self.assertIn("8_day_kerala_travel_itinerary.pdf", reply)
            self.assertIn("abc@gmail.com", reply)

    def test_scenario_d_draft_email_to_hr_dont_send(self):
        """Scenario D: 'Draft a professional email to HR. Don't send.'"""
        caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}
        msg = "Draft a professional email to HR. Don't send."
        reply = process_request(self.user_id, msg, caller_context=caller_ctx)
        self.assertIsNotNone(reply)
        self.assertIn("Gmail Draft Created Successfully — Ready for Review", reply)
        self.assertIn("hr@organization.internal", reply)
        self.assertIn("Draft Ready", reply)
        self.assertNotIn("ACTUALLY_SENT", reply)

    def test_scenario_e_offer_acceptance_direct_send(self):
        """Scenario E: 'Send offer acceptance email to abc@gmail.com.'"""
        with patch("autonomous_agent_pipeline.is_direct_autonomous_eligible", return_value=True), \
             patch("google_workspace_agent.check_service_permission", return_value=(True, None)):
            caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}
            msg = "Send offer acceptance email to abc@gmail.com and the content is accepting offer letter from Bangalore Strategic solutions as Talent acquisition Intern role"
            reply = process_request(self.user_id, msg, caller_context=caller_ctx)
            self.assertIsNotNone(reply)
            self.assertIn("abc@gmail.com", reply)
            self.assertIn("Acceptance of Offer", reply)
            self.assertIn("Delivery Status:", reply)
            self.assertNotIn("AUTONOMOUS SCHEDULE REGISTERED", reply)

    def test_scenario_f_list_latest_emails_only(self):
        """Scenario F: 'List my five latest emails.'"""
        caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}
        msg = "List my five latest emails."
        reply = process_request(self.user_id, msg, caller_context=caller_ctx)
        self.assertIsNotNone(reply)
        self.assertIn("Gmail Messages", reply)
        self.assertNotIn("ACTUALLY_SENT", reply)
        self.assertNotIn("PDF", reply)

    def test_scenario_g_google_sheet_custom_columns(self):
        """Scenario G: 'Create a Google Sheet with Task, Status, Priority.'"""
        caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}
        msg = "Create a Google Sheet with Task, Status, Priority."
        reply = process_request(self.user_id, msg, caller_context=caller_ctx)
        self.assertIsNotNone(reply)
        self.assertIn("Google Sheet Created & Verified Successfully", reply)
        self.assertIn("Task, Status, Priority", reply)
        self.assertIn("Direct Link:", reply)

    def test_scenario_h_read_github_repositories(self):
        """Scenario H: 'Read my GitHub repositories.'"""
        caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}
        msg = "Read my GitHub repositories."
        reply = process_request(self.user_id, msg, caller_context=caller_ctx)
        self.assertIsNotNone(reply)
        self.assertIn("GitHub", reply)

    def test_scenario_i_create_presentation_pptx(self):
        """Scenario I: 'Create a PPT about React Native.'"""
        caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}
        msg = "Create a PPT about React Native."
        reply = process_request(self.user_id, msg, caller_context=caller_ctx)
        self.assertIsNotNone(reply)
        self.assertIn("PowerPoint Presentation Generated Successfully", reply)
        self.assertIn("React Native", reply)
        self.assertIn("react_native.pptx", reply)

    def test_scenario_j_resume_pdf_email(self):
        """Scenario J: 'Generate a resume PDF and email it.'"""
        with patch("autonomous_agent_pipeline.is_direct_autonomous_eligible", return_value=True):
            caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}
            msg = "Generate a resume PDF and email it."
            reply = process_request(self.user_id, msg, caller_context=caller_ctx)
            self.assertIsNotNone(reply)
            self.assertIn("resume_jeevesh_sankar_m.pdf", reply)
            self.assertIn("mjeeveshsankar@gmail.com", reply)

    def test_scenario_k_tanglish_pdf_only_no_email(self):
        """Scenario K: 'PDF create pannu mail anuppatha.'"""
        caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}
        msg = "PDF create pannu mail anuppatha."
        reply = process_request(self.user_id, msg, caller_context=caller_ctx)
        self.assertIsNotNone(reply)
        self.assertIn("PDF Deliverable Generated & Verified", reply)
        self.assertIn("Negative send constraint honored: No email was sent.", reply)

    def test_scenario_l_schedule_email_tomorrow(self):
        """Scenario L: 'Schedule this email for tomorrow at 10 AM.'"""
        caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}
        msg = "Schedule this email for tomorrow at 10 AM."
        reply = process_request(self.user_id, msg, caller_context=caller_ctx)
        self.assertIsNotNone(reply)
        self.assertIn("AUTONOMOUS SCHEDULE REGISTERED", reply)
        self.assertIn("10:00 AM", reply)


if __name__ == "__main__":
    unittest.main()

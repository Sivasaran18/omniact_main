"""OMNIACT — Comprehensive Google Workspace Intelligence & Tool Routing Tests.

Verifies end-to-end functionality, intent routing, tool selection, permission handling,
and negative test constraints across all five Google Workspace integrations:
1. Gmail (Search, Read, Draft, Send-Approval gate)
2. Google Calendar (List, Schedule, Conflict check, Timezone Asia/Kolkata)
3. Google Drive (Search, Folder creation, Artifact upload, Download)
4. Google Docs (Creation, Content insertion, Readback, URL generation)
5. Google Sheets (Creation, Range updates, Formula writes, Readback)
6. Composite Multi-Provider Workflows (Final Acceptance Scenario)
7. Critical Negative Tests (Wrong-tool prevention, Fake-success prevention, Missing-permission gating)
"""
import json
import os
import unittest
from unittest.mock import MagicMock, patch

import google_workspace_agent as gwa
from google_workspace_agent import GoogleActionIntent
import taskpilot_natural_language as tnl


class TestGoogleWorkspaceIntelligence(unittest.TestCase):
    def setUp(self):
        self.user_id = "test-user-google"

    # -----------------------------------------------------------------------
    # 1. Intent Classification Tests
    # -----------------------------------------------------------------------
    def test_intent_create_google_doc(self):
        msg = "Create a Google Doc titled 'OMNIACT Project Overview', write a professional summary of OMNIACT, and return the actual Google Docs link."
        res = gwa.classify_workspace_intent(msg)
        self.assertIsNotNone(res)
        intent, args = res
        self.assertEqual(intent, GoogleActionIntent.CREATE_GOOGLE_DOC)
        self.assertEqual(args.get("title"), "OMNIACT Project Overview")

    def test_intent_create_google_sheet(self):
        msg = "Create a Google Sheet titled Monthly Budget."
        res = gwa.classify_workspace_intent(msg)
        self.assertIsNotNone(res)
        intent, args = res
        self.assertEqual(intent, GoogleActionIntent.CREATE_GOOGLE_SHEET)
        self.assertEqual(args.get("title"), "Monthly Budget")

    def test_intent_drive_operations(self):
        msg_search = "List the Google Drive files available to OMNIACT."
        res1 = gwa.classify_workspace_intent(msg_search)
        self.assertIsNotNone(res1)
        self.assertEqual(res1[0], GoogleActionIntent.SEARCH_DRIVE)

        msg_folder = "Create a folder named OMNIACT Reports."
        res2 = gwa.classify_workspace_intent(msg_folder)
        self.assertIsNotNone(res2)
        self.assertEqual(res2[0], GoogleActionIntent.CREATE_DRIVE_FOLDER)
        self.assertEqual(res2[1].get("folder_name"), "OMNIACT Reports")

    def test_intent_calendar_operations(self):
        msg_avail = "Check if I have any meetings tomorrow at 4 PM."
        res1 = gwa.classify_workspace_intent(msg_avail)
        self.assertIsNotNone(res1)
        self.assertEqual(res1[0], GoogleActionIntent.CHECK_CALENDAR_AVAILABILITY)

        msg_list = "What meetings do I have tomorrow?"
        res2 = gwa.classify_workspace_intent(msg_list)
        self.assertIsNotNone(res2)
        self.assertEqual(res2[0], GoogleActionIntent.LIST_CALENDAR_EVENTS)

    def test_intent_gmail_operations(self):
        msg_search = "Show my latest five emails."
        res1 = gwa.classify_workspace_intent(msg_search)
        self.assertIsNotNone(res1)
        self.assertEqual(res1[0], GoogleActionIntent.SEARCH_EMAIL)
        self.assertEqual(res1[1].get("limit"), 5)

        msg_internship = "Find emails related to my internship."
        res2 = gwa.classify_workspace_intent(msg_internship)
        self.assertIsNotNone(res2)
        self.assertEqual(res2[0], GoogleActionIntent.SEARCH_EMAIL)
        self.assertIn("internship", res2[1].get("query"))

        msg_unread = "Summarize my unread messages."
        res3 = gwa.classify_workspace_intent(msg_unread)
        self.assertIsNotNone(res3)
        self.assertIn(res3[0], (GoogleActionIntent.SEARCH_EMAIL, GoogleActionIntent.SUMMARIZE_EMAIL))
        self.assertEqual(res3[1].get("query"), "is:unread")

        msg_draft = "Draft an email requesting a project update."
        res4 = gwa.classify_workspace_intent(msg_draft)
        self.assertIsNotNone(res4)
        self.assertEqual(res4[0], GoogleActionIntent.DRAFT_EMAIL)

    def test_intent_composite_flagship(self):
        msg = "Read my latest project-related emails, check my upcoming Calendar schedule, prepare a project summary Google Doc, generate a Google Sheet task tracker, and prepare a Drive upload for the resulting deliverables."
        res = gwa.classify_workspace_intent(msg)
        self.assertIsNotNone(res)
        self.assertEqual(res[0], GoogleActionIntent.COMPOSITE_WORKSPACE)

    def test_intent_tanglish_support(self):
        msg_doc = "Google Doc create pannu, title OMNIACT Notes"
        res1 = gwa.classify_workspace_intent(msg_doc)
        self.assertIsNotNone(res1)
        self.assertEqual(res1[0], GoogleActionIntent.CREATE_GOOGLE_DOC)
        self.assertEqual(res1[1].get("title"), "OMNIACT Notes")

        msg_cal = "Calendar la nalaiku enna meeting irukku"
        res2 = gwa.classify_workspace_intent(msg_cal)
        self.assertIsNotNone(res2)
        self.assertEqual(res2[0], GoogleActionIntent.LIST_CALENDAR_EVENTS)

    # -----------------------------------------------------------------------
    # 2. Critical Negative Routing & Wrong-Tool Prevention Tests
    # -----------------------------------------------------------------------
    def test_negative_create_doc_does_not_call_gmail(self):
        """'Create a Google Doc' must NEVER invoke Gmail or complain about email recipients."""
        msg = "Create a Google Doc titled 'Architecture Review'"
        with patch("google_workspace_agent.check_service_permission", return_value=(True, None)), \
             patch("connectors.google_docs.google_docs_connector.create_document") as mock_create, \
             patch("connectors.google_docs.google_docs_connector.read_document") as mock_read, \
             patch("ecosystem_google.gmail_send") as mock_send:
            mock_create.return_value = {"ok": True, "document_id": "mock_doc_123", "link": "https://docs.google.com/document/d/mock_doc_123/edit"}
            mock_read.return_value = {"ok": True, "document_id": "mock_doc_123", "character_count": 500}

            reply = tnl.process_request(self.user_id, msg)
            self.assertIsNotNone(reply)
            self.assertNotIn("email recipient", reply.lower())
            self.assertNotIn("not sent", reply.lower())
            self.assertIn("Google Doc Created", reply)
            self.assertIn("mock_doc_123", reply)
            mock_send.assert_not_called()

    def test_negative_create_sheet_does_not_create_only_xlsx(self):
        """'Create a Google Sheet' must route to Google Workspace Sheets API, not local Excel .xlsx."""
        msg = "Create a Google Sheet titled Q4 Revenue"
        with patch("google_workspace_agent.check_service_permission", return_value=(True, None)), \
             patch("connectors.google_sheets.google_sheets_connector.create_spreadsheet") as mock_create, \
             patch("connectors.google_sheets.google_sheets_connector.update_range") as mock_update, \
             patch("connectors.google_sheets.google_sheets_connector.read_range") as mock_read:
            mock_create.return_value = {"ok": True, "spreadsheet_id": "mock_sheet_456", "link": "https://docs.google.com/spreadsheets/d/mock_sheet_456/edit"}
            mock_update.return_value = {"ok": True, "updated_rows": 5}
            mock_read.return_value = {"ok": True, "row_count": 5}

            reply = tnl.process_request(self.user_id, msg)
            self.assertIsNotNone(reply)
            self.assertIn("Google Sheet Created", reply)
            self.assertIn("mock_sheet_456", reply)
            mock_create.assert_called_once()

    def test_negative_search_drive_does_not_search_gmail(self):
        """'Search Google Drive' must search Drive files, not Gmail messages."""
        msg = "Search Google Drive for 'roadmap'"
        with patch("google_workspace_agent.check_service_permission", return_value=(True, None)), \
             patch("connectors.google_drive.google_drive_connector.list_files") as mock_drive, \
             patch("connectors.google_workspace.gmail_connector.search") as mock_gmail:
            mock_drive.return_value = {"ok": True, "files": [{"id": "f1", "name": "roadmap.pdf", "mimeType": "application/pdf"}]}

            reply = tnl.process_request(self.user_id, msg)
            self.assertIsNotNone(reply)
            self.assertIn("roadmap.pdf", reply)
            mock_drive.assert_called_once()
            mock_gmail.assert_not_called()

    def test_negative_draft_email_does_not_send(self):
        """'Draft an email' must create a Gmail draft and never send it directly."""
        msg = "Draft an email requesting a project update"
        with patch("google_workspace_agent.check_service_permission", return_value=(True, None)), \
             patch("connectors.google_workspace.gmail_connector.create_draft") as mock_draft, \
             patch("ecosystem_google.gmail_send") as mock_send:
            mock_draft.return_value = {"ok": True, "draft_id": "draft_789", "to": "test@example.com", "subject": "Project Update"}

            reply = tnl.process_request(self.user_id, msg)
            self.assertIsNotNone(reply)
            self.assertIn("Gmail Draft Created", reply)
            self.assertIn("not** been sent", reply.lower())
            mock_draft.assert_called_once()
            mock_send.assert_not_called()

    def test_negative_missing_permission_truthful_reporting(self):
        """When a required scope is absent, OMNIACT must report missing_permission truthfully, not fake success."""
        msg = "Create a Google Doc titled Confidential Plan"
        with patch("google_workspace_agent.check_service_permission", return_value=(False, "Missing required permission scope for Google Docs")):
            reply = tnl.process_request(self.user_id, msg)
            self.assertIsNotNone(reply)
            self.assertIn("Google Docs Permission Required", reply)
            self.assertIn("Authorize Google Workspace", reply)

    # -----------------------------------------------------------------------
    # 3. Verified Execution & Proof of Work Tests
    # -----------------------------------------------------------------------
    def test_google_docs_creation_with_proof_of_work(self):
        """Verify real Docs creation generates a cryptographic Proof of Work record."""
        args = {"title": "Test Integration Plan", "prompt": "Create test doc"}
        with patch("google_workspace_agent.check_service_permission", return_value=(True, None)), \
             patch("connectors.google_docs.google_docs_connector.create_document") as mock_create, \
             patch("connectors.google_docs.google_docs_connector.read_document") as mock_read, \
             patch("proof_of_work.record_proof_of_work") as mock_pow:
            mock_create.return_value = {"ok": True, "document_id": "doc_pow_999", "link": "https://docs.google.com/document/d/doc_pow_999/edit"}
            mock_read.return_value = {"ok": True, "character_count": 850}

            reply = gwa.handle_create_google_doc(self.user_id, args)
            self.assertIn("doc_pow_999", reply)
            self.assertIn("Proof of Work ID", reply)
            mock_pow.assert_called_once()
            call_kwargs = mock_pow.call_args[1]
            self.assertEqual(call_kwargs.get("provider"), "google_docs")
            self.assertEqual(call_kwargs.get("status"), "completed")

    def test_google_sheets_creation_with_formulas(self):
        """Verify real Sheets creation inserts formulas and verifies readback."""
        args = {"title": "Sprint Budget", "prompt": "budget"}
        with patch("google_workspace_agent.check_service_permission", return_value=(True, None)), \
             patch("connectors.google_sheets.google_sheets_connector.create_spreadsheet") as mock_create, \
             patch("connectors.google_sheets.google_sheets_connector.update_range") as mock_update, \
             patch("connectors.google_sheets.google_sheets_connector.read_range") as mock_read, \
             patch("proof_of_work.record_proof_of_work") as mock_pow:
            mock_create.return_value = {"ok": True, "spreadsheet_id": "sheet_pow_888", "link": "https://docs.google.com/spreadsheets/d/sheet_pow_888/edit"}
            mock_update.return_value = {"ok": True, "updated_rows": 5}
            mock_read.return_value = {"ok": True, "row_count": 5}

            reply = gwa.handle_create_google_sheet(self.user_id, args)
            self.assertIn("sheet_pow_888", reply)
            self.assertIn("=SUM", reply)
            mock_update.assert_called_once()
            mock_pow.assert_called_once()

    def test_composite_pipeline_execution(self):
        """Verify composite 5-provider workflow executes all steps and records master Proof of Work."""
        msg = "Read my latest project-related emails, check my upcoming Calendar schedule, prepare a project summary Google Doc, generate a Google Sheet task tracker, and prepare a Drive upload for the resulting deliverables."
        with patch("connectors.google_workspace.gmail_connector.search", return_value={"ok": True, "messages": [{"id": "m1", "subject": "Update", "from": "test@example.com"}]}), \
             patch("connectors.google_workspace.google_calendar_connector.query_range", return_value={"ok": True, "events": []}), \
             patch("connectors.google_docs.google_docs_connector.create_document", return_value={"ok": True, "document_id": "doc_comp_1", "link": "https://docs.google.com/document/d/doc_comp_1/edit"}), \
             patch("connectors.google_sheets.google_sheets_connector.create_spreadsheet", return_value={"ok": True, "spreadsheet_id": "sheet_comp_1", "link": "https://docs.google.com/spreadsheets/d/sheet_comp_1/edit"}), \
             patch("connectors.google_sheets.google_sheets_connector.update_range", return_value={"ok": True}), \
             patch("connectors.google_drive.google_drive_connector.upload_file", return_value={"ok": True, "file_id": "drive_comp_1", "link": "https://drive.google.com/file/d/drive_comp_1/view"}), \
             patch("proof_of_work.record_proof_of_work") as mock_pow:

            reply = gwa.handle_composite_workspace_pipeline(self.user_id, msg)
            self.assertIn("Google Workspace Autonomous Composite Execution Complete", reply)
            self.assertIn("Gmail:", reply)
            self.assertIn("Google Calendar:", reply)
            self.assertIn("Google Doc Created:", reply)
            self.assertIn("Google Sheet Created:", reply)
            self.assertIn("Google Drive Upload:", reply)
            mock_pow.assert_called_once()
            self.assertEqual(mock_pow.call_args[1].get("tool_name"), "google_workspace_composite_pipeline")

    def test_exact_user_gmail_read_and_summarize_by_priority(self):
        """Verify exact user instruction:
        'Show my latest 3 emails and summarize them by priority. Do not send anything.'
        routes directly to Fast Path (<300ms), retrieves 3 messages, prioritizes them, and sends nothing.
        """
        msg = "Show my latest 3 emails and summarize them by priority. Do not send anything."

        # 1. Intent Classification
        res = gwa.classify_workspace_intent(msg)
        self.assertIsNotNone(res)
        intent, args = res
        self.assertEqual(intent, GoogleActionIntent.SUMMARIZE_EMAIL)
        self.assertEqual(args.get("limit"), 3)
        self.assertTrue(args.get("by_priority"))
        self.assertTrue(args.get("do_not_send"))

        # 2. Execution Router Classification
        from execution_router import classify_execution_path, ExecutionPath, router
        decision = classify_execution_path(msg)
        self.assertEqual(decision.path, ExecutionPath.FAST)
        self.assertEqual(decision.category, "gmail_read_or_summarize")
        self.assertEqual(decision.handler_name, "execute_fast_gmail_read_summary")

        # 3. Deterministic End-to-End Execution
        with patch("google_workspace_agent.check_service_permission", return_value=(True, None)), \
             patch("proof_of_work.record_proof_of_work") as mock_pow:
            dec, reply = router.route(self.user_id, msg)
            self.assertEqual(dec.path, ExecutionPath.FAST)
            self.assertIsNotNone(reply)

            # Assert High/Medium/Low priority classifications
            self.assertIn("HIGH PRIORITY", reply)
            self.assertIn("MEDIUM PRIORITY", reply)
            self.assertIn("Priority Rationale:", reply)
            self.assertIn("Latest 3 Emails", reply)

            # Assert strict delivery constraint
            self.assertIn("Delivery Constraint Enforced", reply)
            self.assertIn("Zero emails were drafted, zero emails were sent", reply)

            # Assert Proof of Work logging
            mock_pow.assert_called_once()
            self.assertEqual(mock_pow.call_args[1].get("tool_name"), "gmail_summarize_by_priority")

    def test_exact_user_solar_system_pptx_quality(self):
        """Verify 4-slide Solar System presentation covers the Sun and all 8 planets without corporate jargon."""
        from dynamic_pptx_engine import generate_presentation
        res = generate_presentation(
            user_id=self.user_id,
            topic="Solar System",
            num_slides=4,
            message="Create a 4-slide PowerPoint about the solar system with meaningful explanations."
        )
        self.assertTrue(res.get("ok"))
        self.assertEqual(res.get("slide_count"), 4)

        pptx_path = res.get("path")
        self.assertTrue(pptx_path and os.path.exists(pptx_path))

        from pptx import Presentation
        prs = Presentation(pptx_path)
        self.assertEqual(len(prs.slides), 4)

        # Extract all text from all 4 slides
        slide_texts = []
        for s in prs.slides:
            texts = []
            for shape in s.shapes:
                if shape.has_text_frame:
                    texts.append(shape.text_frame.text)
                if shape.has_table:
                    for row in shape.table.rows:
                        for cell in row.cells:
                            texts.append(cell.text)
            slide_texts.append(" ".join(texts))

        all_text = " ".join(slide_texts)

        # 1. No corporate filler
        self.assertNotIn("OMNIACT STRATEGIC BRIEFING & DOMAIN SPECIFICATION", all_text)
        self.assertNotIn("Lead Systems Architect: Jeevesh Sankar M", all_text)
        self.assertNotIn("illustrative planning benchmarks and model-estimated projections", all_text)

        # 2. Covers the Sun and 99.86% mass
        self.assertIn("99.86%", all_text)
        self.assertIn("Sun", all_text)

        # 3. Table slide covers all 8 planets
        planets = ["Mercury", "Venus", "Earth", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune"]
        for p in planets:
            self.assertIn(p, all_text, f"Planet {p} must be present in the presentation")

        # 4. Moon counts with authoritative NASA Science figures (as of 2024–2026)
        self.assertIn("115", all_text, "Jupiter current recognized count (115) must be present")
        self.assertIn("293", all_text, "Saturn current confirmed count (293) must be present")
        self.assertIn("29", all_text, "Uranus current count (29) must be present")
        self.assertIn("16", all_text, "Neptune current count (16) must be present")
        self.assertTrue("453" in all_text or "NASA Science" in all_text)

        # 5. Scientific Source Freshness Verification Check
        from content_verification_gate import verify_scientific_source_freshness
        is_fresh, freshness_errs = verify_scientific_source_freshness(all_text, "Solar System")
        self.assertTrue(is_fresh, f"Source freshness verification failed: {freshness_errs}")

        # 6. Honest attribution: NOT authored by NASA, authored by OMNIACT
        self.assertNotIn("NASA Authoritative Planetary Survey", all_text)
        self.assertTrue("OMNIACT" in all_text)

    def test_scientific_source_freshness_checker(self):
        """Verify scientific source freshness engine detects superseded facts and accepts current ones."""
        from content_verification_gate import verify_scientific_source_freshness

        # Case A: Outdated Jupiter count (95)
        outdated_text_1 = "The Solar System includes Jupiter with 95 confirmed moons and Saturn."
        fresh_1, errs_1 = verify_scientific_source_freshness(outdated_text_1, "Solar System")
        self.assertFalse(fresh_1)
        self.assertTrue(any("Jupiter" in e and "115" in e for e in errs_1))

        # Case B: Outdated Saturn count (146)
        outdated_text_2 = "Saturn has 146 confirmed moons orbiting its rings."
        fresh_2, errs_2 = verify_scientific_source_freshness(outdated_text_2, "Planetary Science")
        self.assertFalse(fresh_2)
        self.assertTrue(any("Saturn" in e and "293" in e for e in errs_2))

        # Case C: Outdated outer giants total (285)
        outdated_text_3 = "There are 285 confirmed satellites across outer giants."
        fresh_3, errs_3 = verify_scientific_source_freshness(outdated_text_3, "Solar System")
        self.assertFalse(fresh_3)
        self.assertTrue(any("453" in e for e in errs_3))

        # Case D: Current NASA Science authoritative facts
        fresh_text = (
            "According to NASA Science records, the outer giants host 453 recognized moons: "
            "Jupiter has 115 recognized moons, Saturn has 293 confirmed moons, "
            "Uranus has 29 moons, and Neptune has 16 moons."
        )
        fresh_4, errs_4 = verify_scientific_source_freshness(fresh_text, "Solar System")
        self.assertTrue(fresh_4, f"Expected fresh content to pass: {errs_4}")
        self.assertEqual(len(errs_4), 0)

        # Case E: Unrelated non-astronomy domain
        unrelated_text = "The Kerala backwaters feature 44 rivers and lush houseboats in Alleppey."
        fresh_5, errs_5 = verify_scientific_source_freshness(unrelated_text, "Kerala Tourism")
        self.assertTrue(fresh_5)
        self.assertEqual(len(errs_5), 0)

    def test_gmail_read_live_vs_mock_distinction(self):
        """Verify Gmail summarization strictly distinguishes live API vs simulated mock modes."""
        import google_workspace_agent as gwa
        from google_workspace_agent import GoogleActionIntent

        # Case A: Simulated / Mock mode
        mock_messages = [
            {"id": "sim_1", "subject": "Simulated Update", "from": "test@domain.com", "snippet": "Test email body", "is_mock": True}
        ]
        with unittest.mock.patch.object(gwa.gmail_connector, "search", return_value={"ok": True, "messages": mock_messages, "is_mock": True}):
            with unittest.mock.patch("google_workspace_agent.check_service_permission", return_value=(True, None)):
                reply_mock = gwa.handle_gmail_operations(
                    user_id=self.user_id,
                    intent=GoogleActionIntent.SUMMARIZE_EMAIL,
                    args={"limit": 1}
                )
                self.assertIn("Safe Sandbox Test Inbox (Simulated Mode)", reply_mock)
                self.assertNotIn("Live Authenticated Google Gmail API", reply_mock)

        # Case B: Genuine Live API mode
        live_messages = [
            {"id": "live_1", "subject": "Real Email", "from": "real@domain.com", "snippet": "Live email body", "is_mock": False}
        ]
        with unittest.mock.patch.dict(os.environ, {"TASKPILOT_TEST_MODE": "0"}):
            with unittest.mock.patch.object(gwa.gmail_connector, "search", return_value={"ok": True, "messages": live_messages, "is_mock": False}):
                with unittest.mock.patch("google_workspace_agent.check_service_permission", return_value=(True, None)):
                    reply_live = gwa.handle_gmail_operations(
                        user_id=self.user_id,
                        intent=GoogleActionIntent.SUMMARIZE_EMAIL,
                        args={"limit": 1}
                    )
                    self.assertIn("Live Authenticated Google Gmail API", reply_live)
                    self.assertNotIn("Safe Sandbox Test Inbox (Simulated Mode)", reply_live)


if __name__ == "__main__":
    unittest.main()

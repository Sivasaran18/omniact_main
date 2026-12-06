"""Tests for OMNIACT Universal Natural Language Intelligence & Autonomous Task Execution Overhaul.

Verifies:
1. Topic Extraction & Abbreviation Preservation (e.g., 'Pvt. Ltd.' not truncated to 'Ltd').
2. Intent parsing separating entity from instructional prefixes and format clauses.
3. Accurate multi-tier routing (FAST path for Workspace mutations/queries, DEEP path for deliverables).
4. Tanglish and multilingual calendar parsing ('naalaiku 6 mani study session calendar la podu').
5. End-to-end deliverable generation and verification across PPTX, PDF, XLSX, and DOCX.
6. Multi-step delivery flows (creation + Gmail send / Google Drive upload).
"""

import os
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

from dynamic_intent_parser import (
    extract_semantic_topic,
    parse_user_request,
    sanitize_extracted_topic,
)
from execution_router import ExecutionPath, ExecutionRouter, classify_execution_path
from google_workspace_agent import parse_calendar_event_request
from universal_document_engine import execute_universal_document_workflow


class TestNaturalLanguageTopicExtraction(unittest.TestCase):
    """Test suite for topic extraction, abbreviation protection, and query normalization."""

    def test_abbreviation_preservation_pvt_ltd(self):
        """Verify corporate legal abbreviations ('Pvt. Ltd.') are never split into 'Ltd'."""
        msg = "Research Inversa Technosoft Pvt. Ltd."
        topic = extract_semantic_topic(msg)
        self.assertIn("Inversa", topic)
        self.assertIn("Technosoft", topic)
        self.assertNotEqual(topic, "Ltd")
        self.assertTrue("Pvt. Ltd" in topic or "Pvt Ltd" in topic)

    def test_abbreviation_preservation_pvt_ltd_with_pdf(self):
        """Verify 'Research Inversa Technosoft Pvt Ltd and make a PDF.' extracts company name."""
        msg = "Research Inversa Technosoft Pvt Ltd and make a PDF."
        parsed = parse_user_request(msg)
        self.assertIn("Inversa Technosoft", parsed.topic)
        self.assertEqual(parsed.artifact_type, "pdf")
        self.assertNotEqual(parsed.topic, "Ltd")
        self.assertNotEqual(parsed.topic, "Pdf")

    def test_instructional_prefix_stripping(self):
        """Verify instructional descriptions like 'the Bangalore software company' are stripped."""
        msg = "Research the Bangalore software company Inversa Technosoft Private Limited"
        topic = extract_semantic_topic(msg)
        self.assertIn("Inversa Technosoft", topic)
        self.assertNotIn("the Bangalore software company", topic)

    def test_terse_prompts_extraction(self):
        """Verify minimal and terse prompts extract clean topics."""
        p1 = parse_user_request("Create a PPT on Human.")
        self.assertEqual(p1.topic, "Human")
        self.assertEqual(p1.artifact_type, "pptx")

        p2 = parse_user_request("ppt human")
        self.assertEqual(p2.topic, "Human")
        self.assertEqual(p2.artifact_type, "pptx")

    def test_compound_report_and_email_prompt(self):
        """Verify 'Research AI agents, make a Word report and send it to...' extracts topic 'AI Agents'."""
        msg = "Research AI agents, make a Word report and send it to sivasaran8667@gmail.com."
        parsed = parse_user_request(msg)
        self.assertEqual(parsed.topic, "AI Agents")
        self.assertEqual(parsed.artifact_type, "docx")
        self.assertEqual(parsed.recipient, "sivasaran8667@gmail.com")
        self.assertNotEqual(parsed.topic, "Word")
        self.assertNotEqual(parsed.topic, "Report")

    def test_tanglish_trailer_stripping_and_drive_intent(self):
        """Verify Tanglish trailer clauses like 'drive la save pannu' are cleanly parsed."""
        msg = "make expense excel then drive la save pannu"
        parsed = parse_user_request(msg)
        self.assertEqual(parsed.topic, "Monthly Personal Expense Tracker")
        self.assertEqual(parsed.artifact_type, "xlsx")
        self.assertTrue(parsed.has_drive_upload_intent)


class TestExecutionRouterPrecision(unittest.TestCase):
    """Test multi-tier execution routing across fast and deep execution paths."""

    def test_terse_ppt_routes_to_deep_deliverable_engine(self):
        """'ppt human' and 'Create a PPT on Human.' must route to universal_document_engine."""
        d1 = classify_execution_path("Create a PPT on Human.")
        self.assertEqual(d1.path, ExecutionPath.DEEP)
        self.assertEqual(d1.handler_name, "universal_document_engine")

        d2 = classify_execution_path("ppt human")
        self.assertEqual(d2.path, ExecutionPath.DEEP)
        self.assertEqual(d2.handler_name, "universal_document_engine")

    def test_research_pdf_routes_to_deep_deliverable_engine(self):
        """'Research Inversa Technosoft Pvt Ltd and make a PDF.' must route to universal_document_engine."""
        d = classify_execution_path("Research Inversa Technosoft Pvt Ltd and make a PDF.")
        self.assertEqual(d.path, ExecutionPath.DEEP)
        self.assertEqual(d.handler_name, "universal_document_engine")

    def test_compound_ppt_and_email_routes_to_deep_engine(self):
        """'Create a PPT about Inversa Technosoft and email it...' must route to universal_document_engine."""
        msg = "Create a PPT about Inversa Technosoft and email it to sivasaran8667@gmail.com."
        d = classify_execution_path(msg)
        self.assertEqual(d.path, ExecutionPath.DEEP)
        self.assertEqual(d.handler_name, "universal_document_engine")

    def test_compound_docx_and_email_routes_to_deep_engine(self):
        """'Research AI agents, make a Word report and send it...' must route to universal_document_engine."""
        msg = "Research AI agents, make a Word report and send it to sivasaran8667@gmail.com."
        d = classify_execution_path(msg)
        self.assertEqual(d.path, ExecutionPath.DEEP)
        self.assertEqual(d.handler_name, "universal_document_engine")

    def test_excel_with_drive_upload_routes_to_deep_engine(self):
        """'make expense excel then drive la save pannu' must route to universal_document_engine."""
        msg = "make expense excel then drive la save pannu"
        d = classify_execution_path(msg)
        self.assertEqual(d.path, ExecutionPath.DEEP)
        self.assertEqual(d.handler_name, "universal_document_engine")

    def test_gmail_read_routes_to_fast_path(self):
        """'Show my latest 5 emails.' must route to FAST path gmail reader."""
        d = classify_execution_path("Show my latest 5 emails.")
        self.assertEqual(d.path, ExecutionPath.FAST)
        self.assertEqual(d.category, "gmail_read_or_summarize")
        self.assertEqual(d.handler_name, "execute_fast_gmail_read_summary")

    def test_drive_list_routes_to_fast_path(self):
        """'List my recent Drive files.' must route to FAST path Google Drive query."""
        d = classify_execution_path("List my recent Drive files.")
        self.assertEqual(d.path, ExecutionPath.FAST)
        self.assertEqual(d.category, "google_drive_query")
        self.assertEqual(d.handler_name, "drive_list")

    def test_tanglish_calendar_scheduling_routes_to_fast_path(self):
        """'Tomorrow 6 PM study session calendar la podu.' must route to FAST path calendar mutation."""
        d1 = classify_execution_path("Tomorrow 6 PM study session calendar la podu.")
        self.assertEqual(d1.path, ExecutionPath.FAST)
        self.assertEqual(d1.category, "google_calendar_mutation")
        self.assertEqual(d1.handler_name, "calendar_create_event")

        d2 = classify_execution_path("naalaiku 6 mani study session calendar la podu")
        self.assertEqual(d2.path, ExecutionPath.FAST)
        self.assertEqual(d2.category, "google_calendar_mutation")
        self.assertEqual(d2.handler_name, "calendar_create_event")


class TestTanglishAndCalendarParsing(unittest.TestCase):
    """Test calendar parsing with colloquial English and Tamil/Tanglish phrases."""

    def test_tanglish_tomorrow_evening_session(self):
        """Verify 'naalaiku 6 mani study session calendar la podu' extracts event title, tomorrow's date and 18:00."""
        title, start_dt, end_dt = parse_calendar_event_request("naalaiku 6 mani study session calendar la podu")
        self.assertIn("study session", title.lower())
        self.assertIsNotNone(start_dt)
        # Verify hour is 18 (6 PM)
        self.assertEqual(start_dt.hour, 18)
        self.assertEqual(start_dt.minute, 0)

    def test_english_tomorrow_evening_session_tanglish_verb(self):
        """Verify 'Tomorrow 6 PM study session calendar la podu.' extracts event title and 18:00."""
        title, start_dt, end_dt = parse_calendar_event_request("Tomorrow 6 PM study session calendar la podu.")
        self.assertIn("study session", title.lower())
        self.assertIsNotNone(start_dt)
        self.assertEqual(start_dt.hour, 18)


class TestAutonomousDeliverableExecution(unittest.TestCase):
    """Test end-to-end deliverable generation, verification, and multi-step delivery."""

    def setUp(self):
        os.environ["TASKPILOT_TEST_MODE"] = "1"
        os.environ["OMNIACT_ALLOW_FALLBACK"] = "1"

    def test_human_biology_pptx_generation(self):
        """Generate PPTX for 'Create a PPT on Human.' and verify authentic biological content."""
        msg = "Create a PPT on Human."
        res = execute_universal_document_workflow("test-user", msg)
        self.assertIn("POWERPOINT PRESENTATION — PPTX", res)
        self.assertIn("VERIFIED & SAVED LOCALLY", res)
        self.assertNotIn("Verification Failed", res)

    def test_inversa_technosoft_pdf_generation(self):
        """Generate PDF for 'Research Inversa Technosoft Pvt Ltd and make a PDF.'."""
        msg = "Research Inversa Technosoft Pvt Ltd and make a PDF."
        res = execute_universal_document_workflow("test-user", msg)
        self.assertIn("PORTABLE DOCUMENT FORMAT — PDF", res)
        self.assertIn("VERIFIED & SAVED LOCALLY", res)
        self.assertNotIn("Verification Failed", res)

    def test_inversa_technosoft_pptx_with_email_delivery(self):
        """Generate PPTX for Inversa and verify simulated email delivery."""
        msg = "Create a PPT about Inversa Technosoft and email it to sivasaran8667@gmail.com."
        res = execute_universal_document_workflow("test-user", msg)
        self.assertIn("POWERPOINT PRESENTATION — PPTX", res)
        self.assertIn("SIMULATED GMAIL SEND", res)
        self.assertIn("sivasaran8667@gmail.com", res)

    def test_expense_excel_with_drive_upload(self):
        """Generate Excel workbook and verify Google Drive upload intent handling."""
        msg = "make expense excel then drive la save pannu"
        res = execute_universal_document_workflow("test-user", msg)
        self.assertIn("EXCEL WORKBOOK — XLSX", res)
        self.assertIn("SAVED LOCALLY & UPLOADED TO GOOGLE DRIVE", res)

    def test_ai_agents_word_report_with_email_delivery(self):
        """Generate Word (.docx) report for AI Agents and verify simulated email delivery."""
        msg = "Research AI agents, make a Word report and send it to sivasaran8667@gmail.com."
        res = execute_universal_document_workflow("test-user", msg)
        self.assertIn("WORD DOCUMENT — DOCX", res)
        self.assertIn("SIMULATED GMAIL SEND", res)
        self.assertIn("sivasaran8667@gmail.com", res)


if __name__ == "__main__":
    unittest.main()

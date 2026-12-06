"""OMNIACT — Master Intelligence, Tool Execution & Professional Communication Overhaul Tests.

Validates:
1. GitHub repository count tool, intent routing, and disconnected status handling.
2. Google Docs approval flow & intent routing (no premature read attempt).
3. Google Sheets custom column schema parsing & preview approval flow.
4. Professional email MIME structure (multipart/alternative), header stripping, and sender personalization (Jeevesh Sankar M).
5. Truthful execution status determination (blocked, awaiting_approval, completed).
"""
import base64
from email import message_from_bytes
import json
import unittest
from unittest.mock import patch, MagicMock

import ecosystem_core
import ecosystem_actions
from connectors.github import github_connector, GitHubConnector
from google_workspace_agent import (
    classify_workspace_intent,
    GoogleActionIntent,
    handle_create_google_doc,
    handle_create_google_sheet,
    _extract_columns,
    _extract_title,
)
from taskpilot_natural_language import (
    _instant_fast_plan,
    _tool_direct,
    _execute_pending_user_approval,
    process_request,
)
import ecosystem_google


class TestGitHubIntelligence(unittest.TestCase):
    def setUp(self):
        ecosystem_core.init_db()

    def test_github_fast_plan_queries(self):
        """Verify natural language patterns for GitHub repo count in English, Tamil, and Tanglish."""
        queries = [
            "how many repos my profile in Github have?",
            "how many repositories do I have on GitHub?",
            "count my github repos",
            "my github repos count",
            "github la ethana repo irukku?",
            "what is my github repo count",
            "how many repos in my github",
            "github repositories count",
        ]
        for q in queries:
            plan = _instant_fast_plan(q)
            self.assertIsNotNone(plan, f"Failed to plan query: {q}")
            self.assertEqual(plan.get("tool"), "github_repos_count", f"Wrong tool for query: {q}")

    def test_github_disconnected_response(self):
        """When GitHub token is not configured, must return clear connection instructions and never claim verified outcome."""
        with patch.object(github_connector, "is_connected", return_value=False):
            res = github_connector.get_repository_count()
            self.assertFalse(res.get("ok"))
            self.assertFalse(res.get("connected"))
            self.assertIn("not currently connected to OMNIACT", res.get("error"))

            # Test through natural language runner
            plan = {"kind": "tool", "tool": "github_repos_count", "args": {}, "confidence": 0.99}
            tools = {}  # Disconnected: no github tools in active set
            msg = _tool_direct(plan, tools)
            self.assertIn("GitHub is not currently connected to OMNIACT", msg)
            self.assertIn("Open Connected Apps → GitHub", msg)

    def test_github_connected_stats(self):
        """When GitHub token is connected, github_repos_count returns truthful statistics and links."""
        mock_user = {
            "login": "jeeveshsankar",
            "name": "Jeevesh Sankar M",
            "public_repos": 14,
            "total_private_repos": 5,
            "html_url": "https://github.com/jeeveshsankar",
        }
        mock_repos = [{"name": "omniact"}, {"name": "taskpilot"}, {"name": "react-native-app"}]

        with patch.object(github_connector, "is_connected", return_value=True), \
             patch.object(github_connector, "_req_headers", return_value={"Authorization": "Bearer fake"}), \
             patch("requests.get") as mock_get:

            def side_effect(url, **kwargs):
                resp = MagicMock()
                resp.status_code = 200
                if url.endswith("/user"):
                    resp.json.return_value = mock_user
                else:
                    resp.json.return_value = mock_repos
                return resp

            mock_get.side_effect = side_effect

            res = github_connector.get_repository_count(user_id="local-demo")
            self.assertTrue(res.get("ok"))
            self.assertEqual(res.get("total_repositories"), 19)
            self.assertEqual(res.get("public_repositories"), 14)
            self.assertEqual(res.get("private_repositories"), 5)
            self.assertIn("omniact", res.get("sample_repositories"))

            # Test tool direct formatting
            tool_fn = [t for t in github_connector.get_tools("local-demo") if t.name == "github_repos_count"][0]
            tools = {"github_repos_count": tool_fn}
            plan = {"kind": "tool", "tool": "github_repos_count", "args": {}, "confidence": 0.99}
            formatted = _tool_direct(plan, tools)
            self.assertIn("You have **19** repositories", formatted)
            self.assertIn("14** public and **5** private", formatted)
            self.assertIn("https://github.com/jeeveshsankar", formatted)


class TestGoogleWorkspaceIntelligence(unittest.TestCase):
    def setUp(self):
        ecosystem_core.init_db()

    def test_google_docs_prepare_intent_classification(self):
        """'Prepare a Google Doc... Show me the proposed content and ask for approval' must classify as CREATE_GOOGLE_DOC with approval."""
        prompt = (
            "Prepare a Google Doc titled OMNIACT Test Overview with a short factual project summary. "
            "Show me the proposed content and ask for approval before creating it. "
            "After approval, verify it and return the actual Google Docs URL."
        )
        intent, args = classify_workspace_intent(prompt)
        self.assertEqual(intent, GoogleActionIntent.CREATE_GOOGLE_DOC)
        self.assertEqual(args.get("title"), "OMNIACT Test Overview")
        self.assertTrue(args.get("requires_approval"))

    def test_google_docs_preview_and_approval_flow(self):
        """Test that preview content is generated and approval creates the doc with real link and proof of work."""
        preview_out = handle_create_google_doc("local-demo", {
            "title": "OMNIACT Test Overview",
            "requires_approval": True,
        })
        self.assertIn("### Proposed Google Doc Preview: OMNIACT Test Overview", preview_out)
        self.assertIn("Awaiting User Approval:", preview_out)
        self.assertIn("Approval ID:", preview_out)

        # Pending action should exist
        pending = ecosystem_core.list_pending("local-demo")
        self.assertTrue(any(p["action"] == "gdocs_create" for p in pending))
        gdoc_pending = next(p for p in pending if p["action"] == "gdocs_create")

        # Mock the live Google Docs API creation on approval
        with patch("connectors.google_docs.google_docs_connector.create_document") as mock_create, \
             patch("connectors.google_docs.google_docs_connector.read_document") as mock_read:
            mock_create.return_value = {
                "ok": True,
                "document_id": "doc_test_12345",
                "link": "https://docs.google.com/document/d/doc_test_12345/edit",
                "title": "OMNIACT Test Overview",
            }
            mock_read.return_value = {"ok": True, "character_count": 850}

            confirm_msg = _execute_pending_user_approval("local-demo", explicit_id=gdoc_pending["id"])
            self.assertIn("Google Doc Created Successfully", confirm_msg)
            self.assertIn("https://docs.google.com/document/d/doc_test_12345/edit", confirm_msg)
            self.assertIn("Proof of Work ID:", confirm_msg)

    def test_google_sheets_custom_column_schema(self):
        """User columns (Task, Status, Priority) must be strictly respected, not overridden by default template."""
        prompt = "Create a Google Sheet titled Q4 Project Sprint with columns Task, Status, Priority. Show the proposed rows and ask for approval before creating it."
        cols = _extract_columns(prompt)
        self.assertEqual(cols, ["Task", "Status", "Priority"])

        intent, args = classify_workspace_intent(prompt)
        self.assertEqual(intent, GoogleActionIntent.CREATE_GOOGLE_SHEET)
        self.assertEqual(args.get("title"), "Q4 Project Sprint")
        self.assertEqual(args.get("columns"), ["Task", "Status", "Priority"])
        self.assertTrue(args.get("requires_approval"))

        # Verify preview table generation
        preview_out = handle_create_google_sheet("local-demo", args)
        self.assertIn("### Proposed Google Sheet Preview: Q4 Project Sprint", preview_out)
        self.assertIn("| Task | Status | Priority |", preview_out)
        self.assertIn("Enterprise UI/UX Design System", preview_out)
        self.assertIn("Awaiting User Approval:", preview_out)

        # Pending action
        pending = ecosystem_core.list_pending("local-demo")
        sheet_pending = next(p for p in pending if p["action"] == "gsheets_create")

        # Mock live Sheets API creation on approval
        with patch("connectors.google_sheets.google_sheets_connector.create_spreadsheet") as mock_create, \
             patch("connectors.google_sheets.google_sheets_connector.update_range") as mock_update, \
             patch("connectors.google_sheets.google_sheets_connector.read_range") as mock_read:
            mock_create.return_value = {
                "ok": True,
                "spreadsheet_id": "sheet_test_67890",
                "link": "https://docs.google.com/spreadsheets/d/sheet_test_67890/edit",
            }
            mock_update.return_value = {"ok": True}
            mock_read.return_value = {"ok": True, "row_count": 5}

            confirm_msg = _execute_pending_user_approval("local-demo", explicit_id=sheet_pending["id"])
            self.assertIn("Google Sheet Created Successfully", confirm_msg)
            self.assertIn("https://docs.google.com/spreadsheets/d/sheet_test_67890/edit", confirm_msg)
            self.assertIn("Task, Status, Priority", confirm_msg)
            self.assertIn("Proof of Work ID:", confirm_msg)


class TestGmailProfessionalFormatting(unittest.TestCase):
    def setUp(self):
        ecosystem_core.init_db()

    def test_sender_name_preference_in_durable_memory(self):
        """Verify default sender name 'Jeevesh Sankar M' is stored and retrieved from durable memory."""
        sender = ecosystem_google.get_sender_name("local-demo")
        self.assertEqual(sender, "Jeevesh Sankar M")

        # Store custom preference and verify override
        ecosystem_core.remember("local-demo", "preferred_sender_name", "Jeevesh Sankar M (Staff Architect)")
        sender_updated = ecosystem_google.get_sender_name("local-demo")
        self.assertEqual(sender_updated, "Jeevesh Sankar M (Staff Architect)")

        # Restore default
        ecosystem_core.remember("local-demo", "preferred_sender_name", "Jeevesh Sankar M")

    def test_clean_and_format_email_removes_markdown_and_placeholders(self):
        """Verify raw markdown headers, bold bullet markers, and [Your Name] placeholders are sanitized."""
        raw_body = (
            "**Subject:** 3-Day Trip Itinerary to Goa\n"
            "**Email Body:**\n"
            "Hi Team,\n\n"
            "Here is the planned itinerary for your upcoming travel:\n\n"
            "### **Day 1: Arrival & Coastal Tour**\n"
            "- **Morning:** Arrival at Dabolim Airport and transfer to hotel.\n"
            "- **Afternoon:** Visit to Anjuna Beach.\n"
            "- **Evening:** Sunset dinner by the coastline.\n\n"
            "Warm regards,\n"
            "[Your Name]"
        )

        plain, html = ecosystem_google.clean_and_format_email(raw_body, user_id="local-demo")

        # Plain text assertions: no raw markdown
        self.assertNotIn("**Subject:**", plain)
        self.assertNotIn("**Email Body:**", plain)
        self.assertNotIn("[Your Name]", plain)
        self.assertNotIn("**Morning:**", plain)
        self.assertIn("Jeevesh Sankar M", plain)
        self.assertIn("- Morning: Arrival at Dabolim Airport", plain)

        # HTML assertions: valid MIME HTML structure
        self.assertIn("<!DOCTYPE html>", html)
        self.assertIn("<strong style=\"color: #111827;\">Morning:</strong>", html)
        self.assertIn("<h3", html)
        self.assertIn("Jeevesh Sankar M", html)
        self.assertNotIn("[Your Name]", html)

    def test_email_message_mime_structure(self):
        """Verify email_message produces standard multipart/alternative with text/plain and text/html."""
        raw_body = "Hello,\n\nThis is a test notification.\n\nBest,\n[Your Name]"
        raw_b64 = ecosystem_google.email_message("sivasaran8667@gmail.com", "Test Subject", raw_body)
        raw_bytes = base64.urlsafe_b64decode(raw_b64)
        msg = message_from_bytes(raw_bytes)

        self.assertEqual(msg["To"], "sivasaran8667@gmail.com")
        self.assertEqual(msg["Subject"], "Test Subject")
        self.assertTrue(msg.is_multipart())

        subtypes = [part.get_content_subtype() for part in msg.walk() if not part.is_multipart()]
        self.assertIn("plain", subtypes)
        self.assertIn("html", subtypes)


if __name__ == "__main__":
    unittest.main()

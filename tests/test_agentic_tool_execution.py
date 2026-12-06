"""Unit and integration tests for agentic chat tool execution across Google Workspace and document synthesis.

Verifies that OMNIACT executes genuine agentic tools across FAST, STANDARD, and DEEP paths
rather than falling through to conversational chatbot text.
"""

import unittest
import os
from unittest.mock import patch, MagicMock
from datetime import datetime

os.environ["TASKPILOT_TEST_MODE"] = "1"

import execution_router
from execution_router import ExecutionRouter, ExecutionPath, classify_execution_path
import google_workspace_agent
from google_workspace_agent import (
    GoogleActionIntent,
    classify_workspace_intent,
    parse_calendar_event_request,
    KOLKATA_TZ,
)
import dynamic_intent_parser


class TestAgenticToolExecution(unittest.TestCase):
    def setUp(self):
        self.router = ExecutionRouter()
        self.user_id = "local-demo"

    def test_prompt_1_email_send_intent_and_routing(self):
        prompt = "Send an email to sivasaran8667@gmail.com saying Hello, this is an OMNIACT test."
        decision = classify_execution_path(prompt)
        self.assertEqual(decision.path, ExecutionPath.FAST)
        self.assertEqual(decision.category, "explicit_email_send")

        intent_data = classify_workspace_intent(prompt)
        self.assertIsNotNone(intent_data)
        intent, args = intent_data
        self.assertEqual(intent, GoogleActionIntent.SEND_EMAIL)
        self.assertEqual(args["to"], "sivasaran8667@gmail.com")

        # Test execution through router
        decision, reply = self.router.route(self.user_id, prompt)
        self.assertIsNotNone(reply)
        self.assertIn("sivasaran8667@gmail.com", reply)
        self.assertIn("Hello, this is an OMNIACT test.", reply)
        # Verify user instruction is not erroneously prefixed as body
        self.assertNotIn("I am writing regarding the following update: Send an email", reply)

    def test_prompt_2_google_drive_files_list(self):
        prompt = "Show my latest 5 Google Drive files."
        decision = classify_execution_path(prompt)
        self.assertEqual(decision.path, ExecutionPath.FAST)
        self.assertEqual(decision.category, "google_drive_query")

        intent_data = classify_workspace_intent(prompt)
        self.assertIsNotNone(intent_data)
        intent, args = intent_data
        self.assertEqual(intent, GoogleActionIntent.SEARCH_DRIVE)
        self.assertEqual(args.get("limit"), 5)

        # Test execution through router
        decision, reply = self.router.route(self.user_id, prompt)
        self.assertIsNotNone(reply)
        self.assertIn("Accessible Google Drive Files", reply)
        self.assertIn("Proof of Work ID:", reply)

    def test_prompt_3_calendar_create_project_review_next_friday(self):
        prompt = "Create a calendar event for my project review next Friday."
        decision = classify_execution_path(prompt)
        self.assertEqual(decision.path, ExecutionPath.FAST)
        self.assertEqual(decision.category, "google_calendar_mutation")

        intent_data = classify_workspace_intent(prompt)
        self.assertIsNotNone(intent_data)
        intent, args = intent_data
        self.assertEqual(intent, GoogleActionIntent.CREATE_CALENDAR_EVENT)

        now = datetime.now(KOLKATA_TZ)
        title, start_dt, end_dt = parse_calendar_event_request(prompt, now)
        self.assertEqual(title, "Project Review")
        self.assertEqual(start_dt.weekday(), 4)  # Friday
        self.assertEqual(start_dt.hour, 10)  # Default 10 AM IST
        self.assertEqual(int((end_dt - start_dt).total_seconds() / 60), 30)  # 30 min default

        decision, reply = self.router.route(self.user_id, prompt)
        self.assertIsNotNone(reply)
        self.assertIn("Calendar Event Scheduled Successfully", reply)
        self.assertIn("Project Review", reply)
        self.assertIn("Proof of Work ID:", reply)

    def test_prompt_4_calendar_schedule_study_session_tomorrow_6pm(self):
        prompt = "Schedule a study session tomorrow at 6 PM."
        decision = classify_execution_path(prompt)
        self.assertEqual(decision.path, ExecutionPath.FAST)
        self.assertEqual(decision.category, "google_calendar_mutation")

        intent_data = classify_workspace_intent(prompt)
        self.assertIsNotNone(intent_data)
        intent, args = intent_data
        self.assertEqual(intent, GoogleActionIntent.CREATE_CALENDAR_EVENT)

        now = datetime.now(KOLKATA_TZ)
        title, start_dt, end_dt = parse_calendar_event_request(prompt, now)
        self.assertEqual(title, "Study Session")
        self.assertEqual(start_dt.hour, 18)  # 6 PM IST
        self.assertEqual(start_dt.minute, 0)
        # Default duration for study session: 60 minutes
        self.assertEqual(int((end_dt - start_dt).total_seconds() / 60), 60)

        decision, reply = self.router.route(self.user_id, prompt)
        self.assertIsNotNone(reply)
        self.assertIn("Calendar Event Scheduled Successfully", reply)
        self.assertIn("Study Session", reply)
        self.assertIn("06:00 PM IST", reply)
        self.assertIn("Proof of Work ID:", reply)

    def test_prompt_5_calendar_list_upcoming_events(self):
        prompt = "Show my upcoming calendar events."
        decision = classify_execution_path(prompt)
        self.assertEqual(decision.path, ExecutionPath.FAST)
        self.assertEqual(decision.category, "google_calendar_query")

        intent_data = classify_workspace_intent(prompt)
        self.assertIsNotNone(intent_data)
        intent, args = intent_data
        self.assertEqual(intent, GoogleActionIntent.LIST_CALENDAR_EVENTS)

        decision, reply = self.router.route(self.user_id, prompt)
        self.assertIsNotNone(reply)
        self.assertIn("Upcoming Schedule", reply)
        self.assertIn("Proof of Work ID:", reply)

    def test_prompt_6_excel_budget_and_save_to_drive(self):
        prompt = "Create an Excel budget and save it to Google Drive."
        decision = classify_execution_path(prompt)
        self.assertEqual(decision.path, ExecutionPath.DEEP)
        self.assertEqual(decision.category, "deliverable_synthesis")
        self.assertEqual(decision.handler_name, "universal_document_engine")

        parsed = dynamic_intent_parser.parse_user_request(prompt)
        self.assertEqual(parsed.artifact_type, "xlsx")
        self.assertTrue(parsed.has_drive_upload_intent)
        self.assertNotIn("save it to google drive", parsed.clean_title.lower())
        self.assertIn("budget", parsed.clean_title.lower())


if __name__ == "__main__":
    unittest.main()

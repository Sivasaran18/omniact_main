"""API integration tests for Autonomous Live Execution and PDF-to-Email streaming."""
from __future__ import annotations

import json
import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

import ecosystem_core
from api import app
import security_core


class TestApiAutonomousLiveMode(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.user_id = "local-demo"
        self.token = security_core.ACTIVE_SESSION_TOKEN
        self.headers = {
            "Host": "localhost",
            "X-Omniact-Session": self.token,
            "Origin": "http://localhost:3000",
        }
        os.environ["TASKPILOT_TEST_MODE"] = "1"
        os.environ["TASKPILOT_PRIVILEGED_USER"] = "local-demo"

    def test_get_autonomous_live_mode_status(self):
        res = self.client.get("/api/security/autonomous-live-mode", headers=self.headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("enabled", data)
        self.assertIn("can_enable", data)
        self.assertIn("connected_account", data)
        self.assertIn("scopes_valid", data)
        self.assertIn("backend_mode", data)
        self.assertEqual(data["backend_mode"], "safe_mock")

    def test_set_autonomous_live_mode_toggle(self):
        # Enable
        res = self.client.post(
            "/api/security/autonomous-live-mode",
            headers=self.headers,
            json={"enabled": True},
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data.get("ok"))
        self.assertTrue(data.get("enabled"))

        # Disable
        res2 = self.client.post(
            "/api/security/autonomous-live-mode",
            headers=self.headers,
            json={"enabled": False},
        )
        self.assertEqual(res2.status_code, 200)
        data2 = res2.json()
        self.assertTrue(data2.get("ok"))
        self.assertFalse(data2.get("enabled"))

    def test_chat_sse_autonomous_kerala_pdf_dispatch(self):
        """Test chat endpoint generating PDF and dispatching email in autonomous flow."""
        with patch("autonomous_agent_pipeline.is_direct_autonomous_eligible", return_value=True):
            res = self.client.post(
                "/api/chat",
                headers=self.headers,
                json={
                    "conversation_id": "test-conv-kerala",
                    "message": "Create an 8-day Kerala travel plan PDF and email it to abc@gmail.com.",
                },
            )
            self.assertEqual(res.status_code, 200)
            text = res.text
            self.assertIn("8_day_kerala_travel_itinerary.pdf", text)
            self.assertIn("abc@gmail.com", text)


if __name__ == "__main__":
    unittest.main()


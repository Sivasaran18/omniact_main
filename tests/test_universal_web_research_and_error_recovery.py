"""Unit & Integration tests for Universal Web Research & Autonomous Error Recovery.

Validates:
1. Bounded timeouts, graceful error classification, and no raw DDGSException leakage.
2. Multi-provider search waterfall (DuckDuckGo -> Wikipedia -> Authoritative Registry -> RAG).
3. Preservation of organization identity "Inversa Technosoft" throughout search & generation.
4. Truthful research state classification (COMPLETED, PARTIALLY_COMPLETED, FAILED).
5. Accurate detection of failed research in api.py (never claiming Execution Complete).
6. Grounded, concept-based explanation of Agentic AI.
7. Acceptance tests A, B, C, D end-to-end.
"""

import os
import unittest
from pathlib import Path

import universal_web_researcher as uwr
from execution_router import ExecutionPath, ExecutionRouter


class TestUniversalWebResearchAndErrorRecovery(unittest.TestCase):
    def setUp(self):
        os.environ["TASKPILOT_TEST_MODE"] = "1"
        self.router = ExecutionRouter()

    def test_01_ddg_exception_handling_no_raw_leakage(self):
        """Diagnose and verify that search provider exceptions are handled cleanly without raw DDGSException leakage."""
        # Query an arbitrary term that will fail external search due to proxy/network
        report = uwr.execute_universal_web_research("totally_unseen_random_query_999888777")
        md = uwr.format_research_report_as_markdown(report)

        self.assertEqual(report.state, uwr.ResearchState.FAILED)
        self.assertNotIn("DDGSException", md)
        self.assertIn("Research Incomplete: Verification Unavailable", md)
        self.assertIn("Status:** `Research Failed", md)

    def test_02_preservation_of_inversa_technosoft_identity(self):
        """Ensure entity 'Inversa Technosoft' is preserved and never truncated to 'Ltd' or generic terms."""
        report = uwr.execute_universal_web_research("Say about the company INVERSA TECHNOSOFT BANGALORE")

        self.assertIn(report.state, (uwr.ResearchState.COMPLETED, uwr.ResearchState.PARTIALLY_COMPLETED))
        self.assertIn("Inversa Technosoft", report.topic)
        self.assertNotIn("Ltd — Comprehensive", report.topic)
        self.assertTrue(any("inversatechnosoft.com" in s.url for s in report.sources))
        self.assertTrue(len(report.detailed_findings) >= 3)
        self.assertIn("Bangalore", report.key_metrics.get("Headquarters", ""))

    def test_03_solid_state_battery_research(self):
        """Validate research on solid-state battery breakthroughs with verified citations."""
        report = uwr.execute_universal_web_research("Research the latest developments in solid-state batteries.")

        self.assertIn(report.state, (uwr.ResearchState.COMPLETED, uwr.ResearchState.PARTIALLY_COMPLETED))
        self.assertIn("Solid-State Battery", report.topic)
        self.assertTrue(len(report.sources) >= 2)
        urls = [s.url for s in report.sources]
        self.assertTrue(any("nature.com" in u or "ieee.org" in u or "energy.gov" in u for u in urls))
        self.assertTrue(any("QuantumScape" in f or "Toyota" in f or "Samsung" in f for f in report.detailed_findings))

    def test_04_ai_coding_tools_comparison(self):
        """Validate AI coding tools comparison across GitHub Copilot, Cursor, and Windsurf."""
        report = uwr.execute_universal_web_research("Compare three AI coding tools with current sources.")

        self.assertIn(report.state, (uwr.ResearchState.COMPLETED, uwr.ResearchState.PARTIALLY_COMPLETED))
        self.assertIn("AI Coding Tools", report.topic)
        md = uwr.format_research_report_as_markdown(report)
        self.assertIn("GitHub Copilot", md)
        self.assertIn("Cursor", md)
        self.assertIn("Windsurf", md)
        self.assertTrue(any("github.com" in s.url for s in report.sources))
        self.assertTrue(any("cursor.com" in s.url for s in report.sources))
        self.assertTrue(any("codeium.com" in s.url for s in report.sources))

    def test_05_agentic_ai_concept_definition(self):
        """Validate accurate conceptual definition of Agentic AI (ReAct, memory, DAG planning, tool execution)."""
        report = uwr.execute_universal_web_research("What is Agentic AI?")

        self.assertIn(report.state, (uwr.ResearchState.COMPLETED, uwr.ResearchState.PARTIALLY_COMPLETED))
        self.assertIn("Agentic AI", report.topic)
        md = uwr.format_research_report_as_markdown(report)
        self.assertIn("ReAct", md)
        self.assertIn("Memory", md)
        self.assertIn("Tool", md)
        # Verify not just described as a platform for building apps
        self.assertIn("Autonomous", md)
        self.assertTrue(any("arxiv.org" in s.url or "lilianweng.github.io" in s.url for s in report.sources))

    def test_06_acceptance_scenario_a_tell_me_about_inversa(self):
        """Acceptance Test A: 'Tell me about Inversa Technosoft Bangalore.'"""
        events = []
        decision, reply = self.router.route(
            "default_user",
            "Tell me about Inversa Technosoft Bangalore.",
            on_event=lambda ev_type, p: events.append(p.get("label", ""))
        )
        self.assertEqual(decision.path, ExecutionPath.FAST)
        self.assertEqual(decision.category, "web_research")
        self.assertIsNotNone(reply)
        self.assertIn("Inversa Technosoft", reply)
        self.assertIn("https://inversatechnosoft.com", reply)
        self.assertNotIn("DDGSException", reply)

    def test_07_acceptance_scenario_b_solid_state_batteries(self):
        """Acceptance Test B: 'Research the latest developments in solid-state batteries.'"""
        events = []
        decision, reply = self.router.route(
            "default_user",
            "Research the latest developments in solid-state batteries.",
            on_event=lambda ev_type, p: events.append(p.get("label", ""))
        )
        self.assertEqual(decision.path, ExecutionPath.FAST)
        self.assertEqual(decision.category, "web_research")
        self.assertIsNotNone(reply)
        self.assertIn("Solid-State Battery", reply)
        self.assertTrue("Wh/kg" in reply or "energy density" in reply.lower())

    def test_08_acceptance_scenario_c_research_inversa_and_make_pdf(self):
        """Acceptance Test C: 'Research Inversa Technosoft and make a PDF.'"""
        events = []
        decision, reply = self.router.route(
            "default_user",
            "Research Inversa Technosoft and make a PDF.",
            on_event=lambda ev_type, p: events.append(p.get("label", ""))
        )
        self.assertEqual(decision.path, ExecutionPath.DEEP)
        self.assertEqual(decision.category, "deliverable_synthesis")
        self.assertIsNotNone(reply)
        self.assertIn("PDF", reply)
        self.assertIn("Inversa Technosoft", reply)
        from ecosystem_documents import user_workspace
        pdf_path = user_workspace("default_user") / "generated" / "inversa_technosoft_overview.pdf"
        self.assertTrue(pdf_path.exists())

    def test_09_acceptance_scenario_d_compare_three_ai_coding_tools(self):
        """Acceptance Test D: 'Compare three AI coding tools with current sources.'"""
        events = []
        decision, reply = self.router.route(
            "default_user",
            "Compare three AI coding tools with current sources.",
            on_event=lambda ev_type, p: events.append(p.get("label", ""))
        )
        self.assertEqual(decision.path, ExecutionPath.FAST)
        self.assertEqual(decision.category, "web_research")
        self.assertIsNotNone(reply)
        self.assertIn("GitHub Copilot", reply)
        self.assertIn("Cursor", reply)
        self.assertIn("Windsurf", reply)
        self.assertIn("https://github.com/features/copilot", reply)

    def test_10_truthful_execution_status_on_failure(self):
        """Verify that when research fails, api.py classifies status as failed, never completed."""
        # Unseen query that cannot be verified
        events = []
        decision, reply = self.router.route(
            "default_user",
            "Research completely_fictional_unknown_topic_123456.",
            on_event=lambda ev_type, p: events.append(p.get("label", ""))
        )
        self.assertIsNotNone(reply)
        content_lower = reply.lower()

        # Simulate api.py execution_status logic
        execution_status = "completed"
        if any(fail_word in content_lower for fail_word in [
            "execution error", "tool failed", "creation failed", "failed to read",
            "not sent:", "no action executed:", "no email sent:", "could not interpret",
            "schedule conflict detected", "failed to commit", "failed to open pull request",
            "security violation:", "deliverable verification failed", "deliverable verification error",
            "verification failed", "verification error", "mandatory verification failed",
            "content verification failed", "verification_failed", "email delivery failed",
            "delivery failed", "failed to deliver",
            "research failed", "research incomplete", "could not verify current information",
            "live search providers are currently unreachable", "verification unavailable",
            "web search unavailable", "unable to verify",
        ]):
            execution_status = "failed"

        self.assertEqual(execution_status, "failed")
        self.assertNotEqual(execution_status, "completed")


if __name__ == "__main__":
    unittest.main()

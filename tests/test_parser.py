"""OMNIACT — Comprehensive Intent & Semantic Topic Parser Unit Tests.

Verifies:
- Separation of subject/topic from multi-sentence user instructions, constraints, and styling requests
- Strict structured intent extraction: action, artifact, slide/page count, content preferences, design preferences
- Universal support across PowerPoint, PDF, Word (DOCX), and Excel (XLSX)
- Backward compatibility across all legacy prompts and Tanglish instructions
- Absolute prevention of instruction/constraint leakage into presentation/document topics
"""
import unittest
from dynamic_intent_parser import parse_user_request, extract_semantic_topic, extract_explicit_constraints


class DynamicIntentParserTests(unittest.TestCase):
    def test_01_jwst_exact_user_prompt_structured_intent(self):
        """Verify the exact user prompt from browser session."""
        prompt = (
            "Create a professional 3-slide PowerPoint about the James Webb Space Telescope's "
            "major scientific discoveries. Include actual discoveries, accurate announcement dates, "
            "meaningful explanations, and clickable official NASA/ESA source links on every slide. "
            "Use a clean, elegant layout."
        )
        parsed = parse_user_request(prompt)

        # 1. Action
        self.assertEqual(parsed.action, "create")

        # 2. Artifact
        self.assertEqual(parsed.artifact_type, "pptx")

        # 3. Topic & Title (Cleanly separated from instructions and design)
        expected_topic = "James Webb Space Telescope's Major Scientific Discoveries"
        self.assertEqual(parsed.topic, expected_topic)
        self.assertEqual(parsed.clean_title, expected_topic)
        self.assertNotIn("include actual discoveries", parsed.topic.lower())
        self.assertNotIn("use a clean", parsed.topic.lower())
        self.assertNotIn("clickable", parsed.topic.lower())

        # 4. Slide count
        self.assertEqual(parsed.target_slides, 3)

        # 5. Content preferences & constraints
        self.assertTrue(parsed.require_discoveries)
        self.assertTrue(parsed.require_dates)
        self.assertTrue(parsed.require_sources)
        self.assertTrue(parsed.require_explanations)
        self.assertIn("Actual documented scientific discoveries", parsed.content_preferences)
        self.assertIn("Accurate announcement dates", parsed.content_preferences)
        self.assertIn("Clickable official NASA/ESA citations", parsed.content_preferences)
        self.assertIn("Meaningful explanations", parsed.content_preferences)

        # 6. Design preferences
        self.assertIn("Clean, elegant, professional layout", parsed.design_preferences)

    def test_02_pdf_multi_sentence_intent(self):
        """Verify PDF request with scientific constraints and layout requests."""
        prompt = (
            "Generate a 3-page PDF report about Deep Sea Hydrothermal Vent Ecology "
            "with scientific diagrams, empirical temperature data, and research citations. "
            "Keep it professional."
        )
        parsed = parse_user_request(prompt)

        self.assertEqual(parsed.action, "create")
        self.assertEqual(parsed.artifact_type, "pdf")
        self.assertEqual(parsed.topic, "Deep Sea Hydrothermal Vent Ecology")
        self.assertEqual(parsed.target_pages, 3)
        self.assertNotIn("with scientific diagrams", parsed.topic.lower())
        self.assertNotIn("keep it", parsed.topic.lower())

    def test_03_word_docx_multi_sentence_intent(self):
        """Verify Word document proposal request with multi-clause instructions."""
        prompt = (
            "Prepare a professional Word document proposal about Renewable Energy Strategy "
            "for Rural Electrification with cost analysis, implementation phases, and risk mitigations. "
            "Use a clean layout."
        )
        parsed = parse_user_request(prompt)

        self.assertEqual(parsed.action, "create")
        self.assertEqual(parsed.artifact_type, "docx")
        self.assertTrue("Renewable Energy Strategy for Rural Electrification" in parsed.topic)
        self.assertNotIn("with cost analysis", parsed.topic.lower())
        self.assertNotIn("use a clean", parsed.topic.lower())

    def test_04_spreadsheet_multi_sentence_intent(self):
        """Verify Excel spreadsheet request with formula and formatting constraints."""
        prompt = (
            "Create an Excel spreadsheet for Monthly Personal Expense Tracker "
            "with formula calculations and charts."
        )
        parsed = parse_user_request(prompt)

        self.assertEqual(parsed.action, "create")
        self.assertEqual(parsed.artifact_type, "xlsx")
        self.assertEqual(parsed.topic, "Monthly Personal Expense Tracker")
        self.assertNotIn("with formula", parsed.topic.lower())

    def test_05_legacy_benchmarks_backward_compatibility(self):
        """Verify all existing benchmarks and Tanglish prompts remain 100% passing."""
        benchmarks = [
            ("create a pdf on the topic of animals and attach it to mail and send to sivasaran8667@gmail.com", "Animals"),
            ("pdf on the topic of animals", "Animals"),
            ("pdf about animals", "Animals"),
            ("create a report on artificial intelligence", "Artificial Intelligence"),
            ("make 3 page java python comparison", "Java Python Comparison"),
            ("8 days kerala travel plan pdf", "8-Day Kerala Travel Itinerary"),
            ("animals pathi pdf create panni mail pannu", "Animals"),
            ("create cybersecurity report and send", "Cybersecurity Report"),
            ("AI report 4 pages", "AI Report"),
            ("Create a 3-page Java vs Python PDF. Don't email it.", "Java vs Python"),
            ("Create a 2-page Renewable Energy Strategy Brief PDF and email it to my connected Gmail address", "Renewable Energy Strategy Brief"),
            ("Generate a 1-page Cybersecurity Audit Report PDF and mail it to my connected Gmail address", "Cybersecurity Audit Report"),
            ("Create a 3-page Market Analysis on Electric Vehicles in India PDF and email it to my connected Gmail address", "Market Analysis on Electric Vehicles in India"),
        ]

        for prompt, expected in benchmarks:
            topic = extract_semantic_topic(prompt)
            self.assertEqual(topic, expected, f"Failed on prompt: {prompt}")

    def test_06_never_display_instruction_as_topic_failsafe(self):
        """Failsafe test: Ensure that long instructions or secondary sentences never leak into topic."""
        bad_prompt = (
            "Create a 4-slide presentation about Quantum Computing Breakthroughs. "
            "Make sure to explain qubit coherence times, gate fidelities, and fault tolerance. "
            "Do not include generic fluff. Use high-contrast dark theme."
        )
        parsed = parse_user_request(bad_prompt)
        self.assertEqual(parsed.topic, "Quantum Computing Breakthroughs")
        self.assertEqual(parsed.target_slides, 4)
        self.assertLess(len(parsed.topic.split()), 8)

    def test_07_coral_reef_bleaching_date_range_intent(self):
        """Verify that multi-year date ranges ('from 2023 to 2025') are not truncated in intent parsing."""
        prompt = (
            "Create a 4-slide PowerPoint about the causes and global consequences of coral reef bleaching "
            "from 2023 to 2025. Include documented scientific findings, accurate dates, real NOAA or ICRI source links, "
            "and relevant visuals. Use a modern ocean-inspired design. Do not include generic business charts, "
            "fabricated statistics, or unrelated information."
        )
        parsed = parse_user_request(prompt)

        self.assertEqual(parsed.action, "create")
        self.assertEqual(parsed.artifact_type, "pptx")
        self.assertEqual(parsed.target_slides, 4)
        self.assertEqual(parsed.target_pages, 4)
        expected_topic = "Causes and Global Consequences of Coral Reef Bleaching from 2023 to 2025"
        self.assertEqual(parsed.topic, expected_topic)
        self.assertEqual(parsed.clean_title, expected_topic)
        self.assertIn("to 2025", parsed.topic)
        self.assertTrue(parsed.require_dates)
        self.assertTrue(parsed.require_sources)
        self.assertTrue(parsed.require_discoveries)

    def test_08_date_ranges_and_quarter_intervals_preservation(self):
        """Verify date ranges like 2023–2025, Q1–Q4, and multi-year spans are preserved across all document formats."""
        p1 = "Create a 3-page PDF about Global Carbon Emission Trends from 2020 to 2026 with charts."
        self.assertEqual(parse_user_request(p1).topic, "Global Carbon Emission Trends from 2020 to 2026")

        p2 = "Prepare an Excel workbook for Financial Revenue Analysis from Q1 to Q4 with balance sheets."
        self.assertEqual(parse_user_request(p2).topic, "Financial Revenue Analysis from Q1 to Q4")

        p3 = "Generate a PowerPoint presentation about Great Barrier Reef Aerial Surveys 2023–2025."
        self.assertEqual(parse_user_request(p3).topic, "Great Barrier Reef Aerial Surveys 2023–2025")


if __name__ == "__main__":
    unittest.main()

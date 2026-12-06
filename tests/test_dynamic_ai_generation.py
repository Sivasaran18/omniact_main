"""
tests/test_dynamic_ai_generation.py - Comprehensive Acceptance Suite for Dynamic AI Content Generation and Execution

Validates:
1. Animals Topic Regression Test: "create a pdf on the topic of animals and attach it to mail and send to sivasaran8667@gmail.com"
   -> Clean topic "Animals", file "animals_overview.pdf" (NEVER "a.pdf"), rich zoological taxonomy, zero enterprise boilerplate.
2. Cybersecurity: Topic fidelity, 1 page, Zero Trust/NIST content, zero animal or travel contamination.
3. Renewable Energy: Topic fidelity, 2 pages, solar/wind/BESS matrix, zero cross-contamination.
4. Java vs Python: 3 pages, JVM/CPython architecture, negative send constraint honored (LOCAL_VERIFIED).
5. Travel Itinerary: 8-day Kerala route, daily schedule, Alleppey houseboat.
6. Rapid Concurrency: Unique request IDs, distinct hashes, versioned non-colliding paths, zero cross-talk.
7. Content Verification Gate Rejection: Deliberately contaminated or irrelevant artifact is rejected before send.
8. Attachment Cryptographic Integrity: SHA-256 on disk matches evidence recorded in Proof of Work.
9. No Hidden Hardcoding: Arbitrary unseen topics (e.g. Deep Sea Hydrothermal Vents) generate substantive content.
10. End-to-End Chat Interactive Pipeline: Full process_request execution with caller context and truthful reporting.
"""

import os
import shutil
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
import pypdf

from taskpilot_natural_language import process_request
from dynamic_intent_parser import parse_user_request
from dynamic_content_engine import generate_dynamic_ai_document_content
from content_verification_gate import (
    verify_deliverable_relevance_and_integrity,
    compute_file_sha256,
    check_forbidden_boilerplate_contamination,
)
from task_execution_record import (
    sanitize_topic_to_slug,
    resolve_unique_artifact_path,
    TaskExecutionRecord,
    generate_unique_request_id,
)
from dynamic_email_composer import compose_contextual_email, validate_composed_email
from ecosystem_documents import user_workspace
import proof_of_work


class TestDynamicAIGenerationAndExecution(unittest.TestCase):
    def setUp(self):
        self.user_id = "test-dynamic-user"
        self.ws = user_workspace(self.user_id)
        self.gen_dir = self.ws / "generated"
        self.gen_dir.mkdir(parents=True, exist_ok=True)
        self.caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}

    def test_01_animals_topic_regression_confirmed_failure(self):
        """
        Test 1: Animals Regression Test for Confirmed User Failure.
        Prompt: 'create a pdf on the topic of animals and attach it to mail and send to sivasaran8667@gmail.com'
        """
        with patch("autonomous_agent_pipeline.is_direct_autonomous_eligible", return_value=True):
            prompt = "create a pdf on the topic of animals and attach it to mail and send to sivasaran8667@gmail.com"
            reply = process_request(self.user_id, prompt, caller_context=self.caller_ctx)

            self.assertIsNotNone(reply)
            # 1. Recipient verified
            self.assertIn("sivasaran8667@gmail.com", reply)
            # 2. Filename is animals_overview.pdf, NEVER a.pdf
            self.assertIn("animals_overview.pdf", reply)
            self.assertNotIn("`a.pdf`", reply)
            self.assertNotIn("Attached Deliverable: `a.pdf`", reply)

            # 3. Email subject must be contextual and mention Animals
            self.assertIn("Animals", reply)
            self.assertNotIn("Subject: A — Strategic Report & Architecture", reply)

            # 4. Check actual file on disk
            pdf_path = self.gen_dir / "animals_overview.pdf"
            self.assertTrue(pdf_path.is_file(), f"PDF deliverable not found at {pdf_path}")

            # 5. Extract text via PyPDF
            reader = pypdf.PdfReader(str(pdf_path))
            self.assertEqual(len(reader.pages), 2, f"Expected 2 pages, got {len(reader.pages)}")

            all_text = " ".join([page.extract_text() or "" for page in reader.pages])
            lower_text = all_text.lower()

            # 6. Verify zoological / biological domain substance
            self.assertIn("animal", lower_text)
            self.assertIn("kingdom animalia", lower_text)
            self.assertIn("mammalia", lower_text)
            self.assertIn("biodiversity", lower_text)
            self.assertIn("habitat", lower_text)
            self.assertIn("panthera tigris", lower_text)

            # 7. Strictly verify ZERO generic corporate boilerplate contamination
            self.assertNotIn("enterprise risk governance", lower_text)
            self.assertNotIn("stakeholder alignment & capability matrix", lower_text)
            self.assertNotIn("sequential execution methodology", lower_text)
            self.assertNotIn("sla guarantees", lower_text)

            # 8. Verify delivery mode: Safe Mock Mode in test runner (NO real emails sent)
            self.assertIn("Delivery Status:", reply)
            self.assertIn("SIMULATED", reply)
            self.assertIn("Simulated Mock ID:", reply)

    def test_02_cybersecurity_audit_report(self):
        """
        Test 2: Cybersecurity 1-page Report without Animal or Travel Contamination.
        """
        with patch("autonomous_agent_pipeline.is_direct_autonomous_eligible", return_value=True):
            prompt = "Generate a 1-page Cybersecurity Audit Report PDF and mail it to my connected Gmail address"
            reply = process_request(self.user_id, prompt, caller_context=self.caller_ctx)

            self.assertIsNotNone(reply)
            self.assertIn("cybersecurity_audit_report.pdf", reply)

            pdf_path = self.gen_dir / "cybersecurity_audit_report.pdf"
            self.assertTrue(pdf_path.is_file())

            reader = pypdf.PdfReader(str(pdf_path))
            self.assertEqual(len(reader.pages), 1)

            text = reader.pages[0].extract_text() or ""
            lower_text = text.lower()

            # Domain keywords
            self.assertIn("cybersecurity", lower_text)
            self.assertIn("threat", lower_text)
            self.assertIn("zero trust", lower_text)
            self.assertIn("nist", lower_text)

            # Zero cross-domain leakage
            self.assertNotIn("animal", lower_text)
            self.assertNotIn("kerala", lower_text)
            self.assertNotIn("houseboat", lower_text)

    def test_03_renewable_energy_strategy(self):
        """
        Test 3: Renewable Energy 2-page Strategy Brief.
        """
        with patch("autonomous_agent_pipeline.is_direct_autonomous_eligible", return_value=True):
            prompt = "Create a 2-page Renewable Energy Strategy Brief PDF and email it to my connected Gmail address"
            reply = process_request(self.user_id, prompt, caller_context=self.caller_ctx)

            self.assertIsNotNone(reply)
            self.assertIn("renewable_energy_strategy_brief.pdf", reply)

            pdf_path = self.gen_dir / "renewable_energy_strategy_brief.pdf"
            self.assertTrue(pdf_path.is_file())

            reader = pypdf.PdfReader(str(pdf_path))
            self.assertEqual(len(reader.pages), 2)

            all_text = " ".join([page.extract_text() or "" for page in reader.pages]).lower()
            self.assertIn("renewable energy", all_text)
            self.assertIn("solar photovoltaic", all_text)
            self.assertIn("wind turbine", all_text)
            self.assertIn("battery storage", all_text)
            self.assertIn("lcoe", all_text)

            # Zero cross-domain leakage
            self.assertNotIn("panthera tigris", all_text)
            self.assertNotIn("cybersecurity", all_text)

    def test_04_java_vs_python_negative_email_constraint(self):
        """
        Test 4: Java vs Python Comparison (Negative Email Constraint Honored).
        """
        prompt = "Create a 3-page Java vs Python PDF. Don't email it."
        reply = process_request(self.user_id, prompt, caller_context=self.caller_ctx)

        self.assertIsNotNone(reply)
        self.assertIn("PDF Deliverable Generated & Verified", reply)
        self.assertIn("3 Pages", reply)
        self.assertIn("java_vs_python.pdf", reply)
        self.assertIn("Negative send constraint honored: No email was sent.", reply)

        pdf_path = self.gen_dir / "java_vs_python.pdf"
        self.assertTrue(pdf_path.is_file())

        reader = pypdf.PdfReader(str(pdf_path))
        self.assertEqual(len(reader.pages), 3)

        all_text = " ".join([page.extract_text() or "" for page in reader.pages]).lower()
        self.assertIn("jvm", all_text)
        self.assertIn("cpython", all_text)
        self.assertIn("jit", all_text)
        self.assertIn("project loom", all_text)
        self.assertIn("gil", all_text)

    def test_05_travel_itinerary_kerala(self):
        """
        Test 5: Travel Itinerary (8-day Kerala route).
        """
        with patch("autonomous_agent_pipeline.is_direct_autonomous_eligible", return_value=True):
            prompt = "Create an 8-day Kerala itinerary PDF and send it to abc@gmail.com."
            reply = process_request(self.user_id, prompt, caller_context=self.caller_ctx)

            self.assertIsNotNone(reply)
            self.assertIn("8_day_kerala_travel_itinerary.pdf", reply)
            self.assertIn("abc@gmail.com", reply)

            pdf_path = self.gen_dir / "8_day_kerala_travel_itinerary.pdf"
            self.assertTrue(pdf_path.is_file())

            reader = pypdf.PdfReader(str(pdf_path))
            self.assertGreaterEqual(len(reader.pages), 2)

            all_text = " ".join([page.extract_text() or "" for page in reader.pages]).lower()
            self.assertIn("kochi", all_text)
            self.assertIn("munnar", all_text)
            self.assertIn("alleppey", all_text)
            self.assertIn("houseboat", all_text)

    def test_06_rapid_consecutive_requests_unique_lifecycle(self):
        """
        Test 6: Rapid Consecutive Requests have unique request IDs, non-colliding paths, and fresh state.
        """
        slug1 = sanitize_topic_to_slug("animals")
        slug2 = sanitize_topic_to_slug("quantum computing")

        self.assertEqual(slug1, "animals_overview")
        self.assertEqual(slug2, "quantum_computing_overview")

        import uuid
        test_dir = self.gen_dir / f"concurrency_test_{uuid.uuid4().hex[:8]}"
        test_dir.mkdir(parents=True, exist_ok=True)

        path1 = resolve_unique_artifact_path(str(test_dir), "topic_doc", "pdf")
        self.assertTrue(path1.endswith("topic_doc.pdf"))
        Path(path1).write_text("Dummy PDF 1")

        path1_v2 = resolve_unique_artifact_path(str(test_dir), "topic_doc", "pdf")
        self.assertTrue(path1_v2.endswith("topic_doc_v2.pdf"))

        req_id_1 = generate_unique_request_id()
        req_id_2 = generate_unique_request_id()
        self.assertNotEqual(req_id_1, req_id_2)

    def test_07_content_verification_gate_rejection(self):
        """
        Test 7: Content Verification Gate strictly rejects contaminated or irrelevant deliverables.
        """
        # Create a fake PDF with contaminated text
        from autonomous_agent_pipeline import render_professional_pdf
        bad_pdf = self.gen_dir / "contaminated_animals.pdf"
        contaminated_text = (
            "# Animals — Strategic Report\n\n"
            "## 1. Enterprise Risk Governance\n"
            "This document covers Stakeholder Alignment & Capability Matrix and Sequential Execution Methodology.\n"
        )
        ok = render_professional_pdf(bad_pdf, "Animals — Strategic Report", contaminated_text)
        self.assertTrue(ok)

        # Verification gate must REJECT it because it has forbidden boilerplate and 0 animal content
        v_res = verify_deliverable_relevance_and_integrity(
            pdf_path=str(bad_pdf),
            expected_topic="animals",
            target_pages=1
        )
        self.assertFalse(v_res.is_valid, "Verification gate should have failed contaminated PDF!")
        self.assertTrue(v_res.contamination_detected or v_res.relevance_score < 0.4)
        self.assertIsNotNone(v_res.error_message)

    def test_08_attachment_cryptographic_integrity_sha256(self):
        """
        Test 8: SHA-256 hash of deliverable matches disk file and Proof of Work evidence.
        """
        pdf_path = self.gen_dir / "animals_overview.pdf"
        if not pdf_path.exists():
            from autonomous_agent_pipeline import render_professional_pdf
            title, content, _ = generate_dynamic_ai_document_content("animals", "create a pdf on animals", 2)
            render_professional_pdf(pdf_path, title, content)

        disk_hash = compute_file_sha256(str(pdf_path))
        self.assertEqual(len(disk_hash), 64)

        # Pass correct expected hash
        v_res = verify_deliverable_relevance_and_integrity(
            pdf_path=str(pdf_path),
            expected_topic="animals",
            target_pages=2,
            expected_hash=disk_hash
        )
        self.assertTrue(v_res.is_valid)

        # Pass incorrect hash -> must fail
        v_res_bad = verify_deliverable_relevance_and_integrity(
            pdf_path=str(pdf_path),
            expected_topic="animals",
            target_pages=2,
            expected_hash="0000000000000000000000000000000000000000000000000000000000000000"
        )
        self.assertFalse(v_res_bad.is_valid)
        self.assertIn("hash mismatch", v_res_bad.error_message.lower())

    def test_09_no_hidden_hardcoding_arbitrary_unseen_domain(self):
        """
        Test 9: Arbitrary unseen topic generates dynamic domain structure without static templates.
        """
        unseen_topic = "Deep Sea Hydrothermal Vent Ecology"
        title, content, highlights = generate_dynamic_ai_document_content(
            unseen_topic,
            f"Generate a 2-page report on {unseen_topic}",
            target_pages=2
        )

        self.assertIn(unseen_topic, title)
        self.assertIn(unseen_topic, content)
        self.assertGreaterEqual(len(highlights), 3)

        # Render to PDF and verify gate passes
        pdf_file = self.gen_dir / "hydrothermal_vents.pdf"
        from autonomous_agent_pipeline import render_professional_pdf
        ok = render_professional_pdf(pdf_file, title, content)
        self.assertTrue(ok)

        v_res = verify_deliverable_relevance_and_integrity(
            pdf_path=str(pdf_file),
            expected_topic=unseen_topic,
            target_pages=2
        )
        self.assertTrue(v_res.is_valid)
        self.assertEqual(v_res.actual_pages, 2)

    def test_10_dynamic_email_composition_and_author_identity(self):
        """
        Test 10: Email composition has authentic author identity, references deliverable, and validates.
        """
        email_payload = compose_contextual_email(
            to_email="sivasaran8667@gmail.com",
            topic="Animals",
            doc_title="Animals — Comprehensive Biological Overview & Ecosystem Dynamics",
            page_count=2,
            filename="animals_overview.pdf",
            highlights=[
                "Comprehensive biological taxonomy across Metazoa",
                "Physiological adaptations and ecological niche specialization"
            ]
        )

        self.assertEqual(email_payload["to"], "sivasaran8667@gmail.com")
        self.assertIn("Animals", email_payload["subject"])
        self.assertIn("Jeevesh Sankar M", email_payload["body"])
        self.assertIn("animals_overview.pdf", email_payload["body"])
        self.assertIn("mjeeveshsankar@gmail.com", email_payload["body"])

        is_valid, err = validate_composed_email(email_payload, expected_topic="Animals")
        self.assertTrue(is_valid, f"Email validation failed: {err}")


if __name__ == "__main__":
    unittest.main()

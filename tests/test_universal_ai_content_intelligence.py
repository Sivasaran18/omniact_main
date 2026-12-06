"""OMNIACT — Universal AI Content Intelligence & Multi-Format Artifact Generation Test Suite.

Acceptance Tests:
- Test A: "Create a 6-slide PPT about Kerala."
- Test B: "Create a 7-day Kerala travel budget Excel workbook."
- Test C: "Create a Word document about the Indian space program."
- Test D: "Create a Google Doc about renewable energy."
- Test E: "Create a Google Sheet for student attendance."
- Test F: "Create a 5-slide PPT about cybersecurity."
- Test G: "Create a PPT about Kerala and email it to my connected Gmail."
- Test H: "Generate an Excel project budget and email the workbook."
- Test I: Arbitrary unseen topic ("Deep Sea Hydrothermal Vents").
- Test J: Rapid consecutive requests across formats with zero cross-task contamination.
"""
from __future__ import annotations

import os
import re
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch, MagicMock

import openpyxl
from docx import Document as DocxDocument
from pptx import Presentation
from pypdf import PdfReader

from ecosystem_documents import user_workspace
from document_engine import read_docx_content, read_pptx_content
from dynamic_pptx_engine import generate_presentation
from dynamic_xlsx_engine import generate_spreadsheet
from dynamic_docx_engine import generate_word_document
import universal_content_intelligence as uci
import content_verification_gate as cvg
from universal_document_engine import execute_universal_document_workflow
from taskpilot_natural_language import process_request


class UniversalAIContentIntelligenceTests(unittest.TestCase):
    def setUp(self):
        self.test_user = f"test_uci_{uuid.uuid4().hex[:8]}"
        self.ws = user_workspace(self.test_user)
        self.gen_dir = self.ws / "generated"
        self.gen_dir.mkdir(parents=True, exist_ok=True)

        # Enforce Safe Test Mode
        os.environ["TASKPILOT_TEST_MODE"] = "1"
        os.environ["OMNIACT_FORCE_MOCK_GMAIL"] = "1"
        os.environ["OMNIACT_ALLOW_FALLBACK"] = "1"

    def tearDown(self):
        pass

    def test_a_kerala_pptx_6_slides(self):
        """Test A: 'Create a 6-slide PPT about Kerala.'"""
        prompt = "Create a 6-slide PPT about Kerala."
        res = execute_universal_document_workflow(self.test_user, prompt)
        self.assertIsNotNone(res)
        self.assertIn("Kerala", res)
        self.assertTrue("[POWERPOINT PRESENTATION — PPTX]" in res or "PPT" in res)

        pptx_files = [f for f in self.gen_dir.glob("*.pptx") if "kerala" in f.name.lower()]
        self.assertGreaterEqual(len(pptx_files), 1, "Kerala PPTX deliverable was not created")
        deck_path = pptx_files[0]

        prs = Presentation(str(deck_path))
        self.assertEqual(len(prs.slides), 6, f"Expected exactly 6 slides, got {len(prs.slides)}")

        # Verify semantic content
        content = read_pptx_content(deck_path)
        full_text = " ".join([
            s.get("title", "") + " " + " ".join(s.get("content", []))
            for s in content.get("slides", [])
        ]).lower()

        # Check genuine Kerala terms
        self.assertIn("kerala", full_text)
        self.assertTrue(any(w in full_text for w in ("backwaters", "western ghats", "munnar", "alleppey", "anamudi")))
        self.assertTrue(any(w in full_text for w in ("kathakali", "kalaripayattu", "onam", "sadhya", "vemdanad", "vembanad")))

        # Check zero generic corporate boilerplate
        self.assertNotIn("functional layer", full_text)
        self.assertNotIn("operational latency", full_text)

        # Gate verification
        vr = cvg.verify_pptx_content(str(deck_path), "Kerala", 6)
        self.assertTrue(vr.is_valid, f"Verification gate failed: {vr.error_message}")
        self.assertGreaterEqual(vr.relevance_score, 0.8)

    def test_b_kerala_travel_budget_xlsx(self):
        """Test B: 'Create a 7-day Kerala travel budget Excel workbook.'"""
        prompt = "Create a 7-day Kerala travel budget Excel workbook."
        res = execute_universal_document_workflow(self.test_user, prompt)
        self.assertIsNotNone(res)
        self.assertIn("Kerala", res)
        self.assertTrue("XLSX" in res or "Excel" in res)

        xlsx_files = [f for f in self.gen_dir.glob("*.xlsx") if "kerala" in f.name.lower() or "itinerary" in f.name.lower()]
        self.assertGreaterEqual(len(xlsx_files), 1, "Kerala travel budget XLSX was not created")
        wb_path = xlsx_files[0]

        wb = openpyxl.load_workbook(str(wb_path), data_only=False)
        self.assertGreaterEqual(len(wb.sheetnames), 2, "Workbook must contain at least 2 sheets")
        self.assertIn("Executive Summary", wb.sheetnames)
        self.assertIn("7-Day Itinerary Budget", wb.sheetnames)

        ws_itin = wb["7-Day Itinerary Budget"]
        # Check destinations
        itin_text = " ".join(str(cell.value) for row in ws_itin.iter_rows() for cell in row if cell.value)
        self.assertIn("Kochi", itin_text)
        self.assertIn("Munnar", itin_text)
        self.assertIn("Alleppey", itin_text)
        self.assertIn("Thekkady", itin_text)

        # Check active formulas
        formulas = [str(cell.value) for row in ws_itin.iter_rows() for cell in row if str(cell.value).startswith("=")]
        self.assertTrue(any("SUM" in f for f in formulas), "Must contain =SUM formula")
        self.assertTrue(any("AVERAGE" in f for f in formulas), "Must contain =AVERAGE formula")
        self.assertTrue(any("+" in f for f in formulas), "Must contain row addition formula")

        # Check zero GPU / cluster filler
        self.assertNotIn("gpu inference", itin_text.lower())
        self.assertNotIn("operational latency", itin_text.lower())

        # Gate verification
        vr = cvg.verify_xlsx_content(str(wb_path), "Kerala")
        self.assertTrue(vr.is_valid, f"Verification gate failed: {vr.error_message}")

    def test_c_indian_space_program_word_docx(self):
        """Test C: 'Create a Word document about the Indian space program.'"""
        prompt = "Create a Word document about the Indian space program."
        res = execute_universal_document_workflow(self.test_user, prompt)
        self.assertIsNotNone(res)
        self.assertIn("Indian Space Program", res)

        docx_files = [f for f in self.gen_dir.glob("*.docx") if "indian_space" in f.name.lower() or "space" in f.name.lower()]
        self.assertGreaterEqual(len(docx_files), 1, "Space program DOCX was not created")
        doc_path = docx_files[0]

        doc = DocxDocument(str(doc_path))
        self.assertGreaterEqual(len(doc.paragraphs), 10, "Document must have substantive paragraphs")
        self.assertGreaterEqual(len(doc.tables), 1, "Document must have formatted tables")

        all_text = " ".join(p.text for p in doc.paragraphs) + " " + " ".join(
            cell.text for t in doc.tables for row in t.rows for cell in row.cells
        ).lower()
        all_text_lower = all_text.lower()

        # Check ISRO and Indian space facts
        self.assertIn("isro", all_text_lower)
        self.assertIn("sarabhai", all_text_lower)
        self.assertIn("pslv", all_text_lower)
        self.assertIn("chandrayaan", all_text_lower)
        self.assertIn("gaganyaan", all_text_lower)

        # Gate verification
        vr = cvg.verify_docx_content(str(doc_path), "Indian Space Program", 2)
        self.assertTrue(vr.is_valid, f"Verification gate failed: {vr.error_message}")
        self.assertGreaterEqual(vr.relevance_score, 0.8)

    def test_d_renewable_energy_google_doc(self):
        """Test D: 'Create a Google Doc about renewable energy.'"""
        caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}
        prompt = "Create a Google Doc about renewable energy and send its link to abc@gmail.com."

        with patch("autonomous_agent_pipeline.is_direct_autonomous_eligible", return_value=True), \
             patch("connectors.google_docs.google_docs_connector.create_document") as mock_create, \
             patch("ecosystem_google.gmail_send", return_value={"ok": True, "message_id": "mock_msg_d", "delivery_status": "SIMULATED", "api_confirmed": False}):

            mock_create.return_value = {
                "ok": True,
                "document_id": "mock_doc_solar_123",
                "link": "https://docs.google.com/document/d/mock_doc_solar_123/edit",
            }

            reply = process_request(self.test_user, prompt, caller_context=caller_ctx)
            self.assertIsNotNone(reply)
            self.assertIn("docs.google.com/document/d/mock_doc_solar_123/edit", reply)

            # Inspect the initial_text passed to Google Docs API
            mock_create.assert_called_once()
            call_kwargs = mock_create.call_args.kwargs
            initial_text = call_kwargs.get("initial_text", "")
            title = call_kwargs.get("title", "")

            # Verify content is 100% about Renewable Energy
            text_lower = initial_text.lower()
            self.assertIn("solar", text_lower)
            self.assertIn("wind", text_lower)
            self.assertIn("bess", text_lower)
            self.assertTrue("lcoe" in text_lower or "levelized cost" in text_lower)

            # Check zero static OMNIACT boilerplate
            self.assertNotIn("fastapi, sqlite, react", text_lower)
            self.assertNotIn("qwen3 8b local engine", text_lower)

            # Gate verification
            vr = cvg.verify_google_content("doc", title, initial_text, "Renewable Energy")
            self.assertTrue(vr.is_valid, f"Verification gate failed: {vr.error_message}")

    def test_e_student_attendance_google_sheet(self):
        """Test E: 'Create a Google Sheet for student attendance.'"""
        caller_ctx = {"source": "chat_interactive", "is_human": True, "is_agent": False}
        prompt = "Create a Google Sheet for student attendance and email the actual Sheet link to abc@gmail.com."

        with patch("autonomous_agent_pipeline.is_direct_autonomous_eligible", return_value=True), \
             patch("connectors.google_sheets.google_sheets_connector.create_spreadsheet") as mock_create, \
             patch("connectors.google_sheets.google_sheets_connector.append_rows") as mock_append, \
             patch("ecosystem_google.gmail_send", return_value={"ok": True, "message_id": "mock_msg_e", "delivery_status": "SIMULATED", "api_confirmed": False}):

            mock_create.return_value = {
                "ok": True,
                "spreadsheet_id": "mock_sheet_attend_456",
                "link": "https://docs.google.com/spreadsheets/d/mock_sheet_attend_456/edit",
            }
            mock_append.return_value = {"ok": True}

            reply = process_request(self.test_user, prompt, caller_context=caller_ctx)
            self.assertIsNotNone(reply)
            self.assertIn("docs.google.com/spreadsheets/d/mock_sheet_attend_456/edit", reply)

            # Inspect rows passed to Google Sheets API
            mock_append.assert_called_once()
            call_args = mock_append.call_args
            args = call_args.args if hasattr(call_args, "args") else call_args[0]
            kwargs = call_args.kwargs if hasattr(call_args, "kwargs") else call_args[1]
            rows = kwargs.get("rows") or kwargs.get("values") or (args[1] if len(args) > 1 else [])
            sheet_text = " ".join(str(c) for r in rows for c in r)

            # Verify genuine student attendance content
            self.assertIn("Student ID", sheet_text)
            self.assertIn("Roll No", sheet_text)
            self.assertIn("Aarav Sharma", sheet_text)
            self.assertIn("Ananya Iyer", sheet_text)

            # Check zero cloud hosting filler
            self.assertNotIn("fastembed onnx vector rag", sheet_text.lower())
            self.assertNotIn("gpu inference", sheet_text.lower())

            # Gate verification
            vr = cvg.verify_google_content("sheet", "Student Attendance", rows, "Student Attendance")
            self.assertTrue(vr.is_valid, f"Verification gate failed: {vr.error_message}")

    def test_f_cybersecurity_pptx_5_slides(self):
        """Test F: 'Create a 5-slide PPT about cybersecurity.'"""
        prompt = "Create a 5-slide PPT about cybersecurity."
        res = execute_universal_document_workflow(self.test_user, prompt)
        self.assertIsNotNone(res)
        self.assertIn("Cybersecurity", res)

        pptx_files = [f for f in self.gen_dir.glob("*.pptx") if "cyber" in f.name.lower()]
        self.assertGreaterEqual(len(pptx_files), 1, "Cybersecurity PPTX deliverable was not created")
        deck_path = pptx_files[0]

        prs = Presentation(str(deck_path))
        self.assertEqual(len(prs.slides), 5, f"Expected exactly 5 slides, got {len(prs.slides)}")

        content = read_pptx_content(deck_path)
        full_text = " ".join([
            s.get("title", "") + " " + " ".join(s.get("content", []))
            for s in content.get("slides", [])
        ]).lower()

        # Check Zero Trust, NIST, MITRE
        self.assertIn("zero trust", full_text)
        self.assertTrue("nist" in full_text or "800-207" in full_text)
        self.assertTrue("mitre" in full_text or "ransomware" in full_text or "threat" in full_text)

        # Gate verification
        vr = cvg.verify_pptx_content(str(deck_path), "Cybersecurity", 5)
        self.assertTrue(vr.is_valid, f"Verification gate failed: {vr.error_message}")

    def test_g_kerala_pptx_with_gmail_send(self):
        """Test G: 'Create a PPT about Kerala and email it to my connected Gmail.'"""
        prompt = "Create a PPT about Kerala and email it to my connected Gmail."
        res = execute_universal_document_workflow(self.test_user, prompt)
        self.assertIsNotNone(res)
        self.assertIn("Kerala", res)
        self.assertIn("mjeeveshsankar@gmail.com", res)
        self.assertTrue("SIMULATED" in res or "ACTUALLY_SENT" in res)
        self.assertIn("kerala.pptx", res)

        # Verify companion email and file exist
        pptx_files = [f for f in self.gen_dir.glob("*.pptx") if "kerala" in f.name.lower()]
        self.assertGreaterEqual(len(pptx_files), 1)

    def test_h_project_budget_xlsx_with_email(self):
        """Test H: 'Generate an Excel project budget and email the workbook.'"""
        prompt = "Generate an Excel project budget and email the workbook."
        res = execute_universal_document_workflow(self.test_user, prompt)
        self.assertIsNotNone(res)
        self.assertIn("Project Budget", res)
        self.assertIn("mjeeveshsankar@gmail.com", res)
        self.assertTrue("SIMULATED" in res or "ACTUALLY_SENT" in res)
        self.assertIn("project_budget.xlsx", res)

        xlsx_files = [f for f in self.gen_dir.glob("*.xlsx") if "project_budget" in f.name.lower()]
        self.assertGreaterEqual(len(xlsx_files), 1)
        wb = openpyxl.load_workbook(str(xlsx_files[0]), data_only=False)
        self.assertGreaterEqual(len(wb.sheetnames), 2)

    def test_i_arbitrary_unseen_domain_deep_sea_hydrothermal_vents(self):
        """Test I: Arbitrary unseen topic ('Deep Sea Hydrothermal Vents')."""
        prompt = "Create a 6-slide PPT about Deep Sea Hydrothermal Vents."
        res = execute_universal_document_workflow(self.test_user, prompt)
        self.assertIsNotNone(res)
        self.assertIn("Deep Sea Hydrothermal Vents", res)

        pptx_files = [f for f in self.gen_dir.glob("*.pptx") if "hydrothermal" in f.name.lower()]
        self.assertGreaterEqual(len(pptx_files), 1)
        deck_path = pptx_files[0]

        prs = Presentation(str(deck_path))
        self.assertEqual(len(prs.slides), 6)

        content = read_pptx_content(deck_path)
        full_text = " ".join([
            s.get("title", "") + " " + " ".join(s.get("content", []))
            for s in content.get("slides", [])
        ]).lower()

        self.assertIn("deep sea hydrothermal vents", full_text)
        self.assertNotIn("functional layer", full_text)
        self.assertNotIn("operational latency", full_text)

    def test_j_rapid_consecutive_isolation_zero_cross_talk(self):
        """Test J: Rapid consecutive requests across formats with zero cross-task contamination."""
        # 1. Kerala PPT
        res_1 = execute_universal_document_workflow(self.test_user, "Create a 6-slide PPT about Kerala.")
        self.assertIn("Kerala", res_1)

        # 2. Space DOCX
        res_2 = execute_universal_document_workflow(self.test_user, "Create a Word document about the Indian space program.")
        self.assertIn("Indian Space Program", res_2)

        # 3. Student Attendance XLSX
        res_3 = execute_universal_document_workflow(self.test_user, "Create a student attendance Excel sheet.")
        self.assertIn("Student Attendance", res_3)

        # 4. Cybersecurity PPT
        res_4 = execute_universal_document_workflow(self.test_user, "Create a 5-slide PPT about cybersecurity.")
        self.assertIn("Cybersecurity", res_4)

        # Check Kerala PPT has zero ISRO terms
        kerala_pptx = [f for f in self.gen_dir.glob("*.pptx") if "kerala" in f.name.lower()][0]
        kerala_text = " ".join([s.get("title", "") for s in read_pptx_content(kerala_pptx).get("slides", [])]).lower()
        self.assertNotIn("isro", kerala_text)
        self.assertNotIn("chandrayaan", kerala_text)

        # Check Space DOCX has zero Kerala terms
        space_docx = [f for f in self.gen_dir.glob("*.docx") if "space" in f.name.lower() or "isro" in f.name.lower()][0]
        space_text = "\n".join(p.text for p in DocxDocument(str(space_docx)).paragraphs).lower()
        self.assertNotIn("kettuvallam", space_text)
        self.assertNotIn("houseboat", space_text)

        # Check Student Attendance XLSX has zero space / kerala terms
        attend_xlsx = [f for f in self.gen_dir.glob("*.xlsx") if "attendance" in f.name.lower()][0]
        wb_attend = openpyxl.load_workbook(str(attend_xlsx), data_only=False)
        attend_text = " ".join(str(c.value) for ws in wb_attend.worksheets for row in ws.iter_rows() for c in row if c.value).lower()
        self.assertNotIn("satish dhawan", attend_text)
        self.assertNotIn("mangalyaan", attend_text)

    def test_k_himalayas_pptx_zero_enterprise_filler(self):
        """Test K: Himalayas presentation generated without generic enterprise architecture filler."""
        prompt = "Create a 6-slide PPT on topic himalayas"
        res = execute_universal_document_workflow(self.test_user, prompt)
        self.assertIsNotNone(res)
        self.assertIn("Himalayas", res)

        pptx_files = [f for f in self.gen_dir.glob("*.pptx") if "himalaya" in f.name.lower()]
        self.assertGreaterEqual(len(pptx_files), 1)
        deck_path = pptx_files[0]
        # Filename must be clean (not topic_himalayas.pptx)
        self.assertEqual(deck_path.name, "himalayas.pptx")

        prs = Presentation(str(deck_path))
        self.assertEqual(len(prs.slides), 6)

        content = read_pptx_content(deck_path)
        full_text = " ".join([
            s.get("title", "") + " " + " ".join(s.get("content", []))
            for s in content.get("slides", [])
        ]).lower()

        # Must contain authentic Himalayan concepts
        self.assertTrue(any(w in full_text for w in ("everest", "himadri", "glacier", "snow leopard", "indus", "ganges", "brahmaputra")))

        # Must NOT contain forbidden enterprise architecture buzzwords
        forbidden = [
            "operational efficiency",
            "+42.5%",
            "domain orchestration",
            "scaling telemetry",
            "cryptographic proof of work",
            "foundational architecture of topic",
            "deployment velocity 10x",
            "system reliability 99.95%",
        ]
        for term in forbidden:
            self.assertNotIn(term, full_text, f"Forbidden term '{term}' found in Himalayas presentation!")

        # Verification gate must pass
        vr = cvg.verify_pptx_content(str(deck_path), "Himalayas", 6)
        self.assertTrue(vr.is_valid, f"Verification failed: {vr.error_message}")

    def test_l_5day_goa_budget_xlsx(self):
        """Test L: 5-Day Goa travel budget workbook with real formulas and zero IT filler."""
        prompt = "Create a 5-day Goa travel budget Excel workbook."
        res = execute_universal_document_workflow(self.test_user, prompt)
        self.assertIsNotNone(res)
        self.assertIn("Goa", res)

        xlsx_files = [f for f in self.gen_dir.glob("*.xlsx") if "goa" in f.name.lower()]
        self.assertGreaterEqual(len(xlsx_files), 1)
        wb_path = xlsx_files[0]

        wb = openpyxl.load_workbook(str(wb_path), data_only=False)
        self.assertEqual(len(wb.sheetnames), 2)
        self.assertIn("Executive Summary", wb.sheetnames)
        self.assertIn("5-Day Expense Log", wb.sheetnames)

        full_text = " ".join(str(c.value) for ws in wb.worksheets for row in ws.iter_rows() for c in row if c.value).lower()
        self.assertTrue(any(w in full_text for w in ("resort", "candolim", "calangute", "dudhsagar", "transit", "water sports")))
        self.assertIn("=sum", full_text)
        self.assertNotIn("cloud gpu", full_text)
        self.assertNotIn("systems architect labor", full_text)

        vr = cvg.verify_xlsx_content(str(wb_path), "Goa")
        self.assertTrue(vr.is_valid, f"Verification failed: {vr.error_message}")

    def test_m_ai_in_agriculture_docx(self):
        """Test M: AI in Agriculture Word report with precision farming concepts and zero IT filler."""
        prompt = "Create a 2-page Word document on AI in Agriculture."
        res = execute_universal_document_workflow(self.test_user, prompt)
        self.assertIsNotNone(res)
        self.assertIn("in agriculture", res.lower())

        docx_files = [f for f in self.gen_dir.glob("*.docx") if "agri" in f.name.lower()]
        self.assertGreaterEqual(len(docx_files), 1)
        doc_path = docx_files[0]

        content = read_docx_content(doc_path)
        full_text = content.get("full_text", "").lower()

        self.assertTrue(any(w in full_text for w in ("precision", "irrigation", "soil", "drone", "harvest", "fertilizer", "crop")))
        self.assertNotIn("immutable cryptographic proof of work", full_text)
        self.assertNotIn("continuous verification gate", full_text)

        vr = cvg.verify_docx_content(str(doc_path), "AI in Agriculture", 2)
        self.assertTrue(vr.is_valid, f"Verification failed: {vr.error_message}")

    def test_n_ocean_ecosystems_3page_pdf(self):
        """Test N: 3-Page Ocean Ecosystems PDF with marine concepts and zero corporate filler."""
        prompt = "Create a 3-page PDF on ocean ecosystems."
        res = execute_universal_document_workflow(self.test_user, prompt)
        self.assertIsNotNone(res)
        self.assertIn("Ocean Ecosystems", res)

        pdf_files = [f for f in self.gen_dir.glob("*.pdf") if "ocean" in f.name.lower()]
        self.assertGreaterEqual(len(pdf_files), 1)
        pdf_path = pdf_files[0]

        reader = PdfReader(str(pdf_path))
        self.assertEqual(len(reader.pages), 3)

        full_text = " ".join(p.extract_text() for p in reader.pages).lower()
        self.assertTrue(any(w in full_text for w in ("coral", "marine", "phytoplankton", "bathymetric", "epipelagic", "reef")))
        self.assertNotIn("automated domain orchestration", full_text)
        self.assertNotIn("operational efficiency +42.5%", full_text)

        vr = cvg.verify_deliverable_relevance_and_integrity(str(pdf_path), "Ocean Ecosystems", 3)
        self.assertTrue(vr.is_valid, f"Verification failed: {vr.error_message}")

    def test_o_solar_system_pptx(self):
        """Test O: Solar System 6-slide presentation with celestial concepts and zero IT filler."""
        prompt = "Create a 6-slide PPT about the Solar System."
        res = execute_universal_document_workflow(self.test_user, prompt)
        self.assertIsNotNone(res)
        self.assertIn("Solar System", res)

        pptx_files = [f for f in self.gen_dir.glob("*.pptx") if "solar" in f.name.lower()]
        self.assertGreaterEqual(len(pptx_files), 1)
        deck_path = pptx_files[0]

        prs = Presentation(str(deck_path))
        self.assertEqual(len(prs.slides), 6)

        content = read_pptx_content(deck_path)
        full_text = " ".join([
            s.get("title", "") + " " + " ".join(s.get("content", []))
            for s in content.get("slides", [])
        ]).lower()

        self.assertTrue(any(w in full_text for w in ("jupiter", "terrestrial", "kuiper", "mercury", "saturn", "orbit")))
        self.assertNotIn("quantitative scaling telemetry", full_text)
        self.assertNotIn("deployment velocity 10x", full_text)

        vr = cvg.verify_pptx_content(str(deck_path), "Solar System", 6)
        self.assertTrue(vr.is_valid, f"Verification failed: {vr.error_message}")

    def test_p_inventory_tracker_xlsx(self):
        """Test P: Inventory tracker workbook with SKU codes, stock levels, and formulas."""
        prompt = "Create an inventory tracker Excel workbook."
        res = execute_universal_document_workflow(self.test_user, prompt)
        self.assertIsNotNone(res)
        self.assertIn("Inventory Tracker", res)

        xlsx_files = [f for f in self.gen_dir.glob("*.xlsx") if "inventory" in f.name.lower()]
        self.assertGreaterEqual(len(xlsx_files), 1)
        wb_path = xlsx_files[0]

        wb = openpyxl.load_workbook(str(wb_path), data_only=False)
        self.assertEqual(len(wb.sheetnames), 2)
        full_text = " ".join(str(c.value) for ws in wb.worksheets for row in ws.iter_rows() for c in row if c.value).lower()

        self.assertIn("sku", full_text)
        self.assertIn("stock", full_text)
        self.assertIn("=sum", full_text)
        self.assertNotIn("cloud gpu", full_text)

        vr = cvg.verify_xlsx_content(str(wb_path), "Inventory Tracker")
        self.assertTrue(vr.is_valid, f"Verification failed: {vr.error_message}")

    def test_q_google_workspace_docs_wildlife(self):
        """Test Q: Indian Wildlife Google Doc content generation."""
        import google_workspace_agent as gwa
        res = gwa.handle_create_google_doc(
            self.test_user,
            {"title": "Indian Wildlife Conservation", "prompt": "create a google doc on indian wildlife", "requires_approval": False}
        )
        self.assertIsNotNone(res)
        self.assertNotIn("Operational efficiency +42.5%", res)
        self.assertNotIn("Automated domain orchestration", res)

    def test_r_google_workspace_sheets_salary(self):
        """Test R: Employee Salary Google Sheet content generation."""
        import google_workspace_agent as gwa
        res = gwa.handle_create_google_sheet(
            self.test_user,
            {"title": "Employee Salary Register", "prompt": "create a google sheet for employee salary", "requires_approval": False}
        )
        self.assertIsNotNone(res)
        self.assertNotIn("Cloud Infrastructure & Compute", res)
        self.assertNotIn("Ollama host and API nodes", res)

    def test_s_mangrove_forests_pptx(self):
        """Test S: 'Create a 5-slide PPT about mangrove forests.'"""
        prompt = "Create a 5-slide PPT about mangrove forests."
        res = execute_universal_document_workflow(self.test_user, prompt)
        self.assertIsNotNone(res)
        self.assertIn("Mangrove", res)

        pptx_files = [f for f in self.gen_dir.glob("*.pptx") if "mangrove" in f.name.lower()]
        self.assertGreaterEqual(len(pptx_files), 1)
        deck_path = pptx_files[0]

        prs = Presentation(str(deck_path))
        self.assertEqual(len(prs.slides), 5)

        content = read_pptx_content(deck_path)
        full_text = " ".join([
            s.get("title", "") + " " + " ".join(s.get("content", []))
            for s in content.get("slides", [])
        ]).lower()

        self.assertIn("mangrove", full_text)
        self.assertTrue(any(w in full_text for w in ("forest", "coastal", "ecosystem", "salt", "saline", "roots", "wetland")))
        self.assertNotIn("operational efficiency +42.5%", full_text)
        self.assertNotIn("automated domain orchestration", full_text)

    def test_t_fish_farm_operating_costs_xlsx(self):
        """Test T: 'Create an Excel sheet calculating fish farm operating costs.'"""
        prompt = "Create an Excel sheet calculating fish farm operating costs."
        res = execute_universal_document_workflow(self.test_user, prompt)
        self.assertIsNotNone(res)
        self.assertIn("Fish Farm", res)

        xlsx_files = [f for f in self.gen_dir.glob("*.xlsx") if "fish" in f.name.lower()]
        self.assertGreaterEqual(len(xlsx_files), 1)
        wb_path = xlsx_files[0]

        wb = openpyxl.load_workbook(str(wb_path), data_only=False)
        self.assertGreaterEqual(len(wb.sheetnames), 2)
        full_text = " ".join(str(c.value) for ws in wb.worksheets for row in ws.iter_rows() for c in row if c.value).lower()

        self.assertIn("fish", full_text)
        self.assertTrue(any(w in full_text for w in ("feed", "fingerling", "aeration", "water", "labor", "cost")))
        self.assertIn("=sum", full_text)
        self.assertNotIn("cloud gpu", full_text)
        self.assertNotIn("operational efficiency +42.5%", full_text)

    def test_u_urban_heat_islands_docx(self):
        """Test U: 'Create a Word report about urban heat islands.'"""
        prompt = "Create a Word report about urban heat islands."
        res = execute_universal_document_workflow(self.test_user, prompt)
        self.assertIsNotNone(res)
        self.assertIn("Urban Heat", res)

        docx_files = [f for f in self.gen_dir.glob("*.docx") if "urban" in f.name.lower()]
        self.assertGreaterEqual(len(docx_files), 1)
        doc_path = docx_files[0]

        doc_data = read_docx_content(doc_path)
        full_text = doc_data.get("full_text", "").lower()

        self.assertIn("urban heat", full_text)
        self.assertTrue(any(w in full_text for w in ("albedo", "microclimate", "temperature", "canopy", "cooling", "asphalt", "vegetati")))
        self.assertNotIn("operational efficiency +42.5%", full_text)
        self.assertNotIn("automated domain orchestration", full_text)

    def test_v_biodegradable_batteries_google_doc(self):
        """Test V: 'Create a Google Doc about biodegradable batteries.'"""
        import universal_content_intelligence as uci
        plan = uci.generate_document_plan("Biodegradable Batteries", 2, "create a google doc about biodegradable batteries")
        self.assertIsNotNone(plan)
        lower_title = (plan.title + " " + plan.subtitle).lower()
        self.assertIn("biodegradable", lower_title)
        self.assertIn("batter", lower_title)
        
        all_text = " ".join([sec.heading + " " + " ".join(sec.paragraphs) for sec in plan.sections]).lower()
        self.assertTrue(any(w in all_text for w in ("electrolyte", "anode", "biocompatib", "polymer", "storage", "zinc")))
        self.assertNotIn("operational efficiency +42.5%", all_text)

        import google_workspace_agent as gwa
        res = gwa.handle_create_google_doc(
            self.test_user,
            {"title": "Biodegradable Batteries", "prompt": "create a google doc about biodegradable batteries", "requires_approval": False}
        )
        self.assertIsNotNone(res)
        self.assertNotIn("operational efficiency +42.5%", res.lower())

    def test_w_antarctic_research_stations_pdf(self):
        """Test W: 'Create a 3-page PDF about Antarctic research stations.'"""
        import pypdf
        prompt = "Create a 3-page PDF about Antarctic research stations."
        res = execute_universal_document_workflow(self.test_user, prompt)
        self.assertIsNotNone(res)
        self.assertIn("Antarctic", res)

        pdf_files = [f for f in self.gen_dir.glob("*.pdf") if "antarctic" in f.name.lower()]
        self.assertGreaterEqual(len(pdf_files), 1)
        pdf_path = pdf_files[0]

        reader = pypdf.PdfReader(str(pdf_path))
        self.assertEqual(len(reader.pages), 3)

        pdf_text = " ".join([page.extract_text() or "" for page in reader.pages]).lower()
        self.assertIn("antarctic", pdf_text)
        self.assertTrue(any(w in pdf_text for w in ("station", "ice", "polar", "mcmurdo", "treaty", "plateau")))
        self.assertNotIn("operational efficiency +42.5%", pdf_text)
        self.assertNotIn("automated domain orchestration", pdf_text)

    def test_x_external_write_isolation_all_providers(self):
        """Test X: Automated test suites must NEVER execute real writes to external production services."""
        from ecosystem_core import is_test_environment
        self.assertTrue(is_test_environment(user_id=self.test_user))

        # 1. Google Docs
        from connectors.google_docs import google_docs_connector
        doc_res = google_docs_connector.create_document(
            title="Isolated Test Doc",
            initial_text="Test content",
            user_id=self.test_user
        )
        self.assertTrue(doc_res.get("ok"))
        self.assertTrue(doc_res.get("test_isolated"))
        self.assertTrue(doc_res.get("document_id", "").startswith("mock-gdoc-"))

        # 2. Google Sheets
        from connectors.google_sheets import google_sheets_connector
        sheet_res = google_sheets_connector.create_spreadsheet(
            title="Isolated Test Sheet",
            user_id=self.test_user
        )
        self.assertTrue(sheet_res.get("ok"))
        self.assertTrue(sheet_res.get("test_isolated"))
        self.assertTrue(sheet_res.get("spreadsheet_id", "").startswith("mock-gsheet-"))

        # 3. Google Drive
        from connectors.google_drive import google_drive_connector
        test_file = self.gen_dir / "isolated_drive_test.txt"
        test_file.write_text("Test isolated drive payload")
        drive_res = google_drive_connector.upload_file(
            local_path=f"generated/{test_file.name}",
            user_id=self.test_user
        )
        self.assertTrue(drive_res.get("ok"))
        self.assertTrue(drive_res.get("test_isolated"))
        self.assertTrue(drive_res.get("file_id", "").startswith("mock-gdrive-"))

        # 4. Google Calendar
        import ecosystem_google
        cal_res = ecosystem_google.calendar_create(
            title="Isolated Test Calendar Event",
            start_iso="2026-11-22T10:00:00+05:30",
            end_iso="2026-11-22T11:00:00+05:30",
        )
        self.assertTrue(cal_res.get("ok"))
        self.assertTrue(cal_res.get("test_isolated"))
        self.assertTrue(cal_res.get("event_id", "").startswith("mock-cal-"))

        # 5. Gmail
        self.assertFalse(ecosystem_google.is_live_external_send_allowed(caller_context={"is_test": True}))
        draft_res = ecosystem_google.gmail_create_draft(
            to="test@example.com",
            subject="Isolated Test Draft",
            body="Test draft body",
        )
        self.assertTrue(draft_res.get("ok"))
        self.assertTrue(draft_res.get("test_isolated"))

        # 6. GitHub
        from connectors.github import github_connector
        gh_res = github_connector.create_issue(
            repo_full_name="test-org/test-repo",
            title="Isolated Test Issue",
            body="Test issue body",
            user_id=self.test_user
        )
        self.assertTrue(gh_res.get("ok"))
        self.assertTrue(gh_res.get("test_isolated"))

        # 7. Notion
        from connectors.notion import notion_connector
        notion_res = notion_connector.create_page(
            parent_page_id="test-parent-123",
            title="Isolated Test Page",
            content_markdown="Test markdown content",
            user_id=self.test_user
        )
        self.assertTrue(notion_res.get("ok"))
        self.assertTrue(notion_res.get("test_isolated"))

        # 8. Slack
        from connectors.slack import slack_connector
        slack_res = slack_connector.post_message(
            channel_id="C12345",
            text="Isolated test message",
            user_id=self.test_user
        )
        self.assertTrue(slack_res.get("ok"))
        self.assertTrue(slack_res.get("test_isolated"))

    def test_y_strict_exact_page_count_enforcement(self):
        """Test Y: Exact page count pipeline must strictly enforce target_pages without slack."""
        import content_verification_gate as cvg
        from autonomous_agent_pipeline import render_professional_pdf
        from dynamic_content_engine import _synthesize_antarctic_research_content

        title, content, _ = _synthesize_antarctic_research_content(
            "Antarctic research stations", 3, "Jeevesh Sankar M", "November 21, 2026"
        )
        pdf_path = self.gen_dir / "antarctic_strict_3page.pdf"
        ok = render_professional_pdf(pdf_path, title, content, target_pages=3)
        self.assertTrue(ok)

        # 1. Target = 3 on 3-page file MUST succeed
        vr3 = cvg.verify_deliverable_relevance_and_integrity(str(pdf_path), "Antarctic research stations", target_pages=3)
        self.assertTrue(vr3.is_valid)
        self.assertEqual(vr3.actual_pages, 3)

        # 2. Target = 4 on 3-page file MUST fail with zero slack
        vr4 = cvg.verify_deliverable_relevance_and_integrity(str(pdf_path), "Antarctic research stations", target_pages=4)
        self.assertFalse(vr4.is_valid)
        self.assertIn("exact page count mismatch", vr4.error_message.lower())

        # 3. Target = 2 on 3-page file MUST fail with zero slack
        vr2 = cvg.verify_deliverable_relevance_and_integrity(str(pdf_path), "Antarctic research stations", target_pages=2)
        self.assertFalse(vr2.is_valid)
        self.assertIn("exact page count mismatch", vr2.error_message.lower())

    def test_z_pdf_intelligent_page_balancing_and_visual_density(self):
        """Test Z: Intelligent page balancing partitions content and rejects empty/imbalanced pages."""
        import content_verification_gate as cvg
        from autonomous_agent_pipeline import render_professional_pdf, partition_markdown_into_pages
        from pypdf import PdfReader

        # Pathological text with empty title page and single short intro page
        imbalanced_md = (
            "# History of Aviation\n\n"
            "<!-- pagebreak -->\n\n"
            "## Introduction\n"
            "This is a brief intro.\n\n"
            "<!-- pagebreak -->\n\n"
            "## Substantive Section\n\n"
            + ("This is substantive text detailing aircraft systems and aerodynamics.\n\n" * 30)
            + "## Modern Aerospace\n\n"
            + ("Modern avionics and digital fly-by-wire flight control systems.\n\n" * 30)
        )

        # partition_markdown_into_pages must rebalance this into 3 balanced pages
        pages = partition_markdown_into_pages(imbalanced_md, 3)
        self.assertEqual(len(pages), 3)
        self.assertGreaterEqual(len(pages[0]), 400)
        self.assertGreaterEqual(len(pages[1]), 400)
        self.assertGreaterEqual(len(pages[2]), 400)

        # Rendered PDF must be exactly 3 pages and well balanced
        pdf_path = self.gen_dir / "rebalanced_aviation_test.pdf"
        ok = render_professional_pdf(pdf_path, "History of Aviation", imbalanced_md, target_pages=3)
        self.assertTrue(ok)

        reader = PdfReader(str(pdf_path))
        self.assertEqual(len(reader.pages), 3)
        page_chars = [len((p.extract_text() or '').strip()) for p in reader.pages]
        self.assertGreaterEqual(min(page_chars), 300)
        self.assertGreaterEqual(min(page_chars) / max(page_chars), 0.25)

    def test_aa_pdf_factual_accuracy_and_clean_markdown_rendering(self):
        """Test AA: Factual accuracy validation (Wright Flyer specs) and clean markdown table rendering."""
        import content_verification_gate as cvg
        from autonomous_agent_pipeline import render_professional_pdf
        from pypdf import PdfReader

        # Text with factual errors and raw markdown in table
        error_md = (
            "# History of Aviation\n\n"
            "## 1. The Wright Brothers\n"
            "The Wright Flyer featured a 12.3-foot wingspan and a 125-horsepower engine.\n\n"
            + ("Detailed flight mechanics and aerodynamics. " * 50) + "\n\n"
            "| **Aircraft** | **Year** | **Innovation** |\n"
            "| :--- | :--- | :--- |\n"
            "| **Wright Flyer** | 1903 | First powered flight |\n"
            "| **Douglas DC-3** | 1935 | Profitable airliner |\n\n"
            + ("Modern aviation systems and flight controls. " * 50)
        )

        pdf_path = self.gen_dir / "aviation_fact_check.pdf"
        # render_professional_pdf auto-corrects factual specs and cleans markdown tables
        ok = render_professional_pdf(pdf_path, "History of Aviation", error_md, target_pages=3)
        self.assertTrue(ok)

        reader = PdfReader(str(pdf_path))
        full_text = "\n".join((p.extract_text() or "") for p in reader.pages)

        # Check facts: must NOT claim 12.3-foot or 125-hp
        self.assertNotIn("12.3-foot", full_text.lower())
        self.assertNotIn("125-horsepower", full_text.lower())
        self.assertIn("12.3-metre", full_text.lower())
        self.assertIn("12-horsepower", full_text.lower())

        # Check table: must NOT leak raw **
        p2_text = reader.pages[1].extract_text() or ""
        self.assertNotIn("**Aircraft**", p2_text)
        self.assertNotIn("**Wright Flyer**", p2_text)

        # Verification gate must validate it successfully
        vr = cvg.verify_deliverable_relevance_and_integrity(str(pdf_path), "History of Aviation", target_pages=3)
        self.assertTrue(vr.is_valid)

    def test_ab_acceptance_four_topics_three_pages_balanced(self):
        """Test AB: Acceptance test across 4 topics: Aviation, Volcanoes, Marine Biodiversity, Ancient Egypt."""
        import content_verification_gate as cvg
        from taskpilot_natural_language import process_request
        from pypdf import PdfReader

        topics = [
            ("History of Aviation", "Create a professional 3-page PDF about the history of aviation, covering the Wright brothers, development of commercial aircraft, and modern aviation technology."),
            ("Volcanoes", "Create a professional 3-page PDF about volcanoes, covering geological mechanics, eruption styles, and volcano monitoring."),
            ("Marine Biodiversity", "Create a professional 3-page PDF about marine biodiversity, covering oceanic ecosystems, vertical zonation, and global conservation."),
            ("Ancient Egypt", "Create a professional 3-page PDF about ancient Egypt, covering Nile River foundations, the pyramid age, and dynastic history."),
        ]

        for topic_name, prompt in topics:
            res = process_request(self.test_user, prompt)
            self.assertIsNotNone(res)
            self.assertNotIn("Verification Error", res)

            slug = topic_name.lower().replace(" ", "_")
            ws_dir = self.ws / "generated"
            pdf_candidates = list(ws_dir.glob(f"*{slug}*.pdf"))
            if not pdf_candidates:
                word = topic_name.lower().split()[0]
                pdf_candidates = list(ws_dir.glob(f"*{word}*.pdf"))
            self.assertTrue(pdf_candidates, f"PDF deliverable not found for {topic_name}")

            pdf_file = pdf_candidates[0]
            reader = PdfReader(str(pdf_file))
            self.assertEqual(len(reader.pages), 3, f"{topic_name} should have exactly 3 pages")

            page_chars = [len((p.extract_text() or "").strip()) for p in reader.pages]
            self.assertGreaterEqual(min(page_chars), 400, f"{topic_name} has underfilled page")
            balance_ratio = min(page_chars) / max(page_chars)
            self.assertGreaterEqual(balance_ratio, 0.25, f"{topic_name} is imbalanced: {balance_ratio}")

            vr = cvg.verify_deliverable_relevance_and_integrity(str(pdf_file), topic_name, target_pages=3, allow_page_slack=0)
            self.assertTrue(vr.is_valid, f"Verification gate failed for {topic_name}: {vr.error_message}")

    def test_ac_negative_test_ollama_unavailable_refuses_to_fabricate_deliverable(self):
        """Test AC: When Ollama is offline/unavailable and allow_fallback=False, OMNIACT MUST refuse to fabricate a deliverable."""
        from dynamic_content_engine import generate_dynamic_ai_document_content, OllamaInferenceError
        from taskpilot_natural_language import process_request

        old_url = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
        old_fb = os.environ.get("OMNIACT_ALLOW_FALLBACK", "1")
        try:
            # Point to dead port and disable fallback
            os.environ["OLLAMA_BASE_URL"] = "http://127.0.0.1:9999"
            os.environ["OMNIACT_ALLOW_FALLBACK"] = "0"

            # 1. Direct call must raise OllamaInferenceError
            with self.assertRaises(OllamaInferenceError):
                generate_dynamic_ai_document_content(
                    "The Silk Road and global trade",
                    "Create a 3-page PDF",
                    target_pages=3,
                    allow_fallback=False
                )

            # 2. Workflow request must report Autonomous Execution Error, NOT success
            res = process_request(self.test_user, "Create a 3-page PDF about The Silk Road and global trade")
            self.assertIn("Autonomous Execution Error", res)
            self.assertIn("Ollama neural engine is offline", res)
        finally:
            os.environ["OLLAMA_BASE_URL"] = old_url
            os.environ["OMNIACT_ALLOW_FALLBACK"] = old_fb

    def test_ad_pil_layout_inspection_detects_overflow_and_whitespace(self):
        """Test AD: Deep PIL layout inspection detects margin overflow, blank pages, and underfilling."""
        from content_verification_gate import inspect_page_image_layout
        from PIL import Image
        import numpy as np

        test_dir = self.ws / "layout_tests"
        test_dir.mkdir(parents=True, exist_ok=True)

        # 1. Create a blank white image
        blank_img = Image.new("RGBA", (595, 842), (255, 255, 255, 0))
        blank_path = test_dir / "test_blank.png"
        blank_img.save(str(blank_path))
        ok, err, meta = inspect_page_image_layout(str(blank_path), 1, 3)
        self.assertFalse(ok)
        self.assertIn("visually underfilled/blank", err)

        # 2. Create an image with bottom margin overflow (ink extending to bottom 5px)
        overflow_img = Image.new("RGBA", (595, 842), (255, 255, 255, 255))
        arr = np.ones((842, 595, 4), dtype=np.uint8) * 255
        # draw text block from y=50 to y=838 (padding = 4px < 15px) with realistic ink ratio (~10%)
        arr[50:838:5, 50:500, :3] = 0  # black text lines
        img = Image.fromarray(arr)
        overflow_path = test_dir / "test_overflow.png"
        img.save(str(overflow_path))
        ok, err, meta = inspect_page_image_layout(str(overflow_path), 1, 3)
        self.assertFalse(ok)
        self.assertIn("overflows bottom margin", err)


if __name__ == "__main__":
    unittest.main()

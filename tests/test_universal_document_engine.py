"""OMNIACT — Universal Dynamic Document & Presentation Engine Test Suite.

Verifies end-to-end multimodal on-demand generation across all supported formats:
1. "Create a 6-slide PPT about the Solar System."
2. "Make an Excel monthly expense tracker with formulas and charts."
3. "Generate a 4-page Word report about cybersecurity."
4. "Create a 2-page PDF about the Bermuda Triangle."
5. "Make a 7-slide PPT explaining machine learning with diagrams."
6. "Create an Excel employee attendance sheet."
7. "Prepare a professional Word project proposal about renewable energy."
8. "Create a PPT about wildlife conservation and email it to my Gmail."
9. Negative email instruction handling ("don't email").
10. Arbitrary unseen domain generation.
11. Rapid consecutive requests across formats.
"""
from __future__ import annotations

import os
import re
import unittest
import uuid
from pathlib import Path

import openpyxl
from docx import Document as DocxDocument
from pptx import Presentation
from pypdf import PdfReader

from document_engine import read_docx_content, read_pptx_content
from ecosystem_documents import user_workspace
from taskpilot_natural_language import process_request
from universal_document_engine import execute_universal_document_workflow


class UniversalDocumentEngineTests(unittest.TestCase):
    def setUp(self):
        self.test_user = f"test_univ_{uuid.uuid4().hex[:8]}"
        self.ws = user_workspace(self.test_user)
        self.gen_dir = self.ws / "generated"
        self.gen_dir.mkdir(parents=True, exist_ok=True)
        # Ensure Safe Mock Mode for all automated tests
        os.environ["TASKPILOT_TEST_MODE"] = "1"
        os.environ["OMNIACT_FORCE_MOCK_GMAIL"] = "1"

    def tearDown(self):
        pass

    def test_01_solar_system_pptx(self):
        """1. 'Create a 6-slide PPT about the Solar System.'"""
        prompt = "Create a 6-slide PPT about the Solar System."
        res = process_request(self.test_user, prompt)
        self.assertIsNotNone(res)
        self.assertIn("Solar System", res)
        self.assertTrue("[POWERPOINT PRESENTATION — PPTX]" in res or "PPT" in res)

        # Inspect generated file
        pptx_files = [f for f in self.gen_dir.glob("*.pptx") if "solar" in f.name.lower()]
        self.assertGreaterEqual(len(pptx_files), 1, "Solar System PPTX file was not found")
        deck_path = pptx_files[0]

        prs = Presentation(str(deck_path))
        self.assertGreaterEqual(len(prs.slides), 6, f"Expected at least 6 slides, got {len(prs.slides)}")

        # Verify content via read_pptx_content
        content = read_pptx_content(deck_path)
        self.assertIn("format", content)
        self.assertEqual(content["format"], "pptx")
        full_text = " ".join([s.get("title", "") + " " + " ".join(s.get("bullet_points", [])) for s in content.get("slides", [])])
        self.assertTrue("solar system" in full_text.lower() or "planet" in full_text.lower())
        self.assertTrue(any(p in full_text.lower() for p in ("jupiter", "mercury", "terrestrial", "gas giant")))

    def test_02_monthly_expense_tracker_xlsx(self):
        """2. 'Make an Excel monthly expense tracker with formulas and charts.'"""
        prompt = "Make an Excel monthly expense tracker with formulas and charts."
        res = process_request(self.test_user, prompt)
        self.assertIsNotNone(res)
        self.assertTrue("[EXCEL WORKBOOK — XLSX]" in res or "XLSX" in res)
        self.assertTrue("Expense" in res or "Tracker" in res)

        # Inspect generated workbook
        xlsx_files = [f for f in self.gen_dir.glob("*.xlsx") if "expense" in f.name.lower() or "tracker" in f.name.lower()]
        self.assertGreaterEqual(len(xlsx_files), 1, "Expense tracker XLSX file was not found")
        wb_path = xlsx_files[0]

        wb = openpyxl.load_workbook(str(wb_path), data_only=False)
        ws = wb.active

        # Verify active formulas
        formula_cells = [cell.value for row in ws.iter_rows() for cell in row if isinstance(cell.value, str) and cell.value.startswith("=")]
        self.assertGreaterEqual(len(formula_cells), 5, f"Expected active formulas, got {formula_cells}")
        self.assertTrue(any("SUM" in f.upper() for f in formula_cells), "Expected SUM formula in expense tracker")

        # Verify chart
        self.assertGreaterEqual(len(ws._charts), 1, "Expected embedded chart in expense tracker")

    def test_03_cybersecurity_word_docx(self):
        """3. 'Generate a 4-page Word report about cybersecurity.'"""
        prompt = "Generate a 4-page Word report about cybersecurity."
        res = process_request(self.test_user, prompt)
        self.assertIsNotNone(res)
        self.assertTrue("[WORD DOCUMENT — DOCX]" in res or "DOCX" in res)
        self.assertIn("Cybersecurity", res)

        # Inspect generated DOCX
        docx_files = [f for f in self.gen_dir.glob("*.docx") if "cybersecurity" in f.name.lower()]
        self.assertGreaterEqual(len(docx_files), 1, "Cybersecurity DOCX file was not found")
        doc_path = docx_files[0]

        doc = DocxDocument(str(doc_path))
        self.assertGreaterEqual(len(doc.paragraphs), 15, "Expected comprehensive paragraph coverage")
        self.assertGreaterEqual(len(doc.tables), 2, "Expected styled data tables")

        # Check content
        content = read_docx_content(doc_path)
        full_text = content["full_text"].lower()
        self.assertIn("zero trust", full_text)
        self.assertTrue("nist" in full_text or "mitre" in full_text)

    def test_04_bermuda_triangle_pdf(self):
        """4. 'Create a 2-page PDF about the Bermuda Triangle.'"""
        prompt = "Create a 2-page PDF about the Bermuda Triangle."
        res = process_request(self.test_user, prompt)
        self.assertIsNotNone(res)
        self.assertIn("bermuda_triangle", res.lower())

        # Inspect generated PDF
        pdf_files = [f for f in self.gen_dir.glob("*.pdf") if "bermuda" in f.name.lower()]
        self.assertGreaterEqual(len(pdf_files), 1, "Bermuda Triangle PDF was not found")
        pdf_path = pdf_files[0]

        reader = PdfReader(str(pdf_path))
        self.assertGreaterEqual(len(reader.pages), 2, f"Expected at least 2 pages, got {len(reader.pages)}")

    def test_05_machine_learning_pptx(self):
        """5. 'Make a 7-slide PPT explaining machine learning with diagrams.'"""
        prompt = "Make a 7-slide PPT explaining machine learning with diagrams."
        res = process_request(self.test_user, prompt)
        self.assertIsNotNone(res)
        self.assertIn("Machine Learning", res)

        # Inspect generated PPTX
        pptx_files = [f for f in self.gen_dir.glob("*.pptx") if "machine_learning" in f.name.lower() or "ml" in f.name.lower()]
        self.assertGreaterEqual(len(pptx_files), 1, "ML PPTX file was not found")
        deck_path = pptx_files[0]

        prs = Presentation(str(deck_path))
        self.assertGreaterEqual(len(prs.slides), 7, f"Expected at least 7 slides, got {len(prs.slides)}")

    def test_06_employee_attendance_sheet_xlsx(self):
        """6. 'Create an Excel employee attendance sheet.'"""
        prompt = "Create an Excel employee attendance sheet."
        res = process_request(self.test_user, prompt)
        self.assertIsNotNone(res)
        self.assertIn("Attendance", res)

        # Inspect generated workbook
        xlsx_files = [f for f in self.gen_dir.glob("*.xlsx") if "attendance" in f.name.lower()]
        self.assertGreaterEqual(len(xlsx_files), 1, "Attendance sheet XLSX file was not found")
        wb_path = xlsx_files[0]

        wb = openpyxl.load_workbook(str(wb_path), data_only=False)
        ws = wb.active

        # Check headers
        headers = [ws.cell(row=4, column=c).value for c in range(1, 11)]
        self.assertTrue(any("Employee" in str(h) for h in headers if h))
        self.assertTrue(any("Attendance" in str(h) for h in headers if h))

        # Check formulas
        formulas = [cell.value for row in ws.iter_rows() for cell in row if isinstance(cell.value, str) and cell.value.startswith("=")]
        self.assertGreaterEqual(len(formulas), 5, "Expected active formulas in attendance sheet")

    def test_07_renewable_energy_word_docx(self):
        """7. 'Prepare a professional Word project proposal about renewable energy.'"""
        prompt = "Prepare a professional Word project proposal about renewable energy."
        res = process_request(self.test_user, prompt)
        self.assertIsNotNone(res)
        self.assertIn("Renewable Energy", res)

        # Inspect generated DOCX
        docx_files = [f for f in self.gen_dir.glob("*.docx") if "renewable" in f.name.lower() or "energy" in f.name.lower()]
        self.assertGreaterEqual(len(docx_files), 1, "Renewable Energy DOCX was not found")
        doc_path = docx_files[0]

        content = read_docx_content(doc_path)
        full_text = content["full_text"].lower()
        self.assertIn("solar", full_text)
        self.assertIn("bess", full_text)
        self.assertTrue("lcoe" in full_text or "levelized cost" in full_text)

    def test_08_wildlife_conservation_pptx_with_email(self):
        """8. 'Create a PPT about wildlife conservation and email it to my Gmail.'"""
        prompt = "Create a PPT about wildlife conservation and email it to my Gmail."
        res = process_request(self.test_user, prompt)
        self.assertIsNotNone(res)
        self.assertIn("Wildlife Conservation", res)
        # Verify email was dispatched in Safe Mock Mode
        self.assertIn("mjeeveshsankar@gmail.com", res)
        self.assertTrue("SIMULATED" in res or "ACTUALLY_SENT" in res)

        # Inspect generated PPTX
        pptx_files = [f for f in self.gen_dir.glob("*.pptx") if "wildlife" in f.name.lower()]
        self.assertGreaterEqual(len(pptx_files), 1, "Wildlife conservation PPTX was not found")
        deck_path = pptx_files[0]

        prs = Presentation(str(deck_path))
        self.assertGreaterEqual(len(prs.slides), 6, f"Expected at least 6 slides, got {len(prs.slides)}")

    def test_09_negative_email_constraint_honored(self):
        """9. Negative email instruction handling ('don't email')."""
        prompt = "Create a 6-slide PPT about Quantum Computing but don't email it."
        res = process_request(self.test_user, prompt)
        self.assertIsNotNone(res)
        self.assertIn("LOCAL_VERIFIED", res)
        self.assertIn("suppressed", res.lower())

    def test_10_arbitrary_unseen_domain_generation(self):
        """10. Arbitrary unseen domain generation."""
        prompt = "Generate a 3-page Word report on Deep Sea Hydrothermal Vents."
        res = process_request(self.test_user, prompt)
        self.assertIsNotNone(res)
        self.assertIn("Deep Sea Hydrothermal Vents", res)

        docx_files = [f for f in self.gen_dir.glob("*.docx") if "hydrothermal" in f.name.lower()]
        self.assertGreaterEqual(len(docx_files), 1, "Hydrothermal vents DOCX was not found")
        doc_path = docx_files[0]

        content = read_docx_content(doc_path)
        self.assertGreaterEqual(len(content["tables"]), 1)
        self.assertIn("hydrothermal", content["full_text"].lower())

    def test_11_rapid_consecutive_requests_isolation(self):
        """11. Rapid consecutive requests across formats."""
        p_ppt = "Create a 6-slide PPT about Astrophysics."
        p_xls = "Make an Excel marketing campaign performance tracker."
        p_doc = "Generate a 2-page Word report on Quantum Cryptography."

        res_ppt = process_request(self.test_user, p_ppt)
        res_xls = process_request(self.test_user, p_xls)
        res_doc = process_request(self.test_user, p_doc)

        self.assertIn("Astrophysics", res_ppt)
        self.assertTrue("Marketing" in res_xls or "Campaign" in res_xls)
        self.assertIn("Quantum Cryptography", res_doc)


if __name__ == "__main__":
    unittest.main()


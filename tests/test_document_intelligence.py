"""OMNIACT vNext Milestone 2 Test Suite.

Exhaustively verifies:
1. Secure multipart file upload & validation (extensions, size limit, path traversal defense).
2. Multi-format document reader & analyzer (PDF, DOCX, PPTX, XLSX, CSV, images, comparison).
3. PowerPoint generation & verification (16:9 widescreen, native charts, tables, roadmaps).
4. Advanced Excel generation & formula calculation (multi-sheet, formulas, number formats, charts).
5. Local dense-vector RAG (fastembed, chunking, cosine similarity, grounded citations, SHA-256 deduplication).
6. Project knowledge workspaces & scoped query isolation.
7. Multi-attachment email packaging & MIME verification.
8. Agent tools execution & grounded workflows.
9. Localhost security & origin enforcement on new routes.
"""
from __future__ import annotations

import base64
import email
import io
import json
import os
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

import document_engine
import ecosystem_google
import knowledge_projects
import office_excel
import office_powerpoint
import rag_engine
import security_core
from agent_extensions import get_extra_tools
from api import app
from ecosystem_documents import user_workspace


class TestDocumentIntelligenceMilestone2(unittest.TestCase):
    def setUp(self):
        self.user_id = os.getenv("TASKPILOT_PRIVILEGED_USER", "local-demo")
        self.token = security_core.ACTIVE_SESSION_TOKEN
        self.client = TestClient(app)
        self.auth_headers = {
            "Host": "localhost",
            "X-Omniact-Session": self.token,
            "Origin": "http://localhost:3000",
        }
        self.ws = user_workspace(self.user_id).resolve()
        rag_engine.init_rag_db()

    # -----------------------------------------------------------------------
    # 1. Secure File Upload & Validation
    # -----------------------------------------------------------------------
    def test_file_upload_success_and_indexing(self):
        csv_bytes = b"Product,Units,Revenue\nWidget A,120,2400\nWidget B,85,1700\nWidget C,210,4200\n"
        files = [("files", ("upload_products_test.csv", io.BytesIO(csv_bytes), "text/csv"))]
        # Clean up if exists from previous test
        target_f = self.ws / "uploads" / "upload_products_test.csv"
        target_f.unlink(missing_ok=True)

        resp = self.client.post("/api/files/upload", files=files, headers=self.auth_headers)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["count"], 1)
        uploaded = data["uploaded"][0]
        self.assertEqual(uploaded["name"], "upload_products_test.csv")
        self.assertEqual(uploaded["extension"], ".csv")
        self.assertTrue(uploaded["indexed"])

    def test_file_upload_rejects_unsupported_extensions(self):
        bad_bytes = b"#!/bin/bash\necho 'malicious script'"
        files = [("files", ("script.sh", io.BytesIO(bad_bytes), "text/x-sh"))]
        resp = self.client.post("/api/files/upload", files=files, headers=self.auth_headers)
        self.assertEqual(resp.status_code, 400)
        self.assertIn("Unsupported file format", resp.json()["detail"])

    def test_file_upload_sanitizes_path_traversal(self):
        txt_bytes = b"Test secret content"
        files = [("files", ("../../../../traversal_test.txt", io.BytesIO(txt_bytes), "text/plain"))]
        resp = self.client.post("/api/files/upload", files=files, headers=self.auth_headers)
        self.assertEqual(resp.status_code, 200)
        uploaded = resp.json()["uploaded"][0]
        self.assertNotIn("..", uploaded["relative_path"])
        self.assertTrue(uploaded["relative_path"].startswith("uploads/"))
        self.assertTrue((self.ws / uploaded["relative_path"]).is_file())

    # -----------------------------------------------------------------------
    # 2. Multi-Format Document Reader
    # -----------------------------------------------------------------------
    def test_multi_format_document_reading(self):
        csv_file = self.ws / "test_sample.csv"
        csv_file.write_text("Quarter,Revenue,Profit\nQ1,50000,12000\nQ2,65000,16000\nQ3,72000,19500\n", encoding="utf-8")
        csv_res = document_engine.read_csv_content(csv_file)
        self.assertEqual(csv_res["total_rows"], 3)
        self.assertEqual(csv_res["headers"], ["Quarter", "Revenue", "Profit"])

        summary_info = document_engine.summarize_document(csv_file)
        self.assertEqual(summary_info["type"], "csv")
        self.assertIn("Quarter", summary_info["summary"])

        csv_file_v2 = self.ws / "test_sample_v2.csv"
        csv_file_v2.write_text("Quarter,Revenue,Profit\nQ1,50000,12000\nQ2,68000,17000\nQ3,72000,19500\nQ4,85000,22000\n", encoding="utf-8")
        diff_res = document_engine.compare_documents(csv_file, csv_file_v2)
        self.assertTrue(diff_res["has_differences"])
        self.assertGreater(diff_res["total_differences"], 0)

    # -----------------------------------------------------------------------
    # 3. PowerPoint Generation Engine
    # -----------------------------------------------------------------------
    def test_powerpoint_generation_and_verification(self):
        out_path = self.ws / "generated" / "unit_test_deck.pptx"
        slides = [
            {
                "layout": "title_content",
                "title": "Executive Summary",
                "content": ["Rapid revenue expansion across Q3", "Zero customer churn on enterprise plans", "Operating efficiency increased by 34%"],
                "notes": "Emphasize efficiency gains during board presentation.",
            },
            {
                "layout": "two_column",
                "title": "Legacy vs Modern Architecture",
                "left_title": "Legacy System",
                "left_content": ["Monolithic architecture", "Slow releases"],
                "right_title": "Modern OMNIACT",
                "right_content": ["Autonomous agent workflows", "Immediate responsiveness"],
            },
            {
                "layout": "table",
                "title": "Key Metrics",
                "headers": ["Metric", "Target", "Actual", "Status"],
                "rows": [["CAC", "$450", "$380", "Beat"], ["LTV", "$3,200", "$4,100", "Beat"]],
            },
            {
                "layout": "chart",
                "title": "Quarterly Expansion",
                "categories": ["Q1", "Q2", "Q3", "Q4"],
                "series": [("Revenue", [10, 20, 35, 50]), ("Profit", [3, 7, 12, 18])],
            },
            {
                "layout": "roadmap",
                "title": "2026 Product Milestones",
                "milestones": [
                    {"phase": "M1", "title": "Security & Scheduler", "desc": "Local API auth and persistent cron"},
                    {"phase": "M2", "title": "Document Intelligence", "desc": "Office generation and vector RAG"},
                ],
            },
        ]

        res = office_powerpoint.create_presentation(
            output_path=str(out_path),
            title="Strategic Briefing 2026",
            subtitle="Autonomous Intelligence Beyond Answers",
            slides=slides,
        )

        self.assertTrue(res["verified"])
        self.assertEqual(res["slide_count"], 6)
        self.assertTrue(out_path.is_file())
        self.assertGreater(out_path.stat().st_size, 30_000)

        extracted = document_engine.read_pptx_content(out_path)
        self.assertEqual(extracted["slide_count"], 6)
        self.assertIn("Executive Summary", extracted["full_text"])

    # -----------------------------------------------------------------------
    # 4. Excel Generation Engine
    # -----------------------------------------------------------------------
    def test_excel_generation_formulas_and_verification(self):
        out_path = self.ws / "generated" / "unit_test_financials.xlsx"
        sheets = [
            {
                "title": "Income Statement",
                "headers": ["Line Item", "2024 Actual", "2025 Actual", "2026 Target"],
                "rows": [
                    ["Gross Revenue", 1200000, 1850000, 2600000],
                    ["Cost of Goods Sold", 450000, 680000, 910000],
                    ["Gross Profit", "=B5-B6", "=C5-C6", "=D5-D6"],
                ],
                "formats": {"B": "$#,##0", "C": "$#,##0", "D": "$#,##0"},
            },
            {
                "title": "Headcount Plan",
                "headers": ["Department", "Current", "Planned Additions", "Total Year End"],
                "rows": [
                    ["Engineering", 18, 12, "=B5+C5"],
                    ["Product & Design", 6, 4, "=B6+C6"],
                    ["Total", "=SUM(B5:B6)", "=SUM(C5:C6)", "=SUM(D5:D6)"],
                ],
            },
        ]

        res = office_excel.create_spreadsheet(
            output_path=str(out_path),
            title="Corporate Financial Plan",
            sheets=sheets,
        )

        self.assertTrue(res["verified"])
        self.assertEqual(res["sheet_count"], 2)
        self.assertTrue(out_path.is_file())
        self.assertGreater(out_path.stat().st_size, 5_000)

        import openpyxl
        wb = openpyxl.load_workbook(str(out_path), data_only=False)
        self.assertEqual(wb.sheetnames, ["Income Statement", "Headcount Plan"])
        sheet1 = wb["Income Statement"]
        self.assertEqual(sheet1["B7"].value, "=B5-B6")

        # CSV to Excel Dashboard generator
        csv_file = self.ws / "test_data.csv"
        csv_file.write_text("Region,Sales,Profit\nNorth,100,20\nSouth,150,35\nEast,120,25\nWest,200,50\n", encoding="utf-8")
        dash_out = self.ws / "generated" / "unit_test_dashboard.xlsx"
        dash_res = office_excel.csv_to_excel_dashboard(str(csv_file), str(dash_out), title="Sales Analytics")
        self.assertTrue(dash_res["verified"])
        self.assertEqual(dash_res["sheet_count"], 2)

    # -----------------------------------------------------------------------
    # 5. Local Vector RAG Engine
    # -----------------------------------------------------------------------
    def test_local_vector_rag_ingest_and_grounded_citations(self):
        test_doc = self.ws / "knowledge_memo.txt"
        test_doc.write_text(
            "Project OMNIACT Milestone 2 delivers enterprise document intelligence.\n"
            "The system includes local fastembed vector embeddings using BAAI bge-small-en-v1.5.\n"
            "Widescreen 16:9 presentations and native Excel formulas are fully supported.\n"
            "All processes run entirely locally on CPU with zero cloud inference dependencies.\n",
            encoding="utf-8",
        )

        rel_path = "knowledge_memo.txt"
        ingest_res = rag_engine.ingest_document(self.user_id, rel_path, force_reindex=True)
        self.assertTrue(ingest_res["ok"])
        self.assertGreater(ingest_res["chunks_count"], 0)

        dedup_res = rag_engine.ingest_document(self.user_id, rel_path)
        self.assertTrue(dedup_res["ok"])
        self.assertEqual(dedup_res.get("status"), "cached")

        rag_query = "What local model is used for vector embeddings?"
        answer_res = rag_engine.answer_with_grounded_rag(self.user_id, rag_query, top_k=2)
        self.assertTrue(answer_res["grounded"])
        self.assertGreater(len(answer_res["citations"]), 0)
        top_citation = answer_res["citations"][0]
        self.assertEqual(top_citation["source_file"], "knowledge_memo.txt")
        self.assertIn("fastembed", top_citation["text"].lower())

    # -----------------------------------------------------------------------
    # 6. Project Knowledge Workspaces & Isolation
    # -----------------------------------------------------------------------
    def test_project_knowledge_workspaces_and_isolation(self):
        proj = knowledge_projects.create_project(self.user_id, "Q4 Product Strategy", "Roadmaps and executive decks")
        proj_id = proj["id"]
        self.assertTrue(proj_id.startswith("proj_"))

        proj_doc = self.ws / "project_doc.txt"
        proj_doc.write_text(
            "Confidential Project Alpha: Launch date is set for December 15.\n"
            "Target revenue for Project Alpha is 5 million dollars.\n",
            encoding="utf-8",
        )
        ingest_res = rag_engine.ingest_document(self.user_id, "project_doc.txt", project_id=proj_id, force_reindex=True)
        self.assertTrue(ingest_res["ok"])

        details = knowledge_projects.get_project_details(self.user_id, proj_id)
        self.assertIsNotNone(details)
        self.assertEqual(details["document_count"], 1)

        proj_answer = rag_engine.answer_with_grounded_rag(self.user_id, "What is the launch date for Alpha?", project_id=proj_id)
        self.assertTrue(proj_answer["grounded"])
        self.assertEqual(proj_answer["citations"][0]["source_file"], "project_doc.txt")

        del_ok = knowledge_projects.delete_project(self.user_id, proj_id)
        self.assertTrue(del_ok)
        self.assertIsNone(knowledge_projects.get_project_details(self.user_id, proj_id))

    # -----------------------------------------------------------------------
    # 7. Multi-Attachment Email Delivery
    # -----------------------------------------------------------------------
    def test_multi_attachment_email_packaging(self):
        pdf_file = self.ws / "generated" / "attach_test.pdf"
        pdf_file.parent.mkdir(parents=True, exist_ok=True)
        pdf_file.write_bytes(b"%PDF-1.4 header test content %%EOF")
        csv_file = self.ws / "generated" / "attach_test.csv"
        csv_file.write_text("A,B,C\n1,2,3\n", encoding="utf-8")

        # Test single attachment
        raw_b64 = ecosystem_google.email_message("recipient@example.com", "Test Subject", "Test Body", attachment_path=pdf_file)
        self.assertIsInstance(raw_b64, str)
        msg_bytes = base64.urlsafe_b64decode(raw_b64)
        msg = email.message_from_bytes(msg_bytes)
        self.assertEqual(msg["to"], "recipient@example.com")
        self.assertTrue(msg.is_multipart())

        # Test multiple attachments list
        raw_multi_b64 = ecosystem_google.email_message(
            "recipient@example.com",
            "Multi-Attachment Deliverable",
            "Please find both attachments enclosed.",
            attachment_path=[pdf_file, csv_file],
        )
        msg_multi_bytes = base64.urlsafe_b64decode(raw_multi_b64)
        msg_multi = email.message_from_bytes(msg_multi_bytes)
        attachments_found = [part.get_filename() for part in msg_multi.walk() if part.get_filename()]
        self.assertIn("attach_test.pdf", attachments_found)
        self.assertIn("attach_test.csv", attachments_found)

    # -----------------------------------------------------------------------
    # 8. Agent Tools Execution
    # -----------------------------------------------------------------------
    def test_agent_tools_execution(self):
        tools = {t.name: t for t in get_extra_tools(self.user_id)}
        self.assertIn("create_presentation_pptx", tools)
        self.assertIn("create_spreadsheet_xlsx", tools)
        self.assertIn("read_presentation_pptx", tools)
        self.assertIn("read_spreadsheet_xlsx", tools)
        self.assertIn("search_knowledge_rag", tools)
        self.assertIn("list_knowledge_projects", tools)
        self.assertIn("compare_workspace_documents", tools)

        # 1. Test create_presentation_pptx tool
        slides_json = json.dumps([
            {"layout": "title_content", "title": "Tool Generated Slide", "content": ["Point A", "Point B"]}
        ])
        pptx_tool_res = json.loads(tools["create_presentation_pptx"].invoke({
            "title": "Tool Briefing",
            "subtitle": "Generated via LangChain Tool",
            "slides_json": slides_json,
            "output_filename": "tool_deck.pptx",
        }))
        self.assertTrue(pptx_tool_res["ok"])
        self.assertTrue(pptx_tool_res["verified"])

        # 2. Test read_presentation_pptx tool
        read_pptx_res = json.loads(tools["read_presentation_pptx"].invoke({"path": "generated/tool_deck.pptx"}))
        self.assertTrue(read_pptx_res["ok"])
        self.assertEqual(read_pptx_res["slide_count"], 2)

        # 3. Test create_spreadsheet_xlsx tool
        sheets_json = json.dumps([
            {"title": "Summary", "headers": ["Dept", "Budget"], "rows": [["IT", 50000], ["HR", 30000], ["Total", "=SUM(B5:B6)"]]}
        ])
        xlsx_tool_res = json.loads(tools["create_spreadsheet_xlsx"].invoke({
            "title": "Budget Report",
            "sheets_json": sheets_json,
            "output_filename": "tool_budget.xlsx",
        }))
        self.assertTrue(xlsx_tool_res["ok"])
        self.assertTrue(xlsx_tool_res["verified"])

        # 4. Test list_knowledge_projects tool
        proj_list_res = json.loads(tools["list_knowledge_projects"].invoke({}))
        self.assertTrue(proj_list_res["ok"])
        self.assertIsInstance(proj_list_res["projects"], list)

    # -----------------------------------------------------------------------
    # 9. API Previews & Security Enforcement
    # -----------------------------------------------------------------------
    def test_api_previews_and_security(self):
        # Create deck and budget fixtures directly to test preview
        out_deck = self.ws / "generated" / "preview_deck.pptx"
        office_powerpoint.create_presentation(output_path=out_deck, title="Preview Test", slides=[{"title": "Slide 1", "content": ["Info"]}])
        out_budget = self.ws / "generated" / "preview_budget.xlsx"
        office_excel.create_spreadsheet(output_path=out_budget, title="Preview Budget", sheets=[{"title": "S1", "headers": ["A"], "rows": [["1"]]}])

        # 1. Preview generated PPTX
        preview_pptx = self.client.get("/api/files/preview?path=generated/preview_deck.pptx", headers=self.auth_headers)
        self.assertEqual(preview_pptx.status_code, 200)
        self.assertEqual(preview_pptx.json()["type"], "pptx")
        self.assertGreater(len(preview_pptx.json()["slides"]), 0)

        # 2. Preview generated XLSX
        preview_xlsx = self.client.get("/api/files/preview?path=generated/preview_budget.xlsx", headers=self.auth_headers)
        self.assertEqual(preview_xlsx.status_code, 200)
        self.assertEqual(preview_xlsx.json()["type"], "xlsx")
        self.assertGreater(len(preview_xlsx.json()["sheets"]), 0)

        # 3. Security: Unauthorized external origin rejection
        evil_headers = {"Origin": "http://evil-attacker.com", "X-Omniact-Session": self.token}
        evil_resp = self.client.get("/api/knowledge/projects", headers=evil_headers)
        self.assertEqual(evil_resp.status_code, 403)

        # 4. Security: Missing token on sensitive write rejected
        unauthed_resp = self.client.post("/api/knowledge/projects", json={"name": "Attacker Project"}, headers={"Origin": "http://localhost:3000"})
        self.assertEqual(unauthed_resp.status_code, 401)


if __name__ == "__main__":
    unittest.main()

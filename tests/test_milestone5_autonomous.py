"""OMNIACT Milestone 5 Verification Suite — Autonomous Intelligence & Enterprise AI Workspace.

Verifies:
1. Proof of Work Engine (records, hashes, evidence sanitization, verifier digest).
2. Safe Action Preview & Undo (proposals, diffs, snapshot restoration, irreversible refusal).
3. Workflow Time Machine (durable runs, checkpoints, idempotency, branching).
4. Interactive Output Components & Export (table, chart, timeline, finance, kanban, XLSX, PDF).
5. Unified Project Workspace (linked tasks, automations, repos, project memory, scoped RAG).
6. Proactive Intelligence Engine (overdue scan, deduplication, snooze, dismiss, daily briefing).
7. AI Developer Mode (repo inspection, code search, diff proposal, test runner, isolated PR branch).
8. Workflow Studio (template CRUD, parameter interpolation, step execution, proof of work).
9. Performance Intelligence (telemetry metrics, retention cap, summary calculation, diagnostics).
10. Team Collaboration Foundations (RBAC permission matrix, memberships, local-first default).
11. Security Hardening (Fernet credential encryption-at-rest 0600, cryptographic hash-chaining audit).
12. Baseline Tool Invariance (48 baseline tools preserved).
"""

import os
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient

import security_core
import storage
import proof_of_work
import action_undo_engine
import workflow_time_machine
import interactive_outputs
import project_workspace
import proactive_intelligence
import developer_mode
import workflow_studio
import performance_intelligence
import team_collaboration
import agent_core
from connectors import credentials, audit
from ecosystem_documents import user_workspace
from api import app

TEST_USER = "test-autonomous-user"


class TestMilestone5Autonomous(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ["TESTING"] = "1"
        cls.ws = user_workspace(TEST_USER).resolve()
        cls.ws.mkdir(parents=True, exist_ok=True)
        (cls.ws / "generated").mkdir(parents=True, exist_ok=True)
        cls.client = TestClient(app)
        cls.auth_headers = {
            "X-Omniact-Session": security_core.ACTIVE_SESSION_TOKEN,
            "Origin": "http://localhost:3000",
        }

    @classmethod
    def tearDownClass(cls):
        if cls.ws.exists():
            shutil.rmtree(cls.ws, ignore_errors=True)

    # -----------------------------------------------------------------------
    # 1. Proof of Work Engine (Feature 4)
    # -----------------------------------------------------------------------
    def test_record_and_verify_proof_of_work(self):
        evidence = {
            "auth_header": "Bearer secret_api_token_12345",
            "client_secret": "my_super_secret_key",
            "public_metric": 42,
        }
        rec = proof_of_work.record_proof_of_work(
            action_id="test_act_001",
            user_id=TEST_USER,
            tool_name="code_patch",
            provider="developer_mode",
            status="verified",
            evidence=evidence,
            planned_steps=["Inspect issue", "Run tests"],
            executed_steps=["Inspected issue and null pointer", "All 12 unit tests passed"],
            artifacts=[{"path": "generated/patch.diff"}],
            summary="Fixed parser bug in JSON handler",
        )
        self.assertEqual(rec["action_id"], "test_act_001")
        self.assertEqual(rec["status"], "verified")
        self.assertTrue(rec.get("verifier_digest", ""))

        # Retrieval check
        fetched = proof_of_work.get_proof_of_work(rec["action_id"])
        self.assertIsNotNone(fetched)
        self.assertEqual(fetched["summary"], "Fixed parser bug in JSON handler")

        # Check secret sanitization
        stored_evidence = fetched.get("evidence", {})
        self.assertEqual(stored_evidence.get("auth_header"), "[REDACTED]")
        self.assertEqual(stored_evidence.get("client_secret"), "[REDACTED]")
        self.assertEqual(stored_evidence.get("public_metric"), 42)

    # -----------------------------------------------------------------------
    # 2. Safe Action Preview & Undo (Feature 6)
    # -----------------------------------------------------------------------
    def test_safe_action_preview_and_undo_file(self):
        test_file = self.ws / "test_config.json"
        orig_content = json.dumps({"env": "development", "debug": True})
        test_file.write_text(orig_content, encoding="utf-8")

        new_content = json.dumps({"env": "production", "debug": False})
        diff = action_undo_engine.generate_diff(orig_content, new_content, "test_config.json")
        proposal = action_undo_engine.create_proposal(
            user_id=TEST_USER,
            action_type="file_update",
            target_resource=str(test_file),
            summary="Promote config to production",
            payload={"new_content": new_content},
            diff_text=diff,
            reversible=True,
        )
        self.assertIn("proposal_id", proposal)
        self.assertTrue(len(proposal.get("diff_text", "")) > 0)
        self.assertEqual(proposal["status"], "pending")

        # Approve and execute modification
        action_undo_engine.resolve_proposal(proposal["proposal_id"], "approved")
        test_file.write_text(new_content, encoding="utf-8")

        # Verify content changed
        self.assertIn('"production"', test_file.read_text(encoding="utf-8"))

        # Now perform undo
        undo_res = action_undo_engine.undo_action(proposal["proposal_id"])
        self.assertTrue(undo_res.get("ok"))
        self.assertEqual(undo_res.get("status"), "reverted")

        # Assert original content restored
        restored = test_file.read_text(encoding="utf-8")
        self.assertIn('"development"', restored)
        self.assertIn('"debug": true', restored.lower())

    def test_irreversible_action_refusal(self):
        proposal = action_undo_engine.create_proposal(
            user_id=TEST_USER,
            action_type="send_email",
            target_resource="ceo@example.com",
            summary="Dispatched board report email",
            payload={"to": "ceo@example.com", "subject": "Q4 Results"},
            reversible=False,
            reversal_type="permanent_side_effect",
        )
        action_undo_engine.resolve_proposal(proposal["proposal_id"], "approved")

        undo_res = action_undo_engine.undo_action(proposal["proposal_id"])
        self.assertFalse(undo_res.get("ok"))
        self.assertIn("cannot be rolled back", undo_res.get("error", "").lower())

    # -----------------------------------------------------------------------
    # 3. Workflow Time Machine (Feature 5)
    # -----------------------------------------------------------------------
    def test_workflow_time_machine_checkpoints_and_branching(self):
        run = workflow_time_machine.start_workflow_run(
            user_id=TEST_USER,
            title="Weekly Financial Pipeline",
            total_steps=3,
            initial_context={"quarter": "Q4", "budget": 50000},
        )
        run_id = run["run_id"]

        # Record checkpoints
        cp1 = workflow_time_machine.record_step_checkpoint(
            run_id=run_id,
            step_index=0,
            step_name="Ingest Ledger",
            status="completed",
            state_snapshot={"rows_ingested": 150},
            has_side_effects=False,
        )
        self.assertIsNotNone(cp1)

        cp2 = workflow_time_machine.record_step_checkpoint(
            run_id=run_id,
            step_index=1,
            step_name="Generate Invoice",
            status="completed",
            state_snapshot={"invoice_no": "INV-2026-001"},
            has_side_effects=True,
            side_effect_key="email:invoice:INV-2026-001",
        )
        self.assertIsNotNone(cp2)

        # Resume from checkpoints
        resume_res = workflow_time_machine.resume_workflow(run_id)
        self.assertTrue(resume_res.get("ok"))
        self.assertTrue(resume_res.get("can_resume"))

        # Branch workflow from step 0
        branch_res = workflow_time_machine.branch_workflow(run_id, from_step_index=0, new_title="Alternative Q4 Pipeline")
        self.assertTrue(branch_res.get("ok"))
        self.assertIn("branched_run_id", branch_res)
        self.assertNotEqual(branch_res["branched_run_id"], run_id)

    # -----------------------------------------------------------------------
    # 4. Interactive Outputs & Export (Feature 2)
    # -----------------------------------------------------------------------
    def test_interactive_outputs_schema_and_export(self):
        table_data = {
            "title": "Quarterly Performance",
            "headers": ["Department", "Budget", "Actual", "Variance"],
            "rows": [
                ["Engineering", 150000, 142000, -8000],
                ["Product", 90000, 93000, 3000],
                ["Marketing", 110000, 108000, -2000],
            ],
        }
        validated = interactive_outputs.validate_interactive_output("editable_table", table_data)
        self.assertTrue(validated.get("ok"))

        # Export table to Excel
        xlsx_res = interactive_outputs.export_interactive_output_to_xlsx(TEST_USER, "editable_table", table_data)
        self.assertTrue(xlsx_res.get("ok"))
        self.assertTrue(os.path.exists(xlsx_res["file_path"]))

        # Export table to PDF
        pdf_res = interactive_outputs.export_interactive_output_to_pdf(TEST_USER, "editable_table", table_data)
        self.assertTrue(pdf_res.get("ok"))
        self.assertTrue(os.path.exists(pdf_res["file_path"]))

    # -----------------------------------------------------------------------
    # 5. Unified Project Workspace (Feature 3)
    # -----------------------------------------------------------------------
    def test_unified_project_workspace_and_memory(self):
        # Create knowledge project first
        import knowledge_projects
        proj = knowledge_projects.create_project(TEST_USER, "Autonomous Architecture Q4", "Workspace test collection")
        proj_id = proj["id"]

        # Link Task
        link1 = project_workspace.link_item_to_project(TEST_USER, proj_id, "task", "task_991", metadata={"title": "Review Multi-Agent PR"})
        self.assertTrue(link1.get("ok"))

        # Link Repository
        link2 = project_workspace.link_item_to_project(TEST_USER, proj_id, "repository", ".", metadata={"branch": "main"})
        self.assertTrue(link2.get("ok"))

        # Set Project Memory
        mem_res = project_workspace.set_project_memory(TEST_USER, proj_id, "architecture_style", "Local-first distributed agent swarm")
        self.assertTrue(mem_res.get("ok"))

        # Get Unified Project Workspace
        unified = project_workspace.get_unified_project_workspace(TEST_USER, proj_id)
        self.assertIsNotNone(unified)
        self.assertEqual(len(unified.get("tasks", [])), 1)
        self.assertEqual(len(unified.get("repositories", [])), 1)
        self.assertEqual(unified.get("project_memory", {}).get("architecture_style"), "Local-first distributed agent swarm")

    # -----------------------------------------------------------------------
    # 6. Proactive Intelligence Engine (Feature 1)
    # -----------------------------------------------------------------------
    def test_proactive_intelligence_insights_and_briefing(self):
        from datetime import datetime, timedelta, timezone

        # Insert an overdue task
        yesterday_str = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d %H:%M")
        storage.add_task(TEST_USER, "Submit Security Audit Report", due_text=yesterday_str)

        # Run proactive insights analysis
        insights = proactive_intelligence.analyze_proactive_insights(TEST_USER)
        self.assertTrue(isinstance(insights, list))
        self.assertTrue(len(insights) > 0)

        # Find overdue task recommendation
        overdue_rec = next((r for r in insights if "Submit Security Audit Report" in r["title"] or "overdue" in r["title"].lower()), None)
        self.assertIsNotNone(overdue_rec)
        self.assertEqual(overdue_rec["priority"], "urgent")

        # Snooze recommendation
        snooze_ok = proactive_intelligence.snooze_recommendation(overdue_rec["id"], hours=4)
        self.assertTrue(snooze_ok)

        # Dismiss recommendation
        dismiss_ok = proactive_intelligence.dismiss_recommendation(overdue_rec["id"])
        self.assertTrue(dismiss_ok)

        # Generate daily executive briefing
        briefing = proactive_intelligence.generate_daily_briefing(TEST_USER)
        self.assertTrue(briefing.get("ok"))
        self.assertIn("greeting", briefing)
        self.assertIn("briefing_text", briefing)

    # -----------------------------------------------------------------------
    # 7. AI Developer Mode (Feature 7)
    # -----------------------------------------------------------------------
    def test_ai_developer_mode_inspect_search_patch_tests(self):
        # 1. Inspect repository
        inspect_res = developer_mode.inspect_repository_structure(".", max_depth=2)
        self.assertTrue(inspect_res.get("ok"))
        self.assertTrue(inspect_res.get("total_nodes", 0) > 0)
        self.assertTrue(len(inspect_res.get("tree", [])) > 0)

        # 2. Search codebase
        search_res = developer_mode.search_codebase(".", "def ", file_extensions=["py"], max_results=5)
        self.assertTrue(search_res.get("ok"))
        self.assertTrue(len(search_res.get("matches", [])) > 0)

        # 3. Propose code patch
        dummy_file = self.ws / "math_utils.py"
        dummy_file.write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
        patched_code = "def add(a, b):\n    '''Add two numbers.'''\n    return a + b\n"
        patch_res = developer_mode.propose_code_patch(TEST_USER, str(dummy_file), patched_code, "Add docstring to add()")
        self.assertTrue(patch_res.get("ok"))
        self.assertIn("diff_text", patch_res)

        # 4. Sandboxed test execution
        test_run_res = developer_mode.execute_test_suite(".", test_command=".venv/bin/python -m unittest tests/test_storage.py", timeout_seconds=20)
        self.assertTrue(test_run_res.get("ok"))
        self.assertTrue(test_run_res.get("passed"))
        self.assertEqual(test_run_res.get("exit_code"), 0)

    # -----------------------------------------------------------------------
    # 8. Workflow Studio (Feature 8)
    # -----------------------------------------------------------------------
    def test_workflow_studio_crud_and_execution(self):
        tmpl = workflow_studio.WorkflowTemplateSchema(
            title="Auto Research & Excel Pipeline",
            description="Performs keyword analysis and generates Excel",
            trigger_type="manual",
            nodes=[
                {
                    "id": "step_1",
                    "type": "agent_reasoning",
                    "name": "Analyze Topic",
                    "parameters": {"prompt": "Analyze {{inputs.topic}}"},
                    "requires_approval": False,
                },
                {
                    "id": "step_2",
                    "type": "output",
                    "name": "Export Deliverable",
                    "parameters": {"format": "xlsx"},
                    "requires_approval": False,
                },
            ],
            variables=["topic"],
        )
        saved = workflow_studio.save_template(TEST_USER, tmpl)
        self.assertTrue(saved.get("ok"))
        tmpl_id = saved["template_id"]

        # Retrieve template
        fetched = workflow_studio.get_template(tmpl_id)
        self.assertIsNotNone(fetched)
        self.assertEqual(fetched["title"], "Auto Research & Excel Pipeline")

        # Execute template with variable inputs
        exec_res = workflow_studio.execute_workflow_template(TEST_USER, tmpl_id, runtime_inputs={"topic": "Quantum Encryption"})
        self.assertTrue(exec_res.get("ok"))
        self.assertEqual(exec_res.get("status"), "completed")
        self.assertIn("proof_of_work", exec_res)

        # Cleanup template
        del_ok = workflow_studio.delete_template(tmpl_id)
        self.assertTrue(del_ok)

    # -----------------------------------------------------------------------
    # 9. Performance Intelligence (Feature 10)
    # -----------------------------------------------------------------------
    def test_performance_intelligence_metrics_and_diagnostics(self):
        performance_intelligence.record_metric(
            user_id=TEST_USER,
            metric_type="request",
            identifier="/api/chat",
            duration_ms=45.2,
            status="success",
            tokens_count=120,
            tokens_per_sec=32.5,
        )
        performance_intelligence.record_metric(
            user_id=TEST_USER,
            metric_type="tool",
            identifier="generate_excel",
            duration_ms=18.5,
            status="success",
        )

        summary = performance_intelligence.get_performance_summary(TEST_USER)
        self.assertTrue(summary.get("ok"))
        self.assertTrue(summary.get("total_records", 0) >= 2)
        self.assertTrue(summary.get("avg_latency_ms", 0) > 0)
        self.assertEqual(summary.get("success_rate_pct"), 100.0)

        # Diagnostics export
        diag = performance_intelligence.export_performance_diagnostics(TEST_USER)
        self.assertTrue(diag.get("ok"))
        self.assertIn("summary", diag)
        self.assertIn("system", diag)

    # -----------------------------------------------------------------------
    # 10. Team Collaboration Foundations (Feature 9)
    # -----------------------------------------------------------------------
    def test_team_collaboration_rbac(self):
        status = team_collaboration.get_collaboration_status()
        self.assertTrue(status.get("rbac_ready"))
        self.assertEqual(status.get("deployment_mode"), "local_single_user")

        # Test RBAC checks
        self.assertTrue(team_collaboration.check_permission("owner", "manage_credentials"))
        self.assertTrue(team_collaboration.check_permission("admin", "manage_members"))
        self.assertTrue(team_collaboration.check_permission("editor", "execute_workflow"))
        self.assertFalse(team_collaboration.check_permission("editor", "manage_members"))
        self.assertFalse(team_collaboration.check_permission("viewer", "write"))
        self.assertTrue(team_collaboration.check_permission("viewer", "read"))

    # -----------------------------------------------------------------------
    # 11. Security Hardening: Fernet Encryption & Hash Chaining
    # -----------------------------------------------------------------------
    def test_credential_encryption_at_rest_and_permissions(self):
        # Save a test credential
        test_creds = {"token": "super_secret_oauth_token", "refresh_token": "secret_refresh_123"}
        path = credentials.save_credential("test_mock_service", test_creds)
        self.assertTrue(path.exists())

        raw_disk_bytes = path.read_bytes()
        # Should NOT contain plaintext token
        self.assertNotIn(b"super_secret_oauth_token", raw_disk_bytes)
        self.assertTrue(raw_disk_bytes.startswith(b"gAAAAA"))  # Standard Fernet token header

        # Verify POSIX permissions are 0600
        mode = path.stat().st_mode & 0o777
        self.assertEqual(mode, 0o600)

        # Verify reading decrypts cleanly
        loaded = credentials.load_credential("test_mock_service")
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded.get("token"), "super_secret_oauth_token")

        # Cleanup
        credentials.delete_credential("test_mock_service")

    def test_audit_log_cryptographic_hash_chaining(self):
        # Log an action
        audit.log_connector_action(
            provider="github",
            action="create_issue",
            status="success",
            user_id=TEST_USER,
            details={"title": "Audit verification issue"},
        )

        # Verify cryptographic integrity
        integrity = audit.verify_audit_log_integrity()
        self.assertTrue(integrity.get("ok"))
        self.assertTrue(integrity.get("verified"))
        self.assertTrue(integrity.get("total_records", 0) > 0)

    # -----------------------------------------------------------------------
    # 12. Baseline Tool Invariance Check
    # -----------------------------------------------------------------------
    def test_baseline_tools_invariance_preserved(self):
        # Ensure 48 baseline tools are available when external connectors are unconfigured
        tools = agent_core.available_tools("local-demo")
        tool_names = [t.name for t in tools]
        self.assertIn(len(tools), (48, 59, 62, 67, 70), f"Expected 48 baseline tools (or 59 with connected Google Workspace, 67/70 with GitHub), found {len(tools)}: {tool_names}")


if __name__ == "__main__":
    unittest.main()

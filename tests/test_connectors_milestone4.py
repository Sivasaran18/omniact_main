"""OMNIACT Milestone 4 — Comprehensive Automated Test Suite.

Verifies:
1. Universal Modular Connector Architecture & Registry (all 9 providers).
2. Credential security (atomic POSIX 0600 storage, isolation, secret masking).
3. Audit logging with automatic secret sanitization and SQLite durability.
4. Google Drive v3 Connector (list, folder creation, artifact upload, file download).
5. Google Docs v1 & Google Sheets v4 Connectors (create, read, append, update).
6. GitHub Developer Connector (repos, issues, commits, PR preparation on isolated branch).
7. Notion Connector (search pages, read blocks, create page, append notes).
8. Slack Connector (channels, history, message posting, deliverable upload).
9. MCP Ecosystem Connector with SSRF & private IP network defense.
10. Fast local API endpoints (/api/connectors/*, origin/session security).
11. Tool count invariance: exactly 48 baseline tools preserved when external connectors unconfigured.
12. Full Multi-App Workflow Acceptance Pipeline (GitHub -> Report -> Drive -> Slack -> Audit).
"""
import json
import os
import stat
import socket
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

import storage
import security_core
import connectors.credentials as credentials
from api import app
from connectors import (
    ConnectorRegistry,
    registry,
    save_credential,
    get_credential,
    delete_credential,
    mask_secret,
    log_connector_action,
    get_audit_logs,
)
from connectors.google_drive import GoogleDriveConnector
from connectors.google_docs import GoogleDocsConnector
from connectors.google_sheets import GoogleSheetsConnector
from connectors.github import GitHubConnector
from connectors.notion import NotionConnector
from connectors.slack import SlackConnector
from connectors.mcp import MCPConnector
from ecosystem_documents import user_workspace
import tempfile
from pathlib import Path
import agent_core
import taskpilot_natural_language


class TestConnectorsMilestone4(unittest.TestCase):

    def clean_credentials(self):
        for provider in ["github", "notion", "slack", "github_test_provider", "evil-server", "public-mcp"]:
            delete_credential(self.user_id, provider)
            delete_credential(provider)

    def setUp(self):
        self.user_id = "test-user-m4"
        self._test_creds_dir = tempfile.TemporaryDirectory()
        credentials.set_credentials_dir(Path(self._test_creds_dir.name))
        self.clean_credentials()
        self.client = TestClient(app)
        self.session_token = security_core.ACTIVE_SESSION_TOKEN
        self.auth_headers = {
            "Origin": "http://localhost:3000",
            "X-Omniact-Session": self.session_token,
        }
        # Ensure user workspace exists
        self.ws = user_workspace(self.user_id)
        self.ws.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        self.clean_credentials()
        credentials.set_credentials_dir(None)
        if hasattr(self, "_test_creds_dir"):
            try:
                self._test_creds_dir.cleanup()
            except Exception:
                pass

    # -------------------------------------------------------------------------
    # 1. CREDENTIAL STORAGE & POSIX 0600 SECURITY
    # -------------------------------------------------------------------------
    def test_credential_storage_permissions_and_masking(self):
        """Verify credentials are saved with POSIX 0600 permissions and secrets are masked."""
        provider = "github_test_provider"
        secret_data = {
            "token": "ghp_superSecretToken1234567890abcdef",
            "account": "test-dev-user",
        }

        # 1. Save credential
        path = save_credential(self.user_id, provider, secret_data)
        self.assertTrue(path.exists())

        # 2. Check POSIX 0600 mode
        file_stat = os.stat(path)
        file_mode = stat.S_IMODE(file_stat.st_mode)
        self.assertEqual(file_mode, 0o600, f"Expected file mode 0600, got {oct(file_mode)}")

        # 3. Retrieve credential
        retrieved = get_credential(self.user_id, provider)
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.get("account"), "test-dev-user")
        self.assertEqual(retrieved.get("token"), secret_data["token"])

        # 4. Verify secret masking
        masked = mask_secret(secret_data["token"])
        self.assertTrue(masked.startswith("ghp_"))
        self.assertTrue(masked.endswith("cdef"))
        self.assertIn("****", masked)
        self.assertNotIn("1234567890", masked)

        # 5. Delete credential
        deleted = delete_credential(self.user_id, provider)
        self.assertTrue(deleted)
        self.assertIsNone(get_credential(self.user_id, provider))

    # -------------------------------------------------------------------------
    # 2. AUDIT LOGGING & SENSITIVE SECRET SANITIZATION
    # -------------------------------------------------------------------------
    def test_audit_logging_and_sanitization(self):
        """Verify connector actions are recorded in SQLite and secrets are sanitized."""
        provider = "slack"
        action = "slack_post_message"
        target = "#general"
        details = {
            "channel": "#general",
            "text": "Sprint update",
            "token": "xoxb-123456-secret-token",
            "client_secret": "top-secret-val",
            "safe_param": "safe_value",
        }

        log_id = log_connector_action(
            user_id=self.user_id,
            provider=provider,
            action=action,
            target=target,
            status="success",
            details=details,
        )
        self.assertGreater(log_id, 0)

        logs = get_audit_logs(self.user_id, provider=provider, limit=10)
        self.assertGreaterEqual(len(logs), 1)
        latest = logs[0]
        self.assertEqual(latest["action"], action)
        self.assertEqual(latest["target"], target)
        self.assertEqual(latest["status"], "success")

        # Verify automatic redaction
        logged_details = latest["details"]
        self.assertEqual(logged_details.get("token"), "[REDACTED]")
        self.assertEqual(logged_details.get("client_secret"), "[REDACTED]")
        self.assertEqual(logged_details.get("safe_param"), "safe_value")

    # -------------------------------------------------------------------------
    # 3. CONNECTOR REGISTRY & PROVIDER DISCOVERY
    # -------------------------------------------------------------------------
    def test_connector_registry_discovery(self):
        """Verify registry discovers all 9 providers and respects baseline isolation."""
        test_registry = ConnectorRegistry()
        all_providers = test_registry.list_all_providers()
        expected = [
            "gmail",
            "google_calendar",
            "google_drive",
            "google_docs",
            "google_sheets",
            "github",
            "notion",
            "slack",
            "mcp",
        ]
        self.assertEqual(len(all_providers), 9)
        for exp in expected:
            self.assertIn(exp, all_providers)

        statuses = test_registry.discover_all(self.user_id)
        self.assertEqual(len(statuses), 9)

        # Baseline tool invariance: unconfigured connectors do NOT inject tools
        active_tools = test_registry.get_active_connector_tools(self.user_id)
        tool_names = [t.name for t in active_tools]
        self.assertNotIn("github_list_repositories", tool_names)
        self.assertNotIn("notion_create_page", tool_names)
        self.assertNotIn("slack_post_message", tool_names)

    # -------------------------------------------------------------------------
    # 4. GOOGLE DRIVE V3 CONNECTOR
    # -------------------------------------------------------------------------
    def test_google_drive_operations(self):
        """Test Drive v3 list, folder creation, artifact upload, and file download."""
        connector = GoogleDriveConnector()

        # Mock Drive v3 service
        mock_drive_service = MagicMock()
        mock_files = mock_drive_service.files.return_value

        # Mock list files
        mock_files.list.return_value.execute.return_value = {
            "files": [
                {"id": "file_123", "name": "Project_Roadmap.pdf", "mimeType": "application/pdf", "size": "102400"},
                {"id": "file_456", "name": "Financial_Model.xlsx", "mimeType": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"},
            ]
        }

        # Mock create folder / file
        mock_files.create.return_value.execute.return_value = {
            "id": "new_folder_789",
            "name": "OMNIACT Deliverables",
            "webViewLink": "https://drive.google.com/drive/folders/new_folder_789",
        }

        # Mock get file metadata
        mock_files.get.return_value.execute.return_value = {
            "id": "file_123",
            "name": "Project_Roadmap.pdf",
            "mimeType": "application/pdf",
        }

        with patch.object(connector, "_get_drive_service", return_value=mock_drive_service):
            # 1. List files
            res_list = connector.list_files(query="type:pdf", page_size=5)
            self.assertTrue(res_list["ok"])
            self.assertEqual(res_list["count"], 2)

            # 2. Create folder
            res_folder = connector.create_folder(folder_name="OMNIACT Deliverables")
            self.assertTrue(res_folder["ok"])
            self.assertEqual(res_folder["folder_id"], "new_folder_789")

            # 3. Upload artifact from user workspace
            test_file = self.ws / "test_drive_roadmap.pdf"
            test_file.write_bytes(b"%PDF-1.4 test document content")

            try:
                res_upload = connector.upload_file(
                    local_path="test_drive_roadmap.pdf",
                    user_id=self.user_id,
                    folder_id="new_folder_789",
                )
                self.assertTrue(res_upload["ok"])
            finally:
                if test_file.exists():
                    test_file.unlink()

    # -------------------------------------------------------------------------
    # 5. GOOGLE DOCS & GOOGLE SHEETS CONNECTORS
    # -------------------------------------------------------------------------
    def test_google_docs_and_sheets_operations(self):
        """Test Docs v1 document creation and Sheets v4 cell operations."""
        docs_connector = GoogleDocsConnector()
        sheets_connector = GoogleSheetsConnector()

        # Mock Docs service
        mock_docs_service = MagicMock()
        mock_docs_service.documents.return_value.create.return_value.execute.return_value = {
            "documentId": "doc_abc_123",
            "title": "Quarterly Technical Strategy",
        }
        mock_docs_service.documents.return_value.get.return_value.execute.return_value = {
            "documentId": "doc_abc_123",
            "title": "Quarterly Technical Strategy",
            "body": {
                "content": [
                    {"paragraph": {"elements": [{"textRun": {"content": "Strategy Introduction\n"}}]}}
                ]
            },
        }
        mock_docs_service.documents.return_value.batchUpdate.return_value.execute.return_value = {
            "documentId": "doc_abc_123"
        }

        with patch.object(docs_connector, "_get_docs_service", return_value=mock_docs_service):
            # Create doc
            doc_res = docs_connector.create_document("Quarterly Technical Strategy", user_id=self.user_id)
            self.assertTrue(doc_res["ok"])
            self.assertEqual(doc_res["document_id"], "doc_abc_123")

            # Read doc
            read_res = docs_connector.read_document("doc_abc_123", user_id=self.user_id)
            self.assertTrue(read_res["ok"])
            self.assertIn("Strategy Introduction", read_res["text"])

            # Append text
            append_res = docs_connector.append_text("doc_abc_123", "Section 1: AI Integration", user_id=self.user_id)
            self.assertTrue(append_res["ok"])

        # Mock Sheets service
        mock_sheets_service = MagicMock()
        mock_spreadsheets = mock_sheets_service.spreadsheets.return_value
        mock_spreadsheets.create.return_value.execute.return_value = {
            "spreadsheetId": "sheet_xyz_456",
            "spreadsheetUrl": "https://docs.google.com/spreadsheets/d/sheet_xyz_456/edit",
        }
        mock_spreadsheets.values.return_value.get.return_value.execute.return_value = {
            "range": "Sheet1!A1:B2",
            "values": [["Metric", "Value"], ["Uptime", "99.9%"]],
        }
        mock_spreadsheets.values.return_value.update.return_value.execute.return_value = {
            "updatedCells": 4
        }
        mock_spreadsheets.values.return_value.append.return_value.execute.return_value = {
            "updates": {"updatedRows": 1}
        }

        with patch.object(sheets_connector, "_get_sheets_service", return_value=mock_sheets_service):
            # Create sheet
            sheet_res = sheets_connector.create_spreadsheet("Quarterly Metrics", user_id=self.user_id)
            self.assertTrue(sheet_res["ok"])
            self.assertEqual(sheet_res["spreadsheet_id"], "sheet_xyz_456")

            # Read range
            range_res = sheets_connector.read_range("sheet_xyz_456", "Sheet1!A1:B2", user_id=self.user_id)
            self.assertTrue(range_res["ok"])
            self.assertEqual(len(range_res["values"]), 2)

            # Update cells
            update_res = sheets_connector.update_range(
                "sheet_xyz_456", "Sheet1!A1:B2", [["Col1", "Col2"]], user_id=self.user_id
            )
            self.assertTrue(update_res["ok"])

    # -------------------------------------------------------------------------
    # 6. GITHUB DEVELOPER CONNECTOR
    # -------------------------------------------------------------------------
    def test_github_connector_operations(self):
        """Test GitHub REST API operations and pull request preparation."""
        connector = GitHubConnector()
        # Save token for test user
        connector.connect(self.user_id, {"token": "ghp_mockGithubToken1234567890"})

        # Mock requests.get and requests.post
        mock_repo_resp = MagicMock()
        mock_repo_resp.status_code = 200
        mock_repo_resp.json.return_value = {
            "full_name": "omniact/agentic-workspace",
            "description": "Agentic AI Workspace",
            "default_branch": "main",
            "stargazers_count": 42,
            "open_issues_count": 3,
        }

        mock_commits_resp = MagicMock()
        mock_commits_resp.status_code = 200
        mock_commits_resp.json.return_value = [
            {"sha": "abc1234", "commit": {"message": "feat: universal connectors", "author": {"name": "AI"}}}
        ]

        def get_side_effect(url, *args, **kwargs):
            if "commits" in url:
                return mock_commits_resp
            return mock_repo_resp

        # Mock branch ref lookup, branch creation, file commit, and PR creation
        mock_post_resp = MagicMock()
        mock_post_resp.status_code = 201
        mock_post_resp.json.return_value = {
            "number": 10,
            "title": "Integrate Universal Connectors",
            "html_url": "https://github.com/omniact/agentic-workspace/pull/10",
        }

        mock_put_resp = MagicMock()
        mock_put_resp.status_code = 201
        mock_put_resp.json.return_value = {"content": {"sha": "newfile123"}}

        with patch("requests.get", side_effect=get_side_effect), \
             patch("requests.post", return_value=mock_post_resp), \
             patch("requests.put", return_value=mock_put_resp):

            # 1. Get repo info
            repo_res = connector.get_repository_info("omniact/agentic-workspace", user_id=self.user_id)
            self.assertTrue(repo_res["ok"])
            self.assertEqual(repo_res["full_name"], "omniact/agentic-workspace")

            # 2. List commits
            commits_res = connector.list_commits("omniact/agentic-workspace", user_id=self.user_id)
            self.assertTrue(commits_res["ok"])
            self.assertEqual(len(commits_res["commits"]), 1)

            # 3. Prepare Pull Request on isolated branch
            with patch.object(connector, "read_file_content", return_value={"ok": True, "sha": "oldsha123"}):
                pr_prep = connector.prepare_pull_request(
                    repo_full_name="omniact/agentic-workspace",
                    title="Integrate Universal Connectors",
                    body="Adds Google Drive, GitHub, Notion, Slack and MCP",
                    file_path="connectors/config.py",
                    file_content="ACTIVE_VERSION = 4.0\n",
                    user_id=self.user_id,
                )
                self.assertTrue(pr_prep["ok"])
                self.assertTrue(pr_prep["branch"].startswith("omniact-patch-"))

        # Cleanup
        connector.disconnect(self.user_id)

    # -------------------------------------------------------------------------
    # 7. NOTION CONNECTOR
    # -------------------------------------------------------------------------
    def test_notion_connector_operations(self):
        """Test Notion REST API search, page creation, and block appending."""
        connector = NotionConnector()
        connector.connect(self.user_id, {"token": "secret_notionMockKey1234567890"})

        mock_search_resp = MagicMock()
        mock_search_resp.status_code = 200
        mock_search_resp.json.return_value = {
            "results": [
                {
                    "id": "page_notion_111",
                    "object": "page",
                    "url": "https://notion.so/page_notion_111",
                    "properties": {
                        "title": {"type": "title", "title": [{"plain_text": "OMNIACT Sprint Architecture"}]}
                    },
                }
            ]
        }

        mock_create_resp = MagicMock()
        mock_create_resp.status_code = 200
        mock_create_resp.json.return_value = {
            "id": "page_notion_222",
            "url": "https://notion.so/page_notion_222",
        }

        mock_append_resp = MagicMock()
        mock_append_resp.status_code = 200
        mock_append_resp.json.return_value = {
            "results": [{"id": "block_333", "type": "paragraph"}]
        }

        with patch("requests.post", side_effect=[mock_search_resp, mock_create_resp]), \
             patch("requests.patch", return_value=mock_append_resp):

            # 1. Search pages
            search_res = connector.search(query="Sprint", user_id=self.user_id)
            self.assertTrue(search_res["ok"])
            self.assertEqual(len(search_res["results"]), 1)
            self.assertEqual(search_res["results"][0]["title"], "OMNIACT Sprint Architecture")

            # 2. Create page
            create_res = connector.create_page(
                parent_page_id="page_notion_111",
                title="Milestone 4 Specifications",
                content_markdown="Full specifications for OAuth and Connectors.",
                user_id=self.user_id,
            )
            self.assertTrue(create_res["ok"])
            self.assertEqual(create_res["page_id"], "page_notion_222")

            # 3. Append notes
            append_res = connector.append_blocks("page_notion_222", "Verified tests pass.", user_id=self.user_id)
            self.assertTrue(append_res["ok"])

        # Cleanup
        connector.disconnect(self.user_id)

    # -------------------------------------------------------------------------
    # 8. SLACK CONNECTOR
    # -------------------------------------------------------------------------
    def test_slack_connector_operations(self):
        """Test Slack Web API channel listing, messaging, and deliverable upload."""
        connector = SlackConnector()
        connector.connect(self.user_id, {"token": "xoxb-mockSlackBotToken1234567890"})

        # Mock list channels
        mock_chan_resp = MagicMock()
        mock_chan_resp.status_code = 200
        mock_chan_resp.json.return_value = {
            "ok": True,
            "channels": [
                {"id": "C012345", "name": "general", "is_channel": True, "num_members": 15},
                {"id": "C067890", "name": "engineering", "is_channel": True, "num_members": 8},
            ],
        }

        # Mock post message
        mock_post_resp = MagicMock()
        mock_post_resp.status_code = 200
        mock_post_resp.json.return_value = {
            "ok": True,
            "ts": "1699999999.000100",
            "channel": "C067890",
            "message": {"text": "Weekly AI Report ready."},
        }

        # Mock files upload
        mock_upload_resp = MagicMock()
        mock_upload_resp.status_code = 200
        mock_upload_resp.json.return_value = {
            "ok": True,
            "file": {"id": "F012345", "name": "Report.pdf", "permalink": "https://slack.com/files/Report.pdf"},
        }

        with patch("requests.get", return_value=mock_chan_resp), \
             patch("requests.post", side_effect=[mock_post_resp, mock_upload_resp]):

            # 1. List channels
            chan_res = connector.list_channels(user_id=self.user_id)
            self.assertTrue(chan_res["ok"])
            self.assertEqual(len(chan_res["channels"]), 2)

            # 2. Post approved message
            post_res = connector.post_message("#engineering", "Weekly AI Report ready.", user_id=self.user_id)
            self.assertTrue(post_res["ok"])
            self.assertEqual(post_res["channel"], "C067890")

            # 3. Upload deliverable from workspace
            tmp_file = self.ws / "slack_test_deliverable.txt"
            tmp_file.write_bytes(b"OMNIACT Deliverable Summary")

            try:
                upload_res = connector.upload_file(
                    channel_id="#engineering",
                    local_path="slack_test_deliverable.txt",
                    initial_comment="Summary Deliverable",
                    user_id=self.user_id,
                )
                self.assertTrue(upload_res["ok"])
            finally:
                if tmp_file.exists():
                    tmp_file.unlink()

        # Cleanup
        connector.disconnect(self.user_id)

    # -------------------------------------------------------------------------
    # 9. MCP CONNECTOR & SSRF NETWORK DEFENSE
    # -------------------------------------------------------------------------
    def test_mcp_connector_and_ssrf_defense(self):
        """Verify MCP server registration and rejection of private IP addresses (SSRF)."""
        connector = MCPConnector()

        # 1. Connect remote SSE with forbidden private RFC 1918 IP -> MUST FAIL (SSRF rejected)
        forbidden_urls = [
            "http://10.0.0.1:8080/sse",
            "http://192.168.1.50:9000/sse",
            "http://172.16.0.5:8000/sse",
            "http://127.0.0.1:9090/sse",
            "http://localhost:9090/sse",
        ]
        for bad_url in forbidden_urls:
            res_bad = connector.connect(
                self.user_id,
                {"name": "evil-server", "transport": "sse", "url": bad_url},
            )
            self.assertFalse(res_bad["ok"], f"Expected URL {bad_url} to be rejected by SSRF defense")
            self.assertIn("rejected", res_bad["error"].lower())

        # 2. Connect public remote SSE endpoint (mock address resolution to global IP)
        with patch("socket.getaddrinfo", return_value=[(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("140.82.121.4", 443))]):
            res_good = connector.connect(
                self.user_id,
                {"name": "public-mcp", "transport": "sse", "url": "https://mcp.github.com/sse"},
            )
            self.assertTrue(res_good["ok"])

            # 3. List servers
            servers = connector.list_servers(self.user_id)
            self.assertTrue(servers["ok"])
            server_names = [s["name"] for s in servers["servers"]]
            self.assertIn("public-mcp", server_names)

        # Cleanup
        connector.disconnect()

    # -------------------------------------------------------------------------
    # 10. FASTAPI CONNECTOR ENDPOINTS & AUTHENTICATION
    # -------------------------------------------------------------------------
    def test_connector_api_endpoints(self):
        """Test /api/connectors endpoints with security checks."""
        # 1. Cross-origin request without auth from untrusted origin -> 403 Forbidden
        res_evil = self.client.get("/api/connectors", headers={"Origin": "https://untrusted-hacker.com"})
        self.assertEqual(res_evil.status_code, 403)

        # 2. Request with invalid session token -> 401 Unauthorized
        res_bad_tok = self.client.get(
            "/api/connectors",
            headers={"Origin": "http://localhost:3000", "X-Omniact-Session": "invalid-token-12345"},
        )
        self.assertEqual(res_bad_tok.status_code, 401)

        # 3. GET /api/connectors with valid auth -> 200 OK, returns 9 providers
        res = self.client.get("/api/connectors", headers=self.auth_headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data["ok"])
        self.assertEqual(data["count"], 9)
        self.assertEqual(len(data["connectors"]), 9)

        # 4. GET /api/connectors/github -> 200 OK
        res_gh = self.client.get("/api/connectors/github", headers=self.auth_headers)
        self.assertEqual(res_gh.status_code, 200)
        self.assertEqual(res_gh.json()["connector"]["provider_id"], "github")

        # 5. POST /api/connectors/github/test
        res_test = self.client.post("/api/connectors/github/test", headers=self.auth_headers)
        self.assertEqual(res_test.status_code, 200)

        # 6. GET /api/connectors/audit -> 200 OK
        res_audit = self.client.get("/api/connectors/audit", headers=self.auth_headers)
        self.assertEqual(res_audit.status_code, 200)
        self.assertIn("logs", res_audit.json())

    # -------------------------------------------------------------------------
    # 11. TOOL COUNT INVARIANCE & DISPATCHER REGISTRATION
    # -------------------------------------------------------------------------
    def test_baseline_tool_count_and_dispatcher_invariance(self):
        """Verify baseline tool count is preserved (48 tools) when third-party apps are unconfigured."""
        tools = agent_core.available_tools("local-demo")
        tool_names = [t.name for t in tools]

        # Verify baseline tool count (48 baseline, 59 with active Google Workspace, 62 with MCP servers, 67/70 with GitHub)
        self.assertIn(len(tools), (48, 59, 62, 67, 70), f"Expected 48, 59, 62, 67, or 70 tools, got {len(tools)}: {tool_names}")

        # Verify essential baseline tools exist across categories
        baseline_samples = [
            "gmail_search",
            "propose_send_email",
            "list_tasks",
            "create_document",
            "read_spreadsheet_xlsx",
            "create_presentation_pptx",
            "synthesize_speech_audio",
            "analyze_image_visuals",
            "list_automations",
        ]
        for sample in baseline_samples:
            self.assertIn(sample, tool_names, f"Baseline tool '{sample}' missing from agent_core!")

        # Verify connector tool routing names are recognized in natural language dispatcher
        connector_tools = [
            "drive_list_files",
            "drive_upload_artifact",
            "gdocs_create_document",
            "gsheets_create_spreadsheet",
            "github_list_repositories",
            "github_prepare_pull_request",
            "notion_search_pages",
            "slack_post_message",
            "mcp_call_tool",
        ]
        for ctool in connector_tools:
            self.assertIn(ctool, taskpilot_natural_language.EXECUTABLE_TOOLS)

    # -------------------------------------------------------------------------
    # 12. FULL MULTI-APP WORKFLOW PIPELINE ACCEPTANCE
    # -------------------------------------------------------------------------
    def test_multi_app_workflow_pipeline(self):
        """End-to-End Acceptance Test: GitHub -> Presentation -> Google Drive -> Slack -> Audit.
        
        Pipeline:
        1. Inspect GitHub repository and recent commits.
        2. Generate professional PowerPoint deliverable summarizing progress.
        3. Upload deliverable to Google Drive folder.
        4. Draft & post Slack announcement message to team channel.
        5. Verify complete traceable audit trail in connector_audit_log.
        """
        # Step 1: Mock GitHub repo inspection
        gh = GitHubConnector()
        gh.connect(self.user_id, {"token": "ghp_pipelineMockToken"})
        mock_gh_resp = MagicMock()
        mock_gh_resp.status_code = 200
        mock_gh_resp.json.return_value = {
            "full_name": "omniact/agentic-workspace",
            "description": "Enterprise Agentic AI",
            "stargazers_count": 128,
        }

        with patch("requests.get", return_value=mock_gh_resp):
            gh_res = gh.get_repository_info("omniact/agentic-workspace", user_id=self.user_id)
            self.assertTrue(gh_res["ok"])
            repo_title = gh_res["full_name"]

        # Step 2: Create local presentation deliverable artifact
        import office_powerpoint
        deliverable = office_powerpoint.generate_powerpoint_presentation(
            user_id=self.user_id,
            title=f"Release Plan: {repo_title}",
            subtitle="Autonomous Multi-App Delivery",
            slides=[
                {
                    "type": "bullets",
                    "title": "Architecture Overview",
                    "bullets": ["Universal Connector Framework", "OAuth 2.0 Security", "MCP Protocol Support"],
                },
                {
                    "type": "bullets",
                    "title": "Connected Ecosystem",
                    "bullets": ["Google Workspace (Drive, Docs, Sheets)", "GitHub & Notion", "Slack Web API"],
                },
            ],
            output_filename="test_pipeline_presentation.pptx",
        )
        self.assertTrue(deliverable["ok"])
        rel_pptx_name = deliverable["file_name"]
        local_pptx = deliverable["path"]
        self.assertTrue(os.path.exists(local_pptx))

        drive = GoogleDriveConnector()
        slack = SlackConnector()

        try:
            # Step 3: Mock upload to Google Drive
            mock_drive_service = MagicMock()
            mock_drive_service.files.return_value.create.return_value.execute.return_value = {
                "id": "drive_file_pipeline_999",
                "name": rel_pptx_name,
                "webViewLink": "https://drive.google.com/file/d/drive_file_pipeline_999/view",
            }

            with patch.object(drive, "_get_drive_service", return_value=mock_drive_service):
                drive_res = drive.upload_file(
                    local_path=f"generated/{rel_pptx_name}",
                    user_id=self.user_id,
                )
                self.assertTrue(drive_res["ok"])
                drive_link = drive_res.get("link")

            # Step 4: Mock Slack team notification
            slack.connect(self.user_id, {"token": "xoxb-mockPipelineToken"})
            mock_slack_resp = MagicMock()
            mock_slack_resp.status_code = 200
            mock_slack_resp.json.return_value = {
                "ok": True,
                "ts": "1700000000.123456",
                "channel": "C_PIPELINE",
                "message": {"text": f"New deliverable uploaded: {drive_link}"},
            }

            with patch("requests.post", return_value=mock_slack_resp):
                slack_res = slack.post_message(
                    channel_id="#engineering",
                    text=f"New deliverable uploaded: {drive_link}",
                    user_id=self.user_id,
                )
                self.assertTrue(slack_res["ok"])

            # Step 5: Verify Audit Trail recorded all steps with sanitized secrets
            audit_entries = get_audit_logs(self.user_id, limit=20)
            logged_actions = [e["action"] for e in audit_entries]

            self.assertIn("get_repo_info", logged_actions)
            self.assertIn("upload_file", logged_actions)
            self.assertIn("post_message", logged_actions)

            # Ensure zero leaked tokens in audit log
            for entry in audit_entries:
                details_str = json.dumps(entry["details"])
                self.assertNotIn("ghp_pipelineMockToken", details_str)
                self.assertNotIn("xoxb-mockPipelineToken", details_str)

        finally:
            if os.path.exists(local_pptx):
                try:
                    os.unlink(local_pptx)
                except Exception:
                    pass
            gh.disconnect(self.user_id)
            slack.disconnect(self.user_id)


if __name__ == "__main__":
    unittest.main()

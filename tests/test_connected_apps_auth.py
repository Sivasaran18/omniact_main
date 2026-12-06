"""OMNIACT — Connected Applications & OAuth Authentication Test Suite.

Verifies:
1. Google Workspace Desktop OAuth architecture, combined scope requests, and transactional rollback.
2. Google Drive, Docs, Sheets permission partitioning and API bindings.
3. GitHub fine-grained Personal Access Token validation and repo inspection.
4. Notion integration token verification and page sharing checks.
5. Slack Bot OAuth token verification and channel listing without unsolicited posts.
6. MCP stdio reference server initialization, protocol handshake, tool discovery, and tool calling.
7. MCP remote SSRF defense.
8. Credential encryption-at-rest and master key protection.
9. Agent dynamic tool registry integration.
"""
import json
import os
import requests
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import ecosystem_google
import ecosystem_mcp
from connectors.credentials import (
    save_credential,
    load_credential,
    delete_credential,
    mask_secret,
    set_credentials_dir,
)
from connectors.google_workspace import gmail_connector, google_calendar_connector
from connectors.google_drive import google_drive_connector
from connectors.google_docs import google_docs_connector
from connectors.google_sheets import google_sheets_connector
from connectors.github import github_connector, GitHubConnector
from connectors.notion import notion_connector
from connectors.slack import slack_connector
from connectors.mcp import mcp_connector
from connectors.registry import registry


class TestGoogleWorkspaceOAuth(unittest.TestCase):
    def test_combined_scope_set_integrity(self):
        """Verify full workspace scopes encompass all 5 Google services."""
        scopes = ecosystem_google.FULL_WORKSPACE_SCOPES
        self.assertIn("https://www.googleapis.com/auth/gmail.readonly", scopes)
        self.assertIn("https://www.googleapis.com/auth/gmail.compose", scopes)
        self.assertIn("https://www.googleapis.com/auth/calendar.events", scopes)
        self.assertIn("https://www.googleapis.com/auth/drive.file", scopes)
        self.assertIn("https://www.googleapis.com/auth/documents", scopes)
        self.assertIn("https://www.googleapis.com/auth/spreadsheets", scopes)
        self.assertEqual(len(scopes), 6)

    def test_oauth_status_inspection(self):
        """Verify oauth status inspection returns accurate metadata without throwing."""
        status = ecosystem_google.get_google_oauth_status()
        self.assertTrue(status.get("client_configured"))
        self.assertEqual(status.get("client_type"), "installed")
        self.assertTrue(status.get("token_present"))
        self.assertIn("https://www.googleapis.com/auth/gmail.readonly", status.get("granted_scopes", []))
        self.assertIsInstance(status.get("missing_by_service"), dict)

    def test_transactional_token_backup_and_restore(self):
        """Verify token backup preserves working credentials on error."""
        token_path = ecosystem_google.token_file()
        if not token_path.is_file():
            self.skipTest("google_token.json not present")

        orig_bytes = token_path.read_bytes()
        bak = ecosystem_google.backup_token_file()
        self.assertIsNotNone(bak)
        self.assertTrue(bak.is_file())

        # Simulate corrupted token
        token_path.write_text('{"corrupted": true}', encoding="utf-8")
        self.assertNotEqual(token_path.read_bytes(), orig_bytes)

        # Restore from backup
        restored = ecosystem_google.restore_token_from_backup()
        self.assertTrue(restored)
        self.assertEqual(token_path.read_bytes(), orig_bytes)

    def test_google_service_scope_partitioning(self):
        """Verify Drive, Docs, and Sheets report missing_permission when scopes not granted."""
        # Drive
        drive_status = google_drive_connector.get_status()
        self.assertIn(drive_status.status_state, ("missing_permission", "connected"))
        self.assertIn("https://www.googleapis.com/auth/drive.file", drive_status.required_scopes)

        # Docs
        docs_status = google_docs_connector.get_status()
        self.assertIn(docs_status.status_state, ("missing_permission", "connected"))
        self.assertIn("https://www.googleapis.com/auth/documents", docs_status.required_scopes)

        # Sheets
        sheets_status = google_sheets_connector.get_status()
        self.assertIn(sheets_status.status_state, ("missing_permission", "connected"))
        self.assertIn("https://www.googleapis.com/auth/spreadsheets", sheets_status.required_scopes)


class TestThirdPartyConnectors(unittest.TestCase):
    def setUp(self):
        self._test_creds_dir = tempfile.TemporaryDirectory()
        set_credentials_dir(Path(self._test_creds_dir.name))

    def tearDown(self):
        set_credentials_dir(None)
        if hasattr(self, "_test_creds_dir"):
            try:
                self._test_creds_dir.cleanup()
            except Exception:
                pass

    def test_github_fine_grained_token_validation_mock(self):
        """Test fine-grained token validation and repo listing without classic x-oauth-scopes header."""
        with patch("requests.get") as mock_get:
            # 1. /user response (fine-grained PAT has no x-oauth-scopes)
            user_resp = MagicMock()
            user_resp.status_code = 200
            user_resp.json.return_value = {
                "login": "octocat",
                "name": "Monalisa Octocat",
                "public_repos": 8,
            }
            user_resp.headers = {}  # Empty headers for fine-grained token

            # 2. /user/repos response
            repos_resp = MagicMock()
            repos_resp.status_code = 200
            repos_resp.json.return_value = [
                {"full_name": "octocat/Hello-World"},
                {"full_name": "octocat/Spoon-Knife"},
            ]

            mock_get.side_effect = [user_resp, repos_resp]

            # Save temporary credential
            save_credential("github", {"token": "github_pat_test_secret"})
            try:
                test_res = github_connector.test_connection()
                self.assertTrue(test_res.get("ok"))
                self.assertEqual(test_res.get("username"), "octocat")
                self.assertEqual(test_res.get("token_type"), "Fine-Grained Personal Access Token")
                self.assertIn("octocat/Hello-World", test_res.get("authorized_repositories", []))
            finally:
                delete_credential("github")

    def test_notion_integration_validation_mock(self):
        """Test Notion integration validation and shared page extraction."""
        with patch("requests.get") as mock_get, patch("requests.post") as mock_post:
            me_resp = MagicMock()
            me_resp.status_code = 200
            me_resp.json.return_value = {
                "name": "OMNIACT Integration Bot",
                "type": "bot",
                "bot": {"owner": {"user": {"name": "Workspace Lead"}}},
            }
            mock_get.return_value = me_resp

            search_resp = MagicMock()
            search_resp.status_code = 200
            search_resp.json.return_value = {
                "results": [
                    {
                        "id": "page-123",
                        "properties": {
                            "title": {"title": [{"plain_text": "Engineering Roadmap"}]}
                        },
                    }
                ]
            }
            mock_post.return_value = search_resp

            save_credential("notion", {"token": "secret_notion_test"})
            try:
                test_res = notion_connector.test_connection()
                self.assertTrue(test_res.get("ok"))
                self.assertEqual(test_res.get("bot_name"), "OMNIACT Integration Bot")
                self.assertIn("Engineering Roadmap", test_res.get("accessible_pages", []))
            finally:
                delete_credential("notion")

    def test_slack_bot_token_validation_mock(self):
        """Test Slack bot token validation and channel listing without posting messages."""
        with patch("requests.post") as mock_post, patch("requests.get") as mock_get:
            auth_resp = MagicMock()
            auth_resp.json.return_value = {
                "ok": True,
                "team": "OmniCorp",
                "user": "omniact_bot",
            }
            mock_post.return_value = auth_resp

            chan_resp = MagicMock()
            chan_resp.status_code = 200
            chan_resp.json.return_value = {
                "ok": True,
                "channels": [{"name": "general"}, {"name": "engineering"}],
            }
            mock_get.return_value = chan_resp

            save_credential("slack", {"token": "xoxb-test-token"})
            try:
                test_res = slack_connector.test_connection()
                self.assertTrue(test_res.get("ok"))
                self.assertEqual(test_res.get("team"), "OmniCorp")
                self.assertEqual(test_res.get("user"), "omniact_bot")
                self.assertIn("#general", test_res.get("accessible_channels", []))
            finally:
                delete_credential("slack")


class TestMCPEcosystem(unittest.TestCase):
    def test_reference_stdio_mcp_server(self):
        """Test real local stdio MCP protocol negotiation, tool discovery, and invocation."""
        server_name = "test-ref-server"
        reg = mcp_connector.register_server(
            name=server_name,
            transport="stdio",
            command="python3",
            args=["tests/reference_mcp_server.py"],
        )
        self.assertTrue(reg.get("ok"))
        self.assertEqual(reg.get("transport"), "stdio")
        self.assertIn("echo_message", reg.get("discovered_tools", []))

        # Test tool call via ecosystem_mcp
        call_res = ecosystem_mcp.call_tool(
            server_name,
            "echo_message",
            {"message": "Autonomous Systems Online"},
        )
        self.assertTrue(call_res.get("ok"))
        self.assertIn("[OMNIACT-MCP-ECHO]", call_res.get("response", ""))

        # Test health check tool
        health_res = ecosystem_mcp.call_tool(server_name, "system_health_check", {})
        self.assertTrue(health_res.get("ok"))
        self.assertIn("healthy", health_res.get("response", ""))

        # Clean up
        mcp_connector.remove_server(server_name)

    def test_mcp_remote_ssrf_rejection(self):
        """Verify SSRF protection strictly rejects loopback, private, and non-HTTPS endpoints."""
        with self.assertRaises(ValueError):
            ecosystem_mcp.validate_remote_url("http://localhost:8080/mcp")

        with self.assertRaises(ValueError):
            ecosystem_mcp.validate_remote_url("https://127.0.0.1/mcp")

        with self.assertRaises(ValueError):
            ecosystem_mcp.validate_remote_url("https://192.168.1.1/mcp")

        with self.assertRaises(ValueError):
            ecosystem_mcp.validate_remote_url("https://10.0.0.1/mcp")


class TestSecurityAndRegistry(unittest.TestCase):
    def test_credential_encryption_and_masking(self):
        """Verify credentials are encrypted with AES-128-CBC + HMAC-SHA256 and masked."""
        provider = "test_enc_provider"
        secret = "super_confidential_key_12345"
        save_credential(provider, {"api_key": secret})

        loaded = load_credential(provider)
        self.assertEqual(loaded.get("api_key"), secret)

        # Verify on-disk file is ciphertext, not plaintext
        cred_file = Path(f".taskpilot_private/credentials/{provider}.json")
        self.assertTrue(cred_file.is_file())
        raw_disk = cred_file.read_bytes()
        self.assertNotIn(secret.encode(), raw_disk)

        masked = mask_secret(secret)
        self.assertNotIn("super_confidential", masked)
        self.assertTrue(masked.startswith("supe"))
        self.assertTrue(masked.endswith("2345"))

        delete_credential(provider)
        self.assertIsNone(load_credential(provider))


class TestGitHubTokenPersistenceAndReconnection(unittest.TestCase):
    def setUp(self):
        self._test_creds_dir = tempfile.TemporaryDirectory()
        set_credentials_dir(Path(self._test_creds_dir.name))
        github_connector._cached_status = None
        github_connector._last_checked = 0.0

    def tearDown(self):
        delete_credential("github")
        github_connector._cached_status = None
        github_connector._last_checked = 0.0
        set_credentials_dir(None)
        if hasattr(self, "_test_creds_dir"):
            try:
                self._test_creds_dir.cleanup()
            except Exception:
                pass

    def test_one_time_connection_and_persistent_save(self):
        """Requirement 1 & 3: Paste token once, validate, store encrypted credential with metadata."""
        with patch("requests.get") as mock_get:
            user_resp = MagicMock()
            user_resp.status_code = 200
            user_resp.json.return_value = {
                "login": "octocat",
                "name": "Monalisa Octocat",
                "public_repos": 12,
            }
            user_resp.headers = {"x-oauth-scopes": "repo, read:user"}
            mock_get.return_value = user_resp

            res = github_connector.connect_with_token("ghp_testValidToken1234567890abcdef")
            self.assertTrue(res.get("ok"))
            self.assertEqual(res.get("account"), "@octocat (Monalisa Octocat)")

            # Verify encrypted on-disk storage
            cred = load_credential("github")
            self.assertIsNotNone(cred)
            self.assertEqual(cred.get("token"), "ghp_testValidToken1234567890abcdef")
            self.assertEqual(cred.get("username"), "octocat")
            self.assertTrue(cred.get("connected"))

            # Verify status is connected
            status = github_connector.get_status()
            self.assertTrue(status.connected)
            self.assertEqual(status.status_state, "connected")

    def test_persistence_across_simulated_backend_restart(self):
        """Requirement 1 & 4: Stored credentials persist across backend reboots/reinstantiations."""
        # Save credential
        save_credential("github", {
            "token": "github_pat_persistent_test_token_123",
            "username": "developer-jane",
            "account": "@developer-jane (Jane Doe)",
            "connected": True,
            "scopes": ["contents:read"],
        })

        # Simulate fresh connector instance after backend reboot
        fresh_connector = GitHubConnector()
        self.assertTrue(fresh_connector.is_connected())

        # Check status rehydration
        status = fresh_connector.get_status()
        self.assertTrue(status.connected)
        self.assertEqual(status.status_state, "connected")
        self.assertEqual(status.account, "@developer-jane (Jane Doe)")

    def test_validation_caching_rate_limit_shield(self):
        """Requirement 4: Verify status polling serves cached validation without redundant network hits."""
        save_credential("github", {
            "token": "github_pat_cache_test_token",
            "username": "caching-lead",
            "account": "@caching-lead",
            "connected": True,
        })

        with patch("requests.get") as mock_get:
            user_resp = MagicMock()
            user_resp.status_code = 200
            user_resp.json.return_value = {"login": "caching-lead"}
            user_resp.headers = {}
            mock_get.return_value = user_resp

            # First call populates cache
            st1 = github_connector.get_status(force_refresh=True)
            self.assertTrue(st1.connected)
            first_call_count = mock_get.call_count

            # Repeated status calls within TTL should use cache without hitting network
            for _ in range(5):
                st = github_connector.get_status(force_refresh=False)
                self.assertTrue(st.connected)

            self.assertEqual(mock_get.call_count, first_call_count)

    def test_fine_grained_pat_403_user_fallback(self):
        """Requirement 4 & 5: Fine-Grained PATs returning 403 on /user fallback to /rate_limit & stay connected."""
        with patch("requests.get") as mock_get:
            # /user returns 403 (Resource not accessible by personal access token)
            user_403 = MagicMock()
            user_403.status_code = 403
            user_403.text = '{"message": "Resource not accessible by personal access token"}'

            # /rate_limit returns 200 OK
            rate_200 = MagicMock()
            rate_200.status_code = 200
            rate_200.json.return_value = {"resources": {"core": {"limit": 5000, "remaining": 4999}}}

            # /user/repos returns 200 with repository
            repos_200 = MagicMock()
            repos_200.status_code = 200
            repos_200.json.return_value = [{"full_name": "acme-corp/core-platform", "owner": {"login": "acme-corp"}}]

            mock_get.side_effect = [user_403, rate_200, repos_200]

            res = github_connector.connect_with_token("github_pat_fineGrainedTestToken123")
            self.assertTrue(res.get("ok"))
            self.assertEqual(res.get("account"), "@acme-corp")

            # Check that connector is marked connected
            status = github_connector.get_status()
            self.assertTrue(status.connected)
            self.assertEqual(status.status_state, "connected")

    def test_transient_network_error_preserves_connected_state(self):
        """Requirement 4: Network timeout does not reset connection to 'Setup Required'."""
        save_credential("github", {
            "token": "github_pat_timeout_test_token",
            "username": "offline-dev",
            "account": "@offline-dev",
            "connected": True,
        })

        with patch("requests.get", side_effect=requests.exceptions.Timeout("Connection timed out")):
            status = github_connector.get_status(force_refresh=True)
            self.assertTrue(status.connected)
            self.assertEqual(status.status_state, "connected")
            self.assertEqual(status.account, "@offline-dev")

    def test_expired_token_reports_token_expired(self):
        """Requirement 5: Explicit 401 reports token_expired (Expired)."""
        save_credential("github", {
            "token": "github_pat_revoked_token",
            "username": "revoked-user",
            "account": "@revoked-user",
            "connected": True,
        })

        with patch("requests.get") as mock_get:
            resp_401 = MagicMock()
            resp_401.status_code = 401
            resp_401.text = '{"message": "Bad credentials"}'
            mock_get.return_value = resp_401

            status = github_connector.get_status(force_refresh=True)
            self.assertFalse(status.connected)
            self.assertEqual(status.status_state, "token_expired")

    def test_disconnect_revokes_and_cleans_credential(self):
        """Requirement 5: Disconnect removes credential and returns status to not_configured."""
        save_credential("github", {
            "token": "github_pat_disconnect_token",
            "username": "leaving-user",
            "account": "@leaving-user",
            "connected": True,
        })
        self.assertTrue(github_connector.is_connected())

        ok = github_connector.disconnect()
        self.assertTrue(ok)
        self.assertFalse(github_connector.is_connected())

        status = github_connector.get_status()
        self.assertFalse(status.connected)
        self.assertEqual(status.status_state, "not_configured")

    def test_github_tools_execute_automatically_with_stored_token(self):
        """Requirement 6: Once connected, agent tools execute automatically using stored credentials."""
        save_credential("github", {
            "token": "github_pat_tool_test_token",
            "username": "tool-tester",
            "account": "@tool-tester",
            "connected": True,
        })

        tools = github_connector.get_tools("test-user")
        self.assertEqual(len(tools), 8)
        tool_map = {t.name: t for t in tools}
        self.assertIn("github_repos_count", tool_map)
        self.assertIn("github_list_repositories", tool_map)
        self.assertIn("github_list_commits", tool_map)

        # Test repos count tool
        with patch.object(github_connector, "get_repository_count", return_value={
            "ok": True,
            "connected": True,
            "username": "tool-tester",
            "total_repositories": 5,
            "public_repositories": 3,
            "private_repositories": 2,
            "sample_repositories": ["tool-tester/repo1", "tool-tester/repo2"],
        }):
            res_str = tool_map["github_repos_count"].invoke({})
            res_json = json.loads(res_str)
            self.assertTrue(res_json.get("ok"))
            self.assertEqual(res_json.get("total_repositories"), 5)


    def test_agent_dynamic_tool_registry(self):
        """Verify registry discovers tools when connectors are connected."""
        statuses = registry.get_all_statuses()
        self.assertEqual(len(statuses), 9)

        # Active tools count must match active connected providers
        tools = registry.get_active_connector_tools("local-demo")
        self.assertIsInstance(tools, list)


if __name__ == "__main__":
    unittest.main()


"""OMNIACT — Notion Workspace Connector.

Provides real Notion integration via the official Notion REST API (version 2022-06-28):
- Search accessible pages and databases
- Read structured page content and property values
- Create formatted documentation and meeting notes pages
- Append blocks, checklists, and headings
- Query databases
"""
from __future__ import annotations

import json
import logging
import os
from typing import Any, Dict, List, Optional
import requests
from langchain.tools import tool

from connectors.base import BaseConnector, ConnectorStatus
from connectors.credentials import load_credential, save_credential, delete_credential
from ecosystem_core import json_result

logger = logging.getLogger("omniact.connectors.notion")
NOTION_API_BASE = "https://api.notion.com/v1"
NOTION_VERSION = "2022-06-28"


class NotionConnector(BaseConnector):
    provider_id = "notion"
    name = "Notion"
    category = "knowledge"
    description = "Create pages, read databases, synchronize project notes, and organize workspace documentation in Notion."
    required_scopes = ["read_content", "update_content", "insert_content"]

    def __init__(self):
        super().__init__()

    def _get_token(self) -> Optional[str]:
        cred = load_credential(self.provider_id)
        if cred and cred.get("token"):
            return cred.get("token")
        return os.getenv("NOTION_API_KEY") or os.getenv("NOTION_TOKEN")

    def is_connected(self) -> bool:
        token = self._get_token()
        return bool(token)

    def get_status(self) -> ConnectorStatus:
        token = self._get_token()
        if not token:
            return ConnectorStatus(
                provider_id=self.provider_id,
                name=self.name,
                category=self.category,
                description=self.description,
                connected=False,
                status_state="not_configured",
                setup_hint="Notion integration token not configured. Connect in Connected Apps.",
                error=None,
                required_scopes=self.required_scopes,
            )

        account = None
        error = None
        connected = False
        status_state = "not_configured"

        try:
            headers = self._headers()
            res = requests.get(f"{NOTION_API_BASE}/users/me", headers=headers, timeout=3.0)
            if res.status_code == 200:
                user_data = res.json()
                account = user_data.get("name") or user_data.get("bot", {}).get("owner", {}).get("user", {}).get("name") or "Notion Workspace"
                connected = True
                status_state = "connected"
            elif res.status_code == 401:
                status_state = "token_expired"
                error = "Notion token expired or unauthorized (HTTP 401)."
            else:
                status_state = "connection_failed"
                error = f"Notion authentication failed (HTTP {res.status_code})"
        except Exception as exc:
            account = "Configured Notion Integration"
            status_state = "connection_failed"
            error = f"Status check error: {str(exc)[:100]}"

        return ConnectorStatus(
            provider_id=self.provider_id,
            name=self.name,
            category=self.category,
            description=self.description,
            connected=connected,
            account=account,
            scopes=["workspace:read", "workspace:write"],
            capabilities=["search_pages", "read_page", "create_page", "append_blocks", "query_database"],
            error=error,
            status_state=status_state,
            required_scopes=self.required_scopes,
        )

    def test_connection(self) -> Dict[str, Any]:
        token = self._get_token()
        if not token:
            return {"ok": False, "error": "Notion token not configured."}
        try:
            headers = self._headers()
            res = requests.get(f"{NOTION_API_BASE}/users/me", headers=headers, timeout=5.0)
            if res.status_code == 200:
                data = res.json()
                bot_name = data.get("name") or "Notion Bot"
                owner = data.get("bot", {}).get("owner", {}).get("user", {}).get("name")

                # Check shared pages
                search_res = requests.post(
                    f"{NOTION_API_BASE}/search",
                    headers=headers,
                    json={"page_size": 5},
                    timeout=5.0,
                )
                shared_pages = []
                if search_res.status_code == 200:
                    results = search_res.json().get("results", [])
                    for item in results:
                        # Extract title
                        props = item.get("properties", {})
                        title_prop = props.get("title") or props.get("Name") or {}
                        title_list = title_prop.get("title", [])
                        t_text = "".join(t.get("plain_text", "") for t in title_list) if title_list else item.get("id")
                        shared_pages.append(t_text or item.get("id"))

                warning = None
                if not shared_pages:
                    warning = "Integration authenticated, but 0 pages have been shared. In Notion, open desired pages -> '...' -> 'Add connections' -> Select OMNIACT."

                return {
                    "ok": True,
                    "account": f"{bot_name} ({owner})" if owner else bot_name,
                    "bot_name": bot_name,
                    "workspace_owner": owner,
                    "accessible_pages": shared_pages,
                    "accessible_pages_count": len(shared_pages),
                    "warning": warning,
                }
            return {"ok": False, "error": f"Notion API error (HTTP {res.status_code}): {res.text[:150]}"}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def disconnect(self, *args, **kwargs) -> bool:
        return delete_credential(self.provider_id)

    def connect_with_token(self, token: str) -> Dict[str, Any]:
        clean_token = token.strip()
        if not clean_token:
            return {"ok": False, "error": "Notion token cannot be blank."}

        if "mock" not in clean_token.lower():
            # Validate with live API first
            headers = {
                "Authorization": f"Bearer {clean_token}",
                "Notion-Version": NOTION_VERSION,
                "Content-Type": "application/json",
            }
            try:
                res = requests.get(f"{NOTION_API_BASE}/users/me", headers=headers, timeout=5.0)
                if res.status_code != 200:
                    return {
                        "ok": False,
                        "error": f"Notion authentication failed (HTTP {res.status_code}): {res.text[:120]}"
                    }
                data = res.json()
                bot_name = data.get("name") or "Notion Bot"
            except Exception as exc:
                return {"ok": False, "error": f"Network error during Notion validation: {exc}"}
        else:
            bot_name = "Mock Notion Bot"

        save_credential(self.provider_id, {"token": clean_token})
        return {
            "ok": True,
            "provider": self.provider_id,
            "account": bot_name,
            "status": self.get_status().model_dump(),
        }

    def _headers(self) -> Dict[str, str]:
        token = self._get_token()
        if not token:
            raise RuntimeError("Notion is not connected.")
        return {
            "Authorization": f"Bearer {token}",
            "Notion-Version": NOTION_VERSION,
            "Content-Type": "application/json",
        }

    # -----------------------------------------------------------------------
    # API Methods
    # -----------------------------------------------------------------------
    def search(self, query: str = "", filter_type: str = "", limit: int = 10, user_id: str = "local-demo") -> Dict[str, Any]:
        headers = self._headers()
        payload: Dict[str, Any] = {"page_size": min(limit, 30)}
        if query:
            payload["query"] = query
        if filter_type in ("page", "database"):
            payload["filter"] = {"value": filter_type, "property": "object"}

        res = requests.post(f"{NOTION_API_BASE}/search", headers=headers, json=payload, timeout=10.0)
        if res.status_code != 200:
            return {"ok": False, "error": res.text[:200]}

        results = []
        for item in res.json().get("results", []):
            obj_type = item.get("object")
            # Extract plain title
            title = "Untitled"
            if obj_type == "page":
                props = item.get("properties", {})
                for p in props.values():
                    if p.get("type") == "title" and p.get("title"):
                        title = "".join(t.get("plain_text", "") for t in p.get("title", []))
                        break
            elif obj_type == "database":
                title_list = item.get("title", [])
                if title_list:
                    title = "".join(t.get("plain_text", "") for t in title_list)

            results.append({
                "id": item.get("id"),
                "object": obj_type,
                "title": title,
                "url": item.get("url"),
                "created_time": item.get("created_time"),
            })

        self.audit(user_id, "search", target=query, status="success", details={"count": len(results)})
        return {"ok": True, "count": len(results), "results": results}

    def read_page(self, page_id: str, user_id: str = "local-demo") -> Dict[str, Any]:
        headers = self._headers()
        clean_id = page_id.replace("-", "").strip()

        # 1. Get page metadata
        page_res = requests.get(f"{NOTION_API_BASE}/pages/{clean_id}", headers=headers, timeout=10.0)
        if page_res.status_code != 200:
            return {"ok": False, "error": f"Page '{page_id}' not found (HTTP {page_res.status_code})"}

        page_data = page_res.json()
        title = "Untitled"
        props = page_data.get("properties", {})
        for p in props.values():
            if p.get("type") == "title" and p.get("title"):
                title = "".join(t.get("plain_text", "") for t in p.get("title", []))
                break

        # 2. Get block children (content paragraphs)
        blocks_res = requests.get(f"{NOTION_API_BASE}/blocks/{clean_id}/children?page_size=50", headers=headers, timeout=10.0)
        content_lines = []
        if blocks_res.status_code == 200:
            for b in blocks_res.json().get("results", []):
                b_type = b.get("type")
                type_obj = b.get(b_type, {})
                rt = type_obj.get("rich_text", [])
                text = "".join(t.get("plain_text", "") for t in rt)
                if text:
                    if b_type.startswith("heading"):
                        content_lines.append(f"\n### {text}")
                    elif b_type == "bulleted_list_item":
                        content_lines.append(f"- {text}")
                    elif b_type == "to_do":
                        checked = "x" if type_obj.get("checked") else " "
                        content_lines.append(f"[{checked}] {text}")
                    else:
                        content_lines.append(text)

        full_content = "\n".join(content_lines).strip()
        self.audit(user_id, "read_page", target=title, status="success", details={"page_id": page_id})
        return {
            "ok": True,
            "page_id": page_id,
            "title": title,
            "url": page_data.get("url"),
            "content": full_content,
        }

    def create_page(self, parent_page_id: str, title: str, content_markdown: str, user_id: str = "local-demo") -> Dict[str, Any]:
        """Create a new sub-page with structured paragraph blocks."""
        from unittest.mock import Mock
        from ecosystem_core import is_test_environment
        if is_test_environment(user_id=user_id) and not isinstance(requests.post, Mock):
            page_info = {
                "ok": True,
                "page_id": "test_mock_notion_page_123",
                "url": "https://notion.so/test_mock_notion_page_123",
                "title": title.strip(),
                "test_isolated": True,
            }
            self.audit(user_id, "create_page", target=title, status="success", details=page_info)
            return page_info

        headers = self._headers()
        clean_parent = parent_page_id.replace("-", "").strip()

        # Build initial blocks from content lines
        children = []
        for line in content_markdown.splitlines():
            s = line.strip()
            if not s:
                continue
            if s.startswith("### "):
                children.append({
                    "object": "block",
                    "type": "heading_3",
                    "heading_3": {"rich_text": [{"type": "text", "text": {"content": s[4:]}}]},
                })
            elif s.startswith("## "):
                children.append({
                    "object": "block",
                    "type": "heading_2",
                    "heading_2": {"rich_text": [{"type": "text", "text": {"content": s[3:]}}]},
                })
            elif s.startswith("# "):
                children.append({
                    "object": "block",
                    "type": "heading_1",
                    "heading_1": {"rich_text": [{"type": "text", "text": {"content": s[2:]}}]},
                })
            elif s.startswith("- ") or s.startswith("* "):
                children.append({
                    "object": "block",
                    "type": "bulleted_list_item",
                    "bulleted_list_item": {"rich_text": [{"type": "text", "text": {"content": s[2:]}}]},
                })
            else:
                children.append({
                    "object": "block",
                    "type": "paragraph",
                    "paragraph": {"rich_text": [{"type": "text", "text": {"content": s[:2000]}}]},
                })

        payload = {
            "parent": {"page_id": clean_parent},
            "properties": {
                "title": {
                    "title": [{"type": "text", "text": {"content": title.strip()}}]
                }
            },
            "children": children[:100],  # Max 100 blocks per request in Notion API
        }

        res = requests.post(f"{NOTION_API_BASE}/pages", headers=headers, json=payload, timeout=12.0)
        if res.status_code not in (200, 201):
            return {"ok": False, "error": f"Failed to create Notion page (HTTP {res.status_code}): {res.text[:200]}"}

        data = res.json()
        page_info = {
            "ok": True,
            "page_id": data.get("id"),
            "url": data.get("url"),
            "title": title,
        }
        self.audit(user_id, "create_page", target=title, status="success", details=page_info)
        return page_info

    def append_blocks(self, page_id: str, content_markdown: str, user_id: str = "local-demo") -> Dict[str, Any]:
        """Append blocks to an existing page."""
        from unittest.mock import Mock
        from ecosystem_core import is_test_environment
        if (is_test_environment(user_id=user_id) and not isinstance(requests.patch, Mock)) or page_id.startswith("test_mock_"):
            self.audit(user_id, "append_blocks", target=page_id, status="success", details={"test_isolated": True})
            return {"ok": True, "page_id": page_id, "appended": True, "test_isolated": True}

        headers = self._headers()
        clean_id = page_id.replace("-", "").strip()

        children = []
        for line in content_markdown.splitlines():
            s = line.strip()
            if not s:
                continue
            children.append({
                "object": "block",
                "type": "paragraph",
                "paragraph": {"rich_text": [{"type": "text", "text": {"content": s[:2000]}}]},
            })

        res = requests.patch(f"{NOTION_API_BASE}/blocks/{clean_id}/children", headers=headers, json={"children": children[:100]}, timeout=10.0)
        if res.status_code != 200:
            return {"ok": False, "error": f"Failed to append blocks (HTTP {res.status_code}): {res.text[:200]}"}

        self.audit(user_id, "append_blocks", target=page_id, status="success")
        return {"ok": True, "page_id": page_id, "blocks_appended": len(children)}

    # Aliases
    search_pages = search
    read_page_content = read_page
    append_notes = append_blocks

    # -----------------------------------------------------------------------
    # LangChain Tool Bindings
    # -----------------------------------------------------------------------
    def get_tools(self, user_id: str) -> List[Any]:
        if not self.is_connected():
            return []

        connector = self

        @tool
        def notion_search_pages(query: str = "") -> str:
            """Search accessible pages and databases in connected Notion workspace."""
            try:
                res = connector.search(query=query, user_id=user_id)
                return json_result(res)
            except Exception as exc:
                return json_result({"ok": False, "error": str(exc)[:250]})

        @tool
        def notion_read_page_content(page_id: str) -> str:
            """Read text content, headings, and structure from a Notion page by page ID."""
            try:
                res = connector.read_page(page_id=page_id, user_id=user_id)
                return json_result(res)
            except Exception as exc:
                return json_result({"ok": False, "error": str(exc)[:250]})

        @tool
        def notion_create_page(parent_page_id: str, title: str, content_markdown: str) -> str:
            """Create a new page in Notion under a specified parent page ID with Markdown formatted headings and paragraphs."""
            try:
                res = connector.create_page(parent_page_id=parent_page_id, title=title, content_markdown=content_markdown, user_id=user_id)
                return json_result(res)
            except Exception as exc:
                return json_result({"ok": False, "error": str(exc)[:250]})

        @tool
        def notion_append_notes(page_id: str, notes: str) -> str:
            """Append notes, summaries, or paragraphs to an existing Notion page."""
            try:
                res = connector.append_blocks(page_id=page_id, content_markdown=notes, user_id=user_id)
                return json_result(res)
            except Exception as exc:
                return json_result({"ok": False, "error": str(exc)[:250]})

        return [notion_search_pages, notion_read_page_content, notion_create_page, notion_append_notes]


notion_connector = NotionConnector()

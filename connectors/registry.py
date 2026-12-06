"""OMNIACT — Universal Connector Registry.

Central registry managing discovery, status polling, tool injection,
and lifecycle operations across all authorized third-party integrations.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from connectors.base import BaseConnector, ConnectorStatus
from connectors.google_workspace import gmail_connector, google_calendar_connector
from connectors.google_drive import google_drive_connector
from connectors.google_docs import google_docs_connector
from connectors.google_sheets import google_sheets_connector
from connectors.github import github_connector
from connectors.notion import notion_connector
from connectors.slack import slack_connector
from connectors.mcp import mcp_connector

logger = logging.getLogger("omniact.connectors.registry")


class ConnectorRegistry:
    def __init__(self):
        self._connectors: Dict[str, BaseConnector] = {
            "gmail": gmail_connector,
            "google_calendar": google_calendar_connector,
            "google_drive": google_drive_connector,
            "google_docs": google_docs_connector,
            "google_sheets": google_sheets_connector,
            "github": github_connector,
            "notion": notion_connector,
            "slack": slack_connector,
            "mcp": mcp_connector,
        }

    def get_connector(self, provider_id: str) -> Optional[BaseConnector]:
        return self._connectors.get(provider_id.lower())

    def list_connectors(self) -> List[BaseConnector]:
        return list(self._connectors.values())

    def list_all_providers(self) -> List[str]:
        return list(self._connectors.keys())

    def get_all_statuses(self) -> List[Dict[str, Any]]:
        statuses = []
        for c in self._connectors.values():
            try:
                st = c.get_status()
                statuses.append(st.model_dump())
            except Exception as exc:
                statuses.append({
                    "provider_id": c.provider_id,
                    "name": c.name,
                    "category": c.category,
                    "description": c.description,
                    "connected": False,
                    "account": None,
                    "scopes": c.required_scopes,
                    "capabilities": [],
                    "error": str(exc)[:100],
                })
        return statuses

    def discover_all(self, user_id: str = "") -> List[Dict[str, Any]]:
        return self.get_all_statuses()

    def get_active_connector_tools(self, user_id: str) -> List[Any]:
        """Aggregate tools exclusively from currently connected and authorized providers."""
        active_tools = []
        for provider_id, connector in self._connectors.items():
            try:
                if connector.is_connected():
                    tools = connector.get_tools(user_id)
                    active_tools.extend(tools)
            except Exception as exc:
                logger.error("Error retrieving tools for connector '%s': %s", provider_id, exc)
        return active_tools


registry = ConnectorRegistry()

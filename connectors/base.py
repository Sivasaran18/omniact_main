"""OMNIACT — Base Connector Interface.

Defines the universal contract for all external application integrations.
Every connector enforces authentication verification, error isolation,
rate-limit resilience, and comprehensive audit logging.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from connectors.audit import log_connector_action


class ConnectorStatus(BaseModel):
    provider_id: str
    name: str
    category: str
    description: str = ""
    connected: bool = False
    account: Optional[str] = None
    scopes: List[str] = Field(default_factory=list)
    capabilities: List[str] = Field(default_factory=list)
    last_checked: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    error: Optional[str] = None
    status_state: str = "not_configured"  # 'connected' | 'missing_permission' | 'not_configured' | 'connection_failed' | 'token_expired'
    setup_hint: Optional[str] = None
    required_scopes: List[str] = Field(default_factory=list)


class BaseConnector(ABC):
    provider_id: str
    name: str
    category: str
    description: str
    required_scopes: List[str] = []

    def __init__(self):
        self._last_status: Optional[ConnectorStatus] = None

    @abstractmethod
    def is_connected(self) -> bool:
        """Check if connector has valid, active authorization."""
        pass

    @abstractmethod
    def get_status(self) -> ConnectorStatus:
        """Return structured connection health, account info, and capabilities."""
        pass

    @abstractmethod
    def test_connection(self) -> Dict[str, Any]:
        """Perform a live ping or verification call against the provider API."""
        pass

    def connect(self, *args, **kwargs) -> Dict[str, Any]:
        """Generic connect handler for credentials dictionary or tokens."""
        data = {}
        if args:
            if isinstance(args[0], dict):
                data = dict(args[0])
            elif len(args) >= 2 and isinstance(args[1], dict):
                data = dict(args[1])
            elif isinstance(args[0], str) and not (len(args) >= 2 and isinstance(args[1], str)):
                data = {"token": args[0]}
        data.update(kwargs)
        from connectors.credentials import save_credential
        save_credential(self.provider_id, data)
        return {"ok": True, "provider": self.provider_id}

    def disconnect(self, *args, **kwargs) -> bool:
        """Revoke or delete stored credentials."""
        from connectors.credentials import delete_credential
        return delete_credential(self.provider_id)

    @abstractmethod
    def get_tools(self, user_id: str) -> List[Any]:
        """Return LangChain/LangGraph tools enabled by this connector.

        If the connector is not connected, this MUST return an empty list.
        """
        pass

    def audit(
        self,
        user_id: str,
        action: str,
        target: str = "",
        status: str = "success",
        details: Optional[Dict[str, Any]] = None,
    ) -> int:
        """Record an audit trail event for this connector."""
        return log_connector_action(
            user_id=user_id,
            provider=self.provider_id,
            action=action,
            target=target,
            status=status,
            details=details,
        )

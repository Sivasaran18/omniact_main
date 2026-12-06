"""OMNIACT Connectors Package."""
from connectors.registry import registry, ConnectorRegistry
from connectors.base import BaseConnector, ConnectorStatus
from connectors.audit import log_connector_action, get_audit_logs, init_audit_db
from connectors.credentials import (
    save_credential,
    get_credential,
    delete_credential,
    has_credential,
    mask_secret,
)

__all__ = [
    "registry",
    "ConnectorRegistry",
    "BaseConnector",
    "ConnectorStatus",
    "log_connector_action",
    "get_audit_logs",
    "init_audit_db",
    "save_credential",
    "get_credential",
    "delete_credential",
    "has_credential",
    "mask_secret",
]

"""OMNIACT — Gmail & Google Calendar Connector Wrappers.

Unifies existing ecosystem_google.py functionality into the universal BaseConnector interface.
"""
from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Optional

from connectors.base import BaseConnector, ConnectorStatus
import ecosystem_google

logger = logging.getLogger("omniact.connectors.google_workspace")


class GmailConnector(BaseConnector):
    provider_id = "gmail"
    name = "Gmail"
    category = "communication"
    description = "Search authorized inbox messages, draft emails, and propose verified email deliveries."
    required_scopes = [
        "https://www.googleapis.com/auth/gmail.readonly",
        "https://www.googleapis.com/auth/gmail.compose",
    ]

    def is_connected(self) -> bool:
        try:
            t_path = ecosystem_google.token_file()
            if t_path.is_file():
                import json
                data = json.loads(t_path.read_text("utf-8"))
                scopes = data.get("scopes", []) or []
                if any("gmail" in s for s in scopes):
                    return True
            creds = ecosystem_google.authorized_credentials(interactive=False)
            if creds and (creds.valid or creds.refresh_token):
                scopes = getattr(creds, "scopes", []) or []
                return any("gmail" in s for s in scopes)
            return False
        except Exception:
            return False

    def get_status(self) -> ConnectorStatus:
        connected = self.is_connected()
        account = None
        error = None
        setup_hint = None
        if connected:
            t_path = ecosystem_google.token_file()
            if t_path.is_file():
                try:
                    d = json.loads(t_path.read_text("utf-8"))
                    account = d.get("account") or "Google Workspace Account"
                except Exception:
                    account = "Google Account"
        else:
            setup_hint = "Gmail not connected. Authenticate via Google OAuth."

        return ConnectorStatus(
            provider_id=self.provider_id,
            name=self.name,
            category=self.category,
            description=self.description,
            connected=connected,
            account=account,
            scopes=self.required_scopes,
            capabilities=["search_inbox", "create_draft", "send_email_with_approval"],
            error=error,
            status_state="connected" if connected else "not_configured",
            setup_hint=setup_hint,
            required_scopes=self.required_scopes,
        )

    def test_connection(self) -> Dict[str, Any]:
        if not self.is_connected():
            return {"ok": False, "error": "Gmail is not connected."}
        try:
            svc = ecosystem_google.service("gmail", "v1")
            prof = svc.users().getProfile(userId="me").execute()
            return {"ok": True, "email": prof.get("emailAddress"), "messages_total": prof.get("messagesTotal")}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def search(self, query: str = "", limit: int = 5) -> Dict[str, Any]:
        if not self.is_connected():
            return {"ok": False, "error": "Gmail is not connected."}
        return ecosystem_google.gmail_find(query=query, limit=limit)

    def read_message(self, message_id: str) -> Dict[str, Any]:
        if not self.is_connected():
            return {"ok": False, "error": "Gmail is not connected."}
        return ecosystem_google.gmail_get_message(message_id=message_id)

    def create_draft(self, to: str, subject: str, body: str, attachment_path: Optional[str] = None) -> Dict[str, Any]:
        if not self.is_connected():
            return {"ok": False, "error": "Gmail is not connected."}
        return ecosystem_google.gmail_create_draft(to=to, subject=subject, body=body, attachment_path=attachment_path)

    def disconnect(self) -> bool:
        return True

    def get_tools(self, user_id: str) -> List[Any]:
        # Tools are already bound via agent_extensions.py; connector registry ensures status reporting
        return []


class GoogleCalendarConnector(BaseConnector):
    provider_id = "google_calendar"
    name = "Google Calendar"
    category = "productivity"
    description = "View upcoming agenda events and propose verified schedule invitations."
    required_scopes = [
        "https://www.googleapis.com/auth/calendar.events",
    ]

    def is_connected(self) -> bool:
        try:
            t_path = ecosystem_google.token_file()
            if t_path.is_file():
                import json
                data = json.loads(t_path.read_text("utf-8"))
                scopes = data.get("scopes", []) or []
                if any("calendar" in s for s in scopes):
                    return True
            creds = ecosystem_google.authorized_credentials(interactive=False)
            if creds and (creds.valid or creds.refresh_token):
                scopes = getattr(creds, "scopes", []) or []
                return any("calendar" in s for s in scopes)
            return False
        except Exception:
            return False

    def get_status(self) -> ConnectorStatus:
        connected = self.is_connected()
        account = None
        error = None
        setup_hint = None
        if connected:
            t_path = ecosystem_google.token_file()
            if t_path.is_file():
                try:
                    d = json.loads(t_path.read_text("utf-8"))
                    account = d.get("account") or "Google Workspace Account"
                except Exception:
                    account = "Google Account"
        else:
            setup_hint = "Google Calendar not connected. Authenticate via Google OAuth."

        return ConnectorStatus(
            provider_id=self.provider_id,
            name=self.name,
            category=self.category,
            description=self.description,
            connected=connected,
            account=account,
            scopes=self.required_scopes,
            capabilities=["view_upcoming_events", "create_event_with_approval"],
            error=error,
            status_state="connected" if connected else "not_configured",
            setup_hint=setup_hint,
            required_scopes=self.required_scopes,
        )

    def test_connection(self) -> Dict[str, Any]:
        if not self.is_connected():
            return {"ok": False, "error": "Google Calendar is not connected."}
        try:
            svc = ecosystem_google.service("calendar", "v3")
            evts = svc.events().list(calendarId="primary", maxResults=1).execute()
            return {
                "ok": True,
                "message": "Google Calendar connection verified.",
                "summary": evts.get("summary", "Primary Calendar"),
                "timezone": evts.get("timeZone", "Asia/Kolkata"),
            }
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def list_upcoming(self, limit: int = 10) -> Dict[str, Any]:
        if not self.is_connected():
            return {"ok": False, "error": "Google Calendar is not connected."}
        return ecosystem_google.calendar_list(limit=limit)

    def query_range(self, time_min_iso: str, time_max_iso: str, limit: int = 25) -> Dict[str, Any]:
        if not self.is_connected():
            return {"ok": False, "error": "Google Calendar is not connected."}
        return ecosystem_google.calendar_query_range(time_min_iso=time_min_iso, time_max_iso=time_max_iso, limit=limit)

    def create_event(self, title: str, start_iso: str, end_iso: str, description: str = "") -> Dict[str, Any]:
        if not self.is_connected():
            return {"ok": False, "error": "Google Calendar is not connected."}
        return ecosystem_google.calendar_create(title=title, start_iso=start_iso, end_iso=end_iso, description=description)

    def disconnect(self) -> bool:
        return True

    def get_tools(self, user_id: str) -> List[Any]:
        return []


gmail_connector = GmailConnector()
google_calendar_connector = GoogleCalendarConnector()


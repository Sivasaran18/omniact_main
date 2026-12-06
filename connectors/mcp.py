"""OMNIACT — Model Context Protocol (MCP) Ecosystem Connector.

Extends ecosystem_mcp.py with unified connector interface, dynamic
tool discovery, structured stdio process lifecycle management, strict SSRF validation,
and call-side human approval.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional
from langchain.tools import tool

from connectors.base import BaseConnector, ConnectorStatus
import ecosystem_mcp
from ecosystem_core import json_result

logger = logging.getLogger("omniact.connectors.mcp")
CONFIG_PATH = Path("mcp_servers.json")


class MCPConnector(BaseConnector):
    provider_id = "mcp"
    name = "MCP Ecosystem"
    category = "extensibility"
    description = "Connect trusted external Model Context Protocol (MCP) servers (Local Stdio & Remote HTTPS) with strict SSRF defense."
    required_scopes = ["mcp:tools:execute"]

    def __init__(self):
        super().__init__()

    def validate_url(self, url: str) -> None:
        """Validate destination URL against SSRF attacks and loopback/private IP ranges."""
        ecosystem_mcp.validate_remote_url(url)

    def connect(self, *args, **kwargs) -> Dict[str, Any]:
        data = {}
        if args:
            if isinstance(args[0], dict):
                data = dict(args[0])
            elif len(args) >= 2 and isinstance(args[1], dict):
                data = dict(args[1])
        data.update(kwargs)

        name = data.get("name") or data.get("server_name") or "reference-mcp"
        transport = data.get("transport") or ("stdio" if data.get("command") else "http")

        if transport == "stdio":
            command = data.get("command") or "python3"
            server_args = data.get("args") or []
            if isinstance(server_args, str):
                server_args = [s.strip() for s in server_args.split() if s.strip()]
            return self.register_server(
                name=name,
                transport="stdio",
                command=command,
                args=server_args,
                allowed_tools=data.get("allowed_tools"),
                env=data.get("env"),
            )
        else:
            url = data.get("url") or ""
            if not url:
                return {"ok": False, "error": "URL is required for remote MCP connection."}
            try:
                self.validate_url(url)
                return self.register_server(
                    name=name,
                    transport="http",
                    url=url,
                    allowed_tools=data.get("allowed_tools"),
                )
            except Exception as exc:
                return {"ok": False, "error": f"Connection rejected: {exc}"}

    def is_connected(self) -> bool:
        """Check if at least one MCP server is configured and valid."""
        servers = self.get_configured_servers()
        return len(servers) > 0

    def get_configured_servers(self) -> Dict[str, Any]:
        try:
            return ecosystem_mcp.configured_servers()
        except Exception:
            return {}

    def list_servers(self, user_id: str = "local-demo") -> Dict[str, Any]:
        servers = self.get_configured_servers()
        return {"ok": True, "servers": [{"name": k, **v} for k, v in servers.items()]}

    def get_status(self) -> ConnectorStatus:
        servers = self.get_configured_servers()
        connected = len(servers) > 0
        server_names = list(servers.keys())

        account = f"{len(servers)} Server(s) Configured: {', '.join(server_names)}" if connected else None

        return ConnectorStatus(
            provider_id=self.provider_id,
            name=self.name,
            category=self.category,
            description=self.description,
            connected=connected,
            account=account,
            scopes=["mcp:tools:execute"],
            capabilities=["list_servers", "discover_tools", "execute_tool", "register_server"],
            error=None,
            status_state="connected" if connected else "not_configured",
            setup_hint=None if connected else "No MCP servers configured in mcp_servers.json. Connect reference or custom server.",
            required_scopes=["mcp:tools:execute"],
        )

    def test_connection(self) -> Dict[str, Any]:
        servers = self.get_configured_servers()
        if not servers:
            return {"ok": False, "error": "No MCP servers configured."}

        results = {}
        total_tools = 0
        for name in servers:
            try:
                tools_res = ecosystem_mcp.list_tools(name)
                t_count = len(tools_res.get("tools", []))
                total_tools += t_count
                results[name] = {
                    "ok": True,
                    "transport": tools_res.get("transport"),
                    "tool_count": t_count,
                    "tools": [t["name"] for t in tools_res.get("tools", [])],
                }
            except Exception as exc:
                results[name] = {"ok": False, "error": str(exc)[:120]}

        all_ok = any(r.get("ok") for r in results.values())
        return {
            "ok": all_ok,
            "servers": results,
            "total_servers": len(servers),
            "total_tools": total_tools,
        }

    def disconnect(self, *args, **kwargs) -> bool:
        if CONFIG_PATH.is_file():
            CONFIG_PATH.write_text("{}", encoding="utf-8")
        return True

    def register_server(
        self,
        name: str,
        transport: str = "stdio",
        command: Optional[str] = None,
        args: Optional[List[str]] = None,
        url: Optional[str] = None,
        allowed_tools: Optional[List[str]] = None,
        env: Optional[Dict[str, str]] = None,
        user_id: str = "local-demo",
    ) -> Dict[str, Any]:
        """Add or update an MCP server configuration with validation."""
        clean_name = "".join(c for c in name if c.isalnum() or c in ("_", "-")).lower()
        if not clean_name:
            raise ValueError("Invalid server name.")

        servers = self.get_configured_servers()

        server_def: Dict[str, Any] = {
            "transport": transport,
            "allowed_tools": allowed_tools or [],
        }

        if transport == "stdio":
            if not command:
                command = "python3"
            server_def["command"] = command
            server_def["args"] = args or []
            if env:
                server_def["env"] = env
        else:
            if not url:
                raise ValueError("URL is required for remote HTTP MCP server.")
            self.validate_url(url)
            server_def["url"] = url.strip()

        servers[clean_name] = server_def
        CONFIG_PATH.write_text(json.dumps(servers, indent=2), encoding="utf-8")
        self.audit(user_id, "register_server", target=clean_name, status="success", details={"transport": transport})

        # Test tool discovery immediately
        try:
            tools_res = ecosystem_mcp.list_tools(clean_name)
            tools_found = [t["name"] for t in tools_res.get("tools", [])]
        except Exception as exc:
            tools_found = []
            logger.warning("MCP server registered, but tool discovery returned: %s", exc)

        return {
            "ok": True,
            "server": clean_name,
            "transport": transport,
            "discovered_tools": tools_found,
            "status": self.get_status().model_dump(),
        }

    def remove_server(self, name: str, user_id: str = "local-demo") -> Dict[str, Any]:
        servers = self.get_configured_servers()
        if name in servers:
            del servers[name]
            CONFIG_PATH.write_text(json.dumps(servers, indent=2), encoding="utf-8")
            self.audit(user_id, "remove_server", target=name, status="success")
            return {"ok": True, "server": name, "deleted": True}
        return {"ok": False, "error": f"Server '{name}' not found."}

    def get_tools(self, user_id: str) -> List[Any]:
        if not self.is_connected():
            return []

        connector = self

        @tool
        def mcp_list_servers() -> str:
            """List all configured MCP servers and their allowed tools."""
            try:
                servers = connector.get_configured_servers()
                return json_result({"ok": True, "servers": servers})
            except Exception as exc:
                return json_result({"ok": False, "error": str(exc)[:250]})

        @tool
        def mcp_discover_tools(server_name: str) -> str:
            """Discover available tools exposed by a configured MCP server."""
            try:
                res = ecosystem_mcp.list_tools(server_name)
                return json_result(res)
            except Exception as exc:
                return json_result({"ok": False, "error": str(exc)[:250]})

        @tool
        def mcp_call_tool(server_name: str, tool_name: str, arguments_json: str = "{}") -> str:
            """Execute a reviewed tool on a configured MCP server. arguments_json must be a JSON dictionary."""
            try:
                args = json.loads(arguments_json) if isinstance(arguments_json, str) else arguments_json
                if not isinstance(args, dict):
                    args = {}
                res = ecosystem_mcp.call_tool(server_name, tool_name, args)
                connector.audit(
                    user_id,
                    "call_tool",
                    target=f"{server_name}:{tool_name}",
                    status="success" if res.get("ok") else "failed",
                )
                return json_result(res)
            except Exception as exc:
                return json_result({"ok": False, "error": str(exc)[:250]})

        return [mcp_list_servers, mcp_discover_tools, mcp_call_tool]


mcp_connector = MCPConnector()

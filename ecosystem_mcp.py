"""OMNIACT — Model Context Protocol (MCP) Multi-Transport Engine.

Supports both Local Stdio (isolated processes with structured arguments)
and Remote Streamable HTTP with strict SSRF defense.
"""
from __future__ import annotations

import asyncio
import ipaddress
import json
import logging
import os
import shutil
import socket
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

logger = logging.getLogger("omniact.mcp")
CONFIG = Path("mcp_servers.json")


def configured_servers() -> Dict[str, Any]:
    """Retrieve all configured MCP servers."""
    if not CONFIG.is_file():
        return {}
    try:
        data = json.loads(CONFIG.read_text("utf8"))
        if not isinstance(data, dict):
            return {}
        return data
    except Exception:
        return {}


def validate_remote_url(url: str) -> None:
    """Validate remote MCP URL against SSRF attacks and loopback/private IP ranges."""
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.port not in (None, 443):
        raise ValueError("MCP server must be a configured HTTPS endpoint (e.g. https://domain/path). SSRF rejected.")
    try:
        addresses = socket.getaddrinfo(parsed.hostname, 443, type=socket.SOCK_STREAM)
        if not addresses or any(not ipaddress.ip_address(ip[4][0]).is_global for ip in addresses):
            raise ValueError("MCP destination resolves to private or unroutable network. SSRF rejected.")
    except Exception as exc:
        raise ValueError(f"MCP server address verification failed: {exc}. SSRF rejected.")


def get_server(name: str) -> Dict[str, Any]:
    config = configured_servers()
    if name not in config:
        raise ValueError(f"MCP server '{name}' is not configured.")
    return config[name]


def _stdio_session(command: str, args: List[str], env: Optional[Dict[str, str]] = None, timeout: float = 12.0) -> subprocess.Popen:
    """Launch an isolated MCP process with structured arguments (no arbitrary shell strings)."""
    # Verify binary exists or is resolvable
    resolved_cmd = shutil.which(command) or command
    if not os.path.exists(resolved_cmd) and not shutil.which(command):
        raise FileNotFoundError(f"MCP executable '{command}' could not be located on host system.")

    safe_env = dict(os.environ)
    if env:
        safe_env.update(env)

    proc = subprocess.Popen(
        [resolved_cmd, *args],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=safe_env,
        bufsize=1,
    )
    return proc


def _stdio_exchange(command: str, args: List[str], requests_to_send: List[Dict[str, Any]], env: Optional[Dict[str, str]] = None, timeout: float = 12.0) -> List[Dict[str, Any]]:
    """Execute JSON-RPC 2.0 handshake and method calls over stdio with lifecycle cleanup."""
    proc = _stdio_session(command, args, env=env, timeout=timeout)
    responses = []
    try:
        for req in requests_to_send:
            line = json.dumps(req) + "\n"
            proc.stdin.write(line)
            proc.stdin.flush()

            # Skip reading response for notifications
            if req.get("id") is None:
                continue

            resp_line = proc.stdout.readline()
            if not resp_line:
                break
            try:
                responses.append(json.loads(resp_line.strip()))
            except Exception as e:
                logger.warning("Failed to parse JSON response from MCP process: %s", e)

        return responses
    finally:
        try:
            if proc.stdin:
                proc.stdin.close()
            if proc.stdout:
                proc.stdout.close()
            if proc.stderr:
                proc.stderr.close()
            proc.terminate()
            proc.wait(timeout=2.0)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass


def list_tools(name: str) -> Dict[str, Any]:
    """Discover tools exposed by a configured MCP server (stdio or http)."""
    cfg = get_server(name)
    transport = cfg.get("transport", "http" if "url" in cfg else "stdio")

    if transport == "stdio":
        cmd = cfg.get("command") or "python3"
        args = cfg.get("args") or []
        env = cfg.get("env")

        init_req = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "OMNIACT", "version": "1.0.0"},
            },
        }
        notify_req = {
            "jsonrpc": "2.0",
            "method": "notifications/initialized",
        }
        list_req = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/list",
            "params": {},
        }

        resps = _stdio_exchange(cmd, args, [init_req, notify_req, list_req], env=env)
        tools = []
        for r in resps:
            if r.get("id") == 2 and "result" in r:
                raw_tools = r["result"].get("tools", [])
                tools = [
                    {
                        "name": t.get("name"),
                        "description": (t.get("description") or "")[:200],
                        "inputSchema": t.get("inputSchema", {}),
                    }
                    for t in raw_tools
                ]
                break

        return {"ok": True, "server": name, "transport": "stdio", "tools": tools, "count": len(tools)}

    else:
        # Remote HTTP / SSE transport
        url = cfg.get("url", "")
        validate_remote_url(url)
        import requests
        headers = {"Content-Type": "application/json"}
        if cfg.get("headers"):
            headers.update(cfg.get("headers"))

        list_req = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/list",
            "params": {},
        }
        res = requests.post(url, headers=headers, json=list_req, timeout=10.0)
        if res.status_code != 200:
            raise RuntimeError(f"Remote MCP server returned HTTP {res.status_code}: {res.text[:150]}")
        data = res.json()
        tools = data.get("result", {}).get("tools", [])
        return {"ok": True, "server": name, "transport": "http", "tools": tools, "count": len(tools)}


def call_tool(name: str, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Execute an approved tool on a configured MCP server."""
    cfg = get_server(name)
    allowed = cfg.get("allowed_tools")
    if allowed and tool_name not in allowed:
        raise ValueError(f"Tool '{tool_name}' is not in the allowed_tools list for server '{name}'.")

    transport = cfg.get("transport", "http" if "url" in cfg else "stdio")

    if transport == "stdio":
        cmd = cfg.get("command") or "python3"
        args = cfg.get("args") or []
        env = cfg.get("env")

        init_req = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "OMNIACT", "version": "1.0.0"},
            },
        }
        notify_req = {
            "jsonrpc": "2.0",
            "method": "notifications/initialized",
        }
        call_req = {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments,
            },
        }

        resps = _stdio_exchange(cmd, args, [init_req, notify_req, call_req], env=env)
        for r in resps:
            if r.get("id") == 3:
                if "error" in r:
                    return {"ok": False, "server": name, "tool": tool_name, "error": r["error"].get("message")}
                res_content = r.get("result", {}).get("content", [])
                text_out = "\n".join(c.get("text", "") for c in res_content if isinstance(c, dict))
                return {
                    "ok": not r.get("result", {}).get("isError", False),
                    "server": name,
                    "tool": tool_name,
                    "response": text_out,
                }

        return {"ok": False, "server": name, "tool": tool_name, "error": "No response received from MCP process."}

    else:
        url = cfg.get("url", "")
        validate_remote_url(url)
        import requests
        headers = {"Content-Type": "application/json"}
        if cfg.get("headers"):
            headers.update(cfg.get("headers"))

        call_req = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": tool_name, "arguments": arguments},
        }
        res = requests.post(url, headers=headers, json=call_req, timeout=15.0)
        if res.status_code != 200:
            return {"ok": False, "server": name, "tool": tool_name, "error": f"HTTP {res.status_code}: {res.text[:150]}"}
        data = res.json()
        if "error" in data:
            return {"ok": False, "server": name, "tool": tool_name, "error": data["error"].get("message")}
        res_content = data.get("result", {}).get("content", [])
        text_out = "\n".join(c.get("text", "") for c in res_content if isinstance(c, dict))
        return {
            "ok": not data.get("result", {}).get("isError", False),
            "server": name,
            "tool": tool_name,
            "response": text_out,
        }

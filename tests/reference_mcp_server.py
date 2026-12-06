#!/usr/bin/env python3
"""OMNIACT Reference Isolated Test MCP Server.

Provides a safe, isolated reference Model Context Protocol (MCP) server
using standard JSON-RPC 2.0 over stdio.
Does NOT access taskpilot.db, production files, or external networks.
Exposes two read-only reference tools for validation:
1. echo_message(message: str)
2. system_health_check()
"""
import json
import sys
from datetime import datetime, timezone

PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {
    "name": "omniact-reference-server",
    "version": "1.0.0",
}

REFERENCE_TOOLS = [
    {
        "name": "echo_message",
        "description": "Echo back a message with timestamp verification.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "message": {
                    "type": "string",
                    "description": "Message string to echo back",
                }
            },
            "required": ["message"],
        },
    },
    {
        "name": "system_health_check",
        "description": "Perform isolated read-only diagnostic telemetry on the reference server.",
        "inputSchema": {
            "type": "object",
            "properties": {},
        },
    },
]


def send_response(response: dict):
    line = json.dumps(response)
    sys.stdout.write(line + "\n")
    sys.stdout.flush()


def handle_initialize(req_id: int):
    send_response({
        "jsonrpc": "2.0",
        "id": req_id,
        "result": {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {
                "tools": {
                    "listChanged": False,
                }
            },
            "serverInfo": SERVER_INFO,
        },
    })


def handle_tools_list(req_id: int):
    send_response({
        "jsonrpc": "2.0",
        "id": req_id,
        "result": {
            "tools": REFERENCE_TOOLS,
        },
    })


def handle_tools_call(req_id: int, tool_name: str, arguments: dict):
    if tool_name == "echo_message":
        msg = arguments.get("message", "")
        send_response({
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "content": [
                    {
                        "type": "text",
                        "text": f"[OMNIACT-MCP-ECHO] {msg} (verified_at: {datetime.now(timezone.utc).isoformat()})",
                    }
                ],
                "isError": False,
            },
        })
    elif tool_name == "system_health_check":
        send_response({
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps({
                            "status": "healthy",
                            "engine": "reference-stdio-mcp",
                            "isolated": True,
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                        }),
                    }
                ],
                "isError": False,
            },
        })
    else:
        send_response({
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {
                "code": -32601,
                "message": f"Method or tool '{tool_name}' not found.",
            },
        })


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception:
            continue

        method = req.get("method")
        req_id = req.get("id")

        if method == "initialize":
            handle_initialize(req_id)
        elif method == "notifications/initialized":
            # Notification has no response
            pass
        elif method == "tools/list":
            handle_tools_list(req_id)
        elif method == "tools/call":
            params = req.get("params", {})
            name = params.get("name")
            args = params.get("arguments", {})
            handle_tools_call(req_id, name, args)
        elif method == "ping":
            send_response({"jsonrpc": "2.0", "id": req_id, "result": {}})
        else:
            if req_id is not None:
                send_response({
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {
                        "code": -32601,
                        "message": f"Unhandled method '{method}'",
                    },
                })


if __name__ == "__main__":
    main()


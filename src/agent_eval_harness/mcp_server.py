"""Minimal zero-dependency MCP JSON-RPC 2.0 stdio server."""

from __future__ import annotations

import json
import sys
from typing import Any

from agent_eval_harness.tools import TOOL_SCHEMAS, call_tool

PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {"name": "agent-eval-harness-mcp", "version": "0.1.0"}


def handle_request(req: dict[str, Any]) -> dict[str, Any] | None:
    method = req.get("method")
    req_id = req.get("id")
    params = req.get("params") or {}

    if method == "notifications/initialized":
        return None
    if method == "initialize":
        result = {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": SERVER_INFO,
        }
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": TOOL_SCHEMAS}
    elif method == "tools/call":
        try:
            out = call_tool(params.get("name", ""), params.get("arguments") or {})
            result = {
                "content": [{"type": "text", "text": json.dumps(out, indent=2)}],
                "isError": False,
            }
        except Exception as exc:  # pragma: no cover
            result = {
                "content": [{"type": "text", "text": f"Tool error: {exc}"}],
                "isError": True,
            }
    else:
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }

    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        resp = handle_request(json.loads(line))
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()

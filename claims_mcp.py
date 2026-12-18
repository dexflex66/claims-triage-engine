"""Zero-dependency stdio JSON-RPC 2.0 MCP server for Claims Triage Engine."""
from __future__ import annotations

import json
import sys
from typing import Any, Dict, Optional

from claims_cli import evaluate_request, inspect_policy_summary

SERVER_INFO = {"name": "claims-triage-mcp", "version": "0.2.0"}
PROTOCOL_VERSION = "2024-11-05"

TOOLS = [
    {
        "name": "evaluate_regulated_claim",
        "description": (
            "Deterministically evaluate a regulated prior-authorisation or compliance request "
            "against US or IN policy rules, returning traceable APPROVE/REVIEW decision, "
            "coverage/conflict/provenance scores, missing evidence, and citations."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "country": {
                    "type": "string",
                    "enum": ["US", "IN"],
                    "default": "US",
                    "description": "Regulatory policy country code.",
                },
                "case_id": {
                    "type": "string",
                    "description": "Optional case identifier for audit trace.",
                },
                "fields": {
                    "type": "object",
                    "description": "Canonical structured claim fields.",
                },
                "evidence": {
                    "type": "array",
                    "description": "Evidence citations with field, value, and provenance ID.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "field": {"type": "string"},
                            "value": {},
                            "provenance": {"type": "string"},
                        },
                        "required": ["field", "value", "provenance"],
                    },
                },
            },
            "required": ["fields", "evidence"],
        },
    },
    {
        "name": "inspect_policy_requirements",
        "description": (
            "Inspect policy thresholds (COV_MIN, CON_MAX, PROV_MIN), required fields, "
            "conflict rules, and provenance reliability weights (rho) before submitting a claim."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "country": {
                    "type": "string",
                    "enum": ["US", "IN"],
                    "default": "US",
                    "description": "Policy country code.",
                },
            },
        },
    },
]


def _call_tool(name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    if name == "evaluate_regulated_claim":
        out = evaluate_request(
            fields=arguments.get("fields") or {},
            evidence=arguments.get("evidence") or [],
            country=arguments.get("country", "US"),
            case_id=arguments.get("case_id"),
        )
        return {
            "content": [{"type": "text", "text": json.dumps(out, indent=2)}],
            "isError": False,
        }

    if name == "inspect_policy_requirements":
        out = inspect_policy_summary(arguments.get("country", "US"))
        return {
            "content": [{"type": "text", "text": json.dumps(out, indent=2)}],
            "isError": False,
        }

    return {
        "content": [{"type": "text", "text": f"Unknown tool: {name}"}],
        "isError": True,
    }


def handle_rpc_message(msg: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Process a single JSON-RPC 2.0 request or notification."""
    method = msg.get("method")
    msg_id = msg.get("id")
    params = msg.get("params") or {}

    if msg_id is None:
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
        result = {"tools": TOOLS}
    elif method == "tools/call":
        tool_name = params.get("name", "")
        arguments = params.get("arguments") or {}
        try:
            result = _call_tool(tool_name, arguments)
        except Exception as exc:
            result = {
                "content": [{"type": "text", "text": f"Tool execution error: {exc}"}],
                "isError": True,
            }
    else:
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }

    return {"jsonrpc": "2.0", "id": msg_id, "result": result}


def main() -> int:
    for line in sys.stdin:
        raw = line.strip()
        if not raw:
            continue
        try:
            msg = json.loads(raw)
        except json.JSONDecodeError as exc:
            err_resp = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {exc}"},
            }
            sys.stdout.write(json.dumps(err_resp) + "\n")
            sys.stdout.flush()
            continue

        resp = handle_rpc_message(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())

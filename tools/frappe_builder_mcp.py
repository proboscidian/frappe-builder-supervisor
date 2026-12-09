#!/usr/bin/env python3
"""Zero-dependency MCP stdio server wrapping `frappe_builder_bridge.py`.

Speaks JSON-RPC 2.0 over newline-delimited stdin/stdout so Antigravity can
discover and call safe Frappe Builder tools on any desktop with Python 3.10+.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

# Ensure sibling imports work regardless of current working directory
sys.path.insert(0, str(Path(__file__).resolve().parent))

from frappe_builder_bridge import (  # noqa: E402
    BridgeError,
    FrappeBuilderClient,
    FrappeConfig,
    validate_blocks,
)

SERVER_INFO = {
    "name": "frappe-builder-bridge",
    "version": "1.0.0",
}
PROTOCOL_VERSION = "2024-11-05"

TOOLS: list[dict[str, Any]] = [
    {
        "name": "validate_blocks",
        "description": (
            "Lint a Frappe Builder block tree JSON using the official frappe/builder linter. "
            "Works offline without Frappe credentials."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "blocks": {
                    "description": "Block tree as a JSON array of root block objects or JSON string.",
                },
                "kind": {
                    "type": "string",
                    "enum": ["page", "component"],
                    "default": "page",
                },
            },
            "required": ["blocks"],
        },
    },
    {
        "name": "list_pages",
        "description": "List Builder Page documents (name, page_title, route, published, modified).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "default": 50},
            },
        },
    },
    {
        "name": "get_page",
        "description": "Fetch a single Builder Page document including blocks, draft_blocks, and modified.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Builder Page document name"},
            },
            "required": ["name"],
        },
    },
    {
        "name": "list_components",
        "description": "List reusable Builder Component documents on the Frappe site.",
        "inputSchema": {
            "type": "object",
            "properties": {"limit": {"type": "integer", "default": 50}},
        },
    },
    {
        "name": "list_tokens",
        "description": "List Builder Token documents (UUID name, label, group, type, light/dark values).",
        "inputSchema": {
            "type": "object",
            "properties": {"limit": {"type": "integer", "default": 200}},
        },
    },
    {
        "name": "snapshot_page",
        "description": "Save a local JSON backup under snapshots/ and optionally create a Frappe Builder Snapshot.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "label": {"type": "string", "default": "Before agent edit"},
                "create_remote_snapshot": {"type": "boolean", "default": True},
            },
            "required": ["name"],
        },
    },
    {
        "name": "create_page",
        "description": "Create a new draft Builder Page (blocks reserved/catch-all routes).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "page_title": {"type": "string"},
                "route": {"type": "string"},
                "draft_blocks": {"description": "Optional initial block tree JSON array or string"},
            },
            "required": ["page_title", "route"],
        },
    },
    {
        "name": "update_page_draft",
        "description": (
            "Lint and update ONLY draft_blocks of a Builder Page with optimistic locking "
            "and automatic pre-edit snapshot."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "draft_blocks": {"description": "Validated block tree JSON array or string"},
                "expected_modified": {"type": "string"},
                "auto_snapshot": {"type": "boolean", "default": True},
                "force": {"type": "boolean", "default": False},
            },
            "required": ["name", "draft_blocks"],
        },
    },
    {
        "name": "restore_draft",
        "description": "Restore draft_blocks of a Builder Page from a saved local snapshot JSON file.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "snapshot_path": {"type": "string"},
                "from_live": {"type": "boolean", "default": False},
            },
            "required": ["name", "snapshot_path"],
        },
    },
    {
        "name": "preview_page_html",
        "description": "Call builder.api.get_page_preview_html to render the draft with live data scripts.",
        "inputSchema": {
            "type": "object",
            "properties": {"name": {"type": "string"}},
            "required": ["name"],
        },
    },
    {
        "name": "upload_file",
        "description": "Upload a local image or media file to Frappe's File DocType.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "file_path": {"type": "string"},
                "is_private": {"type": "boolean", "default": False},
            },
            "required": ["file_path"],
        },
    },
    {
        "name": "publish_page",
        "description": (
            "Double-gated publish: calls run_method='publish' on a Builder Page. "
            "Requires confirm_publish=true AND FRAPPE_ALLOW_PUBLISH=true in .env."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "confirm_publish": {"type": "boolean", "default": False},
            },
            "required": ["name", "confirm_publish"],
        },
    },
]


def _execute_tool(tool_name: str, args: dict[str, Any]) -> Any:
    if tool_name == "validate_blocks":
        return validate_blocks(args["blocks"], kind=args.get("kind", "page"))

    client = FrappeBuilderClient(FrappeConfig.from_env())

    if tool_name == "list_pages":
        return client.list_pages(limit=int(args.get("limit", 50)))
    if tool_name == "get_page":
        return client.get_page(args["name"])
    if tool_name == "list_components":
        return client.list_components(limit=int(args.get("limit", 50)))
    if tool_name == "list_tokens":
        return client.list_tokens(limit=int(args.get("limit", 200)))
    if tool_name == "snapshot_page":
        return client.snapshot_page(
            args["name"],
            label=args.get("label", "Before agent edit"),
            create_remote_snapshot=bool(args.get("create_remote_snapshot", True)),
        )
    if tool_name == "create_page":
        return client.create_page(
            args["page_title"],
            args["route"],
            draft_blocks=args.get("draft_blocks"),
        )
    if tool_name == "update_page_draft":
        return client.update_page_draft(
            args["name"],
            args["draft_blocks"],
            expected_modified=args.get("expected_modified"),
            auto_snapshot=bool(args.get("auto_snapshot", True)),
            force=bool(args.get("force", False)),
        )
    if tool_name == "restore_draft":
        return client.restore_draft(
            args["name"],
            args["snapshot_path"],
            from_live=bool(args.get("from_live", False)),
        )
    if tool_name == "preview_page_html":
        return {"html": client.preview_page_html(args["name"])}
    if tool_name == "upload_file":
        return client.upload_file(args["file_path"], is_private=bool(args.get("is_private", False)))
    if tool_name == "publish_page":
        return client.publish_page(
            args["name"],
            confirm_publish=bool(args.get("confirm_publish", False)),
        )
    raise BridgeError(f"Unknown tool: {tool_name}")


def handle_message(msg: dict[str, Any]) -> dict[str, Any] | None:
    """Process one JSON-RPC 2.0 request and return a response dict (or None for notifications)."""
    msg_id = msg.get("id")
    method = msg.get("method")
    params = msg.get("params") or {}

    if method == "notifications/initialized":
        return None

    if method == "initialize":
        client_version = params.get("protocolVersion") or PROTOCOL_VERSION
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "protocolVersion": client_version,
                "capabilities": {"tools": {}},
                "serverInfo": SERVER_INFO,
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": TOOLS}}

    if method == "tools/call":
        tool_name = params.get("name", "")
        tool_args = params.get("arguments") or {}
        try:
            output = _execute_tool(tool_name, tool_args)
            text = output if isinstance(output, str) else json.dumps(output, indent=2)
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "content": [{"type": "text", "text": text}],
                    "isError": False,
                },
            }
        except (BridgeError, KeyError, ValueError, TypeError) as exc:
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "content": [{"type": "text", "text": f"Error: {exc}"}],
                    "isError": True,
                },
            }

    if msg_id is None:
        return None
    return {
        "jsonrpc": "2.0",
        "id": msg_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def serve_stdio() -> int:
    for line in sys.stdin:
        stripped = line.strip()
        if not stripped:
            continue
        try:
            request = json.loads(stripped)
        except json.JSONDecodeError as exc:
            error_resp = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {exc}"},
            }
            sys.stdout.write(json.dumps(error_resp) + "\n")
            sys.stdout.flush()
            continue

        response = handle_message(request)
        if response is not None:
            sys.stdout.write(json.dumps(response) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(serve_stdio())

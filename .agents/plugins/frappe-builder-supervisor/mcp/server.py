#!/usr/bin/env python3
"""Portable MCP stdio entrypoint resolved relative to the workspace plugin directory."""

from __future__ import annotations

import sys
from pathlib import Path

# .agents/plugins/frappe-builder-supervisor/mcp/server.py -> repo root is 5 parents up
REPO_ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO_ROOT / "tools"))

from frappe_builder_mcp import serve_stdio  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(serve_stdio())

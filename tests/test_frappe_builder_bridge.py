"""Unit & integration tests for frappe_builder_bridge.py and frappe_builder_mcp.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse


class _FastHTTPServer(ThreadingHTTPServer):
    """Avoid slow macOS socket.getfqdn() reverse-DNS stalls during bind."""

    def server_bind(self) -> None:
        self.socket.bind(self.server_address)
        self.server_address = self.socket.getsockname()
        host, port = self.server_address[:2]
        self.server_name = host
        self.server_port = port

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))

from frappe_builder_bridge import (  # noqa: E402
    BridgeError,
    FrappeBuilderClient,
    FrappeConfig,
    validate_blocks,
    validate_route,
)

VALID_PAGE_BLOCKS = [
    {
        "blockId": "root",
        "blockName": "body",
        "element": "div",
        "originalElement": "body",
        "baseStyles": {
            "display": "flex",
            "flexDirection": "column",
            "alignItems": "center",
            "backgroundColor": "#FFFFFF",
        },
        "children": [
            {
                "blockId": "hero-heading",
                "blockName": "Hero Heading",
                "element": "h1",
                "innerHTML": "Welcome to Frappe Builder",
                "baseStyles": {
                    "fontSize": "48px",
                    "fontFamily": "Inter",
                    "color": "#0F172A",
                },
                "children": [],
            }
        ],
    }
]


class _MockFrappeState:
    def __init__(self) -> None:
        self.pages: dict[str, dict] = {
            "PAGE-0001": {
                "name": "PAGE-0001",
                "page_title": "Home",
                "route": "home",
                "published": 1,
                "modified": "2026-12-09 07:00:00.000000",
                "blocks": json.dumps(VALID_PAGE_BLOCKS),
                "draft_blocks": json.dumps(VALID_PAGE_BLOCKS),
            }
        }
        self.published_calls: list[str] = []
        self.snapshot_calls: list[tuple[str, str]] = []
        self.uploaded_files: list[str] = []


def _make_handler(state: _MockFrappeState):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args) -> None:  # noqa: A002
            return

        def _send_json(self, code: int, payload: dict) -> None:
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _read_json(self) -> dict:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8") if length else "{}"
            return json.loads(raw)

        def _auth_ok(self) -> bool:
            return self.headers.get("Authorization") == "token testkey:testsecret"

        def do_GET(self) -> None:  # noqa: N802
            if not self._auth_ok():
                self._send_json(401, {"message": "Unauthorized"})
                return
            path = urlparse(self.path).path
            if path == "/api/resource/Builder%20Page":
                self._send_json(200, {"data": list(state.pages.values())})
            elif path.startswith("/api/resource/Builder%20Page/"):
                name = path.rsplit("/", 1)[-1]
                if name in state.pages:
                    self._send_json(200, {"data": state.pages[name]})
                else:
                    self._send_json(404, {"message": "Not found"})
            elif path == "/api/resource/Builder%20Component":
                self._send_json(200, {"data": [{"name": "cmp-nav", "component_name": "Navbar"}]})
            elif path == "/api/resource/Builder%20Token":
                self._send_json(200, {"data": [{"name": "tok-1", "token_name": "Primary", "value": "#2563EB"}]})
            else:
                self._send_json(404, {"message": f"Unknown GET {path}"})

        def do_PUT(self) -> None:  # noqa: N802
            if not self._auth_ok():
                self._send_json(401, {"message": "Unauthorized"})
                return
            path = urlparse(self.path).path
            body = self._read_json()
            if path.startswith("/api/resource/Builder%20Page/"):
                name = path.rsplit("/", 1)[-1]
                if "blocks" in body:
                    self._send_json(400, {"message": "Direct live blocks edit forbidden!"})
                    return
                page = state.pages[name]
                page["draft_blocks"] = body["draft_blocks"]
                page["modified"] = "2026-12-09 07:05:00.000000"
                self._send_json(200, {"data": page})
            else:
                self._send_json(404, {"message": f"Unknown PUT {path}"})

        def do_POST(self) -> None:  # noqa: N802
            if not self._auth_ok():
                self._send_json(401, {"message": "Unauthorized"})
                return
            path = urlparse(self.path).path
            if path == "/api/method/upload_file":
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length)
                state.uploaded_files.append(raw.decode("utf-8", errors="replace"))
                self._send_json(200, {"message": {"file_url": "/files/hero.png"}})
                return

            body = self._read_json()
            if path == "/api/method/builder.api.get_page_preview_html":
                self._send_json(200, {"message": "<html><body><h1>Preview OK</h1></body></html>"})
            elif path == "/api/resource/Builder%20Page":
                name = "PAGE-0002"
                state.pages[name] = {
                    "name": name,
                    "page_title": body["page_title"],
                    "route": body["route"],
                    "published": 0,
                    "modified": "2026-12-09 07:01:00.000000",
                    "draft_blocks": body.get("draft_blocks", "[]"),
                }
                self._send_json(200, {"data": state.pages[name]})
            elif path.startswith("/api/resource/Builder%20Page/"):
                name = path.rsplit("/", 1)[-1]
                run_method = body.get("run_method")
                if run_method == "create_manual_snapshot":
                    state.snapshot_calls.append((name, body.get("label", "")))
                    self._send_json(200, {"message": {"snapshot": "SNAP-0001"}})
                elif run_method == "publish":
                    state.published_calls.append(name)
                    state.pages[name]["published"] = 1
                    self._send_json(200, {"message": state.pages[name]["route"]})
                else:
                    self._send_json(400, {"message": f"Unknown run_method {run_method}"})
            else:
                self._send_json(404, {"message": f"Unknown POST {path}"})

    return Handler


class TestFrappeBuilderBridge(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.state = _MockFrappeState()
        self.server = _FastHTTPServer(("127.0.0.1", 0), _make_handler(self.state))
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

        self.config = FrappeConfig(
            base_url=f"http://127.0.0.1:{self.port}",
            api_key="testkey",
            api_secret="testsecret",
            allow_publish=False,
            snapshot_dir=Path(self.tmpdir.name),
        )
        self.client = FrappeBuilderClient(self.config)

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.tmpdir.cleanup()

    def test_validate_blocks_uses_official_linter(self) -> None:
        valid = validate_blocks(VALID_PAGE_BLOCKS, kind="page")
        self.assertTrue(valid["valid"])
        self.assertEqual(valid["engine"], "frappe-builder-official-lint")

        missing_body = [{"blockId": "root", "element": "div", "children": []}]
        invalid = validate_blocks(missing_body, kind="page")
        self.assertFalse(invalid["valid"])
        self.assertGreaterEqual(invalid["error_count"], 1)

    def test_validate_route_blocks_reserved_and_catchalls(self) -> None:
        self.assertEqual(validate_route("/agent-smoke-test"), "agent-smoke-test")
        for bad in ("/login", "builder", "/app/home", "/:slug", "<slug>"):
            with self.assertRaises(BridgeError):
                validate_route(bad)

    def test_draft_update_snapshots_and_optimistic_lock(self) -> None:
        res = self.client.update_page_draft(
            "PAGE-0001",
            VALID_PAGE_BLOCKS,
            expected_modified="2026-12-09 07:00:00.000000",
        )
        self.assertEqual(res["modified"], "2026-12-09 07:05:00.000000")
        self.assertTrue(Path(res["snapshot"]["local_snapshot"]).is_file())
        self.assertEqual(len(self.state.snapshot_calls), 1)

        with self.assertRaises(BridgeError):
            self.client.update_page_draft(
                "PAGE-0001",
                VALID_PAGE_BLOCKS,
                expected_modified="stale-timestamp",
            )

    def test_publish_is_double_gated(self) -> None:
        with self.assertRaises(BridgeError):
            self.client.publish_page("PAGE-0001", confirm_publish=False)
        with self.assertRaises(BridgeError):
            self.client.publish_page("PAGE-0001", confirm_publish=True)

        publish_client = FrappeBuilderClient(
            FrappeConfig(
                base_url=self.config.base_url,
                api_key="testkey",
                api_secret="testsecret",
                allow_publish=True,
                snapshot_dir=self.config.snapshot_dir,
            )
        )
        resp = publish_client.publish_page("PAGE-0001", confirm_publish=True)
        self.assertEqual(resp["message"], "home")
        self.assertEqual(self.state.published_calls, ["PAGE-0001"])

    def test_preview_restore_and_upload(self) -> None:
        html = self.client.preview_page_html("PAGE-0001")
        self.assertIn("Preview OK", html)

        snap = self.client.snapshot_page("PAGE-0001", label="Manual test")
        restored = self.client.restore_draft("PAGE-0001", snap["local_snapshot"])
        self.assertEqual(restored["page"], "PAGE-0001")

        sample_file = Path(self.tmpdir.name) / "hero.png"
        sample_file.write_bytes(b"fake-png-bytes")
        upload = self.client.upload_file(sample_file)
        self.assertEqual(upload["message"]["file_url"], "/files/hero.png")

    def test_mcp_stdio_handshake_and_validate_tool(self) -> None:
        messages = [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": "2024-11-05"},
            },
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "validate_blocks",
                    "arguments": {"blocks": VALID_PAGE_BLOCKS, "kind": "page"},
                },
            },
        ]
        stdin_payload = "\n".join(json.dumps(m) for m in messages) + "\n"
        proc = subprocess.run(
            [sys.executable, str(REPO_ROOT / "tools" / "frappe_builder_mcp.py")],
            input=stdin_payload,
            text=True,
            capture_output=True,
            check=True,
        )
        responses = [json.loads(line) for line in proc.stdout.strip().splitlines()]
        self.assertEqual(len(responses), 3)
        self.assertEqual(responses[0]["result"]["serverInfo"]["name"], "frappe-builder-bridge")
        tool_names = [t["name"] for t in responses[1]["result"]["tools"]]
        self.assertIn("update_page_draft", tool_names)
        self.assertIn("publish_page", tool_names)
        call_output = json.loads(responses[2]["result"]["content"][0]["text"])
        self.assertTrue(call_output["valid"])


if __name__ == "__main__":
    unittest.main()

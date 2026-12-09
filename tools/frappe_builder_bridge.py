#!/usr/bin/env python3
"""Safe, zero-dependency Frappe Builder REST/RPC bridge for supervising agents.

Features:
- Draft-only writes (`draft_blocks`) with optimistic concurrency (`modified`)
- Official `frappe-builder` block linter integration (`.agents/skills/frappe-builder/scripts/lint.py`)
- Automatic local JSON snapshots + optional server-side `create_manual_snapshot`
- Double-gated `publish` requiring explicit confirmation + `FRAPPE_ALLOW_PUBLISH=true`
- Route shadowing protection (blocks `/login`, `/builder`, `/app`, root catch-alls)
"""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import mimetypes
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
OFFICIAL_LINT_PATH = REPO_ROOT / ".agents" / "skills" / "frappe-builder" / "scripts" / "lint.py"

FORBIDDEN_ROUTES = {
    "login",
    "builder",
    "app",
    "desk",
    "api",
    "files",
    "assets",
}


class BridgeError(RuntimeError):
    """Raised on configuration, validation, or Frappe API errors."""


def load_dotenv(env_path: Path | None = None) -> dict[str, str]:
    """Parse a simple .env file without overriding already-set environment variables."""
    path = env_path or (REPO_ROOT / ".env")
    loaded: dict[str, str] = {}
    if not path.is_file():
        return loaded
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        loaded[key] = value
        os.environ.setdefault(key, value)
    return loaded


def _load_official_linter():
    if not OFFICIAL_LINT_PATH.is_file():
        return None
    spec = importlib.util.spec_from_file_location("frappe_builder_official_lint", OFFICIAL_LINT_PATH)
    if spec is None or spec.loader is None:
        return None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return getattr(module, "Linter", None)


def normalize_blocks_payload(blocks: str | list[dict[str, Any]] | dict[str, Any]) -> list[dict[str, Any]]:
    """Normalize a block tree input into a list of root block dicts."""
    if isinstance(blocks, str):
        try:
            parsed = json.loads(blocks)
        except json.JSONDecodeError as exc:
            raise BridgeError(f"Invalid JSON in blocks payload: {exc}") from exc
    else:
        parsed = blocks

    if isinstance(parsed, dict):
        parsed = [parsed]
    if not isinstance(parsed, list) or not all(isinstance(item, dict) for item in parsed):
        raise BridgeError("Block tree must be a JSON array containing root block object(s).")
    return parsed


def validate_blocks(
    blocks: str | list[dict[str, Any]] | dict[str, Any],
    kind: str = "page",
    tokens: set[str] | None = None,
    components: set[str] | None = None,
    data_script: str = "",
) -> dict[str, Any]:
    """Validate a Frappe Builder block tree using the official linter when available."""
    roots = normalize_blocks_payload(blocks)
    linter_cls = _load_official_linter()
    issues: list[dict[str, str]] = []

    if linter_cls is not None:
        raw_issues = linter_cls(
            roots,
            tokens=tokens,
            components=components,
            kind=kind,
            data_script=data_script,
        ).run()
        for level, location, message in raw_issues:
            issues.append({"level": level, "location": location, "message": message})
        engine = "frappe-builder-official-lint"
    else:
        engine = "fallback-structural-lint"
        if len(roots) != 1:
            issues.append(
                {
                    "level": "error",
                    "location": "-",
                    "message": f"expected one root block, found {len(roots)}",
                }
            )
        elif kind == "page" and "body" not in (
            roots[0].get("originalElement"),
            roots[0].get("element"),
        ):
            issues.append(
                {
                    "level": "error",
                    "location": "0",
                    "message": 'page root needs originalElement "body", or the page drops its scripts',
                }
            )

    errors = [i for i in issues if i["level"] == "error"]
    warnings = [i for i in issues if i["level"] != "error"]
    return {
        "valid": len(errors) == 0,
        "engine": engine,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "issues": issues,
    }


def validate_route(route: str) -> str:
    """Reject routes that shadow Frappe system routes or root catch-alls."""
    cleaned = route.strip().lstrip("/")
    if not cleaned:
        raise BridgeError("Route cannot be empty.")
    first_segment = cleaned.split("/", 1)[0].lower()
    if first_segment in FORBIDDEN_ROUTES:
        raise BridgeError(
            f"Refusing route '/{cleaned}': shadows reserved Frappe route '/{first_segment}'."
        )
    if first_segment.startswith(":") or first_segment.startswith("<"):
        raise BridgeError(
            f"Refusing root catch-all route '/{cleaned}': would capture /login and /builder."
        )
    return cleaned


@dataclass(frozen=True)
class FrappeConfig:
    base_url: str
    api_key: str
    api_secret: str
    allow_publish: bool = False
    snapshot_dir: Path = REPO_ROOT / "snapshots"
    timeout_seconds: int = 30

    @classmethod
    def from_env(cls, env_path: Path | None = None) -> "FrappeConfig":
        load_dotenv(env_path)
        base_url = os.environ.get("FRAPPE_URL", "").strip().rstrip("/")
        api_key = os.environ.get("FRAPPE_API_KEY", "").strip()
        api_secret = os.environ.get("FRAPPE_API_SECRET", "").strip()
        allow_publish = os.environ.get("FRAPPE_ALLOW_PUBLISH", "false").strip().lower() in (
            "1",
            "true",
            "yes",
        )
        snap_raw = os.environ.get("FRAPPE_SNAPSHOT_DIR", "snapshots").strip() or "snapshots"
        snap_path = Path(snap_raw)
        if not snap_path.is_absolute():
            snap_path = REPO_ROOT / snap_path

        missing = [
            name
            for name, val in (
                ("FRAPPE_URL", base_url),
                ("FRAPPE_API_KEY", api_key),
                ("FRAPPE_API_SECRET", api_secret),
            )
            if not val or val.startswith("your_")
        ]
        if missing:
            raise BridgeError(
                f"Missing Frappe configuration in environment/.env: {', '.join(missing)}. "
                "Copy .env.example to .env and configure your staging Frappe site credentials."
            )
        return cls(
            base_url=base_url,
            api_key=api_key,
            api_secret=api_secret,
            allow_publish=allow_publish,
            snapshot_dir=snap_path,
        )


class FrappeBuilderClient:
    """Thin, safe HTTP client for Frappe Builder DocTypes and methods."""

    def __init__(self, config: FrappeConfig):
        self.config = config

    def _headers(self, content_type: str | None = "application/json") -> dict[str, str]:
        headers = {
            "Authorization": f"token {self.config.api_key}:{self.config.api_secret}",
            "Accept": "application/json",
            "User-Agent": "frappe-builder-supervisor/1.0",
        }
        if content_type:
            headers["Content-Type"] = content_type
        return headers

    def _request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        raw_body: bytes | None = None,
        content_type: str | None = "application/json",
    ) -> Any:
        url = f"{self.config.base_url}{path}"
        if params:
            encoded = urllib.parse.urlencode(
                {
                    k: (json.dumps(v) if isinstance(v, (list, dict)) else str(v))
                    for k, v in params.items()
                    if v is not None
                }
            )
            url = f"{url}?{encoded}"

        body_bytes = raw_body
        if json_body is not None:
            body_bytes = json.dumps(json_body).encode("utf-8")

        req = urllib.request.Request(
            url=url,
            data=body_bytes,
            headers=self._headers(content_type=content_type),
            method=method.upper(),
        )
        try:
            with urllib.request.urlopen(req, timeout=self.config.timeout_seconds) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            err_text = exc.read().decode("utf-8", errors="replace")
            raise BridgeError(f"Frappe HTTP {exc.code} on {method} {path}: {err_text[:600]}") from exc
        except urllib.error.URLError as exc:
            raise BridgeError(f"Unable to reach Frappe site {self.config.base_url}: {exc.reason}") from exc

    def _doc_path(self, doctype: str, name: str | None = None) -> str:
        dt_part = urllib.parse.quote(doctype, safe="")
        if name is None:
            return f"/api/resource/{dt_part}"
        return f"/api/resource/{dt_part}/{urllib.parse.quote(name, safe='')}"

    # --- Read Operations ---

    def list_pages(self, limit: int = 50) -> list[dict[str, Any]]:
        resp = self._request(
            "GET",
            self._doc_path("Builder Page"),
            params={
                "fields": ["name", "page_title", "route", "published", "modified"],
                "limit_page_length": limit,
                "order_by": "modified desc",
            },
        )
        return resp.get("data", [])

    def get_page(self, name: str) -> dict[str, Any]:
        resp = self._request("GET", self._doc_path("Builder Page", name))
        return resp.get("data", {})

    def list_components(self, limit: int = 50) -> list[dict[str, Any]]:
        resp = self._request(
            "GET",
            self._doc_path("Builder Component"),
            params={
                "fields": ["name", "component_name", "modified"],
                "limit_page_length": limit,
            },
        )
        return resp.get("data", [])

    def list_tokens(self, limit: int = 200) -> list[dict[str, Any]]:
        resp = self._request(
            "GET",
            self._doc_path("Builder Token"),
            params={
                "fields": ["name", "token_name", "group", "type", "value", "dark_value"],
                "limit_page_length": limit,
            },
        )
        return resp.get("data", [])

    def preview_page_html(self, name: str) -> str:
        resp = self._request(
            "POST",
            "/api/method/builder.api.get_page_preview_html",
            json_body={"page": name},
        )
        message = resp.get("message", "")
        return message if isinstance(message, str) else json.dumps(message)

    # --- Snapshot & Safe Draft Mutations ---

    def snapshot_page(
        self,
        name: str,
        label: str = "Before agent edit",
        create_remote_snapshot: bool = True,
    ) -> dict[str, Any]:
        page = self.get_page(name)
        self.config.snapshot_dir.mkdir(parents=True, exist_ok=True)
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", name)
        snapshot_path = self.config.snapshot_dir / f"{safe_name}_{stamp}.json"

        payload = {
            "snapshot_time_utc": stamp,
            "label": label,
            "site": self.config.base_url,
            "page": page,
        }
        snapshot_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

        remote_result: dict[str, Any] | None = None
        remote_warning: str | None = None
        if create_remote_snapshot:
            try:
                remote_result = self._request(
                    "POST",
                    self._doc_path("Builder Page", name),
                    json_body={"run_method": "create_manual_snapshot", "label": label},
                )
            except BridgeError as exc:
                remote_warning = f"Local snapshot saved, but remote create_manual_snapshot failed: {exc}"

        return {
            "page": name,
            "local_snapshot": str(snapshot_path),
            "modified": page.get("modified"),
            "remote_snapshot": remote_result,
            "warning": remote_warning,
        }

    def create_page(
        self,
        page_title: str,
        route: str,
        draft_blocks: str | list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        clean_route = validate_route(route)
        doc: dict[str, Any] = {
            "page_title": page_title,
            "route": clean_route,
        }
        if draft_blocks is not None:
            report = validate_blocks(draft_blocks, kind="page")
            if not report["valid"]:
                raise BridgeError(
                    f"Refusing to create page with invalid draft_blocks: {json.dumps(report['issues'])}"
                )
            doc["draft_blocks"] = json.dumps(normalize_blocks_payload(draft_blocks))
        resp = self._request("POST", self._doc_path("Builder Page"), json_body=doc)
        return resp.get("data", {})

    def update_page_draft(
        self,
        name: str,
        draft_blocks: str | list[dict[str, Any]],
        expected_modified: str | None = None,
        auto_snapshot: bool = True,
        force: bool = False,
    ) -> dict[str, Any]:
        roots = normalize_blocks_payload(draft_blocks)
        report = validate_blocks(roots, kind="page")
        if not report["valid"] and not force:
            raise BridgeError(
                f"Block linter found {report['error_count']} error(s); refusing to push draft_blocks: "
                f"{json.dumps(report['issues'])}"
            )

        current = self.get_page(name)
        current_modified = current.get("modified")
        if expected_modified and current_modified and expected_modified != current_modified:
            raise BridgeError(
                f"Optimistic lock conflict on '{name}': expected modified='{expected_modified}', "
                f"but server has '{current_modified}'. Re-read the page and merge before writing."
            )

        snapshot_info = None
        if auto_snapshot:
            snapshot_info = self.snapshot_page(name, label="Auto pre-draft snapshot")

        update_body: dict[str, Any] = {
            "draft_blocks": json.dumps(roots),
        }
        if current_modified:
            update_body["modified"] = current_modified

        resp = self._request("PUT", self._doc_path("Builder Page", name), json_body=update_body)
        return {
            "page": name,
            "modified": resp.get("data", {}).get("modified"),
            "lint": report,
            "snapshot": snapshot_info,
        }

    def restore_draft(
        self,
        name: str,
        snapshot_path: str | Path,
        from_live: bool = False,
    ) -> dict[str, Any]:
        snap_file = Path(snapshot_path)
        if not snap_file.is_file():
            raise BridgeError(f"Snapshot file not found: {snap_file}")
        data = json.loads(snap_file.read_text(encoding="utf-8"))
        page_doc = data.get("page", data)
        field = "blocks" if from_live else "draft_blocks"
        tree = page_doc.get(field) or page_doc.get("blocks")
        if not tree:
            raise BridgeError(f"Snapshot '{snap_file}' does not contain '{field}' or fallback 'blocks'.")
        return self.update_page_draft(name, tree, auto_snapshot=True, force=True)

    def upload_file(self, file_path: str | Path, is_private: bool = False) -> dict[str, Any]:
        target = Path(file_path)
        if not target.is_file():
            raise BridgeError(f"File not found: {target}")

        boundary = f"----FrappeBuilderSupervisor{uuid.uuid4().hex}"
        mime = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        file_bytes = target.read_bytes()

        parts = [
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="is_private"\r\n\r\n'
            f"{'1' if is_private else '0'}\r\n".encode("utf-8"),
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="file"; filename="{target.name}"\r\n'
            f"Content-Type: {mime}\r\n\r\n".encode("utf-8"),
            file_bytes,
            f"\r\n--{boundary}--\r\n".encode("utf-8"),
        ]
        body = b"".join(parts)
        return self._request(
            "POST",
            "/api/method/upload_file",
            raw_body=body,
            content_type=f"multipart/form-data; boundary={boundary}",
        )

    def publish_page(self, name: str, confirm_publish: bool = False) -> dict[str, Any]:
        if not confirm_publish:
            raise BridgeError(
                "Publish gate blocked: pass confirm_publish=True ONLY after visual QA passes "
                "and the user explicitly approves publishing."
            )
        if not self.config.allow_publish:
            raise BridgeError(
                "Publish gate blocked by environment: FRAPPE_ALLOW_PUBLISH is not set to 'true' in .env."
            )
        return self._request(
            "POST",
            self._doc_path("Builder Page", name),
            json_body={"run_method": "publish"},
        )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Safe Frappe Builder CLI bridge")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list-pages", help="List Builder Pages")
    sub.add_parser("list-components", help="List Builder Components")
    sub.add_parser("list-tokens", help="List Builder Tokens")

    p_get = sub.add_parser("get-page", help="Fetch a Builder Page document")
    p_get.add_argument("name")

    p_val = sub.add_parser("validate-blocks", help="Lint a block tree JSON file")
    p_val.add_argument("file", help="Path to JSON file containing blocks array")
    p_val.add_argument("--kind", choices=["page", "component"], default="page")

    p_snap = sub.add_parser("snapshot", help="Save a pre-edit snapshot of a Builder Page")
    p_snap.add_argument("name")
    p_snap.add_argument("--label", default="Before agent edit")
    p_snap.add_argument("--local-only", action="store_true")

    p_create = sub.add_parser("create-page", help="Create a new draft Builder Page")
    p_create.add_argument("--title", required=True)
    p_create.add_argument("--route", required=True)
    p_create.add_argument("--blocks-file")

    p_upd = sub.add_parser("update-draft", help="Validate and push draft_blocks to a Builder Page")
    p_upd.add_argument("name")
    p_upd.add_argument("blocks_file")
    p_upd.add_argument("--expected-modified")
    p_upd.add_argument("--no-snapshot", action="store_true")
    p_upd.add_argument("--force", action="store_true")

    p_rest = sub.add_parser("restore-draft", help="Restore draft_blocks from a saved snapshot JSON")
    p_rest.add_argument("name")
    p_rest.add_argument("snapshot_file")
    p_rest.add_argument("--from-live", action="store_true")

    p_prev = sub.add_parser("preview", help="Render server-side preview HTML for a Builder Page")
    p_prev.add_argument("name")

    p_up = sub.add_parser("upload-file", help="Upload a media file to Frappe File DocType")
    p_up.add_argument("file")
    p_up.add_argument("--private", action="store_true")

    p_pub = sub.add_parser("publish", help="Explicitly publish a Builder Page (double-gated)")
    p_pub.add_argument("name")
    p_pub.add_argument("--yes-publish", action="store_true")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "validate-blocks":
            raw = Path(args.file).read_text(encoding="utf-8")
            result = validate_blocks(raw, kind=args.kind)
            print(json.dumps(result, indent=2))
            return 0 if result["valid"] else 1

        client = FrappeBuilderClient(FrappeConfig.from_env())

        if args.command == "list-pages":
            result = client.list_pages()
        elif args.command == "list-components":
            result = client.list_components()
        elif args.command == "list-tokens":
            result = client.list_tokens()
        elif args.command == "get-page":
            result = client.get_page(args.name)
        elif args.command == "snapshot":
            result = client.snapshot_page(
                args.name,
                label=args.label,
                create_remote_snapshot=not args.local_only,
            )
        elif args.command == "create-page":
            blocks = Path(args.blocks_file).read_text(encoding="utf-8") if args.blocks_file else None
            result = client.create_page(args.title, args.route, draft_blocks=blocks)
        elif args.command == "update-draft":
            blocks = Path(args.blocks_file).read_text(encoding="utf-8")
            result = client.update_page_draft(
                args.name,
                blocks,
                expected_modified=args.expected_modified,
                auto_snapshot=not args.no_snapshot,
                force=args.force,
            )
        elif args.command == "restore-draft":
            result = client.restore_draft(args.name, args.snapshot_file, from_live=args.from_live)
        elif args.command == "preview":
            html = client.preview_page_html(args.name)
            print(html)
            return 0
        elif args.command == "upload-file":
            result = client.upload_file(args.file, is_private=args.private)
        elif args.command == "publish":
            result = client.publish_page(args.name, confirm_publish=args.yes_publish)
        else:
            raise BridgeError(f"Unknown command: {args.command}")

        print(json.dumps(result, indent=2))
        return 0
    except BridgeError as exc:
        print(json.dumps({"error": str(exc)}, indent=2), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

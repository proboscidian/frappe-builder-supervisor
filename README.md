# Frappe Builder Supervising Agent Workspace

A ready-to-run Antigravity workspace for supervising **Frappe Builder** website construction with draft-first guardrails, official block linting, automatic snapshots, double-gated publishing, and multi-viewport Chrome DevTools QA.

## What's Inside

* **`AGENTS.md`** — Always-on supervising rules (draft-first writes, optimistic locking, pre-edit snapshots, explicit publish gate).
* **`.agents/skills/frappe-builder/`** — Official `frappe/builder` skill (`SKILL.md`, schema references, and `scripts/lint.py`).
* **`.agents/plugins/frappe-builder-supervisor/`** — Portable Antigravity workspace plugin bundling:
  * `skills/frappe-builder-supervisor/SKILL.md` (4-phase Supervisor workflow)
  * `mcp_config.json` + `mcp/server.py` (exposes `frappe-builder-bridge` MCP tools automatically when this repo is opened in Antigravity)
* **`tools/frappe_builder_bridge.py`** & **`tools/frappe_builder_mcp.py`** — Zero-dependency Python 3 Frappe Builder CLI and MCP stdio server.
* **`docs/`** — Guardrail playbooks:
  * `DESIGN_SYSTEM.md` — Brand tokens & reusable `Builder Component` map
  * `BLOCK_SCHEMA.md` — Frappe Builder JSON tree rules & traps
  * `SITEMAP_AND_ROUTES.md` — Target routes & dynamic data bindings
  * `QA_RUBRIC.md` & `SEO_AND_A11Y_CHECKLIST.md` — Chrome DevTools QA pass/fail checks
  * `RUNBOOK.md` — Rollback, cache-clearing, and troubleshooting procedures
  * `examples/smoke-test-blocks.json` — Validated starter page JSON for end-to-end smoke testing
* **`tests/test_frappe_builder_bridge.py`** — Automated unit + MCP integration test suite.

---

## Desktop Setup (3 Steps)

### 1. Open This Repo on Your Desktop
Push this folder to GitHub (or copy/sync it) and open it as a project in **Antigravity**.
Make sure the **Chrome DevTools** plugin is enabled on that desktop (and **Figma** if pulling designs from Figma).

### 2. Add Your Staging Frappe Credentials
```bash
cp .env.example .env
```
Edit `.env` with your staging/local Frappe Builder site URL and API key/secret (`Frappe → User → API Access → Generate Keys`):
```dotenv
FRAPPE_URL=https://staging.example.com
FRAPPE_API_KEY=...
FRAPPE_API_SECRET=...
FRAPPE_ALLOW_PUBLISH=false
```
*(Keep `FRAPPE_ALLOW_PUBLISH=false` until you explicitly want to permit live publish calls.)*

### 3. Verify Locally & Run a Smoke Test
```bash
# Run unit + MCP server tests (works offline)
python3 -m unittest discover -s tests -v

# Lint the smoke-test page blocks offline
python3 tools/frappe_builder_bridge.py validate-blocks docs/examples/smoke-test-blocks.json

# Once .env is configured, verify live connectivity:
python3 tools/frappe_builder_bridge.py list-pages

# Optional: create a safe throwaway draft page for visual QA
python3 tools/frappe_builder_bridge.py create-page \
  --title "Agent Smoke Test" \
  --route "/agent-smoke-test" \
  --blocks-file docs/examples/smoke-test-blocks.json
```

Then ask Antigravity in this workspace:
> *"Audit `/agent-smoke-test` in Chrome DevTools across desktop, tablet, and mobile viewports against `docs/QA_RUBRIC.md` and `docs/SEO_AND_A11Y_CHECKLIST.md`."*

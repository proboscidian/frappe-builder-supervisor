---
name: frappe-builder-supervisor
description: >-
  Orchestrate end-to-end Frappe Builder website construction as a supervising
  agent: plan sitemap and design tokens, delegate draft block authoring, run
  official block linting, verify live previews in Chrome DevTools across
  desktop/tablet/mobile viewports, and gate publishing behind snapshots and
  explicit human approval. Use whenever building, redesigning, auditing, or
  publishing pages on a Frappe Builder site.
---

# Frappe Builder Supervisor Workflow

Coordinate Frappe Builder website construction safely across four phases. Always load the companion `frappe-builder` skill (`.agents/skills/frappe-builder/SKILL.md`) for low-level block/component mechanics.

## Phase 1: Discovery & Architecture

1. Verify connectivity and list existing site assets using the `frappe-builder-bridge` MCP server (or `python3 tools/frappe_builder_bridge.py`):
   - `list_pages` — discover routes and avoid shadowing system routes (`/login`, `/builder`, `/app`).
   - `list_tokens` & `list_components` — reuse existing `Builder Token` UUIDs (`var(--<name>)`) and `Builder Component`s before creating new ones.
2. Read workspace playbooks:
   - `docs/DESIGN_SYSTEM.md`
   - `docs/SITEMAP_AND_ROUTES.md`
   - `docs/BLOCK_SCHEMA.md`
3. If a Figma design is provided, extract layout measurements, palette, and typography with the Figma plugin and map them onto `docs/DESIGN_SYSTEM.md`.
4. For multi-page builds, delegate specialized subagents:
   - **Block Author** — writes validated `draft_blocks` JSON trees.
   - **Visual QA** — inspects rendered previews in Chrome DevTools (`1440x900`, `768x1024`, `390x844`).
   - **SEO/A11y Auditor** — checks `docs/SEO_AND_A11Y_CHECKLIST.md`.

## Phase 2: Snapshot & Draft Authoring

1. Before modifying any existing page:
   - Ask the user to close open `/builder` editor tabs for that page.
   - Call `snapshot_page` (saves both a local JSON backup under `snapshots/` and a Frappe `Builder Snapshot` via `create_manual_snapshot`).
2. Author the block tree JSON following `docs/BLOCK_SCHEMA.md` (must keep `originalElement: "body"` on root, units on all CSS lengths, single bare Google Fonts family, and `var(--<doc_name>)` for tokens).
3. Run `validate_blocks` (powered by Frappe's official `lint.py`) — fix **every** error before pushing.
4. Push to `draft_blocks` via `update_page_draft` (passes `modified` for optimistic locking so concurrent edits are never silently clobbered).
5. Call `preview_page_html` (`builder.api.get_page_preview_html`) to confirm server-side Jinja and data scripts render without 500 errors.

## Phase 3: Visual & Functional QA (Chrome DevTools)

1. Open the draft/preview URL in Chrome DevTools.
2. Inspect at Desktop (`1440x900`), Tablet (`768x1024`), and Mobile (`390x844`).
3. Verify every blocking item in `docs/QA_RUBRIC.md`:
   - Zero horizontal overflow
   - Zero broken images or 4xx/5xx requests
   - Zero console errors
   - Clean responsive stacking and contrast
4. Audit against `docs/SEO_AND_A11Y_CHECKLIST.md` (single `<h1>`, meta tags, alt text, focus visibility, LCP image sizing).
5. If any blocking defect is found, return to Phase 2 and re-verify.

## Phase 4: Human Approval & Controlled Publish

1. Present a concise QA summary to the user:
   - Page name, route, and snapshot path
   - Summary of layout/content changes
   - Viewport QA & SEO/A11y pass status
   - Warning of any live-scoped edits (`Builder Token`, `Builder Component`, `Builder Client Script`, data scripts)
2. Wait for explicit user confirmation.
3. Only after approval, call `publish_page` (`confirm_publish=true`), then verify the live route renders cleanly. If stale content appears, consult `docs/RUNBOOK.md` to clear website cache.

# Frappe Builder Supervising Agent — Stack & Blueprint

> **Purpose:** Reference inventory and handoff specification for building a supervising AI agent that plans, constructs, visually verifies, and safely publishes websites in **Frappe Builder** (`frappe/builder`).

---

## 1. Plugins & Agent Skills

Capabilities installed into the supervising agent (and worker subagents):

* **Frappe Builder Official Skill (`frappe/builder`)**
  * Install via: `npx skills add frappe/builder`
  * Provides `SKILL.md` teaching the agent Frappe Builder's block JSON tree schema (`draft_blocks` vs. `blocks`), `Builder Page`, `Builder Component`, `Builder Token`, and safe draft/publish workflows.
* **Browser Automation & Visual QA Plugin**
  * **Chrome DevTools** (`antigravity-plugins-official/plugin/chrome-devtools-plugin`) or Playwright MCP.
  * Used to inspect rendered `/builder` previews and public routes across desktop/tablet/mobile viewports, capture screenshots, verify console/network errors, and run accessibility and LCP/Core Web Vitals audits.
* **Design-to-Code Plugin**
  * **Figma** (`antigravity-plugins-partners/plugin/figma`) or Canva plugin.
  * Reads design frames, spacing, colors, and typography so the supervisor maps mockups into `Builder Token`s and structured block trees.
* **Image / Asset Generation & Optimization Plugin**
  * Generates hero imagery/SVGs and compresses media (WebP/AVIF) before uploading to Frappe's `File` DocType.
* **Documentation Lookup Plugin (`context7`)**
  * Pulls current documentation for Frappe, Vue 3, CSS/Tailwind, and Jinja when authoring scripts or templates.
* **Custom Supervisor Skill (to be authored)**
  * Coordinates specialist roles (*Architect*, *Block Author*, *Visual QA*, *SEO/Perf Auditor*) and enforces explicit approval gates before calling `publish`.

---

## 2. Frappe Add-ins & Site-Side Apps

Apps and extensions installed directly on the Frappe bench hosting the site:

* **`builder` (Frappe Builder App)**
  * Core visual builder providing `Builder Page`, `Builder Component`, `Builder Token`, `Builder Settings`, `Builder Client Script`, and Page Data Scripts.
* **Custom "Builder Supervisor Bridge" Frappe App (Recommended Add-in)**
  * Lightweight custom Frappe app exposing `@frappe.whitelist()` methods for operations that are brittle over raw REST:
    * Atomic updates to `draft_blocks` with JSON schema validation prior to save.
    * Snapshot / rollback hooks storing pre-edit copies of `blocks` and `draft_blocks`.
    * Staging-to-live diffing and gated `publish` execution.
    * Bulk asset upload + URL resolution into `/files/...`.
* **Site-Side Frappe MCP Server App**
  * Options: `EffizienzAgent/mcpserver` (OAuth2, user-scoped permissions, rollback support) or `AlazabDev/mcp-server` (permission boundaries + audit logging).
* **Site Content & Dynamic Data Helpers**
  * Standard Frappe `Web Form`, `Website Settings`, `Blog Post`, or custom DocTypes bound via Builder Page Data Scripts.

---

## 3. Repositories (Reference, Runtime & Tooling)

Repos to clone locally or index for research subagents:

* **Core Frappe Stack**
  * `frappe/builder` — Source of truth for block node structures, HTML/CSS compiler, `Builder Page` controller methods, and bundled `SKILL.md`.
  * `frappe/frappe` — Website router, Jinja context, `File` DocType, REST/RPC API conventions, and permissions.
  * `frappe/bench` — Site provisioning, migrations, `bench clear-website-cache`, and fixture export/import.
* **MCP & Agent Bridge Repos**
  * `EffizienzAgent/mcpserver` or `AlazabDev/mcp-server` — Frappe-native MCP server apps.
  * `rakeshgangwar/erpnext-mcp-server` or `Sena-IT/frappe-mcp-server` — External REST-to-MCP bridges.
  * `ChromeDevTools/chrome-devtools-mcp` or `microsoft/playwright-mcp` — Headless browser inspection and visual QA.
* **Project Config & Fixture Repo (Git-backed)**
  * Dedicated repository storing exported `Builder Page`, `Builder Component`, and `Builder Token` JSON fixtures, custom scripts, and QA baseline screenshots for version control and diffing.

---

## 4. Markdowns (Knowledge Base, Guardrails & Playbooks)

Structured `.md` documents that keep the supervising agent deterministic:

| File | Purpose |
| :--- | :--- |
| `AGENTS.md` / `SUPERVISOR.md` | Role split (Supervisor vs. Builder vs. QA) and hard guardrails (e.g., never mutate live `blocks` directly; always edit `draft_blocks`, inspect preview, then gate `publish`). |
| `DESIGN_SYSTEM.md` | Canonical mapping of brand colors, typography scale, spacing, radii, and dark-mode variables to `Builder Token` IDs, plus reusable `Builder Component` inventory. |
| `BLOCK_SCHEMA.md` | Reference of valid Frappe Builder block JSON node types, layout primitives, responsive breakpoint overrides, and forbidden patterns. |
| `SITEMAP_AND_ROUTES.md` | Target routes, dynamic route patterns, linked Frappe DocTypes for Page Data Scripts, and navigation hierarchy. |
| `SEO_AND_A11Y_CHECKLIST.md` | Meta title/description rules, Open Graph tags, heading hierarchy (`h1`–`h3`), alt text, contrast ratios, and Core Web Vitals budgets. |
| `QA_RUBRIC.md` | Pass/fail visual review rubric (overflows, broken images, mobile collapse, unstyled fallbacks, console errors) used before approving a page. |
| `RUNBOOK.md` | Recovery procedures: clearing website cache, restoring page snapshots, rotating auth tokens, and migrating fixtures between staging and production. |

---

## 5. Connectors & Integrations

Live interfaces wiring the supervisor to Frappe, design inputs, assets, and approvals:

* **Frappe REST / RPC Connector** — Authenticated (`token api_key:api_secret` or OAuth2) client targeting:
  * `/api/resource/Builder Page/<name>` (read/write `draft_blocks`, metadata, scripts)
  * `/api/resource/Builder Component` & `/api/resource/Builder Token`
  * `/api/method/upload_file` (media uploads)
  * `run_method: "publish"` on `Builder Page` (explicit publish gate)
* **Frappe Bench / SSH CLI Connector** — Executes `bench --site <site> clear-website-cache`, `bench export-fixtures`, and site health checks.
* **Headless Browser / DevTools Connector** — Opens preview routes across viewports, captures screenshots, inspects DOM/CSS, and checks HTTP/console errors.
* **Design & Content Connectors** — Figma (layouts/tokens), Google Docs/Drive or Notion (copy & briefs), and GitHub (PRs for JSON fixture snapshots + visual diff reports).
* **Approval / Notification Connector (Optional)** — Slack, Email, or interactive chat confirmation before publishing staging drafts to production.

---

## Supervising Loop (Recommended Execution Flow)

1. **Intake & Plan:** Read brief/design (`Figma` / `SITEMAP_AND_ROUTES.md` / `DESIGN_SYSTEM.md`) and plan tokens, reusable components, and page block trees.
2. **Draft Authoring:** Upsert `Builder Token`s and `Builder Component`s, then write page JSON into `draft_blocks` (never directly to live `blocks`).
3. **Visual & Functional QA:** Load preview route in Chrome DevTools across desktop/tablet/mobile, verify against `QA_RUBRIC.md` and `SEO_AND_A11Y_CHECKLIST.md`, and iterate until clean.
4. **Snapshot & Publish Gate:** Save a pre-publish snapshot/fixture, request human approval, trigger `run_method: "publish"`, and clear website cache if needed.

---

## Handoff Notes (For Continuing on Another Computer)

* **Previous Progress:** Defined the full 5-layer stack above. Installed the **Chrome DevTools** plugin on the original Mac; **Figma** plugin was also recommended if pulling designs from Figma.
* **Suggested Next Steps:**
  1. Scaffold the markdown guardrail files (`AGENTS.md`, `DESIGN_SYSTEM.md`, `BLOCK_SCHEMA.md`, `QA_RUBRIC.md`, `RUNBOOK.md`).
  2. Install the official Frappe Builder skill (`npx skills add frappe/builder`) or inspect `frappe/builder`'s block JSON schema against a target Frappe site.
  3. Build the Frappe REST/MCP connector (or custom Frappe Bridge app) with draft validation, snapshots, and publish gating.

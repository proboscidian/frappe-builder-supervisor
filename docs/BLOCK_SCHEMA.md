# Frappe Builder Block JSON Reference & Linter Rules

> Aligned with the installed official `frappe-builder` skill (`.agents/skills/frappe-builder/reference/blocks.md` and `scripts/lint.py`). Always run `validate-blocks` before pushing any draft tree.

## 1. Root Block Structure (Required)

`blocks` and `draft_blocks` are stored as a **JSON string encoding an array with one root block**:

```json
[
  {
    "blockId": "root",
    "blockName": "body",
    "element": "div",
    "originalElement": "body",
    "baseStyles": {
      "display": "flex",
      "flexDirection": "column",
      "alignItems": "center"
    },
    "children": []
  }
]
```

* **Load-bearing invariant:** `originalElement: "body"` MUST be present on the page root; omitting it silently drops client JS, `window.page_data`, the CSRF token, and `body_html`.
* Every `blockId` across the tree must be unique.

## 2. Elements, Text & Attributes

* `originalElement` renders instead of `element`; update both or omit `originalElement`.
* `innerHTML` is visible/editable in the visual canvas **only** on text elements (`span`, `h1`–`h6`, `p`, `b`, `label`, `a`, `cite`, `li`, `strong`, `em`, `i`, `blockquote`, `summary`, `button`).
* Standard HTML attributes (`src`, `darkSrc`, `alt`, `href`, `target`, `rel`, `placeholder`, `type`, `value`, `title`) go in `attributes`; everything else (`id`, `data-*`, `aria-*`, `role`) goes in `customAttributes`.
* Never target auto-generated `fb-` classes in JS or CSS (they regenerate on render); add explicit semantic names in `classes`.
* Raw HTML embeds (`svg`, `iframe`) use `element: "div"`, `originalElement: "__raw_html__"`, markup in `innerHTML`.

## 3. Styles, Breakpoints & Tokens

* **Units required:** CSS lengths must include units (`"24px"`, `"100%"`, `"1.5rem"`); bare numbers are silently ignored.
* **Breakpoints:** `tabletStyles` apply at `<= 1023px`; `mobileStyles` apply at `<= 576px`.
* **Pseudo-states:** Single colon prefix (`"hover:color"`, `"focus:borderColor"`, `"before:content": "'x'"`). Never use `::before`.
* **No shorthand + longhand mixing:** Server sync/snapshot restore sorts style keys alphabetically; prefer explicit longhands (`paddingTop`, `paddingBottom`, etc.) over mixing `padding` with `paddingTop`.
* **Google Fonts:** `fontFamily` must be a single bare font family (e.g. `"Inter"`), never a fallback stack (`"Inter, sans-serif"`) or `"inherit"`.
* **Background with tokens:** Use `backgroundColor` / `backgroundImage` instead of shorthand `background` when referencing CSS variables (`var(--...)`), because the editor canvas drops `background` containing `var()`.
* **Token references:** Reference a `Builder Token` by its Frappe **document name (UUID)** as `var(--<doc_name>)` — *not* by its human label `token_name`.

## 4. Data Bindings, Repeaters & Jinja Traps

* **Jinja safety:** Block text, attributes, scripts, `head_html`, and `canonical_url` render through Jinja. Avoid raw `{#` (unless inside `{% raw %}`) and never use `.__` (move such JS into a `Builder Client Script`).
* **Repeaters:** Set `isRepeaterBlock: true`, `dataKey: {"key": "...", "comesFrom": "dataScript"}`, and **exactly one** child template block. Source MUST be a list of dicts (a dict or list of strings 500s the live page).
* **Visibility conditions:** Prefer precomputed booleans in the data script rather than complex expressions (`<` and `>` fail live rendering). Never place `visibilityCondition` on a repeater's direct child template.
* **XSS safety:** Bound values render as raw HTML; escape or sanitize user-submitted fields in the data script.

## 5. Full Upstream Reference

For advanced component props, data scripts, and caching behavior, consult:
* `.agents/skills/frappe-builder/SKILL.md`
* `.agents/skills/frappe-builder/reference/blocks.md`
* `.agents/skills/frappe-builder/reference/components.md`
* `.agents/skills/frappe-builder/reference/data-and-scripts.md`
* `.agents/skills/frappe-builder/reference/live-and-cached.md`

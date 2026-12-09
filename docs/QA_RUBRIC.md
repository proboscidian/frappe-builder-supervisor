# Visual & Functional QA Rubric

The supervising agent must evaluate every modified page against this rubric using **Chrome DevTools** before requesting publish approval.

## 1. Required Viewports

Inspect and capture screenshots at all three breakpoints:
* **Desktop:** `1440 x 900`
* **Tablet:** `768 x 1024`
* **Mobile:** `390 x 844`

## 2. Blocking Defects (Automatic FAIL — Must Fix Before Approval)

- [ ] **Horizontal Overflow:** Any unintended horizontal scroll (`document.documentElement.scrollWidth > window.innerWidth`).
- [ ] **Broken Assets:** Any `<img>` with `naturalWidth === 0` or HTTP `4xx`/`5xx` network requests for page assets/scripts.
- [ ] **Runtime Console Errors:** Any uncaught JavaScript exception or failed Frappe API call in the console.
- [ ] **Unreadable Contrast / Overlap:** Overlapping text, clipped buttons, or text unreadable against its background.
- [ ] **Missing Mobile Stacking:** Multi-column grids or navbars that crush or overflow at `390px` width.
- [ ] **Broken Links / Forms:** Primary CTAs with empty `#` or broken target routes; forms failing to submit.

## 3. Visual Polish Checks (Review & Flag Warnings)

- [ ] Consistent section padding and max-width container alignment (`docs/DESIGN_SYSTEM.md`).
- [ ] Typography hierarchy is clear (one `h1`, balanced line lengths, no orphan headings).
- [ ] Global Navbar and Footer match reusable `Builder Component` instances.
- [ ] Above-the-fold hero is balanced and legible without awkward empty space.

## 4. QA Report Format (Required Before Publish)

When reporting readiness to the user, include:
1. Target page name & preview route.
2. Snapshot file path (for instant rollback).
3. Pass/fail status across Desktop, Tablet, and Mobile viewports.
4. Console/network check summary and SEO/A11y check summary.
5. Explicit confirmation prompt asking whether to publish.

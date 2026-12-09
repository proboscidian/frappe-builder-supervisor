# Design System & Frappe Builder Token Map

> Populate this file with your brand's exact values and map each variable to its `Builder Token` name on your Frappe site. Agents must reference these tokens instead of inventing ad-hoc hex colors or font sizes.

## 1. Color Tokens (`Builder Token`)

| Role | Token Name (Frappe) | Light Value | Dark Value (Optional) | Usage |
| :--- | :--- | :--- | :--- | :--- |
| Primary Brand | `color-primary` | `#2563EB` | `#3B82F6` | Primary CTAs, links, active accents |
| Primary Hover | `color-primary-hover` | `#1D4ED8` | `#60A5FA` | Hover states on primary buttons |
| Surface Base | `color-surface` | `#FFFFFF` | `#0F172A` | Page background |
| Surface Muted | `color-surface-muted` | `#F8FAFC` | `#1E293B` | Alternate sections, cards |
| Text Primary | `color-text-primary` | `#0F172A` | `#F8FAFC` | Headings and primary copy |
| Text Secondary | `color-text-secondary` | `#475569` | `#94A3B8` | Subtitles, metadata, captions |
| Border Subtle | `color-border` | `#E2E8F0` | `#334155` | Card borders, dividers |

## 2. Typography Scale

| Role | Font Family | Desktop Size | Mobile Size | Weight | Line Height |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Display / H1 | `Inter` (or brand font) | `48px` | `32px` | `700` | `1.15` |
| Section / H2 | `Inter` | `36px` | `26px` | `700` | `1.2` |
| Card / H3 | `Inter` | `22px` | `18px` | `600` | `1.3` |
| Body | `Inter` | `16px` | `16px` | `400` | `1.6` |
| Small / Label | `Inter` | `14px` | `14px` | `500` | `1.4` |

## 3. Layout & Spacing Rules

* **Max Content Width:** `1200px` centered container with `24px` horizontal padding on mobile (`16px` minimum) and `32px`–`48px` on desktop.
* **Section Vertical Rhythm:** `80px`–`96px` top/bottom padding on desktop; `48px`–`56px` on mobile.
* **Radii:** Cards `12px`, buttons `8px`, badges `9999px`.

## 4. Reusable `Builder Component` Inventory

Sync this table with your Frappe site's `Builder Component` records before generating pages:

| Component Name | Component ID (Frappe) | Exposed Props / Slots | Notes |
| :--- | :--- | :--- | :--- |
| Global Navbar | *(populate after sync)* | Logo, nav links, primary CTA | Reuse on every marketing page |
| Global Footer | *(populate after sync)* | Columns, legal links, copyright | Reuse on every page |
| Hero Section | *(populate after sync)* | Headline, subheadline, CTA, media | Single `h1` per page |
| Feature Grid | *(populate after sync)* | Section heading, cards | 3-col desktop, 1-col mobile |
| CTA Banner | *(populate after sync)* | Heading, description, button | High-contrast surface |

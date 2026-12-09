# SEO, Accessibility & Performance Checklist

Run alongside `docs/QA_RUBRIC.md` prior to publishing any `Builder Page`.

## 1. SEO Fundamentals
- [ ] Unique, descriptive `page_title` (50–60 chars).
- [ ] Meta description set (120–160 chars) with clear page intent.
- [ ] Open Graph tags (`og:title`, `og:description`, `og:image`) configured for shareable pages.
- [ ] Clean semantic route slug (lowercase, hyphenated, no trailing noise).
- [ ] Exactly one `<h1>` per page; headings descend cleanly (`h1` → `h2` → `h3`).

## 2. Accessibility (WCAG 2.1 AA)
- [ ] All meaningful images have descriptive `alt` text; decorative images use empty `alt=""`.
- [ ] Color contrast ≥ `4.5:1` for normal text and ≥ `3:1` for large text / UI components.
- [ ] Interactive controls use semantic `<button>` / `<a href>` elements (not clickable `<div>`s).
- [ ] Keyboard focus order is logical with visible focus outlines.
- [ ] Touch targets on mobile are at least `44 x 44px`.

## 3. Performance & Core Web Vitals
- [ ] Hero / LCP image is compressed (WebP/AVIF preferred), sized appropriately, and not lazy-loaded.
- [ ] Below-the-fold images use `loading="lazy"`.
- [ ] No layout shift (CLS) from unsized images or late-loading web fonts.
- [ ] No unused heavy third-party scripts injected in `Builder Client Script`.

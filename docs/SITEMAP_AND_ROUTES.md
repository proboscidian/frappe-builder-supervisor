# Sitemap, Routes & Dynamic Data Bindings

> Canonical plan of all `Builder Page` routes, their Frappe DocType data bindings, and publication status.

## 1. Site Route Map

| Route | Page Title | Target DocType / Data Script | Status | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `/` | Home | Static (or featured items) | Planned | Main landing page |
| `/about` | About Us | Static | Planned | Team & mission |
| `/pricing` | Pricing | Optional `Item` / Plan DocType | Planned | Tier comparison + FAQ |
| `/contact` | Contact | Frappe `Web Form` | Planned | Lead / inquiry capture |
| `/agent-smoke-test` | Agent Smoke Test | Static | Sandbox | Safe throwaway route for end-to-end QA |

## 2. Dynamic Route Conventions

* Use Frappe Builder's dynamic route syntax (e.g., `/blog/<slug>`) only when paired with a validated **Page Data Script**.
* Every Page Data Script must handle missing/404 records gracefully and never expose restricted fields from private DocTypes.

## 3. Navigation Structure

* **Primary Nav:** Home, About, Pricing, Contact (CTA button).
* **Footer Nav:** Product, Company, Legal (Privacy Policy, Terms).

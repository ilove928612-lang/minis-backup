# Inspection Guide

Use this when cloning or partially emulating a target site. Capture before you build.

## Phase 1 — Visual audit

Capture at three viewports minimum: **1440x900**, **768x1024**, **390x844**.

For every viewport:

- Full-page screenshot (`docs/design-references/original-{viewport}.png`)
- Distinct page states: light/dark mode, hover, open menus, modals, loading, empty, error
- Scroll snapshots at 0%, 25%, 50%, 75%, 100% if the page has scroll-driven motion

`scripts/inspect_site.py` does the screenshot pass automatically. For scroll-driven sites, also run `playwright-cli` and capture intermediate scroll positions manually.

## Phase 2 — Design tokens

Extract concretely with `getComputedStyle` (never eyeball):

- **Colors** — background, foreground (primary/secondary/muted), accent, border, hover, error/success/warning
- **Typography** — family, sizes (h1-h6, body, caption, label), weights, line heights, letter spacing
- **Spacing** — padding/margin scale (look for 4/8/12/16/24/32/48/64 multiples)
- **Border radius** — buttons, cards, avatars, inputs
- **Shadows** — card, dropdown, modal overlay
- **Breakpoints** — when does the layout shift?
- **Icons** — library, custom SVGs, sizes
- **Buttons** — all variants (primary/secondary/ghost/icon/danger)
- **Inputs** — text, textarea, select, checkbox, toggle

Write findings to `docs/research/DESIGN_TOKENS.md`. The `scripts/inspect_site.py` snapshot includes a draft.

## Phase 3 — Component inventory

For each distinct UI block, document:

1. Name (what would you call this component?)
2. Structure (HTML elements / child components)
3. Variants (sizes, colors, states)
4. States (default, hover, active, disabled, loading, error, empty)
5. Responsive behavior
6. Interactions (click, hover, focus, keyboard nav)
7. Animations (transitions, entrance/exit, micro-interactions)

Look for: navigation (top/side/bottom), cards, buttons, forms, modals, dropdowns, tabs, avatars, skeletons, toasts, tooltips.

Write each component to `docs/research/components/<name>.spec.md` using `references/component-spec-template.md`.

## Phase 4 — Layout architecture

- Grid system (CSS Grid? Flexbox? Fixed widths?)
- Column counts per breakpoint
- Max-width of main content area
- Sticky / fixed elements + z-index stack
- Scroll behavior (smooth-scroll lib? sticky pin? infinite scroll? snap?)

## Phase 5 — Tech stack analysis

Check for:

- Framework — `__NEXT_DATA__`, `window.__NUXT__`, `[ng-version]`, `data-reactroot`
- CSS approach — Tailwind utility classes vs CSS modules vs vanilla
- State management — Redux DevTools, React Query patterns in network tab
- API patterns — REST vs GraphQL (`/graphql` in network)
- Font loading — Google Fonts, self-hosted, system stack
- Image strategy — CDN, srcset, WebP/AVIF, lazy
- Animation library — GSAP, Framer Motion, Lenis, CSS-only

Write to `docs/research/TECH_STACK_ANALYSIS.md`.

## Phase 6 — Scroll-driven / parallax detection

Critical: do **not** assume something is click-driven before scrolling. If the target uses scroll-scrubbed motion:

1. Look for a `canvas` element pinned in a sticky wrapper — that's the frame-sequence pattern
2. Check the Network tab: hundreds of sequentially-numbered image URLs = frame sequence
3. Inspect for Lenis (`__lenisVersion` or `data-lenis`) and GSAP (`window.gsap` or `ScrollTrigger`)
4. Measure the section height: 200-400svh outer with a 100svh sticky inner is the tell

If any of these trigger, apply `references/parallax-pattern.md`.

## Output checklist

After inspection, `docs/research/` should contain:

- `DESIGN_TOKENS.md`
- `COMPONENT_INVENTORY.md`
- `LAYOUT_ARCHITECTURE.md`
- `INTERACTION_PATTERNS.md`
- `TECH_STACK_ANALYSIS.md`
- `components/*.spec.md` — one per section
- `network-manifest.json` — produced by `inspect_site.py`
- `snapshot-{viewport}.json` — produced by `inspect_site.py`

## Ethical constraints

- Do not bypass auth, paywalls, bot protections, or private areas
- Only clone content the user is authorized to inspect and use
- Treat output as an implementation reference, not a license transfer for brand assets, copy, or fonts
- For premium typefaces, swap to a permissively-licensed equivalent unless the user owns the license

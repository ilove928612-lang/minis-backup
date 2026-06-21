---
name: parallax-web-design
description: Build, clone, or recreate high-end scroll-scrubbed parallax splash pages. Triggers on requests to clone a website, reverse-engineer a landing page, build a parallax splash, recreate a scroll-driven hero, extract a video into a frame sequence, or reproduce a Terminal Industries / Apple / Stripe-style scroll experience. Bundles a Playwright reconnaissance script, an auto-installing ffmpeg pipeline, React + vanilla starter components, and the clean-room scroll-scrubbed canvas pattern.
---

# Parallax Web Design

Unified skill for two related jobs that almost always overlap on premium splash work:

1. **Clone a target site** — inspect, extract design tokens, write component specs, rebuild faithfully
2. **Build the parallax** — scroll-scrubbed canvas frame sequence (the Terminal Industries pattern) with full asset pipeline

Most "clone this site" requests for high-end marketing pages turn into "and reproduce the scroll thing too." Treat both halves as one flow.

## CRITICAL — Communication style with the user

**Assume the user is non-technical unless they prove otherwise.** Most users invoking this skill are designers, marketers, or founders — not frontend engineers. Translate accordingly.

### Rules

1. **Ask at most one question to start.** Never dump the 17-question bank on the user. Open with a single, plain-language prompt and infer the rest.
2. **No jargon in user-facing questions.** Banned terms: "frame count," "WebP," "AVIF," "devicePixelRatio," "scrub," "ScrollTrigger," "300svh," "DPR," "object-fit cover," "CRF," "lazy load," "IntersectionObserver." If you need to surface a choice, translate.
3. **Smart defaults, not configuration.** Default to premium tier (240 frames, 1920x1080 desktop / 1080x1920 mobile, WebP quality 82). Only ask the user to choose if they explicitly say "I want to tune this."
4. **Show, don't spec.** Confirm with screenshots, not validation checklists. "Here's what it looks like — change anything?" beats "scroll progress reaches first and last intended visual beats."
5. **Hide the plumbing.** Don't mention `docs/research/components/<name>.spec.md`, ffmpeg flags, or template directory paths. Run the scripts; report outcomes in plain English.
6. **Run, don't instruct.** When the user gives you input (URL or video file), run `scripts/start.py` yourself. Do NOT tell the user to "open a terminal and type python …".

### The opener

When the user invokes this skill with no context, send ONE message:

> "Drop a URL (to clone) or a video file path (to turn into a scrolling splash) — or just describe the vibe and I'll suggest something. I'll handle the rest."

If the user has already given enough context (URL pasted, video path attached, clear "build a parallax splash like X" ask), skip the opener and go.

### The translation table (use these phrasings)

| Don't say | Say |
|---|---|
| "Choose simple / premium / high-end (90-180 / 200-300 / 300-450 frames)" | "How polished should this feel — quick demo, polished marketing page, or wow-everyone showcase?" |
| "Pick desktop and mobile target dimensions" | "I'll size it for normal screens and phones unless you have specific dimensions in mind." |
| "Choose WebP or AVIF, quality 0-100" | (don't ask — default to WebP 82) |
| "Configure prefers-reduced-motion fallback" | (don't ask — always include a static fallback) |
| "Set up GSAP ScrollTrigger and Lenis smooth scrolling" | "I'll wire up the scroll animation." |
| "Run scripts/extract_frames.py with these args" | "Extracting frames now — one moment." |

### If `AskUserQuestion` is available

Use it for the opener with two clear options + free-text fallback. Never use it to drill into technical sub-options. Example:

```
question: "What are we building?"
options:
  - "Clone this site (I have a URL)" — proceeds to recon
  - "Scroll splash from a video (I have a file)" — proceeds to extraction
  - (free-text: user describes the vibe)
```

### The advanced bank still exists

For power users who explicitly ask for full control ("give me all the options," "I want to tune frame count and codec," etc.), the 17-question bank in `references/parallax-pattern.md` is available. Use it only when invited.

## Capabilities

| Capability | Provided by |
|---|---|
| Auto-install ffmpeg (Windows / Linux / macOS-hint) | `scripts/install_ffmpeg.py` |
| Video → WebP/AVIF frame sequence | `scripts/extract_frames.py` |
| Optimize an existing frame folder | `scripts/optimize_frames.py` |
| Playwright reconnaissance (screenshots, design tokens, assets) | `scripts/inspect_site.py` |
| React starter (`<ParallaxSplash>` + hook) | `templates/parallax-react/` |
| Vanilla JS/HTML starter | `templates/parallax-vanilla/` |
| Cloning methodology + spec template | `references/inspection-guide.md`, `references/component-spec-template.md` |
| Computed-style extraction snippets for `playwright-cli eval` | `references/browser-extraction-snippets.md` |
| Clean-room parallax architecture (Terminal Industries pattern) | `references/parallax-pattern.md` |
| ffmpeg recipe book | `references/ffmpeg-frame-extraction.md` |
| `TARGET.md` template | `references/target-template.md` |

## When to use this skill

- "Clone this website" / "rebuild this landing page" / "make a copy of …"
- "Build a parallax splash" / "scroll-scrubbed hero" / "canvas frame sequence"
- "Recreate the Terminal Industries scroll experience"
- "Turn this video into a scroll animation"
- "Extract frames from this MP4" / "convert this animation to a WebP sequence"
- Any premium marketing splash with sticky-pinned scroll motion

## Workflow

### Frictionless fast path (default for non-technical users)

For the common cases — pasted URL or video path — use the one-shot orchestrator:

```bash
python scripts/start.py <url-or-video-path>
```

It auto-detects input type, runs recon or frame extraction, and stages a ready-to-edit project. Use this BEFORE falling into the manual phase-by-phase flow below. Only drop into the manual flow if:

- The user explicitly asks for the manual flow
- `start.py` reports something that needs a user decision (e.g. ambiguous input)
- The user is doing something `start.py` doesn't cover (multi-page clone, custom acronym morph, etc.)

### A. Cloning a site (with or without parallax) — manual phases

1. **Intake** — confirm scope (pages, fidelity, parallax y/n) using `references/target-template.md`. If the user already gave a URL, infer "home page, pixel-perfect" and proceed.
2. **Recon** — `python scripts/inspect_site.py <url> ./docs`. Produces:
   - `docs/design-references/original-{desktop,tablet,mobile}.png`
   - `docs/research/snapshot-{viewport}.json`
   - `docs/research/DESIGN_TOKENS.md` (draft)
   - `docs/research/network-manifest.json`
   - `docs/research/console-errors.txt`
3. **Detect parallax** — check `snapshot-desktop.json` for `assets.canvasCount > 0` and scan `network-manifest.json` for numbered image patterns (frame sequences). If found, also apply the parallax half of the flow.
4. **Foundation** — set up fonts, global CSS tokens, download assets. If the project is a Next.js + Tailwind v4 + shadcn target (the Mood-Global cloner pattern), copy `oklch` design tokens from extraction into `globals.css`.
5. **Component loop** — walk the page top-to-bottom, writing one spec per section using `references/component-spec-template.md`, then implementing it. Do NOT batch — write spec, implement, verify, then next section.
6. **Visual QA** — `playwright-cli` screenshot the local clone at desktop + mobile, diff against `docs/design-references/original-*.png`, fix gaps before declaring done.

### B. Building a parallax splash from scratch

1. **Intake** — ask only what's needed. The full question bank is in `references/parallax-pattern.md`; the high-signal ones are:
   - Source: video or pre-rendered frames?
   - Desktop dims (default 1920x1080), mobile dims (default 1080x1920)
   - Frame count tier: simple (90-180), premium (200-300), high-end (300-450)
   - Stack: React, vanilla, Vue, Next.js?
2. **Assets** — if input is a video:
   - `python scripts/install_ffmpeg.py` (one time)
   - `python scripts/extract_frames.py source.mp4 ./public/assets/frames/desktop --count 300 --width 1920`
   - `python scripts/extract_frames.py source.mp4 ./public/assets/frames/mobile  --count 300 --width 1080 --height 1920`
   If input is pre-rendered frames, use `optimize_frames.py` instead.
3. **Component** — copy from `templates/parallax-react/` (React + hook) or `templates/parallax-vanilla/` (no framework). Both implement the clean-room pattern: 300svh outer, 100svh sticky, DPR-aware canvas, batched lazy load, IntersectionObserver, reduced-motion fallback.
4. **Wire copy** — replace headline / sub / scroll hint props. Keep text as real DOM for accessibility and SEO; the canvas stays `aria-hidden`.
5. **Validate** — run through the checklist in `references/parallax-pattern.md`. Capture `playwright-cli screenshot` at desktop and mobile, scroll-sample at 0/25/50/75/100%, check console.

### C. Combined (clone + parallax)

Run A through step 3, then drop into B from step 2 for the parallax section only. Everything else in the page follows the component loop. The parallax section's spec lives in `docs/research/components/parallax-splash.spec.md` like any other component.

## Stack recommendations

| Context | Default |
|---|---|
| New clone project | Next.js 16 + Tailwind CSS v4 + shadcn/ui + TypeScript strict |
| Adding parallax to existing repo | Match the existing stack — the React component in `templates/parallax-react/` drops into any React app; the vanilla template drops into any HTML build |
| Splash-only standalone | `templates/parallax-vanilla/` — zero dependencies, one HTML + JS + CSS |

The Next.js path mirrors the Mood-Global cloner template structure: `src/app/`, `src/components/ui/`, `src/lib/utils.ts`, `public/images/`, `public/videos/`, `docs/research/`, `docs/design-references/`. AGENTS.md guidance lives in `references/target-template.md`.

## Important rules

- **Inspect before building.** Never eyeball values — use `getComputedStyle` via the snippets in `references/browser-extraction-snippets.md`.
- **Do not bypass auth, paywalls, bot protections.** Clone only content the user is authorized to inspect.
- **Use the pattern, not the identity.** The architecture is from terminal-industries.com inspection; do NOT copy their assets, copy, fonts, or brand design.
- **Real DOM text over canvas.** Hero headlines must be `<h1>` etc., not baked into the frame sequence — accessibility, SEO, and dark-mode flexibility all require it.
- **Honor `prefers-reduced-motion`.** Every splash ships with a fallback. The templates do this; if you write custom motion, you must too.
- **Cap asset budgets.** Desktop sequence under 30 MiB premium / 15 MiB simple; mobile under 10 MiB ideally. If you blow it: lower quality, reduce count, crop tighter.
- **One section, one spec.** When cloning, never batch-implement multiple sections without writing their specs first.

## Browser verification gate

Per the user's Rule 7, frontend builds require browser verification before declaring complete. After implementation:

1. Start dev server
2. `playwright-cli open <local-url>`
3. Wait 2-3s, then `playwright-cli screenshot`
4. `playwright-cli console` — zero errors expected
5. Compare screenshot to `docs/design-references/original-*.png`
6. Report URL tested / screenshot taken / console errors / verdict (PASS/FAIL/PARTIAL)

Bypass only with `CLAUDE_BYPASS_BROWSER_VERIFY=1`.

## File map

```
parallax-web-design/
├── SKILL.md                              # this file
├── agents/
│   ├── claude.yaml                       # Claude Code agent config
│   └── openai.yaml                       # Codex agent config
├── references/
│   ├── inspection-guide.md               # clone methodology
│   ├── component-spec-template.md        # per-section spec
│   ├── browser-extraction-snippets.md    # getComputedStyle / asset extraction
│   ├── parallax-pattern.md               # canvas frame-sequence architecture
│   ├── ffmpeg-frame-extraction.md        # ffmpeg recipes
│   └── target-template.md                # TARGET.md scaffold
├── scripts/
│   ├── install_ffmpeg.py                 # cross-platform ffmpeg installer
│   ├── extract_frames.py                 # video → numbered frames
│   ├── optimize_frames.py                # resize/recompress existing frames
│   ├── inspect_site.py                   # Playwright recon
│   └── README.md
├── templates/
│   ├── parallax-react/                   # <ParallaxSplash> + hook + CSS
│   ├── parallax-vanilla/                 # index.html + js + css
│   └── target-project/                   # AGENTS.md / TARGET.md / INSPECTION_GUIDE.md stubs
└── assets/                                # poster placeholder, etc.
```

## Supermemory reference

For the long-form pattern doc (Terminal Industries inspection notes, intake question bank, draw-loop variants), query:

```bash
python ~/.claude/skills/supermemory/scripts/company_memory.py query \
  --q "Parallax Web Design" --container parallax_web_design
```

That container is NOT in the default search scope — you must pass `--container parallax_web_design` explicitly.

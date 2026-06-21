# TARGET.md — Clone Configuration

Copy this into the **project root** (not the skill directory) as `TARGET.md` and fill in before running the skill on a new clone.

```markdown
# Target Website

## URL
<!-- The site we're cloning -->
https://example.com

## Scope

### Pages to Replicate
- [x] Home page
- [ ] (add more)

### Fidelity Level
- [ ] **Pixel-perfect** — exact match in colors, spacing, typography, animations
- [ ] **High fidelity** — visually similar, same layout and feel, minor deviations OK
- [ ] **Structural** — same layout and components, custom styling acceptable

### Parallax / Scroll-driven Content
<!-- If the target has scroll-scrubbed animation, fill these in -->
- [ ] Frame sequence detected (canvas + numbered images in network tab)
- [ ] Source video available: <path or URL>
- [ ] Need to render new frames from scratch (Codex / 3D source)
- [ ] Desktop dimensions: <e.g. 1920x1080>
- [ ] Mobile dimensions: <e.g. 1080x1920>
- [ ] Target frame count: <90-450>

### In Scope
- Visual layout and styling
- Component structure and interactions
- Responsive design
- Scroll-driven motion (if present)
- Mock data for demo purposes

### Out of Scope
- Real backend / database
- Authentication
- Real-time features
- (adjust as needed)

## Why
<!-- One sentence — portfolio piece, demo, internal tool, etc. -->

## Customization Plans
<!-- After base clone is built, what changes do you want? -->
- (none — pure emulation)
```

## How to use this in a clone session

1. Run `python scripts/inspect_site.py <url> ./docs` to populate `docs/research/` and `docs/design-references/`
2. Skim the snapshot JSON to see whether the target uses scroll-driven canvas (check `assets.canvasCount` and the network manifest for numbered image patterns)
3. Fill in `TARGET.md` based on what you found, especially the parallax section
4. Decide stack: Next.js + Tailwind v4 + shadcn matches the Mood-Global cloner template; vanilla works for splash-only builds
5. Walk the page top-to-bottom, writing one `docs/research/components/<name>.spec.md` per section before implementing
6. For the parallax section, apply `references/parallax-pattern.md` and use a starter from `templates/`

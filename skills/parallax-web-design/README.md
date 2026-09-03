# Parallax Web Design — Claude Skill

A Claude Code (and Codex) skill that bundles two related jobs that almost always overlap on premium splash work:

1. **Clone a target site** — inspect, extract design tokens, write component specs, rebuild faithfully
2. **Build the parallax** — scroll-scrubbed canvas frame sequence (the Terminal Industries pattern) with full asset pipeline

## What's in the box

| Capability | File |
|---|---|
| Auto-install ffmpeg (Windows / Linux; macOS hint) | [`scripts/install_ffmpeg.py`](scripts/install_ffmpeg.py) |
| Video → WebP/AVIF frame sequence | [`scripts/extract_frames.py`](scripts/extract_frames.py) |
| Optimize an existing frame folder | [`scripts/optimize_frames.py`](scripts/optimize_frames.py) |
| Playwright reconnaissance (screenshots, design tokens, assets) | [`scripts/inspect_site.py`](scripts/inspect_site.py) |
| React starter (`<ParallaxSplash>` + hook + CSS) | [`templates/parallax-react/`](templates/parallax-react/) |
| Vanilla HTML/JS/CSS starter | [`templates/parallax-vanilla/`](templates/parallax-vanilla/) |
| Cloning methodology | [`references/inspection-guide.md`](references/inspection-guide.md) |
| Component spec template | [`references/component-spec-template.md`](references/component-spec-template.md) |
| Browser extraction snippets | [`references/browser-extraction-snippets.md`](references/browser-extraction-snippets.md) |
| Clean-room parallax architecture | [`references/parallax-pattern.md`](references/parallax-pattern.md) |
| ffmpeg recipes | [`references/ffmpeg-frame-extraction.md`](references/ffmpeg-frame-extraction.md) |
| `TARGET.md` template | [`references/target-template.md`](references/target-template.md) |

## Install

Drop the directory into your Claude skills folder:

```bash
git clone https://github.com/FC-FUZ/parallax-web-design ~/.claude/skills/parallax-web-design
```

The skill auto-registers from `SKILL.md`. Verify with `/help skills` in Claude Code.

For Codex, mirror the path:

```bash
git clone https://github.com/FC-FUZ/parallax-web-design ~/.codex/skills/parallax-web-design
```

## When does it trigger

- "Clone this website" / "rebuild this landing page" / "make a copy of …"
- "Build a parallax splash" / "scroll-scrubbed hero" / "canvas frame sequence"
- "Recreate the Terminal Industries scroll experience"
- "Turn this video into a scroll animation"
- "Extract frames from this MP4"

## Quick start

One command. The skill auto-detects whether you handed it a URL (clone) or a video (parallax) and runs the right pipeline.

```bash
python scripts/start.py https://example.com           # clone a site
python scripts/start.py ./my-brand-video.mp4          # turn a video into a scroll splash
python scripts/start.py ./video.mp4 --polish wow      # high-end 360-frame showcase
```

**Polish tiers** — no need to know frame counts:

| Tier | Use for | Frames |
|---|---|---|
| `quick` | Demo / prototype | 90 |
| `standard` | Standard splash | 180 |
| `polished` *(default)* | Premium marketing page | 240 |
| `wow` | Showcase / high-end | 360 |

That's it. ffmpeg auto-installs the first time you run a video build. Playwright (for cloning) is the only thing you'll need to install yourself once: `pip install playwright && python -m playwright install chromium`.

## Talking to the agent

If you're using this skill inside Claude Code or Codex, just paste a URL or drop a video path into chat. The agent runs `start.py` for you — you never need to open a terminal. The agent is also instructed to ask exactly one plain-English question if it needs more context, never a bank of technical questions.

## Advanced — phase-by-phase control

Power users who want to tune codec quality, frame counts, batching, or do multi-page clones can call the underlying scripts directly. See [`scripts/README.md`](scripts/README.md) for individual script docs.

## Architecture: the parallax pattern

A tall scroll section drives a sticky full-viewport stage that renders an image sequence into a `<canvas>`, with real-DOM text overlaid on top.

- **Outer:** `position: relative; overflow: clip; height: 300svh`
- **Sticky stage:** `position: sticky; top: 0; height: 100svh`
- **Canvas:** `position: absolute; inset: 0`, `aria-hidden`, DPR-aware drawing
- **Copy layer:** sticky, real DOM (`<h1>`, `<p>`) above canvas — accessibility + SEO
- **Loading:** eager poster frame, then `IntersectionObserver`-triggered batched lazy load
- **Reduced motion:** collapses to a static poster

Full spec in [`references/parallax-pattern.md`](references/parallax-pattern.md).

## ffmpeg

`scripts/install_ffmpeg.py` resolves ffmpeg in this order:

1. Cached install at `~/.cache/parallax-web-design/ffmpeg/bin/ffmpeg[.exe]`
2. System PATH
3. Auto-download from [BtbN/FFmpeg-Builds](https://github.com/BtbN/FFmpeg-Builds/releases) (Windows / Linux)

macOS: BtbN doesn't ship macOS builds — install with `brew install ffmpeg`.

## Asset budgets

| Tier | Frames | Desktop total | Mobile total |
|---|---|---|---|
| Simple | 90-180 | <15 MiB | <8 MiB |
| Premium | 200-300 | <30 MiB | <12 MiB |
| High-end | 300-450 | <50 MiB | <18 MiB |

If you blow the budget: lower quality (75-78), reduce count, or crop tighter.

## Ethical use

- Do not bypass auth, paywalls, or bot protections
- Clone only content you are authorized to inspect and use
- Treat the output as an implementation reference, not a license transfer for brand assets, copy, or fonts
- For premium typefaces, swap in a permissively-licensed equivalent unless you own the license

## Origin

- Parallax pattern: clean-room derivation from inspection of [terminal-industries.com](https://terminal-industries.com)
- Clone methodology: extended from [Mood-Global-Services/How-to-Clone-Website](https://github.com/Mood-Global-Services/How-to-Clone-Website---Claude-Skills)
- ffmpeg binaries: [BtbN/FFmpeg-Builds](https://github.com/BtbN/FFmpeg-Builds)

## License

MIT — see [LICENSE](LICENSE).

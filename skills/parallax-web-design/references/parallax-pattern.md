# Parallax Pattern — Scroll-Scrubbed Frame Sequence

The default architecture for premium splash pages in this skill. Derived clean-room from inspection of terminal-industries.com. Use the structure, not the identity — never copy proprietary assets, copy, or brand design.

## Intake — ask before building

**Default for non-technical users:** ask ONE question, accept defaults, run `scripts/start.py`. Do NOT walk through this question bank unless the user explicitly asks for full control. See "User Communication Style" in SKILL.md for the canonical opener.

**The advanced bank below is for power users who say things like "give me all the options," "I want to tune frame count and codec," or "let me configure the loading strategy."** Stop after the user answers each block — don't dump all 17 at once. Skip any the user already answered.

### Block 1 — Source

1. Do you already have a finished animation or video for the splash sequence, or should the sequence be generated / rendered from scratch?
2. If you have a video or animation, what is the source format, duration, frame rate, resolution, and intended crop?
3. Do you need separate desktop and mobile sequences, or should one art direction adapt to both?

### Block 2 — Dimensions & smoothness

4. What desktop target size should the sequence support? (default: 1920x1080)
5. What mobile target size should the sequence support? (default: 1080x1920)
6. How smooth should the scroll scrub feel? Simple (90-180 frames), premium (200-300), Terminal-style high-end (300-450).
7. Should the assets be delivered as numbered frames (WebP / AVIF) or extracted from a video by this skill?

### Block 3 — Assets

8. If frames are pre-supplied: do they all share the exact same dimensions and naming pattern?
9. What poster frame should appear immediately on load before the rest of the sequence is ready?
10. What reduced-motion fallback should be used? Static image, short non-scroll animation, or simplified video?
11. Are there layered assets for foreground/midground/background parallax, or is the sequence fully pre-rendered?

### Block 4 — Brand & rights

12. What brand assets are required: logo, colors, typography, product imagery, textures, icons, or 3D renders?
13. Does the user have rights to use all supplied images, videos, logos, product shots, typefaces, and rendered assets?
14. What text/copy must remain real DOM over the canvas for accessibility and SEO?

### Block 5 — Scope & constraints

15. What visual states or beats should map to scroll milestones? Opening frame, reveal moment, product close-up, transition, ending frame.
16. Are there performance constraints — mobile bandwidth limits, maximum bundle size, target device classes?
17. Should this skill create, process, optimize, and validate the image sequence, or only wire in user-supplied assets?

### High-signal subset

If the user gives you a URL and says "build me something like this," collapse to just these four and infer the rest:

- **Source**: video file? pre-rendered frames? reference video URL? render from scratch?
- **Dimensions**: desktop default 1920x1080, mobile default 1080x1920 — confirm or override
- **Smoothness tier**: simple 90-180 / premium 200-300 / high-end 300-450
- **Stack**: React, Next.js, vanilla, Vue, or "match existing repo"

Use `AskUserQuestion` with these four if you want a one-shot answer; otherwise just ask in chat.

## Architecture (one sentence)

A tall scroll section drives a sticky full-viewport stage that renders an image sequence into a `<canvas>`, with real-DOM text overlaid on top.

## Motion stack

- **Smooth scroll:** Lenis (or equivalent). Optional but recommended on desktop.
- **Scroll orchestration:** GSAP ScrollTrigger with `scrub: true`, `start: "top top"`, `end: "bottom bottom"`. The starter templates in `templates/` use plain `window.scroll` + a `BoundingClientRect` calculation to stay framework-independent — swap in ScrollTrigger if the project already depends on GSAP.
- **Text segmentation:** GSAP SplitText or `split-type` for per-line / per-character reveals.
- **Rendering:** `<canvas>` 2D context drawing an image sequence frame-by-frame. Do NOT use a `<video>` element seeked by JS — seek precision is unreliable across browsers.

## DOM shape

```text
section.splash-sequence[data-frame-count]
  div.sequence-background-wrapper        // sticky, 100svh
    img.sequence-poster[aria-hidden]     // first paint
    canvas.sequence-canvas[aria-hidden]  // frame sequence
  div.splash-copy-layer                  // sticky, real DOM text
    h1.splash-title
    p.splash-support
  div.scroll-indicator[aria-hidden]      // fixed on desktop, absolute on mobile
```

## Geometry

- Outer section: `position: relative; overflow: clip; height: ~300svh`
- Sticky stage: `position: sticky; top: 0; height: 100svh`
- Canvas: `position: absolute; inset: 0; width: 100%; height: 100%`
- Copy layer: `position: sticky; top: 0; height: 100svh; z-index: 2; pointer-events: none`
- Scroll indicator on desktop: `position: fixed; mix-blend-mode: difference; z-index: 20`

## Canvas math (load-bearing)

```js
function resizeCanvas(canvas, ctx) {
  const dpr = window.devicePixelRatio || 1;
  const { width, height } = canvas.getBoundingClientRect();
  canvas.width = Math.round(width * dpr);
  canvas.height = Math.round(height * dpr);
  canvas.style.width = `${width}px`;
  canvas.style.height = `${height}px`;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  return { width, height };
}

function coverRect(image, boxW, boxH) {
  const scale = Math.max(boxW / image.naturalWidth, boxH / image.naturalHeight);
  const w = image.naturalWidth * scale;
  const h = image.naturalHeight * scale;
  return { x: (boxW - w) / 2, y: (boxH - h) / 2, w, h };
}

function drawFrame(ctx, canvas, image) {
  const { width, height } = canvas.getBoundingClientRect();
  const r = coverRect(image, width, height);
  ctx.clearRect(0, 0, width, height);
  ctx.drawImage(image, r.x, r.y, r.w, r.h);
}
```

## Progress → frame index

```js
const rect = section.getBoundingClientRect();
const totalRange = rect.height - window.innerHeight;
const progress = Math.min(1, Math.max(0, -rect.top / totalRange));
const frameIndex = Math.floor(progress * (frames.length - 1));
```

Only draw when `frameIndex` changes. Draw inside `requestAnimationFrame`.

## Frame loading strategy

1. Eagerly load frame 0 (or whichever poster frame is closest to the opening visual)
2. Defer the rest until an `IntersectionObserver` says the section is near viewport (200px rootMargin)
3. Load in batches (default 8) — `Promise.all` per batch, sequential between batches
4. Use `image.decoding = "async"` and let the browser pipeline
5. Prefer `createImageBitmap` if you need to keep main-thread cost lowest (not needed for typical sequences)

## Responsive sequences

Always ship distinct desktop and mobile sets:

| Tier | Desktop | Mobile |
|---|---|---|
| Simple splash | 90-180 frames | 90-180 frames |
| Premium splash | 200-300 frames | 200-300 frames |
| High-end scrub | 300-450 frames | 240-360 frames |

Desktop typical: 1920x1080 (or 2560x1440 for ultra). Mobile typical: 1080x1920 portrait. Pick the set **before** loading any frame — never load both.

## Reduced-motion

Honor `prefers-reduced-motion: reduce`:

- Skip scroll listener
- Collapse outer section to 100svh
- Hide canvas, show the poster image as the splash
- Optional: show a short non-scroll animation instead of the static poster

## Asset pipeline

Use the scripts in this skill:

1. `scripts/install_ffmpeg.py` once
2. `scripts/extract_frames.py video.mp4 ./public/assets/frames/desktop --count 300 --width 1920`
3. `scripts/extract_frames.py video.mp4 ./public/assets/frames/mobile  --count 300 --width 1080 --height 1920`
4. Pick a poster: copy `frame_0001.webp` to `./public/assets/poster.webp` (or pick a more striking mid-sequence frame)

## Common pitfalls

- Forgetting `position: relative; overflow: clip` on the outer section — sticky child won't pin
- Drawing the image before `image.complete` is true — flashes / blanks
- Using `image.complete` from a stale closure — reload on resize
- Loading frames at full FPS (60 frames/sec source × 4 sec = 240 frames at 60 FPS); use the count target, not the source FPS
- Shipping the desktop set to mobile — bandwidth disaster
- Pinning canvas at `position: fixed` instead of sticky — breaks parallax exit when the section ends
- Animating both `top` and `transform` simultaneously — pick `transform` for GPU acceleration

## Follow-on sections that reuse this pattern

- Acronym morph: pin 200svh section, animate source-letter positions into target acronym positions on scrubbed progress
- Fullscreen feature stack: pin media canvas, scrub through feature copy with cross-fades
- Vertical progress rail: `transform: scaleY(progress)` from 0.07 to 1
- Line-by-line text reveal: split text, animate opacity + `translateY` per line on scrub
- Exit parallax: after the main scrub completes, translate the sticky visual `yPercent: 0 → 50` with linear easing as the section leaves

## Validation checklist

- [ ] No console errors
- [ ] Poster / first frame is non-blank within 100ms of load
- [ ] Canvas scales correctly with `devicePixelRatio` on retina
- [ ] Scroll progress reaches first AND last intended visual beats
- [ ] Desktop and mobile crops both look correct (run Playwright at 1440x900 and 390x844)
- [ ] Reduced-motion fallback works (toggle in DevTools rendering panel)
- [ ] Network cost is acceptable for the target audience (check total bytes for the sequence)
- [ ] No layout shift when frames swap in

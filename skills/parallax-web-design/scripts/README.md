# Scripts

Helpers for the parallax-web-design skill. All are stdlib-only Python except `inspect_site.py` (Playwright).

## start.py — frictionless entry point

Use this first. Auto-detects URL vs video file and runs the appropriate pipeline with sensible defaults.

```bash
python start.py https://example.com                         # clone mode -> recon
python start.py ./brand-video.mp4                            # parallax mode -> frames + template
python start.py ./video.mp4 --polish wow                     # 360 frames for high-end showcase
python start.py ./video.mp4 --output ./my-splash --polish quick    # 90-frame quick demo
```

**Polish tiers** (no need to know frame counts):

| Tier | What it means | Frame count |
|---|---|---|
| `quick` | Quick demo / prototype | 90 |
| `standard` | Standard splash | 180 |
| `polished` | **Default** — premium marketing page | 240 |
| `wow` | High-end showcase | 360 |

The other scripts below are called by `start.py`. Invoke them directly only if you need to tune codec quality, frame batching, or other low-level details.

## install_ffmpeg.py

Cross-platform ffmpeg resolver. Order:

1. Cached install at `~/.cache/parallax-web-design/ffmpeg/bin/ffmpeg[.exe]`
2. System PATH
3. Auto-download from BtbN/FFmpeg-Builds (Windows / Linux)

macOS users: BtbN does not ship macOS builds — install with `brew install ffmpeg`.

```bash
python install_ffmpeg.py            # ensure available
python install_ffmpeg.py --which    # print resolved path or "(not installed)"
python install_ffmpeg.py --reinstall
```

## extract_frames.py

Video → numbered frame sequence. Wraps ffmpeg; uses uniform sampling so `--count` is the final frame count, regardless of source FPS.

```bash
python extract_frames.py source.mp4 ./out/desktop --count 300 --width 1920
python extract_frames.py source.mp4 ./out/mobile  --count 300 --width 1080 --height 1920
```

Format defaults to `webp` quality 82. Use `--format avif --quality 28` for AVIF (CRF, lower is better).

Output: `frame_0001.webp`, `frame_0002.webp`, …

## optimize_frames.py

Recompress / resize an *existing* frame folder. Same flags as `extract_frames.py` minus `--count`. Use this when the user already has frames from After Effects or another exporter.

```bash
python optimize_frames.py ./raw ./out/desktop --width 1920 --format webp --quality 80
python optimize_frames.py ./raw ./out/mobile  --width 1080 --height 1920 --format webp --quality 78
```

## inspect_site.py

Playwright-driven reconnaissance for a target URL. Writes:

- `<out>/design-references/original-{desktop,tablet,mobile}.png`
- `<out>/research/snapshot-{viewport}.json` — full computed-style + asset dump
- `<out>/research/DESIGN_TOKENS.md` — human-readable summary
- `<out>/research/network-manifest.json`
- `<out>/research/console-errors.txt`

```bash
pip install playwright && python -m playwright install chromium   # one-time
python inspect_site.py https://example.com ./docs
```

For sites with heavy scroll-driven animation, raise `--wait-ms` and re-run; the playwright-cli harness with manual scroll capture is often better for those.

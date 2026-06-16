# ffmpeg Frame Extraction

The skill ships `scripts/install_ffmpeg.py` to make ffmpeg a non-issue. Use this doc when you need to go off the rails or debug edge cases.

## Install

```bash
python ~/.claude/skills/parallax-web-design/scripts/install_ffmpeg.py
```

Resolves ffmpeg in order:

1. Pinned cache at `~/.cache/parallax-web-design/ffmpeg/bin/ffmpeg[.exe]`
2. `ffmpeg` on PATH
3. Auto-download from [BtbN/FFmpeg-Builds](https://github.com/BtbN/FFmpeg-Builds/releases) (Windows / Linux only)

macOS: BtbN doesn't ship macOS. Run `brew install ffmpeg` instead — the installer will tell you that.

## Pick a frame count

| Use case | Frames | Source duration |
|---|---|---|
| Simple splash | 90-180 | 2-4s |
| Premium splash | 200-300 | 4-6s |
| High-end scrub | 300-450 | 6-10s |

Frame count is the **final** count after uniform sampling. Source FPS doesn't matter — `extract_frames.py` handles the math.

## Common commands

### Video → 300 desktop frames at 1920px wide, WebP quality 82

```bash
python scripts/extract_frames.py source.mp4 ./public/assets/frames/desktop --count 300 --width 1920
```

### Video → 300 mobile portrait frames at 1080x1920, cropped to fit

```bash
python scripts/extract_frames.py source.mp4 ./public/assets/frames/mobile --count 300 --width 1080 --height 1920
```

### Optimize an existing PNG sequence to WebP

```bash
python scripts/optimize_frames.py ./raw_pngs ./public/assets/frames/desktop --width 1920 --format webp --quality 80
```

### AVIF (smaller, slower to decode, narrower browser support)

```bash
python scripts/extract_frames.py source.mp4 ./out --count 300 --width 1920 --format avif --quality 28
```

CRF for AVIF: lower = better quality. 20-28 for premium, 32-40 for budget.

## Manual ffmpeg cheatsheet (if you can't use the helper)

### Uniform-sample N frames from a video

```bash
DURATION=$(ffprobe -v error -show_entries format=duration -of csv=p=0 source.mp4)
FPS=$(python -c "print(300 / $DURATION)")
ffmpeg -y -i source.mp4 -vf "fps=$FPS,scale=1920:-2" -vframes 300 -c:v libwebp -quality 82 frame_%04d.webp
```

### Cover-fit crop to mobile portrait

```bash
ffmpeg -y -i source.mp4 -vf "fps=$FPS,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920" -vframes 300 -c:v libwebp -quality 78 mobile/frame_%04d.webp
```

### Verify total size before shipping

```bash
du -sh ./public/assets/frames/desktop
du -sh ./public/assets/frames/mobile
```

Target budgets:

- Desktop sequence total: under 30 MiB for premium, under 15 MiB for simple
- Mobile sequence total: under 10 MiB ideally; under 20 MiB hard ceiling

If you blow the budget: lower quality (try 75-78), reduce frame count, or crop tighter.

## Poster frame

The poster is what users see during the ~100-300ms before the first lazy-loaded frame paints. Either:

- Use `frame_0001.webp` directly as `poster.webp`
- Hand-pick a mid-sequence frame that's visually stronger as the splash anchor — but make sure your scroll logic snaps to that frame index as the start

## Reduced-motion still

For the reduced-motion fallback, ship one static image — typically the poster — at full desktop resolution (1920+ wide) so it looks good at any viewport. Don't reuse a sequence frame that depends on motion context to make sense.

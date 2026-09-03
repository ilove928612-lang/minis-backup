"""Extract a numbered frame sequence from a video for scroll-scrubbed parallax.

Two-pass pipeline:
  1. Pull frames out of the source video at the requested count (uniform sampling).
  2. Encode to WebP (default) or AVIF at the target dimensions.

Examples:
    python extract_frames.py video.mp4 ./out/desktop --count 300 --width 1920
    python extract_frames.py video.mp4 ./out/mobile  --count 300 --width 1080 --height 1920 --format avif

Output filenames: frame_0001.webp, frame_0002.webp, ...
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from install_ffmpeg import resolve_existing, install


def ensure_ffmpeg() -> Path:
    binary = resolve_existing()
    if binary is None:
        print("[frames] ffmpeg not found — installing", file=sys.stderr)
        binary = install()
    return binary


def probe_duration(ffmpeg: Path, video: Path) -> float:
    ffprobe = ffmpeg.parent / ("ffprobe.exe" if ffmpeg.suffix == ".exe" else "ffprobe")
    if ffprobe.exists():
        cmd = [str(ffprobe), "-v", "error", "-show_entries", "format=duration", "-of", "json", str(video)]
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return float(json.loads(result.stdout)["format"]["duration"])
    cmd = [str(ffmpeg), "-i", str(video), "-hide_banner"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    for line in result.stderr.splitlines():
        line = line.strip()
        if line.startswith("Duration:"):
            hms = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = hms.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    raise RuntimeError("could not probe video duration")


def build_scale_filter(width: int | None, height: int | None) -> str:
    if width and height:
        return f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}"
    if width:
        return f"scale={width}:-2"
    if height:
        return f"scale=-2:{height}"
    return "null"


def extract(video: Path, out_dir: Path, count: int, width: int | None, height: int | None, fmt: str, quality: int) -> None:
    ffmpeg = ensure_ffmpeg()
    out_dir.mkdir(parents=True, exist_ok=True)
    duration = probe_duration(ffmpeg, video)
    target_fps = count / duration

    scale = build_scale_filter(width, height)
    filter_chain = f"fps={target_fps:.6f},{scale}"
    pattern = str(out_dir / f"frame_%04d.{fmt}")

    cmd = [
        str(ffmpeg),
        "-y",
        "-i", str(video),
        "-vf", filter_chain,
        "-vframes", str(count),
    ]

    if fmt == "webp":
        cmd += ["-c:v", "libwebp", "-quality", str(quality), "-preset", "picture", "-lossless", "0"]
    elif fmt == "avif":
        cmd += ["-c:v", "libaom-av1", "-crf", str(quality), "-still-picture", "1", "-cpu-used", "4"]
    elif fmt in ("jpg", "jpeg"):
        cmd += ["-q:v", str(max(2, min(31, quality)))]
    elif fmt == "png":
        pass
    else:
        raise SystemExit(f"unsupported format: {fmt}")

    cmd.append(pattern)
    print(f"[frames] extracting {count} frames at ~{target_fps:.2f}fps -> {out_dir}", file=sys.stderr)
    subprocess.run(cmd, check=True)

    produced = sorted(out_dir.glob(f"frame_*.{fmt}"))
    total = sum(p.stat().st_size for p in produced)
    print(f"[frames] wrote {len(produced)} frames, {total / 1024 / 1024:.1f} MiB total", file=sys.stderr)
    print(f"[frames] avg size: {(total // max(1, len(produced))) // 1024} KiB/frame", file=sys.stderr)


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract a numbered frame sequence from a video.")
    parser.add_argument("video", type=Path, help="source video file")
    parser.add_argument("out_dir", type=Path, help="output directory for frames")
    parser.add_argument("--count", type=int, default=240, help="total frames to produce (default 240)")
    parser.add_argument("--width", type=int, default=None, help="target width (px)")
    parser.add_argument("--height", type=int, default=None, help="target height (px)")
    parser.add_argument("--format", choices=["webp", "avif", "jpg", "png"], default="webp")
    parser.add_argument("--quality", type=int, default=82, help="codec quality (0-100 for webp; 20-40 for avif crf)")
    args = parser.parse_args()

    if not args.video.exists():
        raise SystemExit(f"video not found: {args.video}")
    if args.count < 30 or args.count > 600:
        print(f"[frames] warning: count={args.count} is outside the typical 90-450 range", file=sys.stderr)

    extract(args.video, args.out_dir, args.count, args.width, args.height, args.format, args.quality)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

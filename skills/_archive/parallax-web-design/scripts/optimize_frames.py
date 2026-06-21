"""Optimize an existing frame sequence: resize, recompress, or split desktop/mobile crops.

Use when you already have frames (e.g. exported from After Effects or another video tool)
and just need them sized and encoded for the parallax skill's loading strategy.

Examples:
    python optimize_frames.py ./raw_frames ./out/desktop --width 1920 --format webp --quality 80
    python optimize_frames.py ./raw_frames ./out/mobile  --width 1080 --height 1920 --format webp --quality 78
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from install_ffmpeg import resolve_existing, install


def ensure_ffmpeg() -> Path:
    binary = resolve_existing()
    if binary is None:
        binary = install()
    return binary


def collect_inputs(in_dir: Path) -> list[Path]:
    exts = {".png", ".jpg", ".jpeg", ".webp", ".avif", ".tif", ".tiff"}
    return sorted(p for p in in_dir.iterdir() if p.suffix.lower() in exts)


def optimize(in_dir: Path, out_dir: Path, width: int | None, height: int | None, fmt: str, quality: int) -> None:
    ffmpeg = ensure_ffmpeg()
    inputs = collect_inputs(in_dir)
    if not inputs:
        raise SystemExit(f"no images found in {in_dir}")
    out_dir.mkdir(parents=True, exist_ok=True)

    for idx, src in enumerate(inputs, start=1):
        dst = out_dir / f"frame_{idx:04d}.{fmt}"
        scale_parts = []
        if width and height:
            scale_parts.append(f"scale={width}:{height}:force_original_aspect_ratio=increase")
            scale_parts.append(f"crop={width}:{height}")
        elif width:
            scale_parts.append(f"scale={width}:-2")
        elif height:
            scale_parts.append(f"scale=-2:{height}")
        filter_chain = ",".join(scale_parts) if scale_parts else "null"

        cmd = [str(ffmpeg), "-y", "-i", str(src), "-vf", filter_chain]
        if fmt == "webp":
            cmd += ["-c:v", "libwebp", "-quality", str(quality), "-preset", "picture", "-lossless", "0"]
        elif fmt == "avif":
            cmd += ["-c:v", "libaom-av1", "-crf", str(quality), "-still-picture", "1", "-cpu-used", "4"]
        elif fmt in ("jpg", "jpeg"):
            cmd += ["-q:v", str(max(2, min(31, quality)))]
        cmd += [str(dst)]
        subprocess.run(cmd, check=True, capture_output=True)
        if idx % 20 == 0 or idx == len(inputs):
            print(f"[opt] {idx}/{len(inputs)}", file=sys.stderr)

    total = sum(p.stat().st_size for p in out_dir.glob(f"frame_*.{fmt}"))
    print(f"[opt] wrote {len(inputs)} frames, {total / 1024 / 1024:.1f} MiB total", file=sys.stderr)


def main() -> int:
    parser = argparse.ArgumentParser(description="Recompress and resize an existing frame sequence.")
    parser.add_argument("in_dir", type=Path)
    parser.add_argument("out_dir", type=Path)
    parser.add_argument("--width", type=int, default=None)
    parser.add_argument("--height", type=int, default=None)
    parser.add_argument("--format", choices=["webp", "avif", "jpg"], default="webp")
    parser.add_argument("--quality", type=int, default=80)
    args = parser.parse_args()

    if not args.in_dir.exists():
        raise SystemExit(f"input directory not found: {args.in_dir}")

    optimize(args.in_dir, args.out_dir, args.width, args.height, args.format, args.quality)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

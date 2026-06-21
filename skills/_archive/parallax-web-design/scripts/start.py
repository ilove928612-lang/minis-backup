"""One-command entry point for the parallax-web-design skill.

Auto-detects input type and runs the appropriate pipeline with sensible defaults.
Designed for non-technical users: no flags required for the common cases.

Usage:
    python start.py https://example.com                 # clone mode -> recon
    python start.py ./brand-video.mp4                    # parallax mode -> frame extraction + template
    python start.py https://terminal-industries.com --polish wow      # premium 300 frames
    python start.py ./video.mp4 --output ./my-splash --polish simple  # 120 frames

Polish tiers (translates to frame count internally):
    quick     ->  90  frames (demo / prototype)
    standard  -> 180  frames (default)
    polished  -> 240  frames (premium marketing)
    wow       -> 360  frames (showcase / high-end)
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent

POLISH_TIERS = {
    "quick": 90,
    "standard": 180,
    "polished": 240,
    "wow": 360,
}

URL_RE = re.compile(r"^https?://", re.IGNORECASE)
VIDEO_EXTS = {".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v"}


def log(msg: str) -> None:
    print(f"  {msg}", flush=True)


def heading(msg: str) -> None:
    print(f"\n→ {msg}", flush=True)


def detect_input_type(value: str) -> str:
    if URL_RE.match(value):
        return "url"
    path = Path(value)
    if path.exists() and path.suffix.lower() in VIDEO_EXTS:
        return "video"
    raise SystemExit(f"Couldn't tell what '{value}' is.\nGive me a URL (https://...) or a video file path (.mp4, .mov, .webm, .mkv, .avi).")


def clone_flow(url: str, output: Path) -> None:
    heading(f"Cloning {url}")
    log("Capturing screenshots and design tokens at desktop / tablet / mobile.")
    log(f"This usually takes 30-60 seconds.")
    output.mkdir(parents=True, exist_ok=True)

    inspect = SCRIPT_DIR / "inspect_site.py"
    cmd = [sys.executable, str(inspect), url, str(output)]
    try:
        subprocess.run(cmd, check=True)
    except subprocess.CalledProcessError as e:
        raise SystemExit(f"Recon failed (exit {e.returncode}). Make sure Playwright is installed:\n  pip install playwright && python -m playwright install chromium")

    heading("Recon complete")
    log(f"Screenshots: {output / 'design-references'}")
    log(f"Design tokens: {output / 'research' / 'DESIGN_TOKENS.md'}")
    log(f"Full snapshots: {output / 'research'}/snapshot-*.json")
    log("")
    log("Next: ask the user which sections to rebuild, then walk through them one at a time.")


def video_flow(video: Path, output: Path, polish: str) -> None:
    count = POLISH_TIERS[polish]
    heading(f"Building parallax splash from {video.name} (polish: {polish}, {count} frames)")

    # Ensure ffmpeg before anything else.
    log("Checking ffmpeg.")
    installer = SCRIPT_DIR / "install_ffmpeg.py"
    subprocess.run([sys.executable, str(installer)], check=True, capture_output=True)

    extract = SCRIPT_DIR / "extract_frames.py"
    desktop = output / "public" / "frames" / "desktop"
    mobile = output / "public" / "frames" / "mobile"

    heading("Extracting desktop frames (1920x1080)")
    subprocess.run([sys.executable, str(extract), str(video), str(desktop), "--count", str(count), "--width", "1920"], check=True)

    heading("Extracting mobile frames (1080x1920)")
    subprocess.run([sys.executable, str(extract), str(video), str(mobile), "--count", str(count), "--width", "1080", "--height", "1920"], check=True)

    heading("Picking a poster frame")
    first_desktop = sorted(desktop.glob("frame_*.webp"))[0] if list(desktop.glob("frame_*.webp")) else None
    if first_desktop:
        poster = output / "public" / "poster.webp"
        shutil.copy2(first_desktop, poster)
        log(f"Poster: {poster}")

    heading("Staging starter component")
    react_src = SKILL_DIR / "templates" / "parallax-react"
    vanilla_src = SKILL_DIR / "templates" / "parallax-vanilla"
    splash_dir = output / "splash"
    splash_dir.mkdir(parents=True, exist_ok=True)
    for src in [react_src, vanilla_src]:
        dst = splash_dir / src.name
        if not dst.exists():
            shutil.copytree(src, dst)
    log(f"React component: {splash_dir / 'parallax-react'}")
    log(f"Vanilla template: {splash_dir / 'parallax-vanilla'}")

    heading("Ready")
    log(f"Open {output / 'splash' / 'parallax-vanilla' / 'index.html'} in a browser to preview.")
    log(f"Or import {splash_dir / 'parallax-react' / 'ParallaxSplash.tsx'} into your React project.")
    log("")
    log("If you tell me the headline and supporting copy, I'll wire them in.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Frictionless entry point. Pass a URL or a video path.")
    parser.add_argument("input", help="URL to clone, or path to a video file")
    parser.add_argument("--output", type=Path, default=Path("./parallax-output"), help="Where to put results (default: ./parallax-output)")
    parser.add_argument("--polish", choices=list(POLISH_TIERS), default="polished", help="Smoothness tier for parallax (default: polished). Ignored in clone mode.")
    args = parser.parse_args()

    kind = detect_input_type(args.input)
    if kind == "url":
        clone_flow(args.input, args.output)
    elif kind == "video":
        video_flow(Path(args.input), args.output, args.polish)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

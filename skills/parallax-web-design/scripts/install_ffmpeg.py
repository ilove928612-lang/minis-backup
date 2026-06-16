"""Cross-platform ffmpeg installer.

Resolves ffmpeg in this order:
  1. Pinned cache install at ~/.cache/parallax-web-design/ffmpeg/bin/ffmpeg[.exe]
  2. System PATH
  3. Auto-download from BtbN/FFmpeg-Builds (Windows/Linux) or homebrew hint (macOS)

Usage:
    python install_ffmpeg.py                # ensure ffmpeg is available; print path
    python install_ffmpeg.py --reinstall    # force fresh download
    python install_ffmpeg.py --which        # only print the resolved path; no install
"""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

CACHE_ROOT = Path.home() / ".cache" / "parallax-web-design" / "ffmpeg"
BTBN_BASE = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest"


def cache_binary() -> Path:
    name = "ffmpeg.exe" if platform.system() == "Windows" else "ffmpeg"
    return CACHE_ROOT / "bin" / name


def resolve_existing() -> Path | None:
    cached = cache_binary()
    if cached.exists():
        return cached
    system = shutil.which("ffmpeg")
    if system:
        return Path(system)
    return None


def btbn_asset_name() -> str | None:
    system = platform.system()
    machine = platform.machine().lower()
    arm = machine in {"arm64", "aarch64"}
    if system == "Windows":
        return "ffmpeg-master-latest-winarm64-gpl.zip" if arm else "ffmpeg-master-latest-win64-gpl.zip"
    if system == "Linux":
        return "ffmpeg-master-latest-linuxarm64-gpl.tar.xz" if arm else "ffmpeg-master-latest-linux64-gpl.tar.xz"
    return None


def download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"[ffmpeg] downloading {url}", file=sys.stderr)

    def _hook(block: int, block_size: int, total: int) -> None:
        if total <= 0:
            return
        done = min(block * block_size, total)
        pct = done * 100 // total
        sys.stderr.write(f"\r[ffmpeg] {pct:3d}% ({done // 1024 // 1024} MiB / {total // 1024 // 1024} MiB)")
        sys.stderr.flush()

    urllib.request.urlretrieve(url, dest, _hook)
    sys.stderr.write("\n")


def extract_archive(archive: Path, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as zf:
            zf.extractall(dest)
    elif archive.name.endswith(".tar.xz"):
        with tarfile.open(archive, "r:xz") as tf:
            tf.extractall(dest)
    else:
        raise RuntimeError(f"unsupported archive: {archive.name}")


def stage_binary(extracted_root: Path) -> Path:
    bin_name = "ffmpeg.exe" if platform.system() == "Windows" else "ffmpeg"
    for path in extracted_root.rglob(bin_name):
        if path.is_file() and path.parent.name == "bin":
            target = cache_binary()
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
            ffprobe = "ffprobe.exe" if platform.system() == "Windows" else "ffprobe"
            ffprobe_src = path.parent / ffprobe
            if ffprobe_src.exists():
                shutil.copy2(ffprobe_src, target.parent / ffprobe)
            if platform.system() != "Windows":
                target.chmod(0o755)
                (target.parent / ffprobe).chmod(0o755) if (target.parent / ffprobe).exists() else None
            return target
    raise RuntimeError("ffmpeg binary not found in extracted archive")


def install() -> Path:
    asset = btbn_asset_name()
    if asset is None:
        if platform.system() == "Darwin":
            raise SystemExit(
                "macOS: BtbN does not ship macOS builds. Install ffmpeg with:\n"
                "  brew install ffmpeg\n"
                "Or download a build from https://evermeet.cx/ffmpeg/ and place it on PATH."
            )
        raise SystemExit(f"no BtbN asset for {platform.system()}/{platform.machine()}")

    CACHE_ROOT.mkdir(parents=True, exist_ok=True)
    archive = CACHE_ROOT / asset
    if not archive.exists():
        download(f"{BTBN_BASE}/{asset}", archive)
    extract_root = CACHE_ROOT / "_extract"
    if extract_root.exists():
        shutil.rmtree(extract_root)
    extract_archive(archive, extract_root)
    binary = stage_binary(extract_root)
    shutil.rmtree(extract_root, ignore_errors=True)
    return binary


def verify(binary: Path) -> str:
    result = subprocess.run([str(binary), "-version"], capture_output=True, text=True, check=True)
    return result.stdout.splitlines()[0] if result.stdout else "(no output)"


def main() -> int:
    parser = argparse.ArgumentParser(description="Ensure ffmpeg is available for the parallax-web-design skill.")
    parser.add_argument("--reinstall", action="store_true", help="force a fresh download even if cached")
    parser.add_argument("--which", action="store_true", help="resolve and print the ffmpeg path; do not install")
    args = parser.parse_args()

    if args.which:
        existing = resolve_existing()
        if existing is None:
            print("(not installed)")
            return 1
        print(existing)
        return 0

    if args.reinstall:
        if cache_binary().exists():
            shutil.rmtree(CACHE_ROOT, ignore_errors=True)
        binary = install()
    else:
        binary = resolve_existing() or install()

    version = verify(binary)
    print(f"ffmpeg ready: {binary}")
    print(f"  version: {version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

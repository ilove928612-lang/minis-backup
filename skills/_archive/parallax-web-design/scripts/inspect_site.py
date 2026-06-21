"""Reconnaissance runner for a target site.

Uses Playwright (or the installed playwright-cli harness) to capture:
  - Desktop + mobile + tablet full-page screenshots
  - Computed design tokens dump (colors, fonts, spacing in use)
  - All image / video / canvas / SVG asset URLs
  - Network manifest of static assets actually loaded
  - Console errors

Writes everything under <out_dir>/{design-references,research}/.

Usage:
    python inspect_site.py https://example.com ./docs
    python inspect_site.py https://example.com ./docs --viewports 1440x900,768x1024,390x844
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("Playwright not installed. Install with: pip install playwright && python -m playwright install chromium", file=sys.stderr)
    raise SystemExit(1)


EXTRACT_SCRIPT = r"""
() => {
  const cs = (el) => getComputedStyle(el);
  const root = document.documentElement;
  const body = document.body;
  const sample = (sel) => Array.from(document.querySelectorAll(sel)).slice(0, 8);

  const collectColors = () => {
    const colors = new Set();
    document.querySelectorAll('*').forEach((el) => {
      const s = cs(el);
      ['color', 'backgroundColor', 'borderColor'].forEach((p) => {
        const v = s[p];
        if (v && v !== 'rgba(0, 0, 0, 0)' && v !== 'rgb(0, 0, 0)') colors.add(v);
      });
    });
    return Array.from(colors).slice(0, 100);
  };

  const collectFonts = () => {
    const fonts = new Set();
    document.querySelectorAll('h1,h2,h3,h4,h5,h6,p,a,button,span,li').forEach((el) => {
      fonts.add(cs(el).fontFamily);
    });
    return Array.from(fonts);
  };

  const collectAssets = () => {
    const imgs = Array.from(document.querySelectorAll('img')).map((i) => i.currentSrc || i.src).filter(Boolean);
    const vids = Array.from(document.querySelectorAll('video source')).map((s) => s.src).filter(Boolean);
    const inlineSvgs = document.querySelectorAll('svg').length;
    const canvases = document.querySelectorAll('canvas').length;
    return { images: imgs.slice(0, 200), videos: vids, inlineSvgCount: inlineSvgs, canvasCount: canvases };
  };

  const collectSticky = () => {
    return Array.from(document.querySelectorAll('*'))
      .filter((el) => {
        const pos = cs(el).position;
        return pos === 'sticky' || pos === 'fixed';
      })
      .slice(0, 20)
      .map((el) => ({
        tag: el.tagName.toLowerCase(),
        class: el.className,
        position: cs(el).position,
        zIndex: cs(el).zIndex,
      }));
  };

  return {
    url: location.href,
    title: document.title,
    viewport: { w: innerWidth, h: innerHeight, dpr: devicePixelRatio },
    documentHeight: document.documentElement.scrollHeight,
    rootBg: cs(root).backgroundColor,
    rootFont: cs(root).fontFamily,
    bodyFont: cs(body).fontFamily,
    headingSample: sample('h1,h2').map((el) => ({
      tag: el.tagName.toLowerCase(),
      text: (el.innerText || '').slice(0, 80),
      font: cs(el).fontFamily,
      size: cs(el).fontSize,
      weight: cs(el).fontWeight,
      lineHeight: cs(el).lineHeight,
      letterSpacing: cs(el).letterSpacing,
    })),
    colors: collectColors(),
    fonts: collectFonts(),
    assets: collectAssets(),
    stickyOrFixed: collectSticky(),
    frameworkHints: {
      next: !!document.getElementById('__NEXT_DATA__'),
      nuxt: !!window.__NUXT__,
      angular: !!document.querySelector('[ng-version]'),
      react: !!document.querySelector('[data-reactroot]') || !!window.React,
    },
  };
};
"""


def parse_viewports(spec: str) -> list[tuple[str, int, int]]:
    parts = []
    labels = ["desktop", "tablet", "mobile", "viewport4"]
    for i, item in enumerate(spec.split(",")):
        w, h = item.lower().split("x")
        parts.append((labels[i] if i < len(labels) else f"viewport{i}", int(w), int(h)))
    return parts


def run(url: str, out_dir: Path, viewports: list[tuple[str, int, int]], wait_ms: int) -> None:
    refs = out_dir / "design-references"
    research = out_dir / "research"
    refs.mkdir(parents=True, exist_ok=True)
    research.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context()
        page = context.new_page()
        console_errors: list[str] = []
        page.on("pageerror", lambda exc: console_errors.append(str(exc)))
        page.on("console", lambda msg: console_errors.append(f"{msg.type}: {msg.text}") if msg.type == "error" else None)

        first_viewport_data = None
        network: list[dict] = []

        def on_response(response):
            if response.request.resource_type in {"image", "media", "font", "stylesheet"}:
                network.append({"url": response.url, "type": response.request.resource_type, "status": response.status})

        page.on("response", on_response)

        for label, vw, vh in viewports:
            page.set_viewport_size({"width": vw, "height": vh})
            page.goto(url, wait_until="networkidle", timeout=60000)
            page.wait_for_timeout(wait_ms)
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(200)
            screenshot_path = refs / f"original-{label}.png"
            page.screenshot(path=str(screenshot_path), full_page=True)
            print(f"[recon] {label} screenshot -> {screenshot_path}", file=sys.stderr)
            data = page.evaluate(EXTRACT_SCRIPT)
            if first_viewport_data is None:
                first_viewport_data = data
            (research / f"snapshot-{label}.json").write_text(json.dumps(data, indent=2))

        browser.close()

    (research / "network-manifest.json").write_text(json.dumps(network, indent=2))
    (research / "console-errors.txt").write_text("\n".join(console_errors) or "(none)")

    if first_viewport_data:
        write_token_summary(first_viewport_data, research)

    print(f"[recon] done — artifacts under {out_dir}", file=sys.stderr)


def write_token_summary(data: dict, research: Path) -> None:
    lines = [
        f"# Design Tokens — extracted",
        f"",
        f"Source: {data['url']}",
        f"Viewport at capture: {data['viewport']['w']}x{data['viewport']['h']} @ DPR {data['viewport']['dpr']}",
        f"Document height: {data['documentHeight']}px",
        f"",
        f"## Framework hints",
    ]
    for k, v in data["frameworkHints"].items():
        if v:
            lines.append(f"- {k}: yes")
    lines += ["", "## Root", f"- background: {data['rootBg']}", f"- font (html): {data['rootFont']}", f"- font (body): {data['bodyFont']}", ""]
    lines.append("## Heading samples")
    for h in data["headingSample"]:
        lines.append(f"- `{h['tag']}` size={h['size']} weight={h['weight']} lh={h['lineHeight']} ls={h['letterSpacing']} — \"{h['text']}\"")
    lines.append("")
    lines.append("## Colors in use (top 100)")
    for c in data["colors"]:
        lines.append(f"- {c}")
    lines.append("")
    lines.append("## Font families in use")
    for f in data["fonts"]:
        lines.append(f"- {f}")
    lines.append("")
    lines.append("## Sticky / fixed elements")
    for s in data["stickyOrFixed"]:
        lines.append(f"- {s['tag']}.{s['class']} ({s['position']}, z={s['zIndex']})")
    lines.append("")
    lines.append("## Asset inventory")
    lines.append(f"- Images: {len(data['assets']['images'])}")
    lines.append(f"- Videos: {len(data['assets']['videos'])}")
    lines.append(f"- Inline SVGs: {data['assets']['inlineSvgCount']}")
    lines.append(f"- Canvas elements: {data['assets']['canvasCount']}")
    (research / "DESIGN_TOKENS.md").write_text("\n".join(lines))


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect a target site and dump design tokens, assets, screenshots.")
    parser.add_argument("url")
    parser.add_argument("out_dir", type=Path, help="docs/ root for the target project")
    parser.add_argument("--viewports", default="1440x900,768x1024,390x844")
    parser.add_argument("--wait-ms", type=int, default=1500, help="extra wait after networkidle for animations to settle")
    args = parser.parse_args()
    run(args.url, args.out_dir, parse_viewports(args.viewports), args.wait_ms)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

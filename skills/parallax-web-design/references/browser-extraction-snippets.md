# Browser Extraction Snippets

Copy-paste into `playwright-cli eval` (or DevTools console) to pull exact values off a live target. Each snippet returns serializable JSON.

## Computed styles for a single element

```js
((sel) => {
  const el = document.querySelector(sel);
  if (!el) return null;
  const cs = getComputedStyle(el);
  const out = {};
  for (const k of cs) out[k] = cs.getPropertyValue(k);
  return { selector: sel, tag: el.tagName.toLowerCase(), id: el.id, class: el.className, ...out };
})("YOUR_SELECTOR_HERE")
```

## Visible text + structure for a section

```js
((sel) => {
  const el = document.querySelector(sel);
  if (!el) return null;
  const walk = (node, depth = 0) => {
    if (depth > 6) return null;
    if (node.nodeType === 3) return node.textContent.trim() || null;
    if (node.nodeType !== 1) return null;
    return {
      tag: node.tagName.toLowerCase(),
      id: node.id || undefined,
      class: node.className || undefined,
      children: Array.from(node.childNodes).map((c) => walk(c, depth + 1)).filter(Boolean),
    };
  };
  return walk(el);
})("YOUR_SELECTOR_HERE")
```

## All images on the page with rendered dimensions

```js
Array.from(document.querySelectorAll("img")).map((img) => ({
  src: img.currentSrc || img.src,
  alt: img.alt,
  natural: { w: img.naturalWidth, h: img.naturalHeight },
  rendered: { w: img.clientWidth, h: img.clientHeight },
  loading: img.loading,
  srcset: img.srcset || undefined,
}));
```

## Background images + gradients in use

```js
Array.from(document.querySelectorAll("*"))
  .map((el) => getComputedStyle(el).backgroundImage)
  .filter((bg) => bg && bg !== "none");
```

## Font face details (loaded fonts only)

```js
[...document.fonts].map((f) => ({ family: f.family, style: f.style, weight: f.weight, display: f.display, status: f.status }));
```

## Scroll triggers — detect sticky / pinned sections

```js
Array.from(document.querySelectorAll("*"))
  .filter((el) => {
    const p = getComputedStyle(el).position;
    return p === "sticky" || p === "fixed";
  })
  .map((el) => {
    const r = el.getBoundingClientRect();
    const s = getComputedStyle(el);
    return {
      tag: el.tagName.toLowerCase(),
      class: el.className,
      position: s.position,
      zIndex: s.zIndex,
      top: s.top,
      box: { x: r.x, y: r.y, w: r.width, h: r.height },
    };
  });
```

## Frame sequence URL discovery (canvas-driven parallax)

```js
// Find all image URLs that look like a numbered sequence.
const seen = performance.getEntriesByType("resource").map((e) => e.name);
const numbered = seen.filter((u) => /[_-]?\d{3,5}\.(webp|avif|jpg|jpeg|png)/i.test(u));
const groups = {};
for (const u of numbered) {
  const key = u.replace(/\d+(?=\.[a-z]+$)/, "{index}");
  (groups[key] = groups[key] || []).push(u);
}
Object.entries(groups).map(([pattern, urls]) => ({ pattern, count: urls.length, sample: urls[0] }));
```

## Detect animation libraries

```js
({
  gsap: !!window.gsap,
  scrollTrigger: !!(window.gsap && window.gsap.ScrollTrigger),
  lenis: !!window.__lenis || !!document.querySelector("[data-lenis]"),
  framerMotion: !!document.querySelector("[data-framer-component-type]"),
  splitType: !!window.SplitType,
});
```

## Measure document and section heights

```js
({
  docHeight: document.documentElement.scrollHeight,
  viewportHeight: innerHeight,
  sections: Array.from(document.querySelectorAll("section, [data-section], main > div")).map((el, i) => ({
    i,
    tag: el.tagName.toLowerCase(),
    id: el.id,
    class: el.className,
    height: el.getBoundingClientRect().height,
  })),
});
```

## Asset extraction (for download script generation)

```js
// Emits a list suitable for piping into wget/curl/fetch loop.
[
  ...Array.from(document.querySelectorAll("img")).map((img) => img.currentSrc || img.src),
  ...Array.from(document.querySelectorAll("video source, video")).map((v) => v.src).filter(Boolean),
  ...Array.from(document.querySelectorAll("link[rel*=icon]")).map((l) => l.href),
  ...Array.from(document.querySelectorAll('meta[property="og:image"]')).map((m) => m.content),
].filter(Boolean);
```

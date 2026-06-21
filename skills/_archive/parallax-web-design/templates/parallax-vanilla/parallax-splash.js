// Vanilla parallax splash — no framework, no GSAP dependency.
// Replace CONFIG with your own frame sets, then load this module.

const CONFIG = {
  desktop: {
    baseUrl: "/assets/frames/desktop/",
    pattern: "frame_{index}.webp",
    count: 240,
    start: 1,
    pad: 4,
  },
  mobile: {
    baseUrl: "/assets/frames/mobile/",
    pattern: "frame_{index}.webp",
    count: 240,
    start: 1,
    pad: 4,
  },
  breakpoint: 768,
  posterIndex: 0,
  batchSize: 8,
};

function frameUrl(set, index) {
  const n = (set.start ?? 1) + index;
  const padded = set.pad ? String(n).padStart(set.pad, "0") : String(n);
  return set.baseUrl + set.pattern.replace("{index}", padded);
}

function pickSet() {
  return window.innerWidth >= CONFIG.breakpoint ? CONFIG.desktop : CONFIG.mobile;
}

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

function init(section) {
  const canvas = section.querySelector(".sequence-canvas");
  const poster = section.querySelector(".sequence-poster");
  const ctx = canvas.getContext("2d", { alpha: false });
  if (!ctx) return;

  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const set = pickSet();
  const images = new Array(set.count).fill(null);
  let currentIndex = -1;
  let rafId = 0;

  const draw = () => {
    const img = images[currentIndex];
    if (!img || !img.complete) return;
    const { width, height } = resizeCanvas(canvas, ctx);
    const r = coverRect(img, width, height);
    ctx.clearRect(0, 0, width, height);
    ctx.drawImage(img, r.x, r.y, r.w, r.h);
    if (poster && poster.style.opacity !== "0") poster.style.opacity = "0";
  };

  const setFrame = (i) => {
    const next = Math.max(0, Math.min(set.count - 1, i));
    if (next === currentIndex) return;
    currentIndex = next;
    cancelAnimationFrame(rafId);
    rafId = requestAnimationFrame(draw);
  };

  const loadImage = (i) =>
    new Promise((resolve) => {
      if (images[i]) return resolve();
      const img = new Image();
      img.decoding = "async";
      img.onload = () => {
        images[i] = img;
        if (i === currentIndex) requestAnimationFrame(draw);
        resolve();
      };
      img.onerror = () => resolve();
      img.src = frameUrl(set, i);
    });

  loadImage(CONFIG.posterIndex).then(() => setFrame(CONFIG.posterIndex));

  const loadInBatches = async () => {
    const order = [];
    for (let i = 0; i < set.count; i++) if (i !== CONFIG.posterIndex) order.push(i);
    for (let i = 0; i < order.length; i += CONFIG.batchSize) {
      await Promise.all(order.slice(i, i + CONFIG.batchSize).map(loadImage));
    }
  };

  const io = new IntersectionObserver(
    (entries) => {
      if (entries.some((e) => e.isIntersecting)) {
        io.disconnect();
        if (!reduced) loadInBatches();
      }
    },
    { rootMargin: "200px" }
  );
  io.observe(section);

  const onScroll = () => {
    if (reduced) return;
    const rect = section.getBoundingClientRect();
    const total = rect.height - window.innerHeight;
    if (total <= 0) return;
    const progress = Math.min(1, Math.max(0, -rect.top / total));
    setFrame(Math.floor(progress * (set.count - 1)));
  };

  window.addEventListener("scroll", onScroll, { passive: true });
  window.addEventListener("resize", () => requestAnimationFrame(draw), { passive: true });
  onScroll();
}

document.querySelectorAll(".splash-sequence").forEach(init);

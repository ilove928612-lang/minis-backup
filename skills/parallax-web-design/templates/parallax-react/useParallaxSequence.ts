import { useEffect, useRef, useState } from "react";

export type FrameSet = {
  baseUrl: string;
  pattern: string;
  count: number;
  start?: number;
};

export type UseParallaxSequenceOptions = {
  desktop: FrameSet;
  mobile: FrameSet;
  breakpoint?: number;
  posterIndex?: number;
  batchSize?: number;
  onReady?: () => void;
};

export type UseParallaxSequenceReturn = {
  containerRef: React.RefObject<HTMLDivElement>;
  canvasRef: React.RefObject<HTMLCanvasElement>;
  loaded: number;
  total: number;
  ready: boolean;
};

function frameUrl(set: FrameSet, index: number): string {
  const i = (set.start ?? 1) + index;
  return `${set.baseUrl}${set.pattern.replace("{index}", String(i))}`;
}

function pickSet(opts: UseParallaxSequenceOptions): FrameSet {
  if (typeof window === "undefined") return opts.desktop;
  return window.innerWidth >= (opts.breakpoint ?? 768) ? opts.desktop : opts.mobile;
}

function resizeCanvas(canvas: HTMLCanvasElement, ctx: CanvasRenderingContext2D) {
  const dpr = window.devicePixelRatio || 1;
  const { width, height } = canvas.getBoundingClientRect();
  canvas.width = Math.round(width * dpr);
  canvas.height = Math.round(height * dpr);
  canvas.style.width = `${width}px`;
  canvas.style.height = `${height}px`;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  return { width, height };
}

function coverRect(image: HTMLImageElement | ImageBitmap, boxW: number, boxH: number) {
  const iw = "naturalWidth" in image ? image.naturalWidth : image.width;
  const ih = "naturalHeight" in image ? image.naturalHeight : image.height;
  const scale = Math.max(boxW / iw, boxH / ih);
  const w = iw * scale;
  const h = ih * scale;
  return { x: (boxW - w) / 2, y: (boxH - h) / 2, w, h };
}

export function useParallaxSequence(opts: UseParallaxSequenceOptions): UseParallaxSequenceReturn {
  const containerRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [loaded, setLoaded] = useState(0);
  const total = opts.desktop.count;

  useEffect(() => {
    const container = containerRef.current;
    const canvas = canvasRef.current;
    if (!container || !canvas) return;
    const ctx = canvas.getContext("2d", { alpha: false });
    if (!ctx) return;

    const set = pickSet(opts);
    const images: (HTMLImageElement | null)[] = new Array(set.count).fill(null);
    const posterIdx = opts.posterIndex ?? 0;
    let currentIndex = -1;
    let rafId = 0;
    let cancelled = false;

    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    const draw = () => {
      const img = images[currentIndex];
      if (!img || !img.complete) return;
      const { width, height } = resizeCanvas(canvas, ctx);
      const r = coverRect(img, width, height);
      ctx.clearRect(0, 0, width, height);
      ctx.drawImage(img, r.x, r.y, r.w, r.h);
    };

    const setFrame = (i: number) => {
      const next = Math.max(0, Math.min(set.count - 1, i));
      if (next === currentIndex) return;
      currentIndex = next;
      cancelAnimationFrame(rafId);
      rafId = requestAnimationFrame(draw);
    };

    const loadImage = (i: number) =>
      new Promise<void>((resolve) => {
        if (images[i]) return resolve();
        const img = new Image();
        img.decoding = "async";
        img.onload = () => {
          images[i] = img;
          setLoaded((n) => n + 1);
          if (i === currentIndex) requestAnimationFrame(draw);
          resolve();
        };
        img.onerror = () => resolve();
        img.src = frameUrl(set, i);
      });

    // Eager: poster frame first so the canvas is never blank.
    loadImage(posterIdx).then(() => {
      setFrame(posterIdx);
      opts.onReady?.();
    });

    // Batched lazy load for the rest.
    const batchSize = opts.batchSize ?? 8;
    const loadInBatches = async () => {
      const order: number[] = [];
      for (let i = 0; i < set.count; i++) if (i !== posterIdx) order.push(i);
      for (let i = 0; i < order.length && !cancelled; i += batchSize) {
        const chunk = order.slice(i, i + batchSize);
        await Promise.all(chunk.map(loadImage));
      }
    };

    const io = new IntersectionObserver(
      (entries) => {
        if (entries.some((e) => e.isIntersecting)) {
          io.disconnect();
          if (!reducedMotion) loadInBatches();
        }
      },
      { rootMargin: "200px" }
    );
    io.observe(container);

    const onScroll = () => {
      if (reducedMotion) return;
      const rect = container.getBoundingClientRect();
      const total = rect.height - window.innerHeight;
      if (total <= 0) return;
      const progress = Math.min(1, Math.max(0, -rect.top / total));
      const idx = Math.floor(progress * (set.count - 1));
      setFrame(idx);
    };

    const onResize = () => requestAnimationFrame(draw);
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onResize, { passive: true });
    onScroll();

    return () => {
      cancelled = true;
      io.disconnect();
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onResize);
      cancelAnimationFrame(rafId);
    };
  }, [opts.desktop.baseUrl, opts.mobile.baseUrl]);

  return { containerRef, canvasRef, loaded, total, ready: loaded > 0 };
}

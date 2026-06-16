"use client";

import { useParallaxSequence, type FrameSet } from "./useParallaxSequence";
import "./parallax-splash.css";

export type ParallaxSplashProps = {
  desktop: FrameSet;
  mobile: FrameSet;
  posterSrc?: string;
  headline: React.ReactNode;
  sub?: React.ReactNode;
  scrollHint?: React.ReactNode;
  className?: string;
};

export function ParallaxSplash({
  desktop,
  mobile,
  posterSrc,
  headline,
  sub,
  scrollHint = "Scroll",
  className,
}: ParallaxSplashProps) {
  const { containerRef, canvasRef, ready } = useParallaxSequence({ desktop, mobile });

  return (
    <section
      ref={containerRef}
      className={`splash-sequence ${className ?? ""}`.trim()}
      data-frame-count={desktop.count}
    >
      <div className="sequence-background-wrapper">
        {posterSrc && !ready && (
          <img className="sequence-poster" src={posterSrc} alt="" aria-hidden="true" />
        )}
        <canvas ref={canvasRef} className="sequence-canvas" aria-hidden="true" />
      </div>
      <div className="splash-copy-layer">
        <h1 className="splash-title">{headline}</h1>
        {sub && <p className="splash-support">{sub}</p>}
      </div>
      <div className="scroll-indicator" aria-hidden="true">
        {scrollHint}
      </div>
    </section>
  );
}

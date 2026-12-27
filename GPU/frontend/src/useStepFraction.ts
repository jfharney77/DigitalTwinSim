import { useEffect, useState } from "react";

// DCI-360: how far through the current trace state's dwell the playback is,
// 0..1, or null when nothing is playing (paused, or reduced motion). The
// playback clock stays in App.tsx: it decides `running` and how long a state
// lasts. This only reads the wall clock between two of its ticks so a view
// can animate inside one state; it never moves the cursor.
export function useStepFraction(
  running: boolean,
  stepKey: number,
  durationMs: number,
): number | null {
  const [fraction, setFraction] = useState<number | null>(null);
  useEffect(() => {
    const reduced =
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (!running || reduced || durationMs <= 0) {
      setFraction(null);
      return;
    }
    const t0 = performance.now();
    let frame = 0;
    const tick = () => {
      const f = Math.min(1, (performance.now() - t0) / durationMs);
      setFraction(f);
      if (f < 1) frame = requestAnimationFrame(tick);
    };
    setFraction(0);
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [running, stepKey, durationMs]);
  return fraction;
}

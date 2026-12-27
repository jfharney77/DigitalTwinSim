// DCI-312: drawing geometry for the seat sketch under the monitor. Pure: it
// places a curved (or flat) panel and an eye on a plan view, to scale, and
// picks the served contrast profile nearest a seat. The angles and contrasts
// the page prints come from the backend (the trace and GET /api/viewing);
// nothing here computes one.
//
// Plan-view axes, millimetres: x across the screen (0 at its centre), z from
// the screen's centre towards the viewer. The sketch is drawn turned a
// quarter turn (z runs left to right), so the seat slides along the long
// side of the figure.

export interface Pt { x: number; z: number }

/** A point `arcMm` along a panel bent to `radiusMm` (null: flat). */
export function panelPoint(arcMm: number, radiusMm: number | null): Pt {
  if (radiusMm === null) return { x: arcMm, z: 0 };
  const th = arcMm / radiusMm;
  return { x: radiusMm * Math.sin(th), z: radiusMm * (1 - Math.cos(th)) };
}

/** `n` points from the left edge to the right edge. */
export function panelPoints(widthMm: number, radiusMm: number | null, n = 25): Pt[] {
  return Array.from({ length: n }, (_, i) =>
    panelPoint(widthMm * (i / (n - 1) - 0.5), radiusMm));
}

/** Where a line of `lengthMm` along the surface normal at `arcMm` ends. On
 *  a curved panel the normal points at the centre of curvature. */
export function normalEnd(arcMm: number, radiusMm: number | null, lengthMm: number): Pt {
  const p = panelPoint(arcMm, radiusMm);
  if (radiusMm === null) return { x: p.x, z: p.z + lengthMm };
  const th = arcMm / radiusMm;
  return { x: p.x - lengthMm * Math.sin(th), z: p.z + lengthMm * Math.cos(th) };
}

/** The served profile whose seat is nearest `seatCm` (ties go to the nearer
 *  seat). Null when none is served. */
export function nearestProfile<T extends { seatCm: number }>(
  profiles: T[], seatCm: number,
): T | null {
  let best: T | null = null;
  for (const p of profiles) {
    if (best === null || Math.abs(p.seatCm - seatCm) < Math.abs(best.seatCm - seatCm)) {
      best = p;
    }
  }
  return best;
}

/** Fill opacity for a band cell: the contrast as a share of the native
 *  figure, kept off zero so a low cell still reads as part of the band. */
export function cellOpacity(contrast: number, native: number): number {
  if (!(native > 0)) return 0;
  return Math.max(0.08, Math.min(1, contrast / native));
}

/** First and last column at `threshold` or better, or null if none is. The
 *  profile peaks at the centre and falls outward, so one run covers it. */
export function thresholdRun(profile: number[], threshold: number): [number, number] | null {
  const first = profile.findIndex((v) => v >= threshold);
  if (first < 0) return null;
  let last = first;
  for (let i = first; i < profile.length; i++) if (profile[i] >= threshold) last = i;
  return [first, last];
}

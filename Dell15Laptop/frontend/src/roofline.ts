// Geometry for the roofline chart: log-log axes, nothing else. The numbers
// come from the backend (app/engine.py roofline()); this file only places them.

export interface Frame {
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface Domain {
  xMin: number;
  xMax: number;
  yMin: number;
  yMax: number;
}

/** A value's position along a log axis, 0 at min and 1 at max, clamped. */
export function logUnit(value: number, min: number, max: number): number {
  if (!(value > 0) || !(min > 0) || !(max > min)) return 0;
  const t = (Math.log(value) - Math.log(min)) / (Math.log(max) - Math.log(min));
  return Math.min(1, Math.max(0, t));
}

/** Screen position of a (FLOP per byte, GFLOP/s) point. y grows downward. */
export function place(
  flopPerByte: number,
  gflops: number,
  domain: Domain,
  frame: Frame,
): { x: number; y: number } {
  return {
    x: frame.x + logUnit(flopPerByte, domain.xMin, domain.xMax) * frame.w,
    y: frame.y + (1 - logUnit(gflops, domain.yMin, domain.yMax)) * frame.h,
  };
}

/** The domain that holds every point, with the top a little above the ceiling. */
export function domainOf(
  points: { flopPerByte: number; oneChannelGflops: number; twoChannelGflops: number }[],
  peakGflops: number,
): Domain {
  const xs = points.map((p) => p.flopPerByte);
  const ys = points.flatMap((p) => [p.oneChannelGflops, p.twoChannelGflops]);
  return {
    xMin: Math.min(...xs),
    xMax: Math.max(...xs),
    yMin: Math.min(...ys),
    yMax: peakGflops * 1.6,
  };
}

/** An SVG polyline's points attribute. */
export function polyline(
  points: { x: number; y: number }[],
): string {
  return points.map((p) => `${p.x.toFixed(2)},${p.y.toFixed(2)}`).join(" ");
}

/** What a pass at this intensity gets: the lower of the two ceilings. */
export function attainable(flopPerByte: number, peakGflops: number, gbps: number): number {
  return Math.min(peakGflops, flopPerByte * gbps);
}

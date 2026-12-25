// Geometry for LiveCompare: pure, so it is unit-tested without a browser.

export type Point = [number, number];

export interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}

/** Which edge of the vendor's picture the machine's front is on. */
export type FrontEdge = "left" | "bottom" | "angled";

export function boundsOf(points: Point[]): Box {
  const xs = points.map((p) => p[0]);
  const ys = points.map((p) => p[1]);
  const x = Math.min(...xs);
  const y = Math.min(...ys);
  return { x, y, w: Math.max(...xs) - x, h: Math.max(...ys) - y };
}

/**
 * The part of a picture to show for one outlined component: its bounding box
 * with room round it, no narrower than `minSide` of the picture, brought to the
 * thumbnail's aspect ratio (width over height, in pixels) and kept inside the
 * picture. All in the picture's own 0-1 coordinates.
 */
export function cropFor(points: Point[], picture: { width: number; height: number }, aspect: number, pad = 0.35, minSide = 0.16): Box {
  const b = boundsOf(points);
  // Work in pixels, so the aspect ratio means what the eye sees.
  let w = Math.max(b.w * (1 + 2 * pad), minSide) * picture.width;
  let h = Math.max(b.h * (1 + 2 * pad), minSide) * picture.height;
  if (w / h < aspect) w = h * aspect;
  else h = w / aspect;
  const shrink = Math.min(1, picture.width / w, picture.height / h);
  w *= shrink;
  h *= shrink;
  const cx = (b.x + b.w / 2) * picture.width;
  const cy = (b.y + b.h / 2) * picture.height;
  const x = Math.min(Math.max(cx - w / 2, 0), picture.width - w);
  const y = Math.min(Math.max(cy - h / 2, 0), picture.height - h);
  return { x: x / picture.width, y: y / picture.height, w: w / picture.width, h: h / picture.height };
}

/** CSS percentages that put `crop` of an absolutely placed image in its frame. */
export function imageStyle(crop: Box): { width: string; height: string; left: string; top: string } {
  const pct = (n: number) => `${+(n * 100).toFixed(4)}%`;
  return { width: pct(1 / crop.w), height: pct(1 / crop.h), left: pct(-crop.x / crop.w), top: pct(-crop.y / crop.h) };
}

/**
 * A drawing region turned the way the picture is: the twins draw the front on
 * the left, and half of Dell's pictures have it at the bottom.
 */
export function turned(r: Box, mapWidth: number, front: FrontEdge): Box {
  if (front !== "bottom") return { x: r.x, y: r.y, w: r.w, h: r.h };
  return { x: r.y, y: mapWidth - (r.x + r.w), w: r.h, h: r.w };
}

/** A window on the turned drawing round one region, at the thumbnail's aspect. */
export function mapWindow(r: Box, map: { width: number; height: number }, aspect: number, pad = 0.35, minSide = 0.22): Box {
  let w = Math.max(r.w * (1 + 2 * pad), map.width * minSide);
  let h = Math.max(r.h * (1 + 2 * pad), map.height * minSide);
  if (w / h < aspect) w = h * aspect;
  else h = w / aspect;
  return { x: r.x + r.w / 2 - w / 2, y: r.y + r.h / 2 - h / 2, w, h };
}

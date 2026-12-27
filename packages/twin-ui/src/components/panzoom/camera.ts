// The reader's camera: the same CameraBox the tour drives, in the map's own
// coordinates. Pure: no React, no DOM. `null` always means "the default view",
// so a map that is not zoomed draws exactly the view box it drew before.
import type { CameraBox } from "../tour/types";

export interface MapBounds {
  width: number;
  height: number;
}

/** The closest the reader can get: one eighth of the map's width. */
export const MAX_ZOOM = 8;
/** One press of plus or minus, one click of a zoom button. */
export const ZOOM_STEP = 1.5;
/** One arrow-key press pans by this fraction of the visible window. */
export const PAN_STEP = 0.15;

const EPSILON = 1e-6;

export function defaultCamera(bounds: MapBounds): CameraBox {
  return { x: 0, y: 0, w: bounds.width, h: bounds.height };
}

export function isDefault(camera: CameraBox | null | undefined, bounds: MapBounds): boolean {
  if (!camera) return true;
  return (
    Math.abs(camera.x) < EPSILON * bounds.width &&
    Math.abs(camera.y) < EPSILON * bounds.height &&
    Math.abs(camera.w - bounds.width) < EPSILON * bounds.width &&
    Math.abs(camera.h - bounds.height) < EPSILON * bounds.height
  );
}

/**
 * Keep the camera on the map: no wider than the map, no closer than MAX_ZOOM,
 * the map's own aspect ratio, and never past an edge. A camera that shows the
 * whole map is returned as null.
 */
export function clampCamera(camera: CameraBox | null, bounds: MapBounds): CameraBox | null {
  if (!camera) return null;
  const w = Math.min(bounds.width, Math.max(bounds.width / MAX_ZOOM, camera.w));
  const h = (w * bounds.height) / bounds.width;
  // Re-centre on the requested window before clamping to the edges.
  const cx = camera.x + camera.w / 2;
  const cy = camera.y + camera.h / 2;
  const x = Math.min(bounds.width - w, Math.max(0, cx - w / 2));
  const y = Math.min(bounds.height - h, Math.max(0, cy - h / 2));
  const out = { x, y, w, h };
  return isDefault(out, bounds) ? null : out;
}

/**
 * Zoom by `factor` (>1 is closer) about a point given as a fraction of the
 * visible window (0.5, 0.5 is its centre), so the point under the pointer
 * stays under the pointer.
 */
export function zoomAt(
  camera: CameraBox | null,
  bounds: MapBounds,
  factor: number,
  fx = 0.5,
  fy = 0.5,
): CameraBox | null {
  const from = camera ?? defaultCamera(bounds);
  const w = Math.min(bounds.width, Math.max(bounds.width / MAX_ZOOM, from.w / factor));
  const h = (w * bounds.height) / bounds.width;
  const px = from.x + from.w * fx;
  const py = from.y + from.h * fy;
  return clampCamera({ x: px - w * fx, y: py - h * fy, w, h }, bounds);
}

/** Pan by a fraction of the visible window; positive x moves the window right. */
export function panBy(
  camera: CameraBox | null,
  bounds: MapBounds,
  dxFraction: number,
  dyFraction: number,
): CameraBox | null {
  if (!camera) return null; // the whole map is showing: there is nowhere to pan
  return clampCamera(
    { ...camera, x: camera.x + camera.w * dxFraction, y: camera.y + camera.h * dyFraction },
    bounds,
  );
}

/** Centre the window on a map point, keeping the zoom. */
export function centreOn(
  camera: CameraBox | null,
  bounds: MapBounds,
  x: number,
  y: number,
): CameraBox | null {
  if (!camera) return null;
  return clampCamera({ ...camera, x: x - camera.w / 2, y: y - camera.h / 2 }, bounds);
}

/** Move the window just enough to contain a rectangle's centre. */
export function reveal(
  camera: CameraBox | null,
  bounds: MapBounds,
  rect: { x: number; y: number; w: number; h: number },
): CameraBox | null {
  if (!camera) return null;
  const cx = rect.x + rect.w / 2;
  const cy = rect.y + rect.h / 2;
  const inside =
    cx >= camera.x && cx <= camera.x + camera.w && cy >= camera.y && cy <= camera.y + camera.h;
  return inside ? camera : centreOn(camera, bounds, cx, cy);
}

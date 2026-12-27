// DCI-289: the pure pieces of the graded lab, kept apart from labs.ts (which
// imports the fetch shim) so node --test can load them. The grade itself is
// the backend's; this only previews the sum the inputs make and reads the
// hash.
import { rttMs } from "./latency.ts";
import type { LatencyLabInputs } from "./types.ts";

// One kilometre of fibre, one way: the backend's FIBRE_MS_PER_KM.
export const FIBRE_MS_PER_KM = 0.005;

// Key press to changed pixel for the lab's inputs, slow packets included.
// null when the host sends no frames: nothing is ever shown.
export function previewMs(x: LatencyLabInputs): number | null {
  if (x.fps <= 0) return null;
  const s = {
    partsMs: [x.inputMs, x.renderMs, x.encodeMs, x.decodeMs],
    fps: x.fps,
    routeFactor: x.routeFactor,
    fibreMsPerKm: FIBRE_MS_PER_KM,
  };
  return rttMs(x.distanceKm, s) + x.jitterMs;
}

// #labs opens the lab list; #lab=<id> opens one lab.
export function parseLabHash(h: string): { open: boolean; id: string | null } {
  const m = h.match(/^#lab=([a-z0-9-]+)$/i);
  if (m) return { open: true, id: m[1] };
  return { open: h === "#labs", id: null };
}

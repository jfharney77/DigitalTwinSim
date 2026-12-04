// Where the reader's view is kept: one camera per map, outside React, so it
// survives the map being unmounted. That is what lets a tour take the camera
// (the tour page mounts its own copy of the map) and the reader find their own
// view again when the tour ends.
import type { CameraBox } from "../tour/types";

const cameras = new Map<string, CameraBox>();
const listeners = new Set<() => void>();

export function readerCamera(id: string): CameraBox | null {
  return cameras.get(id) ?? null;
}

export function setReaderCamera(id: string, camera: CameraBox | null): void {
  if (camera) cameras.set(id, camera);
  else cameras.delete(id);
  listeners.forEach((fn) => fn());
}

export function subscribeReaderCamera(fn: () => void): () => void {
  listeners.add(fn);
  return () => {
    listeners.delete(fn);
  };
}

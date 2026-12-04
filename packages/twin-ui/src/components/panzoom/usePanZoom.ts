import { useCallback, useEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";
import type { CameraBox } from "../tour/types";
import { useCameraTween, useReducedMotion } from "../tour/motion";
import {
  PAN_STEP,
  ZOOM_STEP,
  centreOn,
  clampCamera,
  defaultCamera,
  isDefault,
  panBy,
  reveal,
  zoomAt,
  type MapBounds,
} from "./camera";
import { readerCamera, setReaderCamera, subscribeReaderCamera } from "./store";

/** A button or key press glides; the wheel and a drag follow the hand. */
const STEP_MS = 180;
const DRAG_THRESHOLD_PX = 4;
/**
 * A map drawn narrower than this (a catalogue card's "where it lives" map) is
 * a picture, not a workspace: it has no room for the controls, so it gets no
 * reader camera either and always shows the whole map.
 */
export const MIN_INTERACTIVE_PX = 300;

export interface PanZoomOptions {
  /** Which map this is; the reader's view is remembered under it. */
  id: string;
  width: number;
  height: number;
  /** The tour's camera. While it is set the tour owns the view. */
  tourCamera?: CameraBox;
}

export interface PanZoom {
  /**
   * The camera to draw with when the tour has none: undefined at the default
   * view, so the map takes the same code path it took before it could zoom.
   */
  camera: CameraBox | undefined;
  /** Where the reader asked to be (the tween's target), null at the default. */
  target: CameraBox | null;
  bounds: MapBounds;
  tourOwned: boolean;
  /** False in a tour and on a map drawn too small to carry the controls. */
  interactive: boolean;
  zoomed: boolean;
  zoomIn: () => void;
  zoomOut: () => void;
  reset: () => void;
  pan: (dxFraction: number, dyFraction: number) => void;
  centre: (x: number, y: number) => void;
  revealRect: (rect: { x: number; y: number; w: number; h: number }) => void;
  /** Give the map's <svg> here: wheel, drag and pinch are wired to it. */
  attach: (el: SVGSVGElement | null) => void;
  /** Handles plus, minus, zero and (when `arrows`) the arrow keys. True if it took the key. */
  handleKey: (key: string, arrows: boolean) => boolean;
}

/**
 * The reader's hand on the camera the tour already drives. The view component
 * keeps its own view-box arithmetic: it is handed a CameraBox exactly as the
 * tour hands it one.
 */
export function usePanZoom({ id, width, height, tourCamera }: PanZoomOptions): PanZoom {
  const bounds = useMemo(() => ({ width, height }), [width, height]);
  const stored = useSyncExternalStore(
    subscribeReaderCamera,
    () => readerCamera(id),
    () => null,
  );
  const target = useMemo(() => clampCamera(stored, bounds), [stored, bounds]);
  const tourOwned = tourCamera !== undefined;
  const [el, setEl] = useState<SVGSVGElement | null>(null);
  const [small, setSmall] = useState(false);
  // Measured as the element is attached, so a small map never paints zoomed.
  const attach = useCallback((node: SVGSVGElement | null) => {
    setEl(node);
    if (node) {
      const width = node.getBoundingClientRect().width;
      setSmall(width > 0 && width < MIN_INTERACTIVE_PX);
    }
  }, []);
  useEffect(() => {
    if (!el || typeof ResizeObserver === "undefined") return;
    const watch = new ResizeObserver(() => {
      const width = el.getBoundingClientRect().width;
      setSmall(width > 0 && width < MIN_INTERACTIVE_PX);
    });
    watch.observe(el);
    return () => watch.disconnect();
  }, [el]);
  const off = tourOwned || small;
  const reduced = useReducedMotion();
  const [glide, setGlide] = useState(false);
  const shown = useCameraTween(target ?? defaultCamera(bounds), glide ? STEP_MS : 0, reduced);

  const latest = useRef(target);
  latest.current = target;
  const owned = useRef(off);
  owned.current = off;

  const move = useCallback(
    (next: CameraBox | null, smooth: boolean) => {
      if (owned.current) return; // the tour has the camera
      setGlide(smooth);
      latest.current = next;
      setReaderCamera(id, next);
    },
    [id],
  );

  const zoomIn = useCallback(() => move(zoomAt(latest.current, bounds, ZOOM_STEP), true), [move, bounds]);
  const zoomOut = useCallback(() => move(zoomAt(latest.current, bounds, 1 / ZOOM_STEP), true), [move, bounds]);
  const reset = useCallback(() => move(null, true), [move]);
  const pan = useCallback(
    (dx: number, dy: number) => move(panBy(latest.current, bounds, dx, dy), true),
    [move, bounds],
  );
  const centre = useCallback(
    (x: number, y: number) => move(centreOn(latest.current, bounds, x, y), true),
    [move, bounds],
  );
  const revealRect = useCallback(
    (rect: { x: number; y: number; w: number; h: number }) => {
      const next = reveal(latest.current, bounds, rect);
      if (next !== latest.current) move(next, true);
    },
    [move, bounds],
  );

  const handleKey = useCallback(
    (key: string, arrows: boolean): boolean => {
      if (owned.current) return false;
      if (key === "+" || key === "=") return zoomIn(), true;
      if (key === "-" || key === "_") return zoomOut(), true;
      if (key === "0") return reset(), true;
      if (!arrows || !latest.current) return false;
      if (key === "ArrowLeft") return pan(-PAN_STEP, 0), true;
      if (key === "ArrowRight") return pan(PAN_STEP, 0), true;
      if (key === "ArrowUp") return pan(0, -PAN_STEP), true;
      if (key === "ArrowDown") return pan(0, PAN_STEP), true;
      return false;
    },
    [zoomIn, zoomOut, reset, pan],
  );

  useEffect(() => {
    if (!el || off) return;
    const pointers = new Map<number, { x: number; y: number }>();
    let dragged = false;
    let travelled = 0;
    let pinch = 0;

    const fraction = (e: { clientX: number; clientY: number }) => {
      const box = el.getBoundingClientRect();
      return {
        fx: box.width ? (e.clientX - box.left) / box.width : 0.5,
        fy: box.height ? (e.clientY - box.top) / box.height : 0.5,
        box,
      };
    };

    const onWheel = (e: WheelEvent) => {
      // A wheel over the map scrolls the page, as it always did, unless the
      // reader has put focus in the map or is holding Ctrl or Cmd.
      const focused = el.contains(document.activeElement);
      if (!focused && !e.ctrlKey && !e.metaKey) return;
      e.preventDefault();
      const { fx, fy } = fraction(e);
      move(zoomAt(latest.current, bounds, Math.exp(-e.deltaY * 0.0015), fx, fy), false);
    };
    const onDown = (e: PointerEvent) => {
      if (e.pointerType === "mouse" && e.button !== 0) return;
      pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (pointers.size === 1) {
        dragged = false;
        travelled = 0;
      }
      if (pointers.size === 2) {
        const [a, b] = [...pointers.values()];
        pinch = Math.hypot(a.x - b.x, a.y - b.y);
      }
    };
    const onMove = (e: PointerEvent) => {
      const prev = pointers.get(e.pointerId);
      if (!prev) return;
      const now = { x: e.clientX, y: e.clientY };
      pointers.set(e.pointerId, now);
      const { box } = fraction(e);
      if (pointers.size === 2) {
        const [a, b] = [...pointers.values()];
        const dist = Math.hypot(a.x - b.x, a.y - b.y);
        if (pinch > 0 && dist > 0) {
          const mid = { clientX: (a.x + b.x) / 2, clientY: (a.y + b.y) / 2 };
          const { fx, fy } = fraction(mid);
          move(zoomAt(latest.current, bounds, dist / pinch, fx, fy), false);
          dragged = true;
        }
        pinch = dist;
        return;
      }
      if (!latest.current || !box.width || !box.height) return;
      travelled += Math.abs(now.x - prev.x) + Math.abs(now.y - prev.y);
      if (travelled < DRAG_THRESHOLD_PX) return;
      dragged = true;
      move(
        panBy(latest.current, bounds, -(now.x - prev.x) / box.width, -(now.y - prev.y) / box.height),
        false,
      );
    };
    const onUp = (e: PointerEvent) => {
      pointers.delete(e.pointerId);
      if (pointers.size < 2) pinch = 0;
    };
    // A drag ends in a click on whatever is under the pointer; that click is
    // the end of the pan, not a selection.
    const onClickCapture = (e: MouseEvent) => {
      if (!dragged) return;
      dragged = false;
      e.stopPropagation();
      e.preventDefault();
    };

    el.addEventListener("wheel", onWheel, { passive: false });
    el.addEventListener("pointerdown", onDown);
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
    window.addEventListener("pointercancel", onUp);
    el.addEventListener("click", onClickCapture, true);
    return () => {
      el.removeEventListener("wheel", onWheel);
      el.removeEventListener("pointerdown", onDown);
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
      window.removeEventListener("pointercancel", onUp);
      el.removeEventListener("click", onClickCapture, true);
    };
  }, [el, off, bounds, move]);

  // At rest on the default view the map gets no camera at all, so its view box
  // is character for character the one it drew before it could zoom.
  // Once a glide has arrived the camera IS the target, not the tween's last
  // frame (which can differ in the final digit), so the same view always
  // prints the same view box: after a reset, and after a tour hands it back.
  const arrived =
    target !== null &&
    Math.abs(shown.x - target.x) + Math.abs(shown.y - target.y) + Math.abs(shown.w - target.w) <
      1e-9 * bounds.width;
  const camera = target === null ? (isDefault(shown, bounds) ? undefined : shown) : arrived ? target : shown;

  return {
    camera: off ? undefined : camera,
    target,
    bounds,
    tourOwned,
    interactive: !off,
    zoomed: !off && target !== null,
    zoomIn,
    zoomOut,
    reset,
    pan,
    centre,
    revealRect,
    attach,
    handleKey,
  };
}

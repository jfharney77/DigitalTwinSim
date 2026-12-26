import { useSyncExternalStore } from "react";
import "./isometric.css";
import { SILENT, VERDICT_COLOUR, VERDICT_LABEL, usePhotoVerdicts } from "../photocompare/verdicts";
import type { Verdict } from "../photocompare/verdicts";

/**
 * IsoView — an optional isometric, explodable drawing of a chassis map
 * (future_enhancements/15).
 *
 * A region becomes an extruded box when the anatomy gives it a `z` (how far
 * above the chassis floor its underside sits) or a `height`, both in the
 * anatomy's own units. Regions with neither are drawn as thin plates on the
 * floor. The projection is one fixed matrix in SVG, so there is no WebGL and
 * nothing for the static build to carry.
 *
 * The top-down map stays each twin's default; this is a second view the
 * reader switches to (IsoSwitch). "Explode" lifts each stacking level clear
 * of the one below it, and it is a plain button: no tour is needed to reach
 * it. In a tour, pass `peeled` and the layers the tour has peeled away are
 * lifted up and thinned instead of only fading.
 *
 * Every face of a box is a real SVG polygon in the region's own group, and
 * boxes are painted back to front, so what the pointer hits is what the eye
 * sees.
 *
 * Photo verdicts: when the page has a photo comparison (PhotoComparison) and
 * the reader turns on "Photo verdicts" (IsoSwitch), each box is outlined in
 * its verdict's colour, parts the photo cannot show are faded, and a key is
 * drawn under the view. A tour (`camera` set) never shows them.
 */

export interface IsoRegion {
  id: string;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  /** Underside above the chassis floor, in map units. */
  z?: number | null;
  /** Extruded height, in map units. */
  height?: number | null;
}

export interface IsoPaint {
  fill: string;
  stroke: string;
  text: string;
}

const C = Math.cos(Math.PI / 6);
const S = 0.5;
const PLATE = 0.6; // height drawn for a region the anatomy gave none
const PAD = 2.5;

/** True when the anatomy gives any region a z or a height. */
export function hasDepth(regions: readonly IsoRegion[]): boolean {
  return regions.some((r) => r.z != null || r.height != null);
}

const zOf = (r: IsoRegion) => r.z ?? 0;
const heightOf = (r: IsoRegion) => r.height ?? PLATE;

/** The fixed projection: map (x, y, z) to the drawing plane. */
export function project(x: number, y: number, z: number): [number, number] {
  return [(x - y) * C, (x + y) * S - z];
}

/**
 * Stacking levels: each distinct `z` in the anatomy, lowest first. Exploding
 * lifts level n by n gaps.
 */
export function levelsOf(regions: readonly IsoRegion[]): number[] {
  return [...new Set(regions.map(zOf))].sort((a, b) => a - b);
}

/**
 * Back-to-front paint order. Where two footprints overlap the lower one is
 * painted first; where they do not, the one farther from the viewer is. The
 * viewer looks from the +x +y corner, so "farther" is smaller x or smaller y.
 */
export function paintOrder<T extends IsoRegion>(regions: readonly T[]): T[] {
  const eps = 1e-6;
  const n = regions.length;
  const before = (a: T, b: T): boolean => {
    const overlapX = a.x < b.x + b.w - eps && b.x < a.x + a.w - eps;
    const overlapY = a.y < b.y + b.h - eps && b.y < a.y + a.h - eps;
    if (overlapX && overlapY) return zOf(a) < zOf(b);
    const aBehindX = a.x + a.w <= b.x + eps;
    const bBehindX = b.x + b.w <= a.x + eps;
    const aBehindY = a.y + a.h <= b.y + eps;
    const bBehindY = b.y + b.h <= a.y + eps;
    return (aBehindX && !bBehindY) || (aBehindY && !bBehindX);
  };
  const depth = (r: T) => r.x + r.w / 2 + r.y + r.h / 2 + zOf(r) * 0.01;
  const pending = regions.map((r, i) => ({ r, i })).sort((a, b) => depth(a.r) - depth(b.r));
  const out: T[] = [];
  const placed = new Array<boolean>(n).fill(false);
  while (out.length < n) {
    // The first unplaced region that nothing unplaced must precede. If the
    // constraints ever form a cycle, the farthest unplaced one goes next.
    const rest = pending.filter((p) => !placed[p.i]);
    const next = rest.find((p) => !rest.some((q) => q !== p && before(q.r, p.r))) ?? rest[0];
    placed[next.i] = true;
    out.push(next.r);
  }
  return out;
}

function points(pts: [number, number][]): string {
  return pts.map(([x, y]) => `${x.toFixed(3)},${y.toFixed(3)}`).join(" ");
}

export interface IsoViewProps<R extends IsoRegion> {
  /** The anatomy's width and height, in its own units. */
  width: number;
  height: number;
  regions: readonly R[];
  /** The twin's own colours for a region, lit or not. */
  paint: (region: R, active: boolean) => IsoPaint;
  ariaLabel: string;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  onHover?: (id: string | null, cx: number, cy: number) => void;
  /** Lift each stacking level clear of the one below. */
  exploded?: boolean;
  /** Tour: true for a region the tour has peeled away at this step. */
  peeled?: (id: string) => boolean;
  /** Tour: a camera box in map coordinates. */
  camera?: { x: number; y: number; w: number; h: number };
}

export function IsoView<R extends IsoRegion>({
  width,
  height,
  regions,
  paint,
  ariaLabel,
  active,
  selected,
  onSelect,
  onHover,
  exploded = false,
  peeled,
  camera,
}: IsoViewProps<R>) {
  const levels = levelsOf(regions);
  const tallest = regions.reduce((m, r) => Math.max(m, heightOf(r)), PLATE);
  const top = regions.reduce((m, r) => Math.max(m, zOf(r) + heightOf(r)), PLATE);
  // One gap clears the tallest part, so a lifted level never sits inside
  // the level below it. Derived from the anatomy, not a constant.
  const gap = tallest + 0.06 * (width + height);
  // Head-room for the highest lift this view can show, so the frame does not
  // change when the reader explodes it or a tour peels a layer.
  const headroom = top + gap * (levels.length - 1 + (peeled ? 1 : 0));

  const photo = usePhotoVerdicts();
  const verdictOf = (id: string): Verdict | undefined =>
    !camera && photo.show && photo.verdicts ? photo.verdicts[id] : undefined;
  const shown = [...new Set(regions.map((r) => verdictOf(r.id)).filter((v): v is Verdict => !!v))];

  const box = camera ?? { x: 0, y: 0, w: width, h: height };
  const corners: [number, number][] = [
    project(box.x, box.y, 0),
    project(box.x + box.w, box.y, 0),
    project(box.x, box.y + box.h, 0),
    project(box.x + box.w, box.y + box.h, 0),
  ];
  const minX = Math.min(...corners.map((p) => p[0])) - PAD;
  const maxX = Math.max(...corners.map((p) => p[0])) + PAD;
  const minY = Math.min(...corners.map((p) => p[1])) - headroom * (box.h / height) - PAD;
  const maxY = Math.max(...corners.map((p) => p[1])) + PAD;

  const floor: [number, number][] = [
    project(0, 0, 0),
    project(width, 0, 0),
    project(width, height, 0),
    project(0, height, 0),
  ];

  return (
    <>
    <svg
      className="iso-view"
      viewBox={`${minX} ${minY} ${maxX - minX} ${maxY - minY}`}
      role="group"
      aria-label={ariaLabel}
      data-iso-exploded={exploded ? "true" : "false"}
      onClick={() => onSelect?.(null)}
    >
      <rect x={minX} y={minY} width={maxX - minX} height={maxY - minY} fill="#0d1420" rx={1.5} />
      <polygon points={points(floor)} fill="#101a28" stroke="#1f2935" strokeWidth={0.4} />
      {paintOrder(regions).map((r) => {
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const isPeeled = peeled?.(r.id) ?? false;
        const look = paint(r, isActive);
        const z0 = zOf(r);
        const z1 = z0 + heightOf(r);
        const level = levels.indexOf(z0);
        const lift = (exploded ? level * gap : 0) + (isPeeled ? (level + 1) * gap : 0);
        const verdict = verdictOf(r.id);
        const stroke = isSel || isActive ? "var(--accent, #ffd23f)" : verdict ? VERDICT_COLOUR[verdict] : look.stroke;
        const strokeWidth = isSel || isActive ? 0.5 : verdict ? 0.45 : 0.25;
        const faded = verdict ? SILENT.has(verdict) : false;
        // The two side faces the viewer can see: y = y + h and x = x + w.
        const left: [number, number][] = [
          project(r.x, r.y + r.h, z1),
          project(r.x + r.w, r.y + r.h, z1),
          project(r.x + r.w, r.y + r.h, z0),
          project(r.x, r.y + r.h, z0),
        ];
        const right: [number, number][] = [
          project(r.x + r.w, r.y, z1),
          project(r.x + r.w, r.y + r.h, z1),
          project(r.x + r.w, r.y + r.h, z0),
          project(r.x + r.w, r.y, z0),
        ];
        const topFace: [number, number][] = [
          project(r.x, r.y, z1),
          project(r.x + r.w, r.y, z1),
          project(r.x + r.w, r.y + r.h, z1),
          project(r.x, r.y + r.h, z1),
        ];
        // The label lies on the top face, along whichever side is longer.
        const len = r.label.length || 1;
        const along = r.w >= r.h;
        const run = along ? r.w : r.h;
        const across = along ? r.h : r.w;
        const size = Math.min(1.9, across * 0.5, (run - 1.2) / (len * 0.62));
        const [cx, cy] = project(r.x + r.w / 2, r.y + r.h / 2, z1);
        const toggle = () => onSelect?.(isSel ? null : r.id);
        return (
          <g
            key={r.id}
            className="iso-region"
            data-iso-region={r.id}
            data-iso-level={level}
            data-photo-verdict={verdict}
            role="button"
            tabIndex={0}
            aria-pressed={isSel}
            aria-label={verdict ? `${r.label || r.id}: ${VERDICT_LABEL[verdict]}` : r.label || r.id}
            style={{
              transform: `translate(0px, ${-lift}px)`,
              opacity: isPeeled ? 0.4 : faded ? 0.45 : 1,
            }}
            onClick={(e) => {
              e.stopPropagation();
              toggle();
            }}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                toggle();
              }
            }}
            onMouseMove={(e) => onHover?.(r.id, e.clientX, e.clientY)}
            onMouseLeave={() => onHover?.(null, 0, 0)}
          >
            <polygon className="iso-face" data-iso-face="left" points={points(left)}
              fill={look.fill} stroke={stroke} strokeWidth={strokeWidth} strokeLinejoin="round" />
            <polygon className="iso-shade" points={points(left)} fillOpacity={0.28} />
            <polygon className="iso-face" data-iso-face="right" points={points(right)}
              fill={look.fill} stroke={stroke} strokeWidth={strokeWidth} strokeLinejoin="round" />
            <polygon className="iso-shade" points={points(right)} fillOpacity={0.5} />
            <polygon className="iso-face" data-iso-face="top" points={points(topFace)}
              fill={look.fill} stroke={stroke} strokeWidth={strokeWidth} strokeLinejoin="round" />
            {!onHover && <title>{r.label}</title>}
            {size >= 0.95 && (
              <text
                transform={
                  along
                    ? `matrix(${C} ${S} ${-C} ${S} ${cx} ${cy})`
                    : `matrix(${C} ${-S} ${C} ${S} ${cx} ${cy})`
                }
                y={size * 0.35}
                textAnchor="middle"
                fontSize={size}
                letterSpacing={0.1}
                fill={isSel || isActive ? "var(--accent, #ffd23f)" : look.text}
              >
                {r.label}
              </text>
            )}
          </g>
        );
      })}
    </svg>
    {shown.length > 0 && (
      <div className="iso-verdict-key" aria-label="Photo verdict colours">
        {(["match", "moved", "wrong_size", "wrong_count", "absent", "not_visible", "not_physical"] as Verdict[])
          .filter((v) => shown.includes(v))
          .map((v) => (
            <span key={v}>
              <i style={{ borderColor: VERDICT_COLOUR[v], opacity: SILENT.has(v) ? 0.6 : 1 }} />
              {VERDICT_LABEL[v]}
            </span>
          ))}
        <span className="iso-verdict-note">From the photo comparison beside the map.</span>
      </div>
    )}
    </>
  );
}

export type IsoMode = "top" | "iso";

const STORE = "twin-map-view";

/** The reader's last choice of view, kept across pages and twins. */
export function readIsoMode(): IsoMode {
  try {
    return window.localStorage.getItem(STORE) === "iso" ? "iso" : "top";
  } catch {
    return "top";
  }
}

export function writeIsoMode(mode: IsoMode): void {
  try {
    window.localStorage.setItem(STORE, mode);
  } catch {
    // Private mode: the choice lasts for this page only.
  }
}

// One store per page: the anatomy page and the tour show the same choice.
let current: { mode: IsoMode; exploded: boolean } | null = null;
const listeners = new Set<() => void>();
const snapshot = () => (current ??= { mode: readIsoMode(), exploded: false });
const subscribe = (fn: () => void) => {
  listeners.add(fn);
  return () => listeners.delete(fn);
};
function update(next: { mode: IsoMode; exploded: boolean }) {
  current = next;
  listeners.forEach((fn) => fn());
}

/**
 * The reader's view of the map. `available` is `hasDepth(regions)`: a twin
 * whose anatomy carries no depth always gets "top", whatever was stored.
 */
export function useIsoMode(available: boolean): {
  mode: IsoMode;
  exploded: boolean;
  setMode: (mode: IsoMode) => void;
  setExploded: (exploded: boolean) => void;
} {
  const state = useSyncExternalStore(subscribe, snapshot);
  const mode: IsoMode = available ? state.mode : "top";
  return {
    mode,
    exploded: mode === "iso" && state.exploded,
    setMode: (m) => {
      writeIsoMode(m);
      update({ mode: m, exploded: m === "iso" ? snapshot().exploded : false });
    },
    setExploded: (e) => update({ ...snapshot(), exploded: e }),
  };
}

/**
 * The switch above the map: Top-down or Isometric, and Explode when the
 * isometric view is showing. Also carries the sentence that says the heights
 * are illustrative, whenever that view is on screen.
 */
export function IsoSwitch({
  mode,
  onMode,
  exploded,
  onExploded,
  note = "Heights and stacking in the isometric view are illustrative, not measured. The top-down map is the reference drawing.",
}: {
  mode: IsoMode;
  onMode: (mode: IsoMode) => void;
  exploded: boolean;
  onExploded: (exploded: boolean) => void;
  note?: string;
}) {
  const photo = usePhotoVerdicts();
  return (
    <div className="iso-switch-block">
      <div className="iso-switch" role="group" aria-label="Map view">
        <button type="button" aria-pressed={mode === "top"} onClick={() => onMode("top")}>
          Top-down
        </button>
        <button type="button" aria-pressed={mode === "iso"} onClick={() => onMode("iso")}>
          Isometric
        </button>
        {mode === "iso" && (
          <button
            type="button"
            className="iso-gap"
            aria-pressed={exploded}
            onClick={() => onExploded(!exploded)}
          >
            Explode layers
          </button>
        )}
        {mode === "iso" && photo.verdicts && Object.keys(photo.verdicts).length > 0 && (
          <button
            type="button"
            aria-pressed={photo.show}
            onClick={() => photo.setShow(!photo.show)}
          >
            Photo verdicts
          </button>
        )}
      </div>
      {mode === "iso" && <p className="iso-note">{note}</p>}
    </div>
  );
}

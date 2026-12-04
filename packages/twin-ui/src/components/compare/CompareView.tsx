import { useRef, useState } from "react";
import "./compare.css";

/**
 * CompareView — the twin's map on the left and its counterfactual's on the
 * right, stepped by one cursor (future_enhancements/12).
 *
 * This component owns no clock and no cursor. The twin's App.tsx plays the
 * trace as it always has and passes the same `stepIndex` here; each pane
 * prints it, so the two cannot disagree. The maps themselves are the twin's
 * own map component, rendered twice by the caller: once with its anatomy and
 * once with the counterfactual's (GET /api/counterfactual, built in the
 * backend with twinkit.compare.swap_roles).
 *
 * On a narrow screen the two maps do not fit. One is shown, with a two-way
 * switch above it and a sideways swipe to change over.
 */

export interface CompareRegion {
  id: string;
  kind: string;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description?: string;
}

/** The regions that are not the same thing in both designs. */
export function diffRegions(
  left: readonly CompareRegion[],
  right: readonly CompareRegion[],
): Set<string> {
  const other = new Map(right.map((r) => [r.id, r]));
  const out = new Set<string>();
  for (const a of left) {
    const b = other.get(a.id);
    if (!b || a.kind !== b.kind || a.label !== b.label) out.add(a.id);
  }
  for (const b of right) if (!left.some((a) => a.id === b.id)) out.add(b.id);
  return out;
}

/**
 * What is lit in the counterfactual's pane at this step: everything the
 * trace lights, plus each promoted part whose `litWith` regions are lit.
 * (The map itself never lights a ghost, so demoted parts stay dark.)
 */
export function counterfactualActive(
  active: Iterable<string>,
  litWith: Record<string, string[]> | undefined,
): Set<string> {
  const lit = new Set(active);
  for (const [id, sources] of Object.entries(litWith ?? {})) {
    if (sources.some((s) => lit.has(s))) lit.add(id);
  }
  return lit;
}

/** An SVG overlay: a dashed outline round each region that differs. */
export function DiffOutline({
  regions,
  ids,
  offset = 0,
  unit = 1,
}: {
  regions: readonly CompareRegion[];
  ids: Set<string>;
  offset?: number;
  unit?: number;
}) {
  const pad = 0.7 * unit;
  return (
    <g className="compare-outlines" aria-hidden="true">
      {regions
        .filter((r) => ids.has(r.id))
        .map((r) => (
          <rect
            key={r.id}
            className="compare-outline"
            data-compare-differs={r.id}
            x={r.x + offset - pad}
            y={r.y + offset - pad}
            width={r.w + 2 * pad}
            height={r.h + 2 * pad}
            rx={1.1 * unit}
            strokeWidth={0.35 * unit}
            strokeDasharray={`${1.1 * unit} ${0.8 * unit}`}
          />
        ))}
    </g>
  );
}

export interface ComparePane {
  title: string;
  map: React.ReactNode;
  regions: readonly CompareRegion[];
}

export function CompareView({
  stepIndex,
  stepCount,
  stepLabel,
  left,
  right,
  note,
  selected,
}: {
  /** The one cursor, zero-based: the same value the trace page plays. */
  stepIndex: number;
  stepCount: number;
  stepLabel?: string;
  left: ComparePane;
  right: ComparePane;
  /** What the right-hand drawing is and is not (from the backend). */
  note?: string;
  /** A pinned region: its entry in each design is shown under the maps. */
  selected?: string | null;
}) {
  const [shown, setShown] = useState<"left" | "right">("left");
  const swipe = useRef<{ x: number; y: number } | null>(null);
  const differing = diffRegions(left.regions, right.regions).size;
  const stepText = `Step ${stepIndex + 1} of ${stepCount}`;

  const pane = (side: "left" | "right", p: ComparePane) => (
    <section
      className="compare-pane"
      data-compare-pane={side}
      data-compare-step={stepIndex}
      aria-label={p.title}
    >
      <div className="compare-pane-head">
        <h3>{p.title}</h3>
        <span className="compare-step">{stepText}</span>
      </div>
      {p.map}
    </section>
  );
  const pick = (p: ComparePane) => p.regions.find((r) => r.id === selected);
  const a = pick(left);
  const b = pick(right);

  return (
    <div className="compare-view" data-compare-step={stepIndex}>
      <div className="compare-switch" role="group" aria-label="Which design to show">
        <button type="button" aria-pressed={shown === "left"} onClick={() => setShown("left")}>
          {left.title}
        </button>
        <button type="button" aria-pressed={shown === "right"} onClick={() => setShown("right")}>
          {right.title}
        </button>
      </div>
      <div
        className="compare-panes"
        data-compare-shown={shown}
        onPointerDown={(e) => {
          swipe.current = { x: e.clientX, y: e.clientY };
        }}
        onPointerUp={(e) => {
          const from = swipe.current;
          swipe.current = null;
          if (!from) return;
          const dx = e.clientX - from.x;
          const dy = e.clientY - from.y;
          // A deliberate sideways swipe, not a tap or a scroll.
          if (Math.abs(dx) > 48 && Math.abs(dx) > 2 * Math.abs(dy)) {
            setShown(dx < 0 ? "right" : "left");
          }
        }}
        onPointerCancel={() => {
          swipe.current = null;
        }}
      >
        {pane("left", left)}
        {pane("right", right)}
      </div>
      <p className="compare-key">
        <i />
        {differing === 1
          ? "The outlined block is not the same thing in the two designs."
          : `The ${differing} outlined blocks are not the same thing in the two designs.`}{" "}
        Both maps show the same step{stepLabel ? `: ${stepLabel}.` : "."}
      </p>
      {a && b && (
        <div className="compare-detail">
          <div>
            <h4>
              {left.title}: {a.label}
            </h4>
            <p>{a.description}</p>
          </div>
          <div>
            <h4>
              {right.title}: {b.label}
            </h4>
            <p>{b.description}</p>
          </div>
        </div>
      )}
      {note && <p className="compare-note">{note}</p>}
    </div>
  );
}

import { useMemo, useRef, useState } from "react";
import type { KeyboardEvent, PointerEvent } from "react";
import "./charts/vizpalette.css";
import "./timeline.css";
import {
  MIN_SEGMENT_PERCENT,
  indexAtPercent,
  keyTarget,
  longestIndex,
  phaseOrder,
  scaleSentence,
  segmentSpan,
  segmentWidths,
} from "./timelineScale";
import type { TimelineScale } from "./timelineScale";

export type TimelineStep = {
  /** The phase this step belongs to; it picks the segment's colour. */
  phase: string;
  /** How long the twin dwells here. Wider segments are slower stages. */
  cycleCost?: number;
  label?: string;
  /** The step's true cost in `unit`, when it is not the cycle cost (seconds, say). */
  value?: number;
};

const SLOTS = 6;

function costOf(step: TimelineStep): number {
  return Math.max(0, step.value ?? step.cycleCost ?? 1);
}

/**
 * The trace as a strip of segments, one per step, each as wide as its cost.
 *
 * A reader who steps by hand never sees the dwell that marks the long stage;
 * here it is the widest thing on the strip, and it is labelled. Widths use a
 * square-root scale with a stated minimum, and the legend says so; the true
 * value is in each segment's tooltip and in the caption while hovering.
 *
 * The cursor is a slider handle: drag it, click a segment, or focus it and
 * use the arrow keys (one step), Home and End. The consumer still owns the
 * cursor, as it owns the clock.
 */
export function Timeline({
  steps,
  cursor,
  onCursor,
  ariaLabel = "Trace timeline",
  scale = "sqrt",
  unit,
  longestReason,
}: {
  steps: readonly TimelineStep[];
  cursor: number;
  onCursor?: (step: number) => void;
  ariaLabel?: string;
  scale?: TimelineScale;
  /** What a step's cost is counted in; printed after the true value. */
  unit?: string;
  /** The twin's own words for why the longest step is long. */
  longestReason?: string;
}) {
  const costs = useMemo(() => steps.map(costOf), [steps]);
  const widths = useMemo(() => segmentWidths(costs, scale), [costs, scale]);
  const phases = useMemo(() => phaseOrder(steps.map((s) => s.phase)), [steps]);
  const longest = useMemo(() => longestIndex(costs), [costs]);
  const track = useRef<HTMLDivElement>(null);
  const dragging = useRef(false);
  const [hover, setHover] = useState<number | null>(null);

  if (steps.length === 0) return null;

  const at = Math.max(0, Math.min(steps.length - 1, cursor));
  const trueValue = (i: number) => {
    const v = costs[i].toLocaleString("en-US", { maximumFractionDigits: 2 });
    return unit ? `${v} ${unit}` : `cost ${v}`;
  };
  const describe = (i: number) => `${steps[i].label ?? steps[i].phase}: ${trueValue(i)}`;

  const stepAt = (clientX: number): number => {
    const box = track.current?.getBoundingClientRect();
    if (!box || box.width === 0) return at;
    return indexAtPercent(widths, ((clientX - box.left) / box.width) * 100);
  };
  const onDown = (e: PointerEvent<HTMLDivElement>) => {
    dragging.current = true;
    e.currentTarget.setPointerCapture?.(e.pointerId);
    onCursor?.(stepAt(e.clientX));
  };
  const onMove = (e: PointerEvent<HTMLDivElement>) => {
    const i = stepAt(e.clientX);
    setHover(i);
    if (dragging.current && i !== at) onCursor?.(i);
  };
  const onUp = () => {
    dragging.current = false;
  };
  const onKey = (e: KeyboardEvent<HTMLDivElement>) => {
    const next = keyTarget(e.key, at, steps.length);
    if (next === null) return;
    e.preventDefault();
    if (next !== at) onCursor?.(next);
  };

  const handle = segmentSpan(widths, at).centre;
  const longestCentre = longest >= 0 ? segmentSpan(widths, longest).centre : 0;
  const shown = hover ?? at;

  return (
    <div className="tw-viz tw-timeline tw-tl" role="group" aria-label={ariaLabel} data-scale={scale}>
      <div
        className="tw-tl-track"
        ref={track}
        onPointerDown={onDown}
        onPointerMove={onMove}
        onPointerUp={onUp}
        onPointerCancel={onUp}
        onPointerLeave={() => setHover(null)}
      >
        {steps.map((step, i) => (
          <div
            key={i}
            className={[
              "tw-tl-seg",
              i <= at ? "done" : "",
              i === at ? "active" : "",
              i === longest ? "longest" : "",
            ].join(" ")}
            data-step={i}
            data-slot={phases.indexOf(step.phase) % SLOTS}
            style={{ width: `${widths[i]}%` }}
            title={`${describe(i)} (step ${i + 1} of ${steps.length}, ${step.phase})`}
          />
        ))}
        <div
          className="tw-tl-handle"
          role="slider"
          tabIndex={0}
          aria-label="Step"
          aria-orientation="horizontal"
          aria-valuemin={1}
          aria-valuemax={steps.length}
          aria-valuenow={at + 1}
          aria-valuetext={`step ${at + 1} of ${steps.length}, ${describe(at)}`}
          style={{ left: `${handle}%` }}
          onKeyDown={onKey}
        />
      </div>
      {longest >= 0 && (
        <div
          className="tw-tl-longest"
          data-side={longestCentre < 34 ? "left" : longestCentre > 66 ? "right" : "centre"}
        >
          <span className="tw-tl-longest-tick" style={{ left: `${longestCentre}%` }} aria-hidden="true" />
          <span className="tw-tl-longest-text">
            Longest step: {longestReason ?? steps[longest].label ?? steps[longest].phase} ({trueValue(longest)})
          </span>
        </div>
      )}
      <div className="tw-tl-caption">
        <span>{describe(shown)}</span>
        <span>
          step {shown + 1} / {steps.length}
        </span>
      </div>
      <div className="tw-tl-legend">
        {phases.map((phase, i) => (
          <span key={phase} className="tw-tl-key">
            <span className="tw-tl-swatch" data-slot={i % SLOTS} aria-hidden="true" />
            {phase}
          </span>
        ))}
        <span className="tw-tl-scale-note">{scaleSentence(scale, MIN_SEGMENT_PERCENT)}</span>
      </div>
    </div>
  );
}

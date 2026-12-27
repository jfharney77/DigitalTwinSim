import { useId } from "react";
import type { StackRegion } from "../types";
import {
  LABEL_SHARE,
  LAP_GAP,
  MAX_LAPS,
  RING_DANGER,
  RING_LABEL,
  RING_PANEL,
  RING_TRACK,
  arcPath,
  drawn,
  labelAt,
  lateTally,
  leaderAt,
  ms,
  nearestOnBox,
  notchLabel,
  pointAt,
  queueArc,
  ringArcs,
  ringEnd,
  ringTrack,
  slackTick,
} from "../ringArcs";
import type { LedgerState } from "../ringArcs";

// The click's lap (DCI-136), drawn round the map from the step's own ledger.
// All arithmetic and geometry is in ../ringArcs.ts; this file only places SVG.
// Arcs change at once from step to step (no tween); only the dot glides, and
// not under prefers-reduced-motion (styles.css).

const ARC_WIDTH = 0.7;

export function TimeRing({
  regions,
  offset,
  state,
  scaleUs,
  slackUs,
  regionFor,
  colourOf,
}: {
  regions: StackRegion[];
  // The map's margin: the ring is drawn in the anatomy's own coordinates.
  offset: number;
  state: LedgerState;
  scaleUs: number;
  slackUs: number;
  regionFor?: Record<string, string>;
  colourOf: (region: StackRegion) => string;
}) {
  const hatchId = `ring-hatch-${useId().replace(/[^a-zA-Z0-9]/g, "")}`;
  if (scaleUs <= 0 || regions.length === 0) return null;
  const track = ringTrack(regions);
  const arcs = ringArcs(state, scaleUs, regionFor);
  const byId = new Map(regions.map((r) => [r.id, r]));
  const end = Math.min(ringEnd(state, scaleUs), MAX_LAPS);
  const queue = queueArc(state, scaleUs);
  const queueDrawn = queue ? drawn(queue) : null;
  const tick = queue ? slackTick(state, slackUs, scaleUs) : null;
  // Labels sit just outside the outermost lap this step uses.
  const lapsUsed = Math.max(1, Math.ceil(end - 1e-9));
  const LABEL_OUT = (lapsUsed - 1) * LAP_GAP + 1.7;
  const start = pointAt(0, track);
  const dot = pointAt(end, track);
  const outside = (laps: number) => {
    const p = pointAt(laps - Math.floor(laps), track);
    return { x: p.x + p.nx * LABEL_OUT, y: p.y + p.ny * LABEL_OUT, upright: Math.abs(p.ny) >= Math.abs(p.nx) };
  };

  return (
    <g
      className="ring"
      transform={`translate(${offset} ${offset})`}
      pointerEvents="none"
      data-laps={ringEnd(state, scaleUs).toFixed(3)}
      data-round-trip-us={state.roundTripUs}
    >
      <defs>
        <pattern id={hatchId} patternUnits="userSpaceOnUse" width={0.7} height={0.7} patternTransform="rotate(45)">
          <rect x={0} y={0} width={0.32} height={0.7} fill={RING_PANEL} />
        </pattern>
      </defs>
      <path className="ring-track" d={arcPath(0, 1, track)} fill="none" stroke={RING_TRACK} strokeWidth={0.35} />
      {arcs.map((a) => {
        const at = leaderAt(a);
        const region = byId.get(a.regionId);
        if (at === null || !region) return null;
        const p = pointAt(at, track);
        const q = nearestOnBox(p, region);
        return (
          <line
            key={`leader-${a.stage}`}
            className="ring-leader"
            x1={p.x}
            y1={p.y}
            x2={q.x}
            y2={q.y}
            stroke={colourOf(region)}
            strokeWidth={0.14}
            strokeDasharray="0.5 0.4"
          />
        );
      })}
      {arcs.map((a) => {
        const d = drawn(a);
        const region = byId.get(a.regionId);
        if (!d) return null;
        return (
          <path
            key={a.stage}
            className="ring-arc"
            data-stage={a.stage}
            data-us={a.us}
            d={arcPath(d.start, d.end, track)}
            fill="none"
            stroke={region ? colourOf(region) : RING_LABEL}
            strokeWidth={ARC_WIDTH}
          />
        );
      })}
      {queueDrawn && tick && tick.passed && tick.at < queueDrawn.end && (
        // Past the slack tick the wait is what makes a frame late.
        <path
          className="ring-queue-late"
          d={arcPath(Math.max(tick.at, queueDrawn.start), queueDrawn.end, track)}
          fill="none"
          stroke={RING_DANGER}
          strokeWidth={ARC_WIDTH}
        />
      )}
      {queueDrawn && (
        <path
          className="ring-queue"
          data-us={queue?.us}
          d={arcPath(queueDrawn.start, queueDrawn.end, track)}
          fill="none"
          stroke={`url(#${hatchId})`}
          strokeWidth={ARC_WIDTH}
        />
      )}
      {arcs.map((a) => {
        // A cut where one stage ends and the next begins: neighbours can
        // share a kind colour.
        if (a.start <= 0 || a.start >= MAX_LAPS) return null;
        const p = pointAt(a.start, track);
        const lap = Number.isInteger(a.start) ? pointAt(a.start + 1e-9, track) : p;
        return (
          <line
            key={`cut-${a.stage}`}
            x1={lap.x - lap.nx * 0.45}
            y1={lap.y - lap.ny * 0.45}
            x2={lap.x + lap.nx * 0.45}
            y2={lap.y + lap.ny * 0.45}
            stroke={RING_PANEL}
            strokeWidth={0.16}
          />
        );
      })}
      <line
        className="ring-notch"
        x1={start.x}
        y1={start.y - 0.8}
        x2={start.x}
        y2={start.y + (lapsUsed - 1) * LAP_GAP + 0.6}
        stroke={RING_LABEL}
        strokeWidth={0.16}
      />
      <text
        className="ring-notch-label"
        x={start.x + 0.8}
        y={start.y + LABEL_OUT + 0.45}
        fill={RING_LABEL}
        fontSize={1.3}
        letterSpacing={0.1}
      >
        {notchLabel(state, scaleUs)}
      </text>
      {tick && tick.at < MAX_LAPS && (() => {
        const p = pointAt(tick.at, track);
        return (
          <rect
            className="ring-slack"
            data-passed={tick.passed}
            x={-0.14}
            y={-1}
            width={0.28}
            height={2}
            fill={tick.passed ? RING_DANGER : RING_LABEL}
            transform={`translate(${p.x} ${p.y}) rotate(${(Math.atan2(p.ny, p.nx) * 180) / Math.PI - 90})`}
          />
        );
      })()}
      {arcs.map((a) => {
        const at = labelAt(a);
        if (at === null || a.end - a.start < LABEL_SHARE) return null;
        // The start notch's own label is on the bottom-left; keep clear of it.
        const p = outside(at);
        return (
          <text
            key={`label-${a.stage}`}
            className="ring-label"
            x={p.x}
            y={p.y + 0.45}
            textAnchor="middle"
            fill={RING_LABEL}
            fontSize={1.4}
            letterSpacing={0.1}
            transform={p.upright ? undefined : `rotate(-90 ${p.x} ${p.y})`}
          >
            {ms(a.us)} ms
          </text>
        );
      })}
      {state.roundTripUs > 0 && (
        <circle
          className="ring-dot"
          r={0.75}
          fill="#ffffff"
          stroke={RING_PANEL}
          strokeWidth={0.25}
          style={{ transform: `translate(${dot.x}px, ${dot.y}px)` }}
        />
      )}
    </g>
  );
}

// The late frames, counted where they would have been shown: one bar a frame
// inside the display's bottom edge, then the sentence.
export function LateTally({
  region,
  offset,
  state,
  textColour,
}: {
  region: StackRegion;
  offset: number;
  state: LedgerState;
  textColour: string;
}) {
  const tally = lateTally(state);
  if (!tally) return null;
  const x = region.x + offset + 1;
  const bottom = region.y + region.h + offset;
  const pitch = Math.min(0.5, (region.w - 2) / Math.max(tally.bars, 1));
  return (
    <g className="ring-tally" pointerEvents="none" data-late={tally.late} data-sent={tally.sent}>
      {Array.from({ length: tally.bars }, (_, i) => (
        <rect key={i} x={x + i * pitch} y={bottom - 3.7} width={pitch * 0.6} height={1.3} fill={RING_DANGER} />
      ))}
      <text x={x} y={bottom - 0.9} fill={textColour} fontSize={1.25} letterSpacing={0.08}>
        {tally.text}
        {tally.more > 0 ? ` (${tally.bars} drawn)` : ""}
      </text>
    </g>
  );
}

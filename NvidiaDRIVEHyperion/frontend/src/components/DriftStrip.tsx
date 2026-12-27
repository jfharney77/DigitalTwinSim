import { DRIFT_SPAN_MM, DRIFT_SPAN_MS, driftCurve } from "../driftGlyphs";
import type { DriveState } from "../types";

// The silent wrong answer as road: how far a wrong command has pushed the car
// towards the lane edge, and how far the car gets before it is back.

/** Height the map's view box gains to hold the strip, in map units. */
export const DRIFT_BAND = 20;

export interface Drift {
  state: DriveState;
  rule: string;
  detectMs: number;
  laneMarginMm: number;
  laneEdgeMs: number;
  accelMmS2: number;
}

const TEXT = "#dbe5f2";
const MUTED = "#a3b1c6";
const PLATE = "#0d1420";
const OUT = "#ff8f80";

export function DriftStrip({
  state,
  detectMs,
  laneMarginMm,
  laneEdgeMs,
  accelMmS2,
  width,
  top,
}: Drift & { width: number; top: number }) {
  const left = 2.5;
  const plot = 68;
  const y0 = top + 4;
  const depth = 11;
  const x = (ms: number) => left + (plot * ms) / DRIFT_SPAN_MS;
  const y = (mm: number) => y0 + (depth * Math.min(mm, DRIFT_SPAN_MM)) / DRIFT_SPAN_MM;
  const line = (toMs: number) =>
    driftCurve(toMs, accelMmS2)
      .map(([ms, mm], i) => `${i ? "L" : "M"} ${x(ms)} ${y(mm)}`)
      .join(" ");

  const obeyed = state.disagreeMs ?? 0;
  const error = state.commandErrorMm ?? 0;
  const peak = state.peakOffsetMm ?? 0;
  const out = peak > laneMarginMm;
  const panel = left + plot + 3;

  return (
    <g className="drift-strip" pointerEvents="none">
      <rect x={0.5} y={top} width={width - 1} height={DRIFT_BAND - 0.5} rx={1.5} fill={PLATE} />
      <text x={left} y={top + 2.4} fill={TEXT} fontSize={1.6}>
        Sideways from the planned path, over the first second of the wrong command
      </text>

      {/* The planned path, and the edge of the lane beside the car. */}
      <line x1={left} y1={y0} x2={left + plot} y2={y0} stroke="#6b7688" strokeWidth={0.3} />
      <line
        className="lane-edge"
        x1={left}
        y1={y(laneMarginMm)}
        x2={left + plot}
        y2={y(laneMarginMm)}
        stroke={OUT}
        strokeWidth={0.35}
        strokeDasharray="1.4 0.9"
      />
      <text x={left} y={y(laneMarginMm) - 0.5} fill={OUT} fontSize={1.4}>
        lane edge, {laneMarginMm} mm
      </text>

      <path d={line(DRIFT_SPAN_MS)} fill="none" stroke="#6b7688" strokeWidth={0.25} strokeDasharray="0.8 0.6" />
      <circle cx={x(laneEdgeMs)} cy={y(laneMarginMm)} r={0.55} fill={OUT} />
      <text x={x(laneEdgeMs) - 1} y={y(laneMarginMm) + 2} textAnchor="end" fill={MUTED} fontSize={1.4}>
        if nothing acts: {laneEdgeMs} ms
      </text>

      {/* When the chosen rule decides. */}
      <line x1={x(detectMs)} y1={y0} x2={x(detectMs)} y2={y0 + depth} stroke="var(--accent)" strokeWidth={0.2} strokeDasharray="0.6 0.6" />
      <text x={x(detectMs)} y={y0 + depth + 1.6} textAnchor="middle" fill={MUTED} fontSize={1.4}>
        {detectMs} ms
      </text>

      {obeyed > 0 && (
        <>
          <path className="drift-line" d={line(obeyed)} fill="none" stroke="var(--accent)" strokeWidth={0.6} />
          <circle cx={x(obeyed)} cy={y(error)} r={0.7} fill="var(--accent)" />
        </>
      )}

      <g fontSize={1.6} fill={TEXT}>
        <text x={panel} y={top + 6}>
          drift now: {error.toLocaleString("en-US")} mm
        </text>
        <text x={panel} y={top + 9}>
          after {obeyed} ms of it
        </text>
        <text x={panel} y={top + 13} fill={out ? OUT : TEXT}>
          furthest: {peak.toLocaleString("en-US")} mm
        </text>
        <text x={panel} y={top + 16} fill={out ? OUT : MUTED}>
          {out ? "out of the lane" : peak > 0 ? "stays in the lane" : "on the path"}
        </text>
      </g>
      <text x={left} y={top + DRIFT_BAND - 1.2} fill={MUTED} fontSize={1.4}>
        Every distance and time here is an estimate. NVIDIA publishes no arbitration.
      </text>
    </g>
  );
}

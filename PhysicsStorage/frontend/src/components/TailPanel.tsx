import { useMemo } from "react";
import {
  LN100,
  RATIO_Y,
  hasAdded,
  ratioCurve,
  ratioDot,
  tailCaption,
} from "../tail";
import type { RatioPoint, TailModel } from "../tail";
import type { Explain, SimState } from "../types";

// The tail panel (DCI-070): how far the slowest 1% of requests sits above the
// mean, against how busy the array is. Every p99 shown is the engine's; the
// curves are ../tail.ts, the same arithmetic ported and tested against it.
// This file holds layout and colours only.

const INK = "#e8edf4";
const DIM = "#8a95a5";
const NEUTRAL = "#8fa3bd";
const ACCENT = "#e07b28";
const PANEL = "#0d1420";
const GRID = "#1f2935";

function noteFor(level: number): string {
  if (level <= 2)
    return (
      "This is an estimate of the slowest requests, worked out from the same " +
      "waiting line that gives the average. It reads a little high over most " +
      "of the range, and low when the array is nearly idle. It treats the " +
      "array as one line of requests; a real array runs many side by side, so " +
      "its slow requests are less slow than this. The evenness setting (c²) " +
      "is an estimate, not a measured figure for any product."
    );
  if (level >= 5)
    return (
      "M/G/1, P–K mean, exponential conditional wait, Gamma service. Exact at " +
      "c² = 1. At c² = 0: +3% at ρ 0.9, +13% at 0.5, low under ρ ≈ 0.05. " +
      "Single queue overstates a parallel back end. c² is an estimate."
    );
  return (
    "An approximation that errs high: exact for exponential service (c² = 1); " +
    "for constant service it reads 3% high at 90% busy and 13% high at half " +
    "busy, and reads low only below about 5% busy. One queue stands in for an " +
    "array's many parallel ones, which overstates the tail. c² is an estimate, " +
    "1 for every product until a figure is sourced."
  );
}

function Chart({
  model,
  clamp,
  dot,
  off,
  novice,
}: {
  model: TailModel;
  clamp: number;
  dot: RatioPoint | null;
  /** The dot is off the queue's curve: something is added outside the queue. */
  off: boolean;
  novice: boolean;
}) {
  const W = 260;
  const H = 118;
  const L = 22;
  const R = 6;
  const T = 8;
  const B = 16;
  const [y0, y1] = RATIO_Y;
  const x = (rho: number) => L + rho * (W - L - R);
  const y = (ratio: number) =>
    H - B - ((Math.max(y0, Math.min(y1, ratio)) - y0) / (y1 - y0)) * (H - T - B);
  const path = (pts: RatioPoint[]) =>
    pts.map((p, i) => `${i === 0 ? "M" : "L"}${x(p.rho).toFixed(1)},${y(p.ratio).toFixed(1)}`).join(" ");
  const constant = useMemo(() => ratioCurve(0, clamp), [clamp]);
  const pk = model.mode === "pk";
  const own = useMemo(
    () => (pk && model.scv > 0 && model.scv < 1 ? ratioCurve(model.scv, clamp) : null),
    [pk, model.scv, clamp],
  );
  const at = (pts: RatioPoint[], rho: number) =>
    pts.reduce((best, p) => (Math.abs(p.rho - rho) < Math.abs(best.rho - rho) ? p : best)).ratio;
  const summary =
    "p99 latency over mean latency against utilization. " +
    `Exponential service, c² 1: ${LN100.toFixed(2)} at every load. ` +
    `Constant service, c² 0: ${at(constant, 0.5).toFixed(1)} at 50% busy, ${at(constant, 0.9).toFixed(1)} at 90%. ` +
    `The fixed model: ${model.fixedMultiplier} at every load.` +
    (dot ? ` Now ${dot.ratio.toFixed(2)} at ${(100 * dot.rho).toFixed(0)}% busy.` : "");
  const on = (active: boolean) => (active ? ACCENT : NEUTRAL);
  const wide = (active: boolean) => (active ? 1.6 : 0.9);

  return (
    <div className="tail-curve">
      <div className="mini strip-title">
        <span>{novice ? "slowest 1% over the average, against how busy" : "p99 over mean, against utilization"}</span>
        <span>{dot ? `×${dot.ratio.toFixed(2)}` : "—"}</span>
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={summary}>
        <rect x={0} y={0} width={W} height={H} fill={PANEL} stroke={GRID} strokeWidth={0.5} />
        {[1, 2, 3, 4, 5].map((r) => (
          <g key={r}>
            <line x1={L} y1={y(r)} x2={W - R} y2={y(r)} stroke={GRID} strokeWidth={0.6} />
            <text x={L - 3} y={y(r) + 2.5} textAnchor="end" fill={DIM} fontSize={7} fontFamily="monospace">
              ×{r}
            </text>
          </g>
        ))}
        {[0, 0.5, 0.9].map((rho) => (
          <text key={rho} x={x(rho)} y={H - 5} textAnchor="middle" fill={DIM} fontSize={7} fontFamily="monospace">
            {rho === 0.5 ? "50% busy" : `${100 * rho}%`}
          </text>
        ))}
        {/* The fixed model: one ratio at every load. */}
        <g className="tail-fixed">
        <line
          x1={x(0)} y1={y(model.fixedMultiplier)} x2={x(clamp)} y2={y(model.fixedMultiplier)}
          stroke={on(!pk)} strokeWidth={wide(!pk)} strokeDasharray="4 3"
        />
        <text x={x(0) + 4} y={y(model.fixedMultiplier) - 3.5} fill={pk ? DIM : INK} fontSize={7} fontFamily="monospace">
          {`fixed ×${model.fixedMultiplier}`}
        </text>
        </g>
        {/* Exponential service: ln 100 at every load. */}
        <g className="tail-exponential">
        <line
          x1={x(0)} y1={y(LN100)} x2={x(clamp)} y2={y(LN100)}
          stroke={on(pk && model.scv === 1)} strokeWidth={wide(pk && model.scv === 1)}
        />
        <text x={x(0) + 4} y={y(LN100) - 3.5} fill={pk && model.scv === 1 ? INK : DIM} fontSize={7} fontFamily="monospace">
          {`c² = 1 · ×${LN100.toFixed(2)}`}
        </text>
        </g>
        {/* Constant service: the ratio climbs toward the knee. */}
        <path
          className="tail-constant"
          d={path(constant)} fill="none"
          stroke={on(pk && model.scv === 0)} strokeWidth={wide(pk && model.scv === 0)}
        />
        <text x={x(0.3)} y={y(at(constant, 0.3)) + 14} fill={pk && model.scv === 0 ? INK : DIM} fontSize={7} fontFamily="monospace">
          c² = 0
        </text>
        {own && (
          <path className="tail-own" d={path(own)} fill="none" stroke={ACCENT} strokeWidth={1.6} />
        )}
        {dot && (
          <g className="tail-now">
            <line
              x1={x(dot.rho)} y1={T} x2={x(dot.rho)} y2={H - B}
              stroke={INK} strokeWidth={0.6} strokeDasharray="1 3"
            />
            <circle
              cx={x(dot.rho)} cy={y(dot.ratio)} r={3.2}
              fill={off ? PANEL : "#ffffff"} stroke={off ? "#ffffff" : ACCENT} strokeWidth={1.2}
            />
          </g>
        )}
      </svg>
    </div>
  );
}

export function TailPanel({
  state,
  model,
  productScv,
  serviceScv,
  onChange,
  explains,
  explainOn,
  level,
}: {
  state: SimState | null;
  /** The model in force, resolved: mode, c² and the fixed multiplier. */
  model: TailModel;
  /** The product's c² constant: what the dial starts from. */
  productScv: number;
  /** The scenario's own c², or null for the product's constant. */
  serviceScv: number | null;
  onChange: (queueTail: "fixed" | "pk", serviceScv: number | null) => void;
  explains: Explain[];
  explainOn: boolean;
  level: number;
}) {
  const pk = model.mode === "pk";
  const explain = explains.find((e) => e.id === "tail");
  const dot = ratioDot(state);
  const off = !!state && state.online && pk && hasAdded(state);
  const clamp = state && state.rhoClamp > 0 ? state.rhoClamp : 0.98;
  const novice = level <= 2;

  return (
    <div className="an-panel tail-panel">
      <h2>{novice ? "The slowest 1% of requests" : "Tail latency"}</h2>
      <label className="field tail-toggle">
        <input
          type="checkbox"
          checked={pk}
          onChange={(e) => onChange(e.target.checked ? "pk" : "fixed", e.target.checked ? serviceScv : null)}
        />
        <span>{novice ? "Work out the slowest 1% from the waiting line" : "Compute p99 from the queue"}</span>
      </label>
      {!pk && (
        <div className="mini tail-note">
          {novice
            ? `Off: the slowest 1% is taken as ${model.fixedMultiplier} times the average at every load, a rule of thumb. Tick the box to work it out from the waiting line instead.`
            : `Off: p99 is a fixed ${model.fixedMultiplier} × the mean at every load, an estimate. On, it is read off the same queue as the mean, and its distance from the mean depends on the load.`}
        </div>
      )}
      {pk && (
        <label className="field">
          <span>
            {novice ? "How uneven the work is, c²" : "Service-time variability c²"} {model.scv.toFixed(2)}
            <span className="tail-estimate"> · estimate</span>
          </span>
          <input
            className="tail-scv"
            type="range" min={0} max={1} step={0.05}
            value={model.scv}
            aria-valuetext={`c² ${model.scv.toFixed(2)}, an estimate`}
            onChange={(e) => onChange("pk", +e.target.value === productScv ? null : +e.target.value)}
          />
        </label>
      )}
      {pk && (
        <div className="mini tail-note">
          {novice
            ? "0 means every request takes the same time to serve; 1 means service times vary as widely as they do in the simplest textbook queue. Below 1 the average falls too, because an even stream queues less."
            : "0 is constant service, 1 is exponential. Below 1 the mean falls with it (Pollaczek–Khinchine); at 1 the mean is the knee's 1/(1 − ρ), unchanged."}
        </div>
      )}
      <Chart model={model} clamp={clamp} dot={dot} off={off} novice={novice} />
      <div className="stat">
        <span>{novice ? "slowest 1% (p99)" : "p99"}</span>
        <span>{state && state.online ? `${state.p99Ms.toFixed(3)} ms` : "—"}</span>
      </div>
      <div className="stat">
        <span>{novice ? "times the average" : "p99 over mean"}</span>
        <span>{dot ? `×${dot.ratio.toFixed(2)}` : "—"}</span>
      </div>
      <div className="mini tail-caption">{tailCaption(state, model)}</div>
      {explainOn && explain && (
        <div className="mini explain-card">
          <div className="explain-eq">{explain.equation}</div>
          <div className="explain-live">{tailCaption(state, model)}</div>
          <div>{explain.explanation}</div>
          <div className="explain-chain">{explain.inputs.join(" → ")}</div>
        </div>
      )}
      <div className="mini tail-caveat">{noteFor(level)}</div>
    </div>
  );
}

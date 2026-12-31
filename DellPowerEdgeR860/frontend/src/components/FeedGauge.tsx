import { LINE_RANGE, byOutlet, gauge, watts } from "../feedBars";
import type { FeedState, SupplyRow } from "../types";

// Under the map: the build's watts as one bar, with one supply's output and
// the pair's marked on it. The axis is the same on every step, so the line
// moves and the bar does not when only the feed changes. Below it, one supply on
// each kind of outlet, with the build's load drawn across both.

const X0 = 3;
const AXIS = 94;
const BAR_Y = 9;
const BAR_H = 4;
const OK = "#6fd3a0";
const SHORT = "#ff9a6b";

export function FeedGauge({ state, supplies }: { state: FeedState; supplies: SupplyRow[] }) {
  // Room for the pair of the largest supply either build uses.
  const axis = 2 * Math.max(...supplies.filter((s) => s.id === "2400" || s.id === state.supplyId).map((s) => s.highLineWatts));
  const g = gauge(state, axis);
  const outlets = byOutlet(state, supplies);
  const x = (at: number) => X0 + at * AXIS;
  const summary =
    `The build asks for ${watts(state.buildWatts)}; one ${state.supplyLabel} supply gives ` +
    `${watts(state.singleSupplyWatts)} at ${LINE_RANGE[state.line]}: ${g.verdict}. ` +
    outlets.map((o) => `At ${LINE_RANGE[o.line]} it ${o.output === null ? "is not rated" : `gives ${watts(o.output)}`}`).join(". ") + ".";
  return (
    <svg className="feed-gauge" viewBox="0 0 100 40" role="img" aria-label={summary}>
      <rect x={0.3} y={0.3} width={99.4} height={39.4} rx={1.5} fill="#0d1420" stroke="#1f2935" strokeWidth={0.4} />
      <g fontSize={1.9} fill="#dbe4f0">
        <text x={X0} y={3.6}>
          Build {watts(state.buildWatts)} on {state.supplyLabel} supplies at {LINE_RANGE[state.line]}:{" "}
          <tspan fill={state.redundantAtThisVoltage ? OK : SHORT}>{g.verdict}</tspan>
        </text>
        <rect x={X0} y={BAR_Y} width={AXIS} height={BAR_H} fill="#1c2739" />
        <rect x={X0} y={BAR_Y} width={g.sourced * AXIS} height={BAR_H} fill="#6fa8ff" fillOpacity={0.85} />
        <rect x={x(g.sourced)} y={BAR_Y} width={(g.build - g.sourced) * AXIS} height={BAR_H} fill="#6fa8ff" fillOpacity={0.4} />
        <line x1={x(g.one)} x2={x(g.one)} y1={BAR_Y - 1.2} y2={BAR_Y + BAR_H + 1.2} stroke="#ffffff" strokeWidth={0.5} />
        <text x={x(g.one)} y={BAR_Y - 1.9} textAnchor="middle">one supply {watts(state.singleSupplyWatts)}</text>
        <line x1={x(g.pair)} x2={x(g.pair)} y1={BAR_Y - 1.2} y2={BAR_Y + BAR_H + 1.2} stroke="#8494aa" strokeWidth={0.4} />
        <text x={Math.min(x(g.pair), X0 + AXIS)} y={BAR_Y - 1.9} textAnchor={g.pair > 0.9 ? "end" : "middle"}>
          both {watts(2 * state.singleSupplyWatts)}
        </text>
        <rect x={X0} y={16.9} width={1.8} height={1.8} fill="#6fa8ff" fillOpacity={0.85} />
        <text x={X0 + 2.6} y={18.5}>processors {watts(state.sourcedWatts)}, sourced</text>
        <rect x={X0 + 36} y={16.9} width={1.8} height={1.8} fill="#6fa8ff" fillOpacity={0.4} />
        <text x={X0 + 38.6} y={18.5}>everything else {watts(state.estimatedWatts)}, estimates</text>
        <text x={X0} y={23.6}>One supply alone, by outlet. The white line is the build's {watts(state.buildWatts)}.</text>
        {outlets.map((o, i) => {
          const y = 26 + i * 6;
          const w = ((o.output ?? 0) / axis) * AXIS;
          return (
            <g key={o.line} className={o.here ? "outlet-row outlet-here" : "outlet-row"}>
              <rect x={X0} y={y} width={AXIS} height={3.6} fill={o.output === null ? "none" : "#1c2739"} stroke={o.here ? "#ffffff" : "none"} strokeWidth={0.25}
                    strokeDasharray={o.output === null ? "0.8 0.6" : undefined} />
              <rect x={X0} y={y} width={w} height={3.6} fill={o.carries ? OK : SHORT} fillOpacity={o.here ? 0.85 : 0.45} />
              <text x={X0 + AXIS - 1} y={y + 2.5} textAnchor="end">
                {LINE_RANGE[o.line]}: {o.output === null ? "not rated" : `${watts(o.output)}, ${o.carries ? "enough" : "too little"}`}{o.here ? ", in use now" : ""}
              </text>
            </g>
          );
        })}
        <line x1={x(g.build)} x2={x(g.build)} y1={25.2} y2={36.6} stroke="#ffffff" strokeWidth={0.5} />
      </g>
    </svg>
  );
}

import type { SimState, Summary } from "../types";

// The pace strip (MODEL.md, DCI-012): one bar per thermal position at the
// rate that position would run alone, and one line across all of them at the
// synchronous pace. Every number is read from the trace.

const W = 260;
const H = 84;
const TOP = 6;
const BASE = 66;
// The bars start at 50% of full pace so a few percent is visible.
const FLOOR = 0.5;

function y(pace: number): number {
  const f = Math.max(0, Math.min(1, (pace - FLOOR) / (1 - FLOOR)));
  return BASE - f * (BASE - TOP);
}

function pct(v: number, digits = 1): string {
  return `${(100 * v).toFixed(digits)}%`;
}

export function PaceStrip({
  state,
  summary,
  sync,
  positionNoun,
}: {
  state: SimState | null;
  summary: Summary | null;
  sync: boolean;
  positionNoun: string;
}) {
  const paces = state?.paceByPosition ?? [];
  const n = paces.length;
  const gap = n > 10 ? 2 : 4;
  const bw = n ? (W - 8 - gap * (n - 1)) / n : 0;
  const setter = state?.paceSetterPosition ?? null;
  const label = state && n
    ? `Pace by ${positionNoun}: ${paces.map((p, i) => `${positionNoun} ${i + 1} ${pct(p)}`).join(", ")}. ` +
      `Synchronous pace ${pct(state.paceSync)}, independent pace ${pct(state.paceIndependent)}.`
    : "No GPU is running.";

  return (
    <div className="an-panel pace-panel">
      <h2>Pace</h2>
      <svg className="pace-strip" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={label}>
        <rect x={0} y={0} width={W} height={H} fill="#0d1420" stroke="#1f2935" strokeWidth={0.5} />
        <line x1={0} y1={y(1)} x2={W} y2={y(1)} stroke="#33414f" strokeWidth={0.5} />
        <text x={3} y={y(1) + 8} fill="#8fa3b5" fontSize={6} fontFamily="monospace">100%</text>
        <text x={3} y={BASE - 2} fill="#8fa3b5" fontSize={6} fontFamily="monospace">50%</text>
        {paces.map((p, i) => {
          const x = 4 + i * (bw + gap);
          return (
            <g key={i}>
              <rect
                x={x} y={y(p)} width={bw} height={Math.max(BASE - y(p), 0.5)}
                fill={i === setter ? "#e07b28" : "#2596be"}
              />
              {n <= 18 && (
                <text x={x + bw / 2} y={BASE + 9} fill="#c9d6e2" fontSize={6}
                  fontFamily="monospace" textAnchor="middle">{i + 1}</text>
              )}
            </g>
          );
        })}
        {state && n > 0 && (
          <>
            {/* A rect, not a line: a horizontal line has a zero-height box,
                which browsers and Playwright treat as not visible. */}
            <rect className="pace-barrier" x={0} y={y(state.paceSync) - 0.5} width={W} height={1}
              fill="none" stroke="#f2f5f8" strokeWidth={0.5} strokeDasharray="5 3" />
            <text x={W - 3} y={H - 3} fill="#f2f5f8" fontSize={6.5} fontFamily="monospace"
              textAnchor="end">
              ┅ barrier {pct(state.paceSync)}
            </text>
          </>
        )}
      </svg>
      <div className="stat">
        <span title="One over the expected step time of the slowest GPU">synchronous pace</span>
        <span className="pace-sync">{state && n ? pct(state.paceSync) : "—"}</span>
      </div>
      <div className="stat">
        <span title="Mean of each GPU's own rate, as if none waited for another">independent pace</span>
        <span>{state && n ? pct(state.paceIndependent) : "—"}</span>
      </div>
      <div className="stat">
        <span>slowest {positionNoun}</span>
        <span>{state && n ? (setter == null ? "all equal" : `${positionNoun} ${setter + 1}`) : "—"}</span>
      </div>
      <div className="stat">
        <span title="GPU power spent busy-waiting for the slowest GPU to finish the step">waiting at the barrier</span>
        <span>{state && sync ? `${state.barrierWaitW.toFixed(0)} W` : "—"}</span>
      </div>
      <div className="stat">
        <span>energy per token</span>
        <span>{state && state.joulesPerToken > 0 ? `${state.joulesPerToken.toFixed(2)} J` : "—"}</span>
      </div>
      {summary && (
        <>
          <div className="stat">
            <span title="1 − synchronous pace ÷ independent pace, summed over the run">straggler loss, whole run</span>
            <span>{summary.stragglerLossPct.toFixed(2)}%</span>
          </div>
          {summary.bestFanPct != null && summary.bestTokensPerJoule != null && summary.bestPace != null && (
            <div className="stat">
              <span title="Fan speed and common power cap that maximize tokens per joule at steady state. It gives up pace.">
                most tokens per joule
              </span>
              <span>
                fans {summary.bestFanPct.toFixed(0)}% · pace {pct(summary.bestPace, 0)} ·{" "}
                {(1 / summary.bestTokensPerJoule).toFixed(2)} J
              </span>
            </div>
          )}
          {summary.throughputFreeFanPct != null && summary.throughputFreeTokensPerJoule != null && (
            <div className="stat">
              <span title="The lowest fan speed that still holds the best clock the worst seat can sustain">
                lowest fans at full pace
              </span>
              <span>
                fans {summary.throughputFreeFanPct.toFixed(0)}% ·{" "}
                {(1 / summary.throughputFreeTokensPerJoule).toFixed(2)} J
              </span>
            </div>
          )}
        </>
      )}
      <div className="mini" style={{ marginTop: 6 }}>
        {sync
          ? "Synchronous training: every step waits for the slowest GPU, so the dashed line is the pace of the whole job."
          : "Independent replicas: this is the original ledger, where throughput follows the power clamp. The dashed line shows the pace the same clamps would give a synchronous job."}{" "}
        Compare the two paces here, not tokens per second across the two modes.
        A proxy model with estimated constants, not a measurement.
      </div>
    </div>
  );
}

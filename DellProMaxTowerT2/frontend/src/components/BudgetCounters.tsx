import type { BudgetPhase, BudgetState, FitRow } from "../types";
import { FitBars } from "./FitBars";

const PHASE_LABEL: Record<BudgetPhase, string> = {
  off: "off — plugged in",
  power: "supply rails up",
  post: "firmware and memory training",
  boot: "OS booting from NVMe",
  idle: "idle at the desktop",
  prepare: "CPU burst — preparing the job",
  ramp: "graphics card ramping",
  peak: "peak — CPU and GPU together",
  sustained: "sustained — hours of rendering",
  surge: "surge — the card for 20 ms",
  done: "done — back to idle",
};

export function BudgetCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: BudgetState | null;
  stepIndex: number;
  stepCount: number;
}) {
  const w = (n: number | undefined) => `${(n ?? 0).toLocaleString("en-US")} W`;
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <div className="stat">
        <span>phase</span>
        <span>{state ? PHASE_LABEL[state.phase] : "—"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat">
        <span>over budget</span>
        <span>{w(state?.overBudgetWatts)}</span>
      </div>
      <div className="stat">
        <span>headroom</span>
        <span>{w(state?.headroomWatts)}</span>
      </div>
      <div className="stat">
        <span>supply rating</span>
        <span>{w(state?.psuRatingWatts)}</span>
      </div>
      <div className="stat">
        <span>processor</span>
        <span>{w(state?.cpuWatts)}</span>
      </div>
      <div className="stat">
        <span>graphics card</span>
        <span>{w(state?.gpuWatts)}</span>
      </div>
      <div className="stat">
        <span>everything else</span>
        <span>{w(state?.restWatts)}</span>
      </div>
      <div className="stat">
        <span>DC load (the sum)</span>
        <span>
          {w(state?.dcWatts)} · {state?.loadPercent ?? 0}%
        </span>
      </div>
      <div className="stat">
        <span>supply efficiency</span>
        <span>{state && state.dcWatts > 0 ? `${state.efficiencyPercent}%` : "—"}</span>
      </div>
      <div className="stat">
        <span>from the wall</span>
        <span>{w(state?.wallWatts)}</span>
      </div>
      <div className="stat">
        <span>lost as heat in the supply</span>
        <span>{w(state?.lossWatts)}</span>
      </div>
      <div className="stat">
        <span>elapsed (typical)</span>
        <span>{state ? `t+${state.elapsedSeconds}s` : "t+0s"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Over budget is the number this build exists to keep at zero. The DC
        load is always the sum of the three lines above it, headroom is the
        rating minus that sum, and the wall draw is the DC load divided by
        the supply's efficiency. Ratings and the parts' power limits are
        published figures; the per-step watts, the efficiency curve between
        the certified points, and the timings are illustrative.
      </div>
    </div>
  );
}

// The peak-step sum repeated for other builds: the contrast the trace's one
// build cannot show.
export function FitMatrix({ rows }: { rows: FitRow[] }) {
  if (rows.length === 0) return null;
  return (
    <div className="an-panel">
      <h2>The same sum, other builds</h2>
      <FitBars rows={rows} />
      <div className="tw-sr-only">
      <table className="fit-table">
        <thead>
          <tr>
            <th>Supply</th>
            <th>Processor + card</th>
            <th>Peak</th>
            <th>Result</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr
              key={`${r.psuId}-${r.cpuId}-${r.gpuId}`}
              className={r.fitted ? "fit-row fit-fitted" : "fit-row"}
            >
              <td>{r.psuRatingWatts.toLocaleString("en-US")} W</td>
              <td>
                {r.cpuName} + {r.gpuName}
              </td>
              <td>{r.peakDcWatts.toLocaleString("en-US")} W</td>
              <td className={r.fits ? "fit-yes" : "fit-no"}>
                {r.fits
                  ? `fits, ${r.headroomWatts.toLocaleString("en-US")} W spare`
                  : `over by ${r.overBudgetWatts.toLocaleString("en-US")} W`}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Each row adds the processor's turbo limit, the card's maximum board
        power and the same allowance for everything else, then compares the
        sum with the supply's rating, the upright line on each bar. The build
        in bold is the one the trace plays. A row that fits here has passed a necessary test, not Dell's
        whole one: Dell's configurator also checks cables, card length and
        cooling, and it is the authority on what can be ordered.
      </div>
    </div>
  );
}

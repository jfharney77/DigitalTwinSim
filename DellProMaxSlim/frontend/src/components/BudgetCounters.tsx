import type { BudgetPhase, BudgetState, BuildRow, BuildSummary, CpuBinding } from "../types";

const PHASE_LABEL: Record<BudgetPhase, string> = {
  off: "off — plugged in",
  power: "supply rails up",
  post: "firmware and memory training",
  boot: "OS booting from NVMe",
  idle: "idle at the desktop",
  prepare: "CPU burst — preparing the job",
  ramp: "graphics card ramping",
  peak: "peak — processor and card together",
  sustained: "sustained — hours of rendering",
  done: "done — back to idle",
};

const BINDING_LABEL: Record<CpuBinding, string> = {
  none: "nothing, the work asks for less",
  turbo: "Intel's turbo limit",
  rail: "one 18 A rail",
  total: "the 360 W total",
  cooler: "the cooler",
  base: "base power",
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
        <span>processor held by</span>
        <span>{state ? BINDING_LABEL[state.cpuBinding] : "—"}</span>
      </div>
      <div className="stat">
        <span>headroom under 360 W</span>
        <span>{w(state?.headroomWatts)}</span>
      </div>
      <div className="stat">
        <span>room left in the slot's 75 W</span>
        <span>{w(state?.slotHeadroomWatts)}</span>
      </div>
      <div className="stat">
        <span>current on 12VA</span>
        <span>{state ? `${state.primaryRailAmps} of 18 A` : "—"}</span>
      </div>
      <div className="stat">
        <span>current on 12VB from the processor</span>
        <span>{state ? `${state.secondRailAmps} of 18 A` : "—"}</span>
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
        Ratings, rail currents and the parts' power limits are published
        figures. The per-step watts, the 90 W for everything else, the
        regulator's efficiency, the supply's efficiency at low load and the
        timings are estimates.
      </div>
    </div>
  );
}

// Each processor on each cooler with the 70 W card.
export function BuildMatrix({ rows, summary }: { rows: BuildRow[]; summary: BuildSummary | null }) {
  if (rows.length === 0 || !summary) return null;
  return (
    <div className="an-panel">
      <h2>Every build on offer</h2>
      <p className="mini">
        {summary.offered} combinations of processor, cooler and card:{" "}
        {summary.unsupported} ask the slot for more than it gives,{" "}
        {summary.open} carry a question Dell has not answered. Below, each
        processor and cooler with a 70 W card.
      </p>
      <table className="fit-table">
        <thead>
          <tr>
            <th>Processor</th>
            <th>Cooler</th>
            <th>Peak</th>
            <th>Open questions</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr
              key={`${r.cpuId}-${r.coolerWatts}`}
              className={r.fitted ? "fit-row fit-fitted" : "fit-row"}
            >
              <td>{r.cpuName.replace("Core ", "")}</td>
              <td>{r.coolerWatts} W</td>
              <td>{r.peakDcWatts === null ? "not known" : `${r.peakDcWatts} W`}</td>
              <td className={r.openReasons.length === 0 ? "fit-yes" : undefined}>
                {r.openReasons.length === 0 ? "none" : r.openReasons.join("; ")}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="mini" style={{ marginTop: 8 }}>
        Peak adds Intel's turbo limit, the card's board power and the 90 W
        estimate with nothing capped. The marked row is the build the trace
        plays.
      </div>
    </div>
  );
}

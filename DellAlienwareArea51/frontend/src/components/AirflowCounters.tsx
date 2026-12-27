import type { AirflowPhase, AirflowState, LayoutRow } from "../types";

const PHASE_LABEL: Record<AirflowPhase, string> = {
  off: "off — plugged in",
  spinup: "fans start, case pressurises",
  boot: "firmware and OS",
  idle: "idle at the desktop",
  load: "game loading — processor first",
  ramp: "graphics card ramping",
  peak: "peak — card at its limit",
  soak: "heat soak — the session",
  cooldown: "fans running on",
  clean: "peak load, filters clean",
  quarter: "floor filter a quarter down",
  half: "floor filter half down",
  compensate: "fans sped up",
  cleaned: "filter cleaned",
};

export function AirflowCounters({
  state,
  stepIndex,
  stepCount,
  scenario = false,
}: {
  state: AirflowState | null;
  stepIndex: number;
  stepCount: number;
  // The clogged-filter steps are states at one load, not a timed session.
  scenario?: boolean;
}) {
  const cfm = (n: number | undefined) => `${(n ?? 0).toLocaleString("en-US")} CFM`;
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
        <span>exhaust fans</span>
        <span>{state?.exhaustFans ?? 0}</span>
      </div>
      <div className="stat">
        <span>intake fans turning</span>
        <span>
          {state?.intakeFansRunning ?? 0} · {state?.fanPercent ?? 0}%
        </span>
      </div>
      <div className="stat">
        <span>unfiltered intake</span>
        <span>{cfm(state?.unfilteredIntakeCfm)}</span>
      </div>
      <div className="stat">
        <span>front fans in</span>
        <span>{cfm(state?.frontCfm)}</span>
      </div>
      <div className="stat">
        <span>bottom fans in</span>
        <span>{cfm(state?.bottomCfm)}</span>
      </div>
      {scenario && (
        <div className="stat">
          <span>bottom filter flow lost (estimate)</span>
          <span>{state?.filterLostPercent?.["filter-bottom"] ?? 0}%</span>
        </div>
      )}
      <div className="stat">
        <span>top fans in</span>
        <span>{cfm(state?.topCfm)}</span>
      </div>
      <div className="stat">
        <span>intake (the sum)</span>
        <span>{cfm(state?.intakeCfm)}</span>
      </div>
      <div className="stat">
        <span>rear vent out</span>
        <span>{cfm(state?.rearVentCfm)}</span>
      </div>
      <div className="stat">
        <span>slot vents out</span>
        <span>{cfm(state?.slotVentCfm)}</span>
      </div>
      <div className="stat">
        <span>exhaust (the sum)</span>
        <span>{cfm(state?.exhaustCfm)}</span>
      </div>
      <div className="stat">
        <span>case pressure above the room</span>
        <span>{state ? `${state.pressurePa} Pa` : "0 Pa"}</span>
      </div>
      <div className="stat">
        <span>heat: processor + card + rest</span>
        <span>
          {state ? `${state.cpuWatts} + ${state.gpuWatts} + ${state.restWatts} = ` : ""}
          {w(state?.heatWatts)}
        </span>
      </div>
      <div className="stat">
        <span>exhaust warmer than intake by</span>
        <span>{state ? `${state.exhaustRiseC} °C` : "0 °C"}</span>
      </div>
      {!scenario && (
        <div className="stat">
          <span>elapsed (typical)</span>
          <span>{state ? `t+${state.elapsedSeconds}s` : "t+0s"}</span>
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Exhaust fans and unfiltered intake are the two numbers this case
        exists to keep at zero. Intake is always the sum of the three fan
        lines, exhaust the sum of the two vent lines, and the two are equal.
        The pressure is whatever makes them equal. The fan layout, the
        filters and the fanless rear are Dell's description; every airflow
        figure, the pressure, the per-step watts and the timings are
        illustrative, because Dell publishes none.
      </div>
    </div>
  );
}

// The full-speed balance repeated for other fan layouts: the contrast the
// trace's one layout cannot show.
export function LayoutTable({ rows }: { rows: LayoutRow[] }) {
  if (rows.length === 0) return null;
  return (
    <div className="an-panel">
      <h2>The same case, other fan layouts</h2>
      <table className="fit-table">
        <thead>
          <tr>
            <th>Layout</th>
            <th>Fans in / out</th>
            <th>Pressure</th>
            <th>Result</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id} className={r.built ? "fit-row fit-fitted" : "fit-row"}>
              <td>{r.name}</td>
              <td>
                {r.fanInCfm} / {r.fanOutCfm} CFM
              </td>
              <td>{r.pressurePa > 0 ? `+${r.pressurePa}` : r.pressurePa} Pa</td>
              <td className={r.positive ? "fit-yes" : "fit-no"}>
                {r.positive
                  ? `${r.passiveOutCfm} CFM leaves by the vents, 0 unfiltered`
                  : `${r.unfilteredInCfm} CFM enters unfiltered`}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="mini" style={{ marginTop: 8 }}>
        Each row adds the fans that blow in, subtracts the fans that pull
        out, and lets the passive openings carry the difference whichever
        way the pressure pushes it, all at full speed. The marked row is the
        layout Dell ships. The second is one a reviewer tried, with no major
        measured difference. The third is not a Dell configuration; it is
        there to show the sign changing. Flows are illustrative.
      </div>
    </div>
  );
}

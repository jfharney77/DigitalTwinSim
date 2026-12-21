import type { ArmPhase, ArmState, Drift } from "../types";

const PHASE_LABEL: Record<ArmPhase, string> = {
  clamped: "clamped, nothing mounted",
  mount: "first monitor on, tension wrong",
  tension: "tension set",
  swing: "moved through its travel",
  second: "second monitor on",
  reach: "both pulled forward",
  swap: "heavier monitor, old setting",
  retension: "tension at the top of its range",
  limit: "both arms at Dell's limit",
  refused: "a monitor refused",
};

const DRIFT_LABEL: Record<Drift, string> = {
  empty: "empty",
  holds: "holds",
  rises: "rises",
  sinks: "sinks",
};

const nm = (v: number) => `${v.toFixed(1)} N·m`;

export function MountCounters({
  state,
  stepIndex,
  stepCount,
  deskNote,
}: {
  state: ArmState | null;
  stepIndex: number;
  stepCount: number;
  deskNote: string;
}) {
  return (
    <>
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
          <span>monitors drifting</span>
          <span className="hero">{state ? state.monitorsDrifting : "—"}</span>
        </div>
        <div className="stat">
          <span>monitors mounted</span>
          <span>{state ? state.monitorsMounted : "—"}</span>
        </div>
        {state && (
          <div className="mini ledger-sum">
            {state.monitorsHolding} holding + {state.monitorsDrifting} drifting ={" "}
            {state.monitorsMounted} mounted
          </div>
        )}
        {state && (
          <table className="data-table arm-table">
            <thead>
              <tr>
                <th>Arm</th>
                <th>Carrying</th>
                <th>Set for</th>
                <th>Result</th>
              </tr>
            </thead>
            <tbody>
              {state.arms.map((a) => (
                <tr key={a.id} className={a.id === state.focus ? "row-focus" : undefined}>
                  <td>{a.label}</td>
                  <td>
                    {a.massKg > 0 ? `${a.massKg} kg` : "nothing"}
                    {a.monitor && <span className="row-terms">{a.monitor}</span>}
                  </td>
                  <td>{a.settingKg} kg</td>
                  <td>
                    {DRIFT_LABEL[a.drift]}
                    {a.massKg > 0 && (
                      <span className="row-terms">
                        spring less weight {a.netTorqueNm.toFixed(1)} N·m
                      </span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        <div className="stat" style={{ marginTop: 10 }}>
          <span>moment on the clamp</span>
          <span>{state ? nm(state.poleMomentNm) : "—"}</span>
        </div>
        {state && (
          <div className="mini ledger-sum">
            {nm(state.monitorMomentNm)} monitors + {nm(state.armMomentNm)} arms ={" "}
            {nm(state.poleMomentNm)}
          </div>
        )}
        <div className="stat">
          <span>couple across the clamp plate</span>
          <span>{state ? `${Math.round(state.clampForceN)} N` : "—"}</span>
        </div>
        <div className="stat">
          <span>desk thickness</span>
          <span>{state ? `${state.deskMm} mm` : "—"}</span>
        </div>
        <div className="mini" style={{ marginTop: 8 }}>
          Monitors drifting is 0 on every settled step and 1 on the two steps
          where the tension is left wrong on purpose. The 2.2 to 10 kg range
          and the monitor weights are Dell's. The torques, the hold band and
          the moment use the twin's estimates of arm length, friction, reach
          and arm mass. {deskNote} Times are illustrative.
        </div>
      </div>
    </>
  );
}

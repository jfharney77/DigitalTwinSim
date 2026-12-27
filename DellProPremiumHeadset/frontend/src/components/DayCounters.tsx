import type { Activity, DayState } from "../types";

const DOING: Record<Activity, (anc: boolean) => string> = {
  start: () => "just off the dock",
  listen: (anc) => `listening, ANC ${anc ? "on" : "off"}`,
  talk: (anc) => `on a call, ANC ${anc ? "on" : "off"}`,
  off: () => "switched off",
  dock: () => "on the dock",
};

export function doing(state: DayState): string {
  return DOING[state.activity](state.anc);
}

const n = (x: number, places = 1) => x.toFixed(places);

function duration(min: number): string {
  if (min === 0) return "a moment";
  if (min < 60) return `${min} minutes`;
  const h = min / 60;
  return h === 1 ? "1 hour" : `${h} hours`;
}

export function DayCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: DayState | null;
  stepIndex: number;
  stepCount: number;
}) {
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <div className="stat">
        <span>clock</span>
        <span>{state ? state.clock : "—"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat">
        <span>ledger gap</span>
        <span className="hero">{state ? `${n(state.ledgerGapMah, 0)} mAh` : "—"}</span>
      </div>
      <div className="stat">
        <span>the headset is</span>
        <span>{state ? doing(state) : "—"}</span>
      </div>
      <div className="stat">
        <span>this step lasted</span>
        <span>{state ? duration(state.durationMin) : "—"}</span>
      </div>
      <div className="stat">
        <span>average current (Dell's figures divided)</span>
        <span>{state ? `${n(state.currentMa, 2)} mA` : "—"}</span>
      </div>
      <div className="stat">
        <span>{state && state.stepMah < 0 ? "charge put back this step" : "charge used this step"}</span>
        <span>{state ? `${n(Math.abs(state.stepMah))} mAh` : "—"}</span>
      </div>
      <div className="stat">
        <span>charge in the pack</span>
        <span>{state ? `${n(state.chargeMah)} mAh · ${n(state.chargePct)} %` : "—"}</span>
      </div>
      {state && (
        <div className="mini ledger-sum">
          {n(state.chargeMah)} held + {n(state.listenMah)} listening + {n(state.talkMah)} calls ={" "}
          {n(state.suppliedMah)} mAh put in ({n(state.ratedMah, 0)} full
          {state.dockedMah > 0 ? ` + ${n(state.dockedMah)} from the dock` : ""})
        </div>
      )}
      <div className="stat">
        <span>hours so far</span>
        <span>{state ? `${n(state.talkH)} h calls · ${n(state.listenH)} h listening` : "—"}</span>
      </div>
      {state && (
        <table className="host-table pack-hours">
          <thead>
            <tr>
              <th>What is left would give, ANC on</th>
              <th>Hours</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>Listening</td>
              <td>{n(state.listenLeftH)} h</td>
            </tr>
            <tr>
              <td>Talk</td>
              <td>{n(state.talkLeftH)} h</td>
            </tr>
          </tbody>
        </table>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Each current is Dell's 750 mAh over one of Dell's four run times,
        all measured with the busy light off. The day is the twin's, so the
        totals are estimates. The twin counts no draw while the headset is
        off and adds the fast charge at a flat rate; Dell publishes neither
        a standby figure nor a charging curve.
      </div>
    </div>
  );
}

import type { PackPhase, PackState } from "../types";

const PHASE_LABEL: Record<PackPhase, string> = {
  new: "a new pack",
  week: "one week of use",
  "first-year": "one year",
  warranty: "warranty ends",
  faded: "the pack holds 80 %",
  swap: "the pack is changed",
  renewed: "a new pack, same headset",
};

const n = (x: number, places = 0) => x.toFixed(places);

export function PackCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: PackState | null;
  stepIndex: number;
  stepCount: number;
}) {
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
        <span>headsets replaced for a battery</span>
        <span className="hero">{state ? state.headsetsReplaced : "—"}</span>
      </div>
      <div className="stat">
        <span>packs fitted</span>
        <span>{state ? state.packsFitted : "—"}</span>
      </div>
      <div className="stat">
        <span>headset age</span>
        <span>{state ? `${n(state.headsetYears, 1)} years` : "—"}</span>
      </div>
      <div className="stat">
        <span>age of the pack in the bay</span>
        <span>{state ? `${n(state.packYears, 1)} years` : "—"}</span>
      </div>
      <div className="stat">
        <span>capacity left (estimate)</span>
        <span>{state ? `${n(state.capacityPct, 1)} %` : "—"}</span>
      </div>
      <div className="stat">
        <span>full cycles delivered (estimate)</span>
        <span>{state ? n(state.cyclesUsed, state.cyclesUsed < 10 ? 1 : 0) : "—"}</span>
      </div>
      {state && (
        <div className="mini ledger-sum">
          {n(state.capacityMah)} still held + {n(state.cycleFadeMah)} lost to cycling +{" "}
          {n(state.calendarFadeMah)} lost to age = {n(state.ratedMah)} mAh rated
        </div>
      )}
      <div className="stat">
        <span>warranty</span>
        <span>{state ? (state.inWarranty ? "running" : "ended at 3 years") : "—"}</span>
      </div>
      <div className="stat">
        <span>charging</span>
        <span>{state ? (state.charging ? "yes, over USB-C" : "no") : "—"}</span>
      </div>
      {state && (
        <table className="host-table pack-hours">
          <thead>
            <tr>
              <th>On a full charge</th>
              <th>ANC off</th>
              <th>ANC on</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>Listening</td>
              <td>{n(state.listenAncOffH)} h</td>
              <td>{n(state.listenAncOnH)} h</td>
            </tr>
            <tr>
              <td>Talk</td>
              <td>{n(state.talkAncOffH)} h</td>
              <td>{n(state.talkAncOnH)} h</td>
            </tr>
          </tbody>
        </table>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        The hours for a new pack are Dell's. Hours for a faded pack are Dell's
        scaled by the capacity left, which is the twin's assumption. Capacity,
        cycles and both losses come from the twin's fade estimate on an
        assumed week; Dell publishes no fade figure. The two days around the
        swap are spacing for the clock.
      </div>
    </div>
  );
}

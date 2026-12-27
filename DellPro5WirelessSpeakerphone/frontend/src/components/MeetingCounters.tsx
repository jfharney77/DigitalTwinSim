import type { MeetingPhase, MeetingState } from "../types";
import { fmtDb } from "../roomPlan";

const PHASE_LABEL: Record<MeetingPhase, string> = {
  charged: "charged",
  paired: "paired",
  seated: "people seated",
  "far-end": "the far end talks",
  "double-talk": "both ends talk",
  moved: "puck moved",
  "day-end": "end of the day",
};

const n = (x: number, places = 0) => x.toFixed(places);

export function MeetingCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: MeetingState | null;
  stepIndex: number;
  stepCount: number;
}) {
  const seated = state !== null && state.seatsTotal > 0;
  return (
    <div className="an-panel meeting-counters">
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
        <span>in Dell's pickup range</span>
        <span>{seated ? `${state.seatsInsidePickupRange} of ${state.seatsTotal}` : "—"}</span>
      </div>
      <div className="stat">
        <span>inside critical distance</span>
        <span className="hero">{seated ? `${state.seatsInsideCriticalDistance} of ${state.seatsTotal}` : "—"}</span>
      </div>
      <div className="stat">
        <span>critical distance</span>
        <span>{state ? `${n(state.criticalDistanceM, 2)} m` : "—"}</span>
      </div>
      <div className="stat">
        <span>farthest seat</span>
        <span>{seated ? `${n(state.worstSeatM, 1)} m, ${fmtDb(state.worstDrrDb)}` : "—"}</span>
      </div>
      {seated && (
        <table className="host-table seat-table">
          <thead>
            <tr>
              <th>Seat</th>
              <th>Distance</th>
              <th>Direct against echo</th>
            </tr>
          </thead>
          <tbody>
            {state.seats.map((s) => (
              <tr key={s.id}>
                <td>{s.label}</td>
                <td>{n(s.distanceM, 2)} m</td>
                <td>{fmtDb(s.drrDb)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <div className="stat">
        <span>paired / connected</span>
        <span>{state ? `${state.pairedDevices} / ${state.connectedDevices}` : "—"}</span>
      </div>
      <div className="stat">
        <span>far end talking</span>
        <span>{state ? (state.farEndTalking ? "yes" : "no") : "—"}</span>
      </div>
      <div className="stat">
        <span>echo outside the filter</span>
        <span>{state ? fmtDb(state.residualEchoDb) : "—"}</span>
      </div>
      <div className="stat">
        <span>speech clipped</span>
        <span>{state ? `${n(state.doubleTalkClippedMs)} ms` : "—"}</span>
      </div>
      <div className="stat">
        <span>hours of calls</span>
        <span>{state ? n(state.callHours, state.callHours < 1 ? 2 : 0) : "—"}</span>
      </div>
      <div className="stat">
        <span>charge left</span>
        <span>{state ? `${n(state.batteryPct, 1)} %` : "—"}</span>
      </div>
      {state && (
        <div className="mini ledger-sum">
          {n(state.batteryWh, 2)} left + {n(state.usedWh, 2)} used = {n(state.ratedWh, 2)} Wh (assumed)
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        The pickup range, the limits of 8 paired and 2 connected devices and the 12 talk hours behind the charge are Dell's. The room, the critical
        distance, every decibel, the 128 ms filter and the clipped speech are the twin's estimates.
        The watt-hours read Dell's "3200" as mAh at 3.7 V; the percentage does not depend on that.
      </div>
    </div>
  );
}

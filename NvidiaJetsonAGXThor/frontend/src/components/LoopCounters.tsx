import { TraceHeroCounters } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import type { LoopArithmetic, LoopPhase, LoopState } from "../types";

const PHASE_LABEL: Record<LoopPhase, string> = {
  tick: "timer tick",
  sense: "sensors in",
  ingest: "vision engines",
  reason: "model: vision-language backbone",
  act: "model: action head",
  check: "limit check on the CPU",
  actuate: "commands out",
  slack: "slack",
  wait: "waiting for the next tick",
};

const us = (n: number) => `${n.toLocaleString("en-US")} µs`;

export function LoopCounters({
  state,
  stepIndex,
  viz,
  trace,
  stepCount,
  arithmetic,
}: {
  state: LoopState | null;
  stepIndex: number;
  viz?: Viz | null;
  trace?: readonly object[];
  stepCount: number;
  arithmetic: LoopArithmetic | null;
}) {
  const period = arithmetic?.periodUs ?? 0;
  const pct = state && period ? Math.min(100, (state.cumulativeUs / period) * 100) : 0;
  const cfPct =
    state && period ? Math.min(100, (state.cfCumulativeUs / period) * 100) : 0;
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <TraceHeroCounters specs={viz?.heroCounters} trace={trace ?? []} cursor={stepIndex} />
      <div className="stat">
        <span>stage</span>
        <span>{state ? PHASE_LABEL[state.phase] : "—"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat">
        <span>this stage</span>
        <span>{state ? us(state.durationUs) : "—"}</span>
      </div>
      <div className="stat">
        <span>used of the period</span>
        <span>
          {state ? `${us(state.cumulativeUs)} / ${us(period)}` : "—"}
        </span>
      </div>
      <div className="ledger-bar" aria-hidden="true">
        <i style={{ width: `${pct}%` }} />
      </div>
      <div className="stat">
        <span>slack left</span>
        <span>{state ? us(state.slackUs) : "—"}</span>
      </div>
      {state?.overrunUs !== undefined && (
        <>
          <div className="stat">
            <span>past the deadline by</span>
            <span className={state.overrunUs ? "cf-bad" : ""}>
              {us(state.overrunUs)}
            </span>
          </div>
          <div className="stat">
            <span>periods this cycle occupies</span>
            <span>{state.periodsUsed}</span>
          </div>
        </>
      )}
      <div className="stat">
        <span>module power in this stage</span>
        <span>{state ? `${state.moduleWatts} W` : "—"}</span>
      </div>
      <div className="stat">
        <span>energy this cycle so far</span>
        <span>{state ? `${(state.energyUj / 1e6).toFixed(4)} J` : "—"}</span>
      </div>

      <h2 style={{ marginTop: 16 }}>The same cycle, offloaded</h2>
      <div className="stat">
        <span>deadlines missed</span>
        <span className={state?.cfDeadlinesMissed ? "cf-bad" : ""}>
          {state ? state.cfDeadlinesMissed : 0}
        </span>
      </div>
      <div className="stat">
        <span>network hops</span>
        <span className={state?.cfNetworkHops ? "cf-bad" : ""}>
          {state ? state.cfNetworkHops : 0}
        </span>
      </div>
      <div className="stat">
        <span>this stage</span>
        <span>{state ? us(state.cfDurationUs) : "—"}</span>
      </div>
      <div className="stat">
        <span>used of the period</span>
        <span>
          {state ? `${us(state.cfCumulativeUs)} / ${us(period)}` : "—"}
        </span>
      </div>
      <div className="ledger-bar cf" aria-hidden="true">
        <i style={{ width: `${cfPct}%` }} />
      </div>
      <div className="stat">
        <span>past the deadline by</span>
        <span>{state ? us(state.cfOverrunUs) : "—"}</span>
      </div>
      {arithmetic && (
        <div className="mini runtime-sum">
          Offloaded: {us(arithmetic.workUs)} −{" "}
          {us(arithmetic.onboardInferenceUs)} on-board inference +{" "}
          {us(arithmetic.remoteInferenceUs)} remote inference +{" "}
          {us(arithmetic.codecUs)} compress and unpack +{" "}
          {us(arithmetic.roundTripUs)} round trip ={" "}
          {us(arithmetic.offloadedTotalUs)}. It fits only if the round trip
          is {us(arithmetic.breakEvenRoundTripUs)} or less.
          {state?.overrunUs !== undefined &&
            " In this scenario both inference figures are NVIDIA's own."}
        </div>
      )}

      {arithmetic && (
        <>
          <h2 style={{ marginTop: 16 }}>Power cap and loop rate</h2>
          <table className="power-table">
            <thead>
              <tr>
                <th>cap</th>
                <th>work per cycle</th>
                <th>highest rate</th>
                <th>fits 20 Hz</th>
              </tr>
            </thead>
            <tbody>
              {arithmetic.powerModes.map((m) => (
                <tr key={m.capWatts}>
                  <td>{m.capWatts} W</td>
                  <td>{us(m.workUs)}</td>
                  <td>{m.maxRateHz.toFixed(1)} Hz</td>
                  <td>{m.fitsPeriod ? "yes" : "no"}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="mini" style={{ marginTop: 8 }}>
            Average module power this cycle: {arithmetic.averageWatts} W,
            inside NVIDIA's {arithmetic.envelopeMinWatts} to{" "}
            {arithmetic.envelopeMaxWatts} W range. The table is the twin's
            simple model: a stage that would draw more than the cap takes
            proportionally longer. NVIDIA's stock modes (MAXN, 120W by
            default, 90W and 70W) cap clocks and switch off cores instead;
            120W clocks the GPU lower than MAXN, which this model does not
            show.
          </div>
        </>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Both counters are computed. A deadline is missed when the running
        total passes the period; a hop is a stage that lights the wireless
        round trip on the map. Stage times and watts are illustrative; on
        the default trace the 41 ms of inference and its split follow an independent developer's
        engine (FlashRT, GR00T N1.6), not NVIDIA's stack: NVIDIA's own
        published figures on Thor are 92 ms for that model and 35.6 ms for
        GR00T N1.7. The module's specifications are NVIDIA's.
      </div>
    </div>
  );
}

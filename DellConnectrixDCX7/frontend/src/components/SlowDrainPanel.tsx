import { useEffect, useState } from "react";
import { fetchSlowDrain } from "../api";
import type { FabricState, SlowDrainResponse } from "../types";
import { useLevel } from "../level";
import "./SlowDrainPanel.css";

// DCI-148: the same step under the credit-flow model. The trace above plays
// the constant model (an illustrative 700,000 µs/s stall and a full recovery
// at quarantine); this panel shows what buffer-to-buffer credits give for
// the same flows, from GET /api/slowdrain. Shown on the last three steps.

const VICTIM = "host-h2>stor-s2";
const SLOW_PHASES = ["slowdrain", "quarantine", "steady"];

export function SlowDrainPanel({ state }: { state: FabricState | null }) {
  const level = useLevel();
  const [scenario, setScenario] = useState<"slow" | "stuck">("slow");
  const [data, setData] = useState<SlowDrainResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    fetchSlowDrain(scenario)
      .then((d) => live && (setData(d), setError(null)))
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [scenario, level]);

  if (!state || !SLOW_PHASES.includes(state.phase)) return null;
  const credit = data?.trace[state.step];
  return (
    <section className="slowdrain-panel" aria-labelledby="slowdrain-title">
      <h3 id="slowdrain-title">The same step, worked out from credits</h3>
      <div className="slowdrain-controls" role="radiogroup" aria-label="Slow host">
        <label>
          <input
            type="radio"
            name="slowdrain-scenario"
            checked={scenario === "slow"}
            onChange={() => setScenario("slow")}
          />
          Slow host (drains 1 Gb/s)
        </label>
        <label>
          <input
            type="radio"
            name="slowdrain-scenario"
            checked={scenario === "stuck"}
            onChange={() => setScenario("stuck")}
          />
          Stuck host (drains nothing)
        </label>
      </div>
      {error && <div className="mini an-error">{error}</div>}
      {credit && data && (
        <>
          <div className="slowdrain-totals">
            <div>
              <span>Victim, constant model</span>
              <strong>{state.flowGbps[VICTIM]} Gb/s</strong>
            </div>
            <div>
              <span>Victim, from credits</span>
              <strong className="slowdrain-result">{credit.flowGbps[VICTIM]} Gb/s</strong>
            </div>
            <div>
              <span>Victim waits</span>
              <strong>{credit.victimStallMicrosPerSec.toLocaleString()} µs/s</strong>
            </div>
            <div>
              <span>Discarded at the hold time</span>
              <strong>{credit.framesDiscardedHoldTime.toLocaleString()}</strong>
            </div>
          </div>
          <table className="slowdrain-ports">
            <caption>Share of time each switch port held no transmit credit</caption>
            <thead>
              <tr>
                <th scope="col">port toward</th>
                <th scope="col">at zero credit</th>
                <th scope="col">ticks a second</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(credit.txCreditZeroPct).map(([port, pct]) => (
                <tr key={port}>
                  <th scope="row">{port}</th>
                  <td>{pct}%</td>
                  <td>{credit.txCreditZeroTicksPerSec[port].toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="slowdrain-desc">{credit.description}</p>
          <p className="slowdrain-desc">{credit.remedy}</p>
          <p className="mini">
            Below demand (what a throughput alarm would flag):{" "}
            {credit.flowsBelowDemand.join(", ") || "none"}. Figures: {data.model.credits}{" "}
            credits, {data.model.holdTimeMs} ms hold time, {data.model.lineGbps} Gb/s line,
            interleave {data.model.interleave}; all estimates, see the README.
          </p>
        </>
      )}
    </section>
  );
}

import type { PowerResponse, PowerStep } from "../types";

// A power budget for the pool (DCI-128). The day's schedule does not change:
// at each step the backend divides one facility cap among the workloads
// holding GPUs, one clock per gang, and serves the other policies beside the
// chosen one. Every number here is read from GET /api/power; every input
// behind it is an estimate, and the panel says so.

const POLICY_LABEL: Record<string, string> = {
  marginal: "Equal marginal",
  equal: "Equal clocks",
  cap: "Same watt cap",
  borrowers: "Borrowers first",
  weighted: "Borrowed weighted 1/2",
};

const pct = (x: number) => `${(x * 100).toFixed(1)}%`;
const kw = (w: number) => `${(w / 1000).toFixed(2)} kW`;

export function PowerPanel({
  on,
  budgetPct,
  policy,
  budgets,
  policies,
  data,
  stepIndex,
  onToggle,
  onBudget,
  onPolicy,
}: {
  on: boolean;
  budgetPct: number;
  policy: string;
  budgets: number[];
  policies: string[];
  data: PowerResponse | null;
  stepIndex: number;
  onToggle: (on: boolean) => void;
  onBudget: (pct: number) => void;
  onPolicy: (policy: string) => void;
}) {
  const step: PowerStep | null = data?.steps[stepIndex] ?? null;
  const index = Math.max(0, budgets.indexOf(budgetPct));
  return (
    <section className="an-panel power-panel">
      <h2>Power budget</h2>
      <div className="btnrow" role="group" aria-label="Power budget">
        <button className={on ? "" : "primary"} aria-pressed={!on} onClick={() => onToggle(false)}>
          Every GPU at full clock
        </button>
        <button className={on ? "primary" : ""} aria-pressed={on} onClick={() => onToggle(true)}>
          Under a facility cap
        </button>
      </div>
      {!on && (
        <div className="mini" style={{ marginTop: 8 }}>
          The day assumes the room can power every allocated GPU at full
          clock. The other setting caps the pool's watts and lets the
          scheduler divide them: one clock per gang, chosen so that the last
          watt buys the same work everywhere.
        </div>
      )}
      {on && (
        <>
          <label className="field" style={{ marginTop: 10 }}>
            Cap: {budgetPct}% of the pool's full draw at 11:00
            <input
              type="range"
              className="power-budget"
              min={0}
              max={budgets.length - 1}
              step={1}
              value={index}
              aria-valuetext={`${budgetPct} percent`}
              onChange={(e) => onBudget(budgets[Number(e.target.value)])}
            />
          </label>
          <div className="btnrow power-policies" role="group" aria-label="How the watts are divided">
            {policies.map((p) => (
              <button
                key={p}
                className={p === policy ? "primary" : ""}
                aria-pressed={p === policy}
                onClick={() => onPolicy(p)}
              >
                {POLICY_LABEL[p] ?? p}
              </button>
            ))}
          </div>
        </>
      )}
      {on && step && (
        <div className="power-step">
          <div className="stat">
            <span>pool draw against the cap</span>
            <span>
              {kw(step.poolW)} of {kw(step.budgetW)} (full {kw(step.fullW)})
            </span>
          </div>
          <div className="stat">
            <span>work kept</span>
            <span>{pct(step.throughputFraction)}</span>
          </div>
          <div className="stat">
            <span>work per extra kW, per GPU</span>
            <span>{step.lambdaPerKw === null ? "cap not binding" : step.lambdaPerKw.toFixed(3)}</span>
          </div>
          <div className="stat">
            <span>watts wasted at barriers</span>
            <span>{step.wattsWastedAtBarriers}</span>
          </div>
          <div className="power-clocks">
            {step.workloads.map((w) => (
              <div key={w.id} className="power-clock" title={`${w.id}: ${w.capWPerGpu} W per GPU`}>
                <span className="power-clock-name">
                  {w.id}
                  {w.quotaStatus === "over" ? " (borrowing)" : ""}
                  {w.pinned ? " (held at full)" : ""}
                </span>
                <span className="power-clock-bar" aria-hidden="true">
                  <i style={{ width: `${(w.phi * 100).toFixed(1)}%` }} />
                </span>
                <span className="power-clock-value">
                  clock {w.phi.toFixed(2)} · {w.capWPerGpu} W
                </span>
              </div>
            ))}
          </div>
          {step.policies.length > 0 && step.lambdaPerKw !== null && (
            <table className="fleet-table power-policy-table">
              <thead>
                <tr>
                  <th>Division</th>
                  <th>Work kept</th>
                </tr>
              </thead>
              <tbody>
                {step.policies.map((p) => (
                  <tr key={p.policy}>
                    <td>{POLICY_LABEL[p.policy] ?? p.policy}</td>
                    <td>{pct(p.throughputFraction)}</td>
                  </tr>
                ))}
                {step.evictId && step.evictIdleFraction !== null && (
                  <tr>
                    <td>Evict {step.evictId} instead</td>
                    <td>
                      {pct(step.evictIdleFraction)} (powered down{" "}
                      {pct(step.evictPoweredDownFraction ?? 0)})
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          )}
        </div>
      )}
      {on && data && (
        <div className="mini power-estimates" style={{ marginTop: 8 }}>
          Every input behind these clocks is an estimate.
          {data.power.estimates.slice(0, 4).map((e) => (
            <p key={e.id}>
              {e.name}: {e.value} {e.unit}. {e.basis}
            </p>
          ))}
          {data.power.caveats.map((c) => (
            <p key={c}>{c}</p>
          ))}
        </div>
      )}
    </section>
  );
}

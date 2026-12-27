import { useEffect, useState } from "react";
import { fetchCapPlan } from "../api";
import { useLevel } from "../level";
import type { CapPlan, CapRow, Overlap } from "../types";

// The two inputs the panel offers. Each is sent exactly as listed in
// frontend/static.json, so the hosted site has a snapshot for every choice.
const OVERLAPS: { id: Overlap; label: string }[] = [
  { id: "roofline", label: "Overlap fully (roofline)" },
  { id: "additive", label: "Take turns (additive)" },
];
const WORKLOADS = [
  { m: "0.4", label: "Memory-bound code" },
  { m: "2.0", label: "Compute-bound code" },
];

function fromHash<T extends string>(key: string, allowed: readonly T[]): T {
  const found = window.location.hash.match(new RegExp(`[#&]${key}=([a-z0-9.]+)`));
  return allowed.find((a) => a === found?.[1]) ?? allowed[0];
}

const fmt = (n: number, digits = 0) =>
  n.toLocaleString("en-US", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });

export function CapPlanPage() {
  const level = useLevel();
  const [overlap, setOverlap] = useState<Overlap>(() =>
    fromHash("overlap", OVERLAPS.map((o) => o.id)),
  );
  const [m, setM] = useState<string>(() => fromHash("m", WORKLOADS.map((w) => w.m)));
  const [plan, setPlan] = useState<CapPlan | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let stale = false;
    fetchCapPlan(overlap, m)
      .then((p) => {
        if (!stale) {
          setPlan(p);
          setError(null);
        }
      })
      .catch((e) => !stale && setError(String(e)));
    return () => {
      stale = true;
    };
  }, [overlap, m, level]);

  const choose = (nextOverlap: Overlap, nextM: string) => {
    setOverlap(nextOverlap);
    setM(nextM);
    window.history.replaceState(null, "", `#capplan&overlap=${nextOverlap}&m=${nextM}`);
  };

  // The full-speed fleet, the fullest one and a few between.
  const shown: CapRow[] = plan
    ? plan.rows.filter(
        (r, i) => i % 4 === 0 || r.nodes === plan.filled.nodes,
      )
    : [];

  return (
    <div className="capplan-page">
      <h2>Cap the nodes, or run fewer of them?</h2>
      <fieldset className="capplan-switch">
        <legend>How computing and waiting for memory combine</legend>
        {OVERLAPS.map((o) => (
          <button
            key={o.id}
            aria-pressed={overlap === o.id}
            className={overlap === o.id ? "active" : ""}
            onClick={() => choose(o.id, m)}
          >
            {o.label}
          </button>
        ))}
      </fieldset>
      <fieldset className="capplan-switch">
        <legend>The work</legend>
        {WORKLOADS.map((w) => (
          <button
            key={w.m}
            aria-pressed={m === w.m}
            className={m === w.m ? "active" : ""}
            onClick={() => choose(overlap, w.m)}
          >
            {w.label}
          </button>
        ))}
      </fieldset>
      {error && <div className="mini an-error">{error}</div>}
      {plan && (
        <>
          <p>{plan.intro}</p>
          <p>{plan.overlapNote}</p>
          <p className="capplan-verdict">{plan.verdict}</p>
          <p>{plan.otherModel}</p>
          {plan.sameReading && <p>{plan.sameReading}</p>}

          <h3>
            Node counts inside {fmt(plan.budgetWatts)} W, {plan.overlapName}
          </h3>
          <div className="capplan-scroll">
            <table>
              <thead>
                <tr>
                  <th>Nodes</th>
                  <th>Clock, GHz</th>
                  <th>Cores + memory + rest, W</th>
                  <th>Rack, W</th>
                  <th>Work, nodes</th>
                  <th>Cost per unit of work, $ a year</th>
                </tr>
              </thead>
              <tbody>
                {shown.map((r) => (
                  <tr key={r.nodes}>
                    <td>{r.nodes}</td>
                    <td>{r.fGhz.toFixed(2)}</td>
                    <td>
                      {fmt(r.coresWatts, 1)} + {fmt(r.memoryWatts, 1)} + {fmt(r.restWatts)} ={" "}
                      {fmt(r.nodeWatts, 1)}
                    </td>
                    <td>{fmt(r.rackWatts)}</td>
                    <td>{fmt(r.throughput, 2)}</td>
                    <td>{fmt(r.costPerUnit)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <p>
            The same {plan.lowClock.nodes} nodes at {plan.lowClock.fGhz} GHz draw{" "}
            {fmt(plan.lowClock.rackWatts)} W, lose {fmt(plan.lowClock.throughputLossPct, 1)}% of
            their work and save ${fmt(plan.lowClock.savingPerYear)} a year. Energy per unit of
            work is lowest at {plan.energyOptimalGhz.toFixed(2)} GHz.
          </p>
          <p>{plan.howToCap}</p>
          <h3>Estimates behind these numbers</h3>
          <ul>
            {plan.estimates.map((e) => (
              <li key={e}>{e}</li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}

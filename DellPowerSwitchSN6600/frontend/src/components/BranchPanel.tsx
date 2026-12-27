import { useEffect, useState } from "react";
import { fetchBranches } from "../api";
import { useLevel } from "../level";
import type { BranchesResponse } from "../types";

// Eight branches drawn as bars, with the two rack-level readings beside them.
// Every number is the backend's (app/branches.py); this only places them.
export function BranchBars({
  flows,
  rises,
  rackFlowLpm,
  mixedRiseC,
}: {
  flows: number[];
  rises: number[];
  rackFlowLpm: number;
  mixedRiseC: number;
}) {
  const maxFlow = Math.max(...flows);
  const maxRise = Math.max(...rises);
  // The odd one out, if any: the branch with the least flow.
  const low = Math.min(...flows);
  return (
    <div className="branches">
      <table className="branch-table">
        <caption>Each switch's own branch</caption>
        <thead>
          <tr>
            <th>switch</th>
            <th>flow, L/min</th>
            <th>coolant rise, °C</th>
          </tr>
        </thead>
        <tbody>
          {flows.map((q, i) => {
            const odd = q === low && low < maxFlow;
            return (
              <tr key={i} className={odd ? "branch-odd" : ""}>
                <th scope="row">{i + 1}</th>
                <td>
                  <span className="branch-bar" style={{ width: `${(q / maxFlow) * 70}%` }} />
                  {q.toFixed(2)}
                </td>
                <td>
                  <span
                    className="branch-bar branch-bar-rise"
                    style={{ width: `${(rises[i] / maxRise) * 70}%` }}
                  />
                  {rises[i].toFixed(1)}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <div className="branch-rack">
        <h3>What the rack meter sees</h3>
        <p>
          Total flow <strong>{rackFlowLpm.toFixed(1)} L/min</strong>
        </p>
        <p>
          Mixed return rise <strong>{mixedRiseC.toFixed(1)} °C</strong>
        </p>
      </div>
    </div>
  );
}

export function BranchPanel() {
  const level = useLevel();
  const [data, setData] = useState<BranchesResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [position, setPosition] = useState(4);
  const [k, setK] = useState(4);
  const [pumpId, setPumpId] = useState("constant-flow");

  useEffect(() => {
    fetchBranches()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);

  const pump = data?.pumps.find((p) => p.id === pumpId);
  const c = pump?.cases.find((x) => x.k === k);

  return (
    <div className="branch-page">
      <div className="an-card">
        <h2>One starved switch</h2>
        {error && <div className="mini an-error">{error}</div>}
        {data && pump && c && (
          <>
            <p className="branch-text">{data.intro}</p>
            <div className="branch-controls">
              <label className="field">
                Switch with the restriction
                <select value={position} onChange={(e) => setPosition(Number(e.target.value))}>
                  {Array.from({ length: data.switches }, (_, i) => (
                    <option key={i} value={i}>
                      Switch {i + 1}
                    </option>
                  ))}
                </select>
              </label>
              <label className="field">
                Branch resistance, times normal
                <select
                  data-testid="branch-k"
                  value={k}
                  onChange={(e) => setK(Number(e.target.value))}
                >
                  {pump.cases.map((x) => (
                    <option key={x.k} value={x.k}>
                      {x.k}
                    </option>
                  ))}
                </select>
              </label>
              <div className="btnrow">
                {data.pumps.map((p) => (
                  <button
                    key={p.id}
                    className={p.id === pumpId ? "primary" : ""}
                    aria-pressed={p.id === pumpId}
                    onClick={() => setPumpId(p.id)}
                  >
                    {p.name}
                  </button>
                ))}
              </div>
            </div>
            <BranchBars
              flows={Array.from({ length: data.switches }, (_, i) =>
                i === position ? c.starvedFlowLpm : c.otherFlowLpm,
              )}
              rises={Array.from({ length: data.switches }, (_, i) =>
                i === position ? c.starvedRiseC : c.otherRiseC,
              )}
              rackFlowLpm={c.rackFlowLpm}
              mixedRiseC={c.mixedRiseC}
            />
            <p className="branch-text" data-testid="meter-note">{pump.meterNote}</p>
            <p className="branch-text">
              Pressure across each branch: {c.manifoldPsi.toFixed(1)} psi. Switch{" "}
              {position + 1} would return coolant at {c.returnAtMaxSupplyC.toFixed(1)} °C
              on the warmest supply NVIDIA allows.
            </p>
            <h3>How much restriction a rise limit allows (the limits are estimates)</h3>
            <table className="branch-table">
              <thead>
                <tr>
                  <th>rise limit</th>
                  <th>least flow, L/min</th>
                  <th>reached at, CDU holds flow</th>
                  <th>reached at, CDU holds pressure</th>
                </tr>
              </thead>
              <tbody>
                {data.tolerances.map((t) => (
                  <tr key={t.riseLimitC}>
                    <th scope="row">{t.riseLimitC} °C</th>
                    <td>{t.minFlowLpm.toFixed(2)}</td>
                    <td>{t.kConstantFlow.toFixed(2)} times normal</td>
                    <td>{t.kConstantPressure.toFixed(2)} times normal</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="mini">{data.provenance}</p>
          </>
        )}
      </div>
    </div>
  );
}

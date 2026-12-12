import { useEffect, useState } from "react";
import { fetchProtection } from "../api";
import type { ProtectionResponse } from "../types";
import { NODE_CHOICES, bars, failuresText, headline, minutes, odds } from "../protectionChart";

// DCI-114: one node failure under mirroring and PowerFlex 5.0's two
// erasure-coding schemes. Shown on the failure, rebuild and rebalanced
// steps. Every number is the backend's GET /api/protection.

export function ProtectionPanel() {
  const [nodes, setNodes] = useState(11);
  const [data, setData] = useState<ProtectionResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    fetchProtection(nodes)
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [nodes]);
  return (
    <section className="pf-panel" data-nodes={nodes}>
      <h3>The same failure under PowerFlex 5.0's erasure coding</h3>
      <div className="pf-nodes" role="group" aria-label="Nodes in the pool">
        {NODE_CHOICES.map((n) => (
          <button
            key={n}
            className={n === nodes ? "active primary" : ""}
            aria-pressed={n === nodes}
            onClick={() => setNodes(n)}
          >
            {n} nodes
          </button>
        ))}
      </div>
      {error && <p className="mini">{error}</p>}
      {data && (
        <>
          <p className="pf-lead">{headline(data.rows)}</p>
          <table className="pf-table">
            <thead>
              <tr>
                <th>Scheme</th>
                <th>Usable of raw</th>
                <th>Rebuild after one node fails</th>
                <th>Data is lost on</th>
                <th>Odds of loss during the rebuild</th>
              </tr>
            </thead>
            <tbody>
              {data.rows.map((r) => {
                const b = bars(r, data.rows);
                return r.legal ? (
                  <tr key={r.scheme} data-scheme={r.scheme}>
                    <td>{r.label}</td>
                    <td>
                      <span className="pf-bar" style={{ width: `${(b.usable - b.spare) * 6}em` }} />
                      <span className="pf-bar pf-spare" style={{ width: `${b.spare * 6}em` }} />
                      {r.usablePercent}% ({r.sparePercent}% of it spare)
                    </td>
                    <td>
                      <span className="pf-bar" style={{ width: `${b.rebuild * 6}em` }} />
                      {minutes(r.rebuildMinutes)}, {r.rebuildReadTb} TB read
                    </td>
                    <td>{failuresText(r.failuresToLoss)}</td>
                    <td>{odds(r.lossProbability)}</td>
                  </tr>
                ) : (
                  <tr key={r.scheme} data-scheme={r.scheme} className="pf-refused">
                    <td>{r.label}</td>
                    <td colSpan={4}>Not allowed on {r.nodes} nodes. Dell: "{r.refusal}"</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          <p className="mini pf-note">{data.note}</p>
        </>
      )}
    </section>
  );
}

import { useEffect, useState } from "react";
import { fetchLevers } from "../api";
import { useLevel } from "../level";
import type { Levers } from "../types";
import "./LeversPanel.css";

// The lever ranking (DCI-200). Every number comes from POST /api/levers
// (app/levers.py); nothing here depends on the trace cursor, and the order of
// the rows is the order the formula gives.

export function LeversPanel() {
  const [repaired, setRepaired] = useState(7);
  const [second, setSecond] = useState(3);
  const [yieldPct, setYieldPct] = useState(54.3);
  const [data, setData] = useState<Levers | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    let live = true;
    const t = window.setTimeout(() => {
      fetchLevers({
        repairedYears: repaired,
        secondLifeYears: second,
        feedstockYield: Number((yieldPct / 100).toFixed(3)),
        level,
      })
        .then((d) => {
          if (live) {
            setData(d);
            setError(null);
          }
        })
        .catch((e) => live && setError(String(e)));
    }, 120);
    return () => {
      live = false;
      window.clearTimeout(t);
    };
  }, [repaired, second, yieldPct, level]);

  const worst = data ? Math.max(...data.rows.map((r) => r.virginKg)) : 1;
  const names = data ? data.ranking.map((id) => data.rows.find((r) => r.id === id)!) : [];

  return (
    <section className="levers-panel" aria-labelledby="levers-title">
      <h3 id="levers-title">Which lever saves the most new material?</h3>
      {data && <p className="levers-lede">{data.notes[0]}</p>}
      <div className="levers-controls">
        <label>
          Years in first use, with repair: {repaired}
          <input type="range" min={4} max={10} step={1} value={repaired}
            onChange={(e) => setRepaired(Number(e.target.value))} />
        </label>
        <label>
          Years of second life: {second} (estimate)
          <input type="range" min={0} max={6} step={1} value={second}
            onChange={(e) => setSecond(Number(e.target.value))} />
        </label>
        <label>
          Reclaimed mass usable again: {yieldPct}% (estimate)
          <input type="range" min={0} max={100} step={0.1} value={yieldPct}
            onChange={(e) => setYieldPct(Number(e.target.value))} />
        </label>
      </div>
      {error && <div className="mini an-error">{error}</div>}
      {data && (
        <>
          <p className="levers-ranking">
            One lever at a time, largest cut first:{" "}
            <strong>
              {names.map((r) => `${r.label} (${Math.abs(r.changePercent)}%)`).join(", ")}
            </strong>
          </p>
          <table className="levers-table">
            <thead>
              <tr>
                <th>Case</th>
                <th>Recycled input</th>
                <th>First use</th>
                <th>Second life</th>
                <th>New kg per device-year</th>
                <th>Change</th>
              </tr>
            </thead>
            <tbody>
              {data.rows.map((r) => (
                <tr key={r.id} data-case={r.id}>
                  <td>{r.label}</td>
                  <td>{r.recycledPercent}%</td>
                  <td>{r.firstLifeYears} y</td>
                  <td>{r.secondLifeYears === null ? "none" : `${r.secondLifeYears} y`}</td>
                  <td>
                    <span className="levers-bar" style={{ width: `${(60 * r.virginKg) / worst}px` }} />
                    {r.virginKg.toFixed(3)}
                  </td>
                  <td>{r.changePercent === 0 ? "baseline" : `${r.changePercent}%`}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mini levers-note">
            {data.notes[1]} The next cohort would start at {data.nextRecycledPercent}%
            recycled; {data.carryOverNextPercent}% of it is this cohort's own material,
            and {data.carryOverAfterPercent}% of the one after. The trace's own cohort is
            the "Repair and reuse" row; "All three" gives it the next cohort's recycled
            share as well. A refurbished laptop is assumed to replace a new one.
          </p>
        </>
      )}
    </section>
  );
}

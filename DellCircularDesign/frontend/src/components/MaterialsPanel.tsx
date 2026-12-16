import { useEffect, useState } from "react";
import { fetchMaterials } from "../api";
import { useLevel } from "../level";
import type { MaterialLedger, MaterialRow } from "../types";
import "./MaterialsPanel.css";

// The cohort's mass split by material (TI-047). Every number comes from
// GET /api/materials (app/materials.py); the trace is not involved.

export const MATERIALS_PANEL_ID = "materials-panel";

const mass = (g: number) =>
  g < 1000
    ? `${g} g`
    : `${(g / 1000).toLocaleString("en-US", {
        maximumFractionDigits: g < 10_000 ? 1 : 0,
      })} kg`;

// "estimate" for the mass and for the yield, unless the study gives it.
const basis = (b: string) => (b === "estimate" ? "estimate" : "2012 study");

function Split({ row }: { row: MaterialRow }) {
  const part = (g: number) => `${(100 * g) / row.inputGrams}%`;
  return (
    <span
      className="materials-split"
      role="img"
      aria-label={`${row.label}: ${mass(row.reusedGrams)} reused, ${mass(row.reclaimedGrams)} reclaimed, ${mass(row.lostGrams)} lost`}
    >
      <span className="materials-reused" style={{ width: part(row.reusedGrams) }} />
      <span className="materials-reclaimed" style={{ width: part(row.reclaimedGrams) }} />
      <span className="materials-lost" style={{ width: part(row.lostGrams) }} />
    </span>
  );
}

export function MaterialsPanel() {
  const [data, setData] = useState<MaterialLedger | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    let live = true;
    fetchMaterials()
      .then((d) => {
        if (live) {
          setData(d);
          setError(null);
        }
      })
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [level]);

  const heaviest = data ? Math.max(...data.rows.map((r) => r.inputGrams)) : 1;
  const lowest = data?.rows.find((r) => r.id === data.lowestCriticalId);

  return (
    <section
      className="materials-panel"
      id={MATERIALS_PANEL_ID}
      aria-labelledby="materials-title"
      tabIndex={-1}
    >
      <h3 id="materials-title">The same 10,000 kg, material by material (illustrative)</h3>
      {error && <div className="mini an-error">{error}</div>}
      {data && lowest && (
        <>
          <div className="materials-rates">
            <div data-rate="mass">
              <strong>{data.massRatePercent}%</strong>
              <span>recovered by mass</span>
            </div>
            <div data-rate="critical">
              <strong>{data.lowestCriticalPercent}%</strong>
              <span>
                of the {lowest.label.toLowerCase()} recovered, the lowest of cobalt,
                lithium and gold
              </span>
            </div>
          </div>
          <p className="materials-note">{data.notes[0]}</p>
          <p className="materials-note">{data.notes[1]}</p>
          <div className="materials-scroll">
            <table className="materials-table">
              <thead>
                <tr>
                  <th>Material</th>
                  <th>In the cohort</th>
                  <th>
                    <span className="materials-key materials-reused" /> reused{" "}
                    <span className="materials-key materials-reclaimed" /> reclaimed{" "}
                    <span className="materials-key materials-lost" /> lost
                  </th>
                  <th>Recovered</th>
                  <th>Lost</th>
                  <th>Mass, yield from</th>
                </tr>
              </thead>
              <tbody>
                {data.rows.map((r) => (
                  <tr key={r.id} data-material={r.id}>
                    <td>{r.label}</td>
                    <td>
                      <span
                        className="materials-mass"
                        style={{ width: `${(60 * r.inputGrams) / heaviest}px` }}
                      />
                      {mass(r.inputGrams)}
                    </td>
                    <td>
                      <Split row={r} />
                    </td>
                    <td>{r.recoveryPercent}%</td>
                    <td>{mass(r.lostGrams)}</td>
                    <td>
                      {basis(r.massBasis)}, {basis(r.yieldBasis)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="materials-note">{data.notes[2]}</p>
          <p className="mini">
            <a href={data.sourceUrl} target="_blank" rel="noreferrer">
              {data.sourceLabel}
            </a>
          </p>
        </>
      )}
    </section>
  );
}

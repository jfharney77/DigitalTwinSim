import { useEffect, useState } from "react";
import { fetchCoverage } from "../api";
import type { CoverageResponse } from "../types";

// The wait across a week, by who can answer (backend/app/coverage.py).

const span = (m: number) =>
  m < 90 ? `${Math.round(m)} min` : `${(m / 60).toFixed(1)} h`;

export function ApprovalTable() {
  const [data, setData] = useState<CoverageResponse | null>(null);
  const [arrivals, setArrivals] = useState("any-hour");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchCoverage()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, []);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;

  return (
    <div className="approval-table">
      <h3>The wait, by who can answer</h3>
      <label className="field">
        When requests arrive
        <select value={arrivals} onChange={(e) => setArrivals(e.target.value)}>
          {data.arrivals.map((a) => (
            <option key={a.id} value={a.id}>
              {a.name}
            </option>
          ))}
        </select>
      </label>
      <div className="approval-scroll">
        <table>
          <thead>
            <tr>
              <th>Who can approve</th>
              <th>Hours a week</th>
              <th>Mean wait</th>
              <th>Median</th>
              <th>9 in 10 within</th>
              <th>Within 30 min</th>
              <th>Refused at a 24 h timeout</th>
            </tr>
          </thead>
          <tbody>
            {data.rows
              .filter((r) => r.arrivals === arrivals)
              .map((r) => (
                <tr key={r.label}>
                  <td>{r.label}</td>
                  <td>{r.coveredHoursPerWeek}</td>
                  <td>{span(r.meanMin)}</td>
                  <td>{span(r.medianMin)}</td>
                  <td>{span(r.p90Min)}</td>
                  <td>{Math.round(r.within30 * 100)}%</td>
                  <td>{Math.round(r.refusedAt1440 * 100)}%</td>
                </tr>
              ))}
          </tbody>
        </table>
      </div>
      <p className="mini">{data.note}</p>
      <div className="an-sources">
        {data.sources.map((s) => (
          <a key={s.url} href={s.url} target="_blank" rel="noreferrer">
            {s.label}
          </a>
        ))}
      </div>
    </div>
  );
}

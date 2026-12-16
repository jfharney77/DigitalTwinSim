import { useEffect, useState } from "react";
import { fetchResiliency } from "../api";
import { useLevel } from "../level";
import type { ResiliencyChoice, ResiliencyResponse } from "../types";

// One failure or two: the stripe for a chosen drive count, and the table for
// every count. All numbers come from the backend (app/resiliency.py).

const percent = (share: number) => `${(share * 100).toFixed(1)} %`;

function Stripe({ c }: { c: ResiliencyChoice }) {
  return (
    <div
      className="rs-stripe"
      role="img"
      aria-label={`One stripe: ${c.data} data slices and ${c.parity} parity`}
    >
      {Array.from({ length: c.data + c.parity }, (_, i) => (
        <span key={i} className={i < c.data ? "rs-cell" : "rs-cell rs-parity"}>
          {i < c.data ? "D" : "P"}
        </span>
      ))}
    </div>
  );
}

export function ResiliencyPlanner() {
  const [data, setData] = useState<ResiliencyResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [drives, setDrives] = useState<number | null>(null);
  const [tolerance, setTolerance] = useState<number | null>(null);
  const level = useLevel();

  useEffect(() => {
    fetchResiliency()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;

  const n = drives ?? data.drives;
  const t = tolerance ?? data.tolerance;
  const row = data.rows.find((r) => r.drives === n);
  const chosen = row ? (t === 2 ? row.double : row.single) : null;

  return (
    <div className="rs-planner">
      <h4>{data.title}</h4>
      {data.explain.map((p) => (
        <p key={p} className="cat-details">
          {p}
        </p>
      ))}

      <span className="wb-dial-label">Drives at initialization</span>
      <div className="wb-options rs-drives" role="group" aria-label="Drives at initialization">
        {data.rows.map((r) => (
          <button
            key={r.drives}
            className={r.drives === n ? "active" : ""}
            aria-pressed={r.drives === n}
            onClick={() => setDrives(r.drives)}
          >
            {r.drives}
          </button>
        ))}
      </div>
      <span className="wb-dial-label">Drive failures survived</span>
      <div className="wb-options rs-tolerance" role="group" aria-label="Drive failures survived">
        {[1, 2].map((v) => (
          <button
            key={v}
            className={v === t ? "active" : ""}
            aria-pressed={v === t}
            onClick={() => setTolerance(v)}
          >
            {v === 1 ? "One" : "Two"}
          </button>
        ))}
      </div>

      <div className="rs-verdict" aria-live="polite">
        {chosen ? (
          <>
            <Stripe c={chosen} />
            <p>
              {chosen.width} stripe (D is data, P is parity), {chosen.spareDrives}{" "}
              drive of spare spread across all {n}. Usable {percent(chosen.usableShare)}{" "}
              of raw, or {chosen.usableDrives.toFixed(1)} drives' worth.
            </p>
          </>
        ) : (
          <p>
            Minimum drive rule: double drive failure tolerance needs at least{" "}
            {data.minDrivesDouble} drives, not {n}.
          </p>
        )}
      </div>
      <p className="cat-details">{data.note}</p>

      <div className="rs-scroll">
        <table className="wb-table">
          <caption>Usable share of raw capacity for every drive count</caption>
          <thead>
            <tr>
              <th>Drives</th>
              <th>One failure</th>
              <th>Usable</th>
              <th>Two failures</th>
              <th>Usable</th>
              <th>Second failure costs</th>
            </tr>
          </thead>
          <tbody>
            {data.rows.map((r) => (
              <tr key={r.drives} className={r.drives === n ? "wb-current" : ""}>
                <td>{r.drives}</td>
                <td>{r.single.width}</td>
                <td>{percent(r.single.usableShare)}</td>
                <td>{r.double ? r.double.width : "not offered"}</td>
                <td>{r.double ? percent(r.double.usableShare) : ""}</td>
                <td>
                  {r.secondFailureCostDrives === null
                    ? ""
                    : r.secondFailureCostDrives === 0
                      ? "nothing"
                      : `${r.secondFailureCostDrives.toFixed(1)} drives`}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <p className="wb-caveat">{data.excluded}</p>
      <p className="wb-caveat">{data.disagreement}</p>
      <ul className="wb-caveat">
        {data.rules.map((r) => (
          <li key={r.width}>
            {r.width}, from {r.minDrives} drives: {r.basis}
          </li>
        ))}
      </ul>
      <ul className="wb-caveat">
        {data.sources.map((s) => (
          <li key={s.url}>
            <a href={s.url} target="_blank" rel="noreferrer">
              {s.label}
            </a>
          </li>
        ))}
      </ul>
    </div>
  );
}

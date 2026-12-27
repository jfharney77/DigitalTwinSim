import { useEffect, useState } from "react";
import { fetchPsu } from "../api";
import { useLevel } from "../level";
import type { PsuTable } from "../types";

// The supplies against the draw (backend/app/psu.py). The capacities are the
// backend's; this only subtracts the draw being tested.

const watts = (w: number) => `${w.toLocaleString("en-US")} W`;

export function PsuPanel({ stepWatts }: { stepWatts: number }) {
  const [table, setTable] = useState<PsuTable | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [entered, setEntered] = useState("");
  const level = useLevel();

  useEffect(() => {
    let stale = false;
    fetchPsu()
      .then((t) => {
        if (stale) return;
        setTable(t);
        setError(null);
      })
      .catch((e) => !stale && setError(String(e)));
    return () => {
      stale = true;
    };
  }, [level]);

  const own = entered !== "" && Number(entered) >= 0;
  const load = own ? Number(entered) : stepWatts;

  return (
    <section className="an-panel psu-panel">
      <h2>Supplies against the draw</h2>
      {error && <div className="mini an-error">{error}</div>}
      {table && (
        <>
          <div className="mini">
            Draw tested: <strong>{watts(load)}</strong>,{" "}
            {own ? "your figure" : "this step (illustrative)"}.
          </div>
          <table>
            <thead>
              <tr>
                <th>{watts(table.wattsEach)} supplies</th>
                <th>Rated</th>
                <th>Left over</th>
              </tr>
            </thead>
            <tbody>
              {table.rows.map((r) => {
                const left = r.usableWatts - load;
                return (
                  <tr key={r.live} className={left < 0 ? "psu-short" : undefined}>
                    <td>
                      {r.live}
                      {r.feedLost ? " (one feed lost)" : ""}
                    </td>
                    <td>{watts(r.usableWatts)}</td>
                    <td>{left < 0 ? `short ${watts(-left)}` : watts(left)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          <label className="field">
            Measured draw in watts (blank follows the trace)
            <input
              type="number"
              min={0}
              step={100}
              value={entered}
              placeholder={String(stepWatts)}
              onChange={(e) => setEntered(e.target.value)}
            />
          </label>
          <p className="mini">{table.note}</p>
        </>
      )}
    </section>
  );
}

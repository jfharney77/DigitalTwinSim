import { useEffect, useState } from "react";
import { fetchUpgrade } from "../api";
import { useLevel } from "../level";
import type { UpgradeResponse } from "../types";

const list = (names: string[]) => (names.length ? names.join(", ") : "nothing");

// What each two-processor riser set keeps of Dell's starting one (Config 9).
// A comparison of factory orders: it does not follow the build picked above.
export function UpgradePanel() {
  const level = useLevel();
  const [data, setData] = useState<UpgradeResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [need, setNeed] = useState(0);

  useEffect(() => {
    fetchUpgrade()
      .then((d) => {
        setError(null);
        setData(d);
      })
      .catch((e) => setError(String(e)));
  }, [level]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;

  const most = Math.max(...data.rows.map((r) => r.dwMax));
  const choices = Array.from({ length: most + 1 }, (_, n) => n);
  const shown = data.rows.filter((r) => r.dwMax >= need);

  return (
    <section className="an-card upgrade">
      <h3 className="grid-title">Two processors: what stays from Riser Config {data.fromConfig}</h3>
      <p className="upgrade-intro">{data.intro}</p>
      <div className="upgrade-filter" role="group" aria-label="Double-wide GPUs needed">
        <span>Double-wide GPUs needed</span>
        {choices.map((n) => (
          <button key={n} className={need === n ? "active" : ""} aria-pressed={need === n} onClick={() => setNeed(n)}>
            {n === 0 ? "Any number" : `At least ${n}`}
          </button>
        ))}
      </div>
      <div className="mini upgrade-count">
        Showing {shown.length} of {data.rows.length} two-processor riser sets
      </div>
      <div className="upgrade-scroll">
        <table className="upgrade-table">
          <thead>
            <tr>
              <th scope="col">Config</th>
              <th scope="col">Keeps</th>
              <th scope="col">Adds</th>
              <th scope="col">Leaves out</th>
              <th scope="col">Double-wide</th>
              <th scope="col">A2</th>
              <th scope="col">Rear storage</th>
            </tr>
          </thead>
          <tbody>
            {shown.map((r) => (
              <tr key={r.config} className={r.discarded.length === 0 ? "upgrade-keeps-all" : ""}>
                <th scope="row" title={r.risers}>
                  {r.config}
                </th>
                <td>{list(r.kept)}</td>
                <td>{list(r.added)}</td>
                <td>{list(r.discarded)}</td>
                <td>{r.dwMax}</td>
                <td>{r.a2Max}</td>
                <td>{r.rear ? "yes" : "no"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <ul className="mini upgrade-caveats">
        {data.caveats.map((c) => (
          <li key={c}>{c}</li>
        ))}
      </ul>
      <div className="mini">
        <a href={data.url} target="_blank" rel="noreferrer">
          {data.source}
        </a>
      </div>
    </section>
  );
}

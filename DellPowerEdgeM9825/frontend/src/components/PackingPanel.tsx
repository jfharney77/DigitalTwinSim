import { useEffect, useState } from "react";
import { fetchPacking, fetchPackingAt } from "../api";
import { useLevel } from "../level";
import type { PackingPage, PackingResponse } from "../types";

// What a partly used rack draws, spread, packed, or packed with the rest off
// (backend/app/packing.py). Every number comes from the backend.

const int = (n: number) => n.toLocaleString("en-US");

export function PackingPanel() {
  const level = useLevel();
  const [page, setPage] = useState<PackingPage | null>(null);
  const [at, setAt] = useState<PackingResponse | null>(null);
  const [percent, setPercent] = useState(50);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchPacking().then(setPage).catch((e) => setError(String(e)));
  }, [level]);

  const moved = !!page && percent !== Math.round(page.current.busy * 100);

  useEffect(() => {
    if (!moved) {
      setAt(null);
      return;
    }
    let live = true;
    fetchPackingAt(percent / 100)
      .then((r) => live && setAt(r))
      .catch((e) => setError(String(e)));
    return () => {
      live = false;
    };
  }, [percent, moved]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!page) return null;
  const p = (moved && at) || page.current;

  return (
    <section className="packing-panel" aria-label="What a partly used rack draws">
      <h3>What a partly used rack draws</h3>
      <p role="status">
        <strong>
          Booted and idle, the rack draws {int(p.idleWatts)} W, {p.idlePercent} % of its full{" "}
          {int(p.fullWatts)} W.
        </strong>{" "}
        At {Math.round(p.busy * 100)} % busy, powering off the emptied sleds saves{" "}
        {int(p.savingWatts)} W against leaving them idle.
      </p>
      <div className="margin-controls">
        <label>
          Share of the rack that is busy: {percent} %
          <input type="range" min={0} max={100} value={percent} onChange={(e) => setPercent(+e.target.value)} />
        </label>
      </div>
      {p.rows.map((r) => (
        <div key={r.id} className={`margin-bar${r.id === "packed-off" ? " binding" : ""}`}>
          <div>
            <strong>{r.label}</strong>: {int(r.itWatts)} W, {r.percentOfFull} % of full load
          </div>
          <div className="margin-track" aria-hidden="true">
            <div className="margin-fill" style={{ width: `${r.percentOfFull}%` }} />
          </div>
        </div>
      ))}
      <table className="margin-table">
        <caption>The same work, three ways (watts are estimates)</caption>
        <thead>
          <tr>
            <th scope="col">Placement</th>
            <th scope="col">Sleds on</th>
            <th scope="col">To liquid, W</th>
            <th scope="col">To air, W</th>
            <th scope="col">Coolant rise, °C</th>
            <th scope="col">Cores ready now</th>
            <th scope="col">Wait for the rest</th>
          </tr>
        </thead>
        <tbody>
          {p.rows.map((r) => (
            <tr key={r.id}>
              <th scope="row">{r.label}</th>
              <td>{r.nodesOn}</td>
              <td>{int(r.liquidWatts)}</td>
              <td>{int(r.airWatts)}</td>
              <td>{r.coolantRiseC.toFixed(1)}</td>
              <td>{int(r.coresReady)}</td>
              <td>{r.restoreMinutes ? `${r.restoreMinutes} min` : "none"}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {page.notes.map((n) => (
        <p className="mini" key={n.slice(0, 24)}>
          {n}
        </p>
      ))}
    </section>
  );
}

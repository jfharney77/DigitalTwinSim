import { useEffect, useState } from "react";
import { fetchMargins, fetchMarginsAt } from "../api";
import { useLevel } from "../level";
import type { MarginResponse, MarginRow, MarginsPage } from "../types";

// Which of the rack's limits binds and by how much (backend/app/margins.py).
// Every number comes from the backend; the sliders only ask it again.

/** Bars run to 150 % of what 72 full slots need; 100 % is the marker. */
const SCALE = 1.5;

const int = (n: number) => n.toLocaleString("en-US");
const signed = (n: number) => `${n > 0 ? "+" : ""}${n.toFixed(1)} %`;

function Bar({ row }: { row: MarginRow }) {
  const ratio = row.marginPercent === null ? 1 : 1 + row.marginPercent / 100;
  const detail =
    row.id === "slots"
      ? `${row.nodes} nodes`
      : `${int(row.capacityWatts ?? 0)} W for ${int(row.demandWatts ?? 0)} W needed, ` +
        `margin ${signed(row.marginPercent ?? 0)}` +
        (row.counted ? `, ${row.nodes} nodes` : ", not counted");
  return (
    <div className={`margin-bar${row.binding ? " binding" : ""}${row.counted ? "" : " uncounted"}`}>
      <div className="margin-name">
        <strong>{row.label}</strong>
        {row.binding ? " (binding)" : ""}
      </div>
      <div className="margin-track" aria-hidden="true">
        <div className="margin-fill" style={{ width: `${Math.min(100, (ratio / SCALE) * 100)}%` }} />
        <div className="margin-need" style={{ left: `${100 / SCALE}%` }} />
      </div>
      <div className="margin-detail">
        {detail}
        {ratio > SCALE ? " (bar cut off)" : ""}
      </div>
    </div>
  );
}

export function MarginPanel() {
  const level = useLevel();
  const [page, setPage] = useState<MarginsPage | null>(null);
  const [at, setAt] = useState<MarginResponse | null>(null);
  const [socket, setSocket] = useState(550);
  const [flow, setFlow] = useState(120);
  const [shelves, setShelves] = useState(5);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchMargins().then(setPage).catch((e) => setError(String(e)));
  }, [level]);

  const moved =
    !!page &&
    (socket !== page.current.socketWatts || flow !== page.current.flowLpm || shelves !== page.current.shelvesOn);

  useEffect(() => {
    if (!moved) {
      setAt(null);
      return;
    }
    let live = true;
    fetchMarginsAt({ socketWatts: socket, flowLpm: flow, shelvesOn: shelves })
      .then((r) => live && setAt(r))
      .catch((e) => setError(String(e)));
    return () => {
      live = false;
    };
  }, [socket, flow, shelves, moved]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!page) return null;
  const m = (moved && at) || page.current;
  const coolant = m.rows.find((r) => r.id === "coolant");
  const air = m.rows.find((r) => r.id === "air");
  const binding = m.binding === "power" ? "power shelves" : m.binding;

  return (
    <section className="margin-panel" aria-label="Which limit binds">
      <h3>Which limit binds, and by how much</h3>
      <p role="status">
        <strong>Binding limit: {binding}.</strong> {int(m.coresSupported)} cores supported with{" "}
        {m.socketWatts} W a processor, {m.flowLpm} L/min and {m.shelvesOn} shelves on. Coolant rise
        with every slot full: {m.coolantRiseC.toFixed(1)} of {m.maxCoolantRiseC} °C.
      </p>
      <div className="margin-controls">
        <label>
          Processors draw {socket} W each
          <input type="range" min={400} max={700} value={socket} onChange={(e) => setSocket(+e.target.value)} />
        </label>
        <label>
          Coolant flow {flow} L/min
          <input type="range" min={60} max={160} value={flow} onChange={(e) => setFlow(+e.target.value)} />
        </label>
        <label>
          Power shelves on
          <select value={shelves} onChange={(e) => setShelves(+e.target.value)}>
            {[5, 4, 3].map((n) => (
              <option key={n} value={n}>
                {n}, one held in reserve
              </option>
            ))}
          </select>
        </label>
      </div>
      {m.rows.map((r) => (
        <Bar key={r.id} row={r} />
      ))}
      <p className="mini">
        The mark is what 72 full slots need. Coolant binds above {coolant?.bindsAboveSocketWatts} W a
        processor at this flow, or below {coolant?.bindsBelowFlowLpm} L/min at this draw.{" "}
        {air?.source && (
          <a href={air.source.url} target="_blank" rel="noreferrer">
            Source for the rear door's 80 kW
          </a>
        )}
      </p>

      <table className="margin-table">
        <caption>If the processors draw this much, at {page.current.flowLpm} L/min and five shelves</caption>
        <thead>
          <tr>
            <th scope="col">W a processor</th>
            <th scope="col">Coolant nodes</th>
            <th scope="col">Coolant margin</th>
            <th scope="col">Power nodes</th>
            <th scope="col">Power margin</th>
            <th scope="col">Flow needed</th>
          </tr>
        </thead>
        <tbody>
          {page.socketSweep.map((s) => {
            const p = s.rows.find((r) => r.id === "power")!;
            const c = s.rows.find((r) => r.id === "coolant")!;
            return (
              <tr key={s.socketWatts}>
                <th scope="row">{s.socketWatts}</th>
                <td>{c.nodes}</td>
                <td>{signed(c.marginPercent ?? 0)}</td>
                <td>{p.nodes}</td>
                <td>{signed(p.marginPercent ?? 0)}</td>
                <td>{c.bindsBelowFlowLpm} L/min</td>
              </tr>
            );
          })}
        </tbody>
      </table>

      <table className="margin-table">
        <caption>Losing power shelves, at 550 W a processor</caption>
        <thead>
          <tr>
            <th scope="col">Shelves on</th>
            <th scope="col">Cores, one still held in reserve</th>
            <th scope="col">Cores, reserve spent</th>
          </tr>
        </thead>
        <tbody>
          {page.shelfLoss.map((r) => (
            <tr key={r.shelvesOn}>
              <th scope="row">{r.shelvesOn}</th>
              <td>{int(r.coresReserveHeld)}</td>
              <td>{int(r.coresReserveSpent)}</td>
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

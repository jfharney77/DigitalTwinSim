import { useEffect, useState } from "react";
import { fetchSweep } from "../api";
import { useLevel } from "../level";
import type { SharePoint, SweepResponse } from "../types";

// Liquid and air watts against GPU load (backend/app/sweep.py): two stacked
// areas, the line a flat 70 % would draw, and the rack's air load on a second
// axis. Every number comes from the backend.

const W = 720;
const H = 260;
const PAD = { left: 56, right: 56, top: 12, bottom: 38 };
const IW = W - PAD.left - PAD.right;
const IH = H - PAD.top - PAD.bottom;
const Y_MAX = 14_000; // W a server
const KW_MAX = 60; // kW of air a rack

const LIQUID = "#2f7fc4";
const AIR = "#d9822b";

const x = (u: number) => PAD.left + u * IW;
const y = (watts: number) => PAD.top + IH - (watts / Y_MAX) * IH;
const yKw = (kw: number) => PAD.top + IH - (kw / KW_MAX) * IH;
const int = (n: number) => n.toLocaleString("en-US");

function area(rows: SharePoint[], top: (p: SharePoint) => number, base: (p: SharePoint) => number) {
  const up = rows.map((p) => `${x(p.utilisation)},${y(top(p))}`);
  const down = rows.map((p) => `${x(p.utilisation)},${y(base(p))}`).reverse();
  return `M ${[...up, ...down].join(" L ")} Z`;
}

const line = (rows: SharePoint[], at: (p: SharePoint) => number) =>
  `M ${rows.map((p) => `${x(p.utilisation)},${at(p)}`).join(" L ")}`;

export function SharePanel() {
  const level = useLevel();
  const [data, setData] = useState<SweepResponse | null>(null);
  const [model, setModel] = useState<"straight" | "cube">("straight");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchSweep().then(setData).catch((e) => setError(String(e)));
  }, [level]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;
  const rows = data[model];
  const quarters = rows.filter((p) => Number.isInteger(p.utilisation * 4));
  const idle = rows[0];
  const full = rows[rows.length - 1];
  const dell = data.dellCapturePercent / 100;

  return (
    <section className="share-panel" aria-label="Liquid and air at every GPU load">
      <h3>Liquid and air at every GPU load</h3>
      <p>
        Liquid takes {idle.liquidSharePercent} % of the heat with the GPUs idle and {full.liquidSharePercent} % at
        full load. A rack of {data.serversPerRack} servers ({data.gpusPerRack} GPUs, Dell) puts {idle.rackAirKw} kW
        into the room's air at idle and {full.rackAirKw} kW at full load.
      </p>
      <div className="share-model" role="group" aria-label="How the points in between are estimated">
        {(["straight", "cube"] as const).map((m) => (
          <button key={m} className={model === m ? "primary" : ""} aria-pressed={model === m} onClick={() => setModel(m)}>
            {m === "straight" ? "Straight lines" : "Fans by the cube of speed"}
          </button>
        ))}
      </div>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`Stacked liquid and air watts from idle to full GPU load. Air ${idle.airWatts} W at idle, ${full.airWatts} W at full load.`}
      >
        {[0, 3500, 7000, 10_500, 14_000].map((v) => (
          <text key={v} x={PAD.left - 6} y={y(v) + 4} textAnchor="end" className="share-tick">
            {int(v)}
          </text>
        ))}
        {[0, 15, 30, 45, 60].map((v) => (
          <text key={v} x={W - PAD.right + 6} y={yKw(v) + 4} className="share-tick">
            {v} kW
          </text>
        ))}
        <path d={area(rows, (p) => p.liquidWatts, () => 0)} fill={LIQUID} fillOpacity={0.35} />
        <path d={area(rows, (p) => p.powerWatts, (p) => p.liquidWatts)} fill={AIR} fillOpacity={0.35} />
        <path d={line(rows, (p) => y(p.powerWatts * dell))} className="share-dell" />
        <path d={line(rows, (p) => yKw(p.rackAirKw))} fill="none" stroke={AIR} strokeWidth={2.5} />
        {[0, 0.25, 0.5, 0.75, 1].map((u) => (
          <text key={u} x={x(u)} y={H - 22} textAnchor="middle" className="share-tick">
            {u === 0 ? "idle" : u === 1 ? "full load" : `${u * 100} %`}
          </text>
        ))}
        <text x={W / 2} y={H - 5} textAnchor="middle" className="share-tick">
          GPU load
        </text>
      </svg>
      <p className="mini share-key">
        <span style={{ borderColor: LIQUID }}>liquid watts, one server</span>
        <span style={{ borderColor: AIR }}>air watts, one server, above the liquid</span>
        <span className="share-key-dell">{data.dellCapturePercent} % of the draw (Dell, full load)</span>
        <span style={{ borderColor: AIR, borderBottomStyle: "double" }}>rack air, right axis (solid line)</span>
      </p>
      <table className="share-table">
        <thead>
          <tr>
            <th scope="col">GPU load</th>
            <th scope="col">Server W</th>
            <th scope="col">Liquid W</th>
            <th scope="col">Air W</th>
            <th scope="col">Liquid share</th>
            <th scope="col">Rack air</th>
            <th scope="col">Rack liquid</th>
          </tr>
        </thead>
        <tbody>
          {quarters.map((p) => (
            <tr key={p.utilisation}>
              <th scope="row">{p.utilisation * 100} %</th>
              <td>{int(p.powerWatts)}</td>
              <td>{int(p.liquidWatts)}</td>
              <td>{int(p.airWatts)}</td>
              <td>{p.liquidSharePercent} %</td>
              <td>{p.rackAirKw} kW</td>
              <td>{p.rackLiquidKw} kW</td>
            </tr>
          ))}
        </tbody>
      </table>
      {data.notes.map((n) => (
        <p className="mini" key={n.slice(0, 24)}>
          {n}
        </p>
      ))}
    </section>
  );
}

import { useEffect, useRef, useState } from "react";
import { fetchThermal } from "../api";
import { useLevel } from "../level";
import type { Mount, ShellSpread, ThermalProfile, ThermalResponse } from "../types";

// DCI-213: three guesses at the fanless box. Every number is from
// GET /api/thermal; this file only draws.

const ROOMS = [15, 25, 35];
const MOUNTS: [Mount, string][] = [
  ["flat", "flat on the desk"],
  ["vertical", "standing on its stand"],
  ["behind-monitor", "behind a monitor"],
];

const SOURCE: Record<string, string> = {
  intel: "Intel",
  dell: "Dell",
  notebookcheck: "Notebookcheck",
  retailer: "a retailer's listing",
};

const PW = 300;
const PH = 190;
const L = 34;
const R = 16;
const T = 10;
const B = 30;
const T_MAX = 180;

function SweepChart({ p, data }: { p: ThermalProfile; data: ThermalResponse }) {
  const x = (w: number) => L + ((w - 1) / 14) * (PW - L - R);
  const y = (c: number) => T + (1 - Math.min(c, T_MAX) / T_MAX) * (PH - T - B);
  const path = (key: "hotspotC" | "junctionC") =>
    p.sweep.map((s, i) => `${i ? "L" : "M"}${x(s.powerW).toFixed(1)},${y(s[key]).toFixed(1)}`).join(" ");
  return (
    <figure className="heat-fig">
      <figcaption>{p.label}</figcaption>
      <svg
        viewBox={`0 0 ${PW} ${PH}`}
        role="img"
        aria-label={`${p.label}: the touched surface reaches ${data.touchLimitC} degrees at ${p.maxPowerTouchW} watts, the chip reaches ${data.junctionLimitC} degrees at ${p.maxPowerJunctionW} watts.`}
      >
        {[0, 60, 120, 180].map((c) => (
          <text key={c} className="heat-tick" x={L - 4} y={y(c) + 3} textAnchor="end">
            {c}
          </text>
        ))}
        {[1, 5, 10, 15].map((w) => (
          <text key={w} className="heat-tick" x={x(w)} y={PH - B + 13} textAnchor={w === 15 ? "end" : "middle"}>
            {w} W
          </text>
        ))}
        <text className="heat-tick" x={(L + PW - R) / 2} y={PH - 3} textAnchor="middle">
          sustained power; °C up the side
        </text>
        <line className="heat-limit heat-surface" x1={L} x2={PW - R} y1={y(data.touchLimitC)} y2={y(data.touchLimitC)} />
        <line className="heat-limit heat-chip" x1={L} x2={PW - R} y1={y(data.junctionLimitC)} y2={y(data.junctionLimitC)} />
        <path className="heat-line heat-surface" d={path("hotspotC")} />
        <path className="heat-line heat-chip" d={path("junctionC")} />
        {p.sweep.map((s) => (
          <rect key={s.powerW} x={x(s.powerW) - 9} y={T} width={18} height={PH - T - B} fill="transparent">
            <title>{`${s.powerW} W: ${p.vented ? "outlet air" : "hottest surface"} ${s.hotspotC.toFixed(0)} °C, chip ${s.junctionC.toFixed(0)} °C`}</title>
          </rect>
        ))}
      </svg>
    </figure>
  );
}

function SpreadChart({ shells }: { shells: ShellSpread[] }) {
  const w = 620;
  const h = 200;
  const rim = shells[0].points[shells[0].points.length - 1].rMm;
  const x = (r: number) => L + (r / rim) * (w - L - R);
  const y = (v: number) => T + (1 - v) * (h - T - B);
  const cls: Record<string, string> = { aluminium: "heat-surface", "plastic-vented": "heat-chip" };
  const name: Record<string, string> = { aluminium: "aluminium", "plastic-vented": "plastic" };
  return (
    <svg
      viewBox={`0 0 ${w} ${h}`}
      role="img"
      aria-label="Temperature rise from the heat pad out to the edge of the face, for an aluminium and a plastic shell."
    >
      {[0, 0.5, 1].map((v) => (
        <text key={v} className="heat-tick" x={L - 4} y={y(v) + 3} textAnchor="end">
          {v * 100}%
        </text>
      ))}
      {[0, 25, 50, 75, 100].map((r) => (
        <text key={r} className="heat-tick" x={x(r)} y={h - B + 13} textAnchor={r === 0 ? "start" : r === 100 ? "end" : "middle"}>
          {r} mm
        </text>
      ))}
      <text className="heat-tick" x={(L + w - R) / 2} y={h - 3} textAnchor="middle">
        distance from the middle of the pad
      </text>
      {shells
        .filter((s) => cls[s.id])
        .map((s) => (
          <g key={s.id}>
            <path
              className={`heat-line ${cls[s.id]}`}
              d={s.points.map((p, i) => `${i ? "L" : "M"}${x(p.rMm).toFixed(1)},${y(p.ratio).toFixed(1)}`).join(" ")}
            >
              <title>{`${s.label}: works at ${s.efficiencyPct} % of a face that is all at pad temperature`}</title>
            </path>
            <text className="heat-label" x={x(55)} y={y(s.points[22].ratio) - 6}>
              {name[s.id]}
            </text>
          </g>
        ))}
    </svg>
  );
}

export function HeatPanel({ scrollTo }: { scrollTo: boolean }) {
  const level = useLevel();
  const ref = useRef<HTMLElement>(null);
  const scrolled = useRef(false);
  const [room, setRoom] = useState(25);
  const [mount, setMount] = useState<Mount>("flat");
  const [data, setData] = useState<ThermalResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    fetchThermal(room, mount)
      .then((d) => live && (setData(d), setError(null)))
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [room, mount, level]);

  useEffect(() => {
    if (data && scrollTo && !scrolled.current) {
      scrolled.current = true;
      ref.current?.scrollIntoView();
    }
  }, [data, scrollTo]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;
  return (
    <section className="an-card heat-panel" ref={ref} aria-labelledby="heat-title">
      <h3 id="heat-title">Where the heat goes</h3>
      <p>{data.finding}</p>
      <p>{data.unknown}</p>
      <div className="heat-controls">
        <label className="field">
          Room
          <select value={room} onChange={(e) => setRoom(Number(e.target.value))}>
            {ROOMS.map((r) => (
              <option key={r} value={r}>
                {r} °C
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          Mounting
          <select value={mount} onChange={(e) => setMount(e.target.value as Mount)}>
            {MOUNTS.map(([id, label]) => (
              <option key={id} value={id}>
                {label}
              </option>
            ))}
          </select>
        </label>
      </div>
      <div className="heat-key">
        <span>
          <i className="heat-swatch heat-surface" />
          surface you can touch, limit {data.touchLimitC} °C (estimate)
        </span>
        <span>
          <i className="heat-swatch heat-chip" />
          chip, limit {data.junctionLimitC} °C (Intel)
        </span>
      </div>
      <div className="heat-grid">
        {data.profiles.map((p) => (
          <SweepChart key={p.id} p={p} data={data} />
        ))}
      </div>
      <table className="heat-table">
        <thead>
          <tr>
            <th>Box</th>
            <th>Sustained, touch limit</th>
            <th>Sustained, chip limit</th>
            <th>{data.burstPowerW} W from cold reaches the touch limit</th>
          </tr>
        </thead>
        <tbody>
          {data.profiles.map((p) => (
            <tr key={p.id}>
              <td>{p.label}</td>
              <td>{p.maxPowerTouchW.toFixed(2)} W</td>
              <td>{p.maxPowerJunctionW.toFixed(2)} W</td>
              <td>{p.burstToTouchS === null ? "never" : `after ${p.burstToTouchS} s`}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">
        Intel lists the N150 at {data.basePowerW} W base power. {data.conservative}
      </p>
      <h4>How far the heat spreads</h4>
      <p>
        {data.spreading
          .map(
            (s) =>
              `${s.label}: about ${s.lengthMm} mm of sideways travel, ${s.efficiencyPct} % of the face working, and ${data.basePowerW} W through that face alone would warm the pad by ${s.riseAtBaseK.toFixed(0)} K.`,
          )
          .join(" ")}
      </p>
      <SpreadChart shells={data.spreading} />
      <details>
        <summary>What each figure rests on</summary>
        <ul className="drops-sources">
          {data.inputs.map((i) => (
            <li key={i.name}>
              {i.name}: {i.value} (
              {i.url ? (
                <a href={i.url} target="_blank" rel="noreferrer">
                  from {SOURCE[i.status]}
                </a>
              ) : (
                "estimate"
              )}
              )
            </li>
          ))}
        </ul>
      </details>
    </section>
  );
}

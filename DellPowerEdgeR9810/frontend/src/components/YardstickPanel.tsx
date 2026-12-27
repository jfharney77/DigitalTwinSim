import { useState } from "react";
import type { YardstickResponse } from "../types";

// What the one-socket zero is worth (TI-115). Every number is read from
// GET /api/yardstick; the sliders only pick a position in its grid.

const W = 520;
const H = 250;
const LEFT = 52;
const RIGHT = 20;
const TOP = 12;
const BOTTOM = 42;
const TICKS = [0, 25, 50, 75, 100];

const x = (percent: number) => LEFT + (percent / 100) * (W - LEFT - RIGHT);
const y = (percent: number) => H - BOTTOM - (percent / 100) * (H - TOP - BOTTOM);

export function YardstickPanel({ data }: { data: YardstickResponse }) {
  const [shared, setShared] = useState(data.defaultSharedPercent);
  const [migrated, setMigrated] = useState(data.defaultMigratedPercent);
  const s = data.sharedPercents.indexOf(shared);
  const m = data.migratedPercents.indexOf(migrated);
  const pinned = data.twoSocketPercent[0];
  const moved = data.twoSocketPercent[m];
  const one = data.oneSocketPercent[m];
  const line = (values: number[]) =>
    values.map((v, i) => `${x(data.sharedPercents[i])},${y(v)}`).join(" ");
  const series = [
    { id: "moved", label: `two sockets, ${migrated}% of threads moved`, values: moved },
    { id: "pinned", label: "two sockets, threads pinned", values: pinned },
    { id: "one", label: "one socket", values: one },
  ];
  const preset = data.presets.find((p) => p.sharedPercent === shared);
  return (
    <section className="an-card yardstick-panel">
      <h2>What the zero is worth depends on sharing</h2>
      <p className="yardstick-pinning">{data.pinning}</p>
      <div className="yardstick-presets" role="group" aria-label="Workload presets (estimates)">
        {data.presets.map((p) => (
          <button
            key={p.id}
            className={p.sharedPercent === shared ? "primary" : ""}
            aria-pressed={p.sharedPercent === shared}
            onClick={() => setShared(p.sharedPercent)}
          >
            {p.label}
          </button>
        ))}
      </div>
      <div className="mini">
        {preset ? preset.summary : "The presets are estimates of how much is shared."}
      </div>
      <label className="snc-slider">
        <span>{shared}% of accesses go to data all threads share</span>
        <input
          type="range"
          min={0}
          max={100}
          step={data.sharedPercents[1]}
          value={shared}
          onChange={(e) => setShared(Number(e.target.value))}
        />
      </label>
      <label className="snc-slider">
        <span>{migrated}% of threads moved away from their own memory</span>
        <input
          type="range"
          min={0}
          max={100}
          step={data.migratedPercents[1]}
          value={migrated}
          onChange={(e) => setMigrated(Number(e.target.value))}
        />
      </label>
      <div className="yardstick-readout" aria-live="polite">
        {series.map((r) => (
          <div className="stat" key={r.id} data-series={r.id}>
            <span>
              <i className={`yardstick-key yardstick-${r.id}`} aria-hidden="true" />
              {r.label}
            </span>
            <span>{r.values[s]}%</span>
          </div>
        ))}
      </div>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`Accesses that cross a socket against the shared fraction. At ${shared}% shared: ${series
          .map((r) => `${r.label} ${r.values[s]}%`)
          .join("; ")}.`}
      >
        {TICKS.map((t) => (
          <g key={t}>
            <text x={LEFT - 8} y={y(t) + 4} textAnchor="end">
              {t}%
            </text>
            <text x={x(t)} y={H - BOTTOM + 18} textAnchor="middle">
              {t}%
            </text>
          </g>
        ))}
        <text x={x(50)} y={H - 6} textAnchor="middle">
          shared fraction of accesses
        </text>
        <text transform={`translate(12 ${y(50)}) rotate(-90)`} textAnchor="middle">
          accesses that cross
        </text>
        {series.map((r) => (
          <g key={r.id} className={`yardstick-${r.id}`}>
            <polyline points={line(r.values)} />
            <circle cx={x(shared)} cy={y(r.values[s])} r={4} />
          </g>
        ))}
      </svg>
      <div className="mini">{data.note}</div>
    </section>
  );
}

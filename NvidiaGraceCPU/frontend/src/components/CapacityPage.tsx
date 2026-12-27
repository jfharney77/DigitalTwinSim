import { useEffect, useState } from "react";
import { fetchCapacity } from "../api";
import { useLevel } from "../level";
import type { Capacity } from "../types";

// The comparison node's two inputs. Each value is listed in frontend/static.json,
// so the hosted site has a snapshot for every choice.
const DIMM_GB = ["480", "960", "1920"];
const WATTS_PER_GB = ["0", "0.1", "0.2", "0.3"];

const fmt = (n: number, digits = 0) =>
  n.toLocaleString("en-US", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });

function fromHash(key: string): string | null {
  return window.location.hash.match(new RegExp(`[#&]${key}=([0-9.]+)`))?.[1] ?? null;
}

const pick = (key: string, allowed: string[], fallback: string) => {
  const v = fromHash(key);
  return v !== null && allowed.includes(v) ? v : fallback;
};

// Chart geometry, in viewBox units.
const W = 860;
const H = 360;
const LEFT = 52;
const RIGHT = 150;
const TOP = 24;
const BOTTOM = 40;

export function CapacityPage() {
  const level = useLevel();
  const [dimmGb, setDimmGb] = useState(() => pick("dimm", DIMM_GB, "960"));
  const [watts, setWatts] = useState(() => pick("w", WATTS_PER_GB, "0"));
  const [job, setJob] = useState(() => {
    const g = Number(fromHash("g") ?? 3);
    return g >= 0.5 && g <= 12 ? Math.round(g * 10) / 10 : 3;
  });
  const [data, setData] = useState<Capacity | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let stale = false;
    fetchCapacity(dimmGb, watts)
      .then((d) => {
        if (!stale) {
          setData(d);
          setError(null);
        }
      })
      .catch((e) => !stale && setError(String(e)));
    return () => {
      stale = true;
    };
  }, [dimmGb, watts, level]);

  useEffect(() => {
    window.history.replaceState(null, "", `#capacity&g=${job}&dimm=${dimmGb}&w=${watts}`);
  }, [job, dimmGb, watts]);

  if (!data) {
    return (
      <div className="capplan-page capacity-page">
        {error && <div className="mini an-error">{error}</div>}
      </div>
    );
  }

  const gMin = data.rows[0].gbPerCore;
  const gMax = data.rows[data.rows.length - 1].gbPerCore;
  const top = 5000;
  const x = (g: number) => LEFT + ((g - gMin) / (gMax - gMin)) * (W - LEFT - RIGHT);
  const y = (c: number) => TOP + (1 - c / top) * (H - TOP - BOTTOM);
  const series = [
    ...data.options.map((o, i) => ({
      key: String(o.gb),
      name: `Grace ${o.gb} GB`,
      values: data.rows.map((r) => r.grace[i]),
    })),
    {
      key: "dimm",
      name: `DIMM ${fmt(data.dimm.gb)} GB`,
      values: data.rows.map((r) => r.dimm),
    },
  ];
  const path = (values: number[]) =>
    values
      .map((v, i) => `${i ? "L" : "M"}${x(data.rows[i].gbPerCore).toFixed(1)} ${y(v).toFixed(1)}`)
      .join(" ");
  // End labels, pushed apart where two lines finish close together.
  const labels = series
    .map((s) => ({ ...s, at: y(s.values[s.values.length - 1]) }))
    .sort((a, b) => a.at - b.at);
  labels.forEach((l, i) => {
    if (i && l.at - labels[i - 1].at < 15) l.at = labels[i - 1].at + 15;
  });
  const now = data.rows.find((r) => Math.abs(r.gbPerCore - job) < 0.05) ?? data.rows[0];
  const main = data.options.find((o) => o.gb === data.defaultGb)!;
  const cross = main.crossoverGbPerCore;

  const hover = (e: React.MouseEvent<SVGSVGElement>) => {
    const box = e.currentTarget.getBoundingClientRect();
    const px = ((e.clientX - box.left) / box.width) * W;
    const g = gMin + ((px - LEFT) / (W - LEFT - RIGHT)) * (gMax - gMin);
    setJob(Math.round(Math.min(gMax, Math.max(gMin, g)) * 10) / 10);
  };

  return (
    <div className="capplan-page capacity-page">
      <h2>{data.title}</h2>
      <p>{data.intro}</p>
      <label className="capacity-slider">
        Your job needs <strong>{job.toFixed(1)} GB a core</strong>
        <input
          type="range"
          min={gMin}
          max={gMax}
          step={0.1}
          value={job}
          aria-label="GB of memory each core of your job needs"
          onChange={(e) => setJob(Number(e.target.value))}
        />
      </label>
      <fieldset className="capplan-switch">
        <legend>Memory fitted to each DIMM node</legend>
        {DIMM_GB.map((v) => (
          <button
            key={v}
            aria-pressed={dimmGb === v}
            className={dimmGb === v ? "active" : ""}
            onClick={() => setDimmGb(v)}
          >
            {fmt(Number(v))} GB
          </button>
        ))}
      </fieldset>
      <label className="capacity-slider">
        Watts for each DIMM GB added above 480 (estimate): <strong>{watts} W</strong>
        <input
          type="range"
          min={0}
          max={WATTS_PER_GB.length - 1}
          step={1}
          value={WATTS_PER_GB.indexOf(watts)}
          aria-valuetext={`${watts} watts per added GB`}
          onChange={(e) => setWatts(WATTS_PER_GB[Number(e.target.value)])}
        />
      </label>
      {error && <div className="mini an-error">{error}</div>}

      <p className="capplan-verdict">{data.verdict}</p>
      <p className="capacity-now">
        At {job.toFixed(1)} GB a core, usable cores:{" "}
        {data.options.map((o, i) => `Grace ${o.gb} GB ${fmt(now.grace[i])}`).join(", ")}, DIMM
        rack {fmt(now.dimm)}.
      </p>

      <div className="capacity-legend">
        {series.map((s) => (
          <span key={s.key}>
            <i style={{ background: `var(--cap-${s.key})` }} />
            {s.name}
          </span>
        ))}
      </div>
      <svg
        className="capacity-chart"
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`Usable cores in the rack against GB per core. ${data.verdict}`}
        onMouseMove={(e) => e.buttons === 1 && hover(e)}
        onClick={hover}
      >
        {[0, 1000, 2000, 3000, 4000, 5000].map((c) => (
          <g key={c}>
            <line className="grid" x1={LEFT} x2={W - RIGHT} y1={y(c)} y2={y(c)} />
            <text x={LEFT - 8} y={y(c) + 4} textAnchor="end">
              {fmt(c)}
            </text>
          </g>
        ))}
        {[1, 2, 4, 6, 8, 10, 12].map((g) => (
          <text key={g} x={x(g)} y={H - BOTTOM + 18} textAnchor="middle">
            {g}
          </text>
        ))}
        <text x={(LEFT + W - RIGHT) / 2} y={H - 6} textAnchor="middle">
          GB of memory the job needs per core
        </text>
        <text x={4} y={12}>
          Usable cores in the rack
        </text>
        {series.map((s) => (
          <path
            key={s.key}
            className="series"
            d={path(s.values)}
            stroke={`var(--cap-${s.key})`}
            strokeDasharray={s.key === "dimm" ? "7 4" : undefined}
          >
            <title>{s.name}</title>
          </path>
        ))}
        {cross !== null && cross <= gMax && (
          <g>
            <line
              x1={x(cross)}
              x2={x(cross)}
              y1={TOP}
              y2={H - BOTTOM}
              stroke="var(--dell-text)"
              strokeDasharray="2 3"
            />
            <text className="ink" x={x(cross) + 6} y={TOP + 10}>
              {data.defaultGb} GB falls behind above {cross.toFixed(2)}
            </text>
          </g>
        )}
        <line x1={x(job)} x2={x(job)} y1={TOP} y2={H - BOTTOM} stroke="var(--dell-muted)" />
        {series.map((s) => (
          <circle
            key={s.key}
            cx={x(job)}
            cy={y(s.values[data.rows.indexOf(now)])}
            r={4}
            fill={`var(--cap-${s.key})`}
            stroke="var(--dell-surface)"
            strokeWidth={2}
          />
        ))}
        {labels.map((l) => (
          <text key={l.key} className="ink" x={W - RIGHT + 8} y={l.at + 4}>
            {l.name}
          </text>
        ))}
      </svg>

      <div className="capplan-scroll">
        <table>
          <thead>
            <tr>
              <th>Rack</th>
              <th>Nodes</th>
              <th>Cores at most</th>
              <th>Every core usable up to, GB a core</th>
              <th>Falls behind the DIMM rack above, GB a core</th>
              <th>Listed bandwidth, GB/s</th>
            </tr>
          </thead>
          <tbody>
            {data.options.map((o) => (
              <tr key={o.gb}>
                <td>Grace {o.gb} GB</td>
                <td>{o.nodes}</td>
                <td>{fmt(o.coresAtMost)}</td>
                <td>{o.fullUpTo.toFixed(2)}</td>
                <td>{o.crossoverGbPerCore === null ? "never" : o.crossoverGbPerCore.toFixed(2)}</td>
                <td>up to {fmt(o.bandwidthGbps)}</td>
              </tr>
            ))}
            <tr>
              <td>
                DIMM {fmt(data.dimm.gb)} GB, {fmt(data.dimm.nodeWatts)} W a node
              </td>
              <td>{data.dimm.nodes}</td>
              <td>{fmt(data.dimm.coresAtMost)}</td>
              <td>{data.dimm.fullUpTo.toFixed(2)}</td>
              <td></td>
              <td></td>
            </tr>
          </tbody>
        </table>
      </div>
      <p>{data.roundingNote}</p>
      <p>{data.bandwidthNote}</p>
      <h3>Estimates behind these numbers</h3>
      <ul>
        {data.estimates.map((e) => (
          <li key={e}>{e}</li>
        ))}
      </ul>
    </div>
  );
}

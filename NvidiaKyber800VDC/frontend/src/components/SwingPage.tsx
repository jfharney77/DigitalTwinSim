import { useEffect, useState } from "react";
import { DEFAULT_SWING_PRESET, fetchSwing } from "../api";
import { useLevel } from "../level";
import type { SwingLayer, SwingResponse, SwingSample } from "../types";

// The power swing on the 800 V bus (DCI-043). One load shape, in periodic
// steady state, through three storage layers and the grid. Every number on
// this page is a field of GET /api/swing (backend app/swing_presets.py); the
// page only formats and draws them. The charts stay dark like the map.

function presetFromHash(): string {
  const m = window.location.hash.match(/^#swing\/([a-z0-9-]+)$/i);
  return m ? m[1] : DEFAULT_SWING_PRESET;
}

const fmtW = (w: number): string => {
  const a = Math.abs(w);
  if (a >= 1e6) return `${(w / 1e6).toFixed(2)} MW`;
  if (a >= 1e3) return `${(w / 1e3).toFixed(1)} kW`;
  return `${w.toFixed(0)} W`;
};

const fmtJ = (j: number): string => {
  const a = Math.abs(j);
  const wh = j / 3600;
  const whText =
    Math.abs(wh) >= 1000 ? `${(wh / 1000).toFixed(1)} kWh` : `${wh.toFixed(wh < 10 ? 1 : 0)} Wh`;
  if (a >= 1e6) return `${(j / 1e6).toFixed(2)} MJ (${whText})`;
  if (a >= 1e3) return `${(j / 1e3).toFixed(1)} kJ (${whText})`;
  return `${j.toFixed(0)} J`;
};

const fmtS = (s: number): string =>
  s < 1 ? `${(s * 1000).toFixed(0)} ms` : `${s.toFixed(s < 10 ? 1 : 0)} s`;

const fmtCount = (n: number): string =>
  n >= 1e6 ? `${(n / 1e6).toFixed(1)} million` : Math.round(n).toLocaleString("en-US");

// Series colours: the diagram tokens, which stay dark in both themes.
const SERIES = {
  load: "var(--txt)",
  grid: "var(--accent)",
  capacitor: "var(--map-focus)",
  supercapacitor: "var(--code-txt)",
  battery: "var(--core-hot)",
  volts: "var(--map-focus)",
} as const;

interface Series {
  key: string;
  label: string;
  color: string;
  value: (s: SwingSample) => number;
  dashed?: boolean;
}

const W = 600;
const H = 170;
const PAD_L = 62;
const PAD_R = 10;
const PAD_T = 10;
const PAD_B = 22;

function LineChart({
  className,
  title,
  samples,
  tMax,
  series,
  yMin,
  yMax,
  yFmt,
  guides = [],
}: {
  className: string;
  title: string;
  samples: SwingSample[];
  tMax: number;
  series: Series[];
  yMin: number;
  yMax: number;
  yFmt: (v: number) => string;
  guides?: { value: number; label: string }[];
}) {
  const span = yMax - yMin || 1;
  const x = (t: number) => PAD_L + ((W - PAD_L - PAD_R) * t) / tMax;
  const y = (v: number) => PAD_T + ((H - PAD_T - PAD_B) * (yMax - v)) / span;
  const ticks = [yMin, (yMin + yMax) / 2, yMax];
  const tTicks = [0, tMax / 4, tMax / 2, (3 * tMax) / 4, tMax];
  return (
    <figure className={`swing-chart ${className}`}>
      <figcaption className="swing-chart-title">{title}</figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={title}>
        <rect x={0.5} y={0.5} width={W - 1} height={H - 1} rx={4} fill="var(--die)" stroke="var(--line)" />
        {ticks.map((v) => (
          <g key={v}>
            <line x1={PAD_L} x2={W - PAD_R} y1={y(v)} y2={y(v)} stroke="var(--line)" strokeWidth={1} />
            <text x={PAD_L - 6} y={y(v) + 3.5} textAnchor="end" fontSize={10} fill="var(--txt-dim)">
              {yFmt(v)}
            </text>
          </g>
        ))}
        {guides.map((g) => (
          <g key={g.label}>
            <line
              x1={PAD_L} x2={W - PAD_R} y1={y(g.value)} y2={y(g.value)}
              stroke="var(--txt-dim)" strokeWidth={1} strokeDasharray="4 3"
            />
            <text x={W - PAD_R - 4} y={y(g.value) - 4} textAnchor="end" fontSize={10} fill="var(--txt-dim)">
              {g.label}
            </text>
          </g>
        ))}
        {tTicks.map((t) => (
          <text key={t} x={x(t)} y={H - 6} textAnchor="middle" fontSize={10} fill="var(--txt-dim)">
            {fmtS(t)}
          </text>
        ))}
        {series.map((s) => (
          <polyline
            key={s.key}
            className={`swing-line swing-line-${s.key}`}
            fill="none"
            stroke={s.color}
            strokeWidth={s.key === "load" ? 1.2 : 1.8}
            strokeDasharray={s.dashed ? "5 3" : undefined}
            strokeLinejoin="round"
            points={samples.map((p) => `${x(p.t).toFixed(1)},${y(s.value(p)).toFixed(1)}`).join(" ")}
          />
        ))}
      </svg>
      <ul className="swing-key">
        {series.map((s) => (
          <li key={s.key}>
            <span
              className={s.dashed ? "swing-swatch dashed" : "swing-swatch"}
              style={{ ["--swatch" as string]: s.color }}
              aria-hidden="true"
            />
            {s.label}
          </li>
        ))}
      </ul>
    </figure>
  );
}

function sizing(l: SwingLayer, years: number): string[] {
  if (l.kind === "capacitor") {
    return [
      `${l.farads?.toFixed(3)} F at the bus holds this swing inside the window`,
      `${l.suppliesIfUsable} supplies if all 1,200 J of each is usable, ${l.suppliesIfTotal} if 1,200 J is what each stores when full`,
    ];
  }
  const rows = [
    `${fmtCount(l.cyclesPerYear ?? 0)} cycles a year`,
    `for energy: ${fmtJ(l.ratedForEnergyJoules ?? 0)} (swing over a ${((l.depthLimit ?? 0) * 100).toFixed(0)}% usable share)`,
    `for ${years} years of life, k = ${l.lifeK}: ${fmtJ(l.ratedForLifeJoules ?? 0)}`,
    `for ${years} years of life, k = ${l.lifeKAlt}: ${fmtJ(l.ratedForLifeAltJoules ?? 0)}`,
    `rated: ${fmtJ(l.ratedJoules ?? 0)}, set by ${l.binding}`,
    `peak power over rated energy: ${l.impliedCRate?.toFixed(1)}C`,
  ];
  return rows;
}

export function SwingPage() {
  const level = useLevel();
  const [preset, setPreset] = useState<string>(presetFromHash);
  const [data, setData] = useState<SwingResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    fetchSwing(preset)
      .then((d) => {
        if (live) {
          setData(d);
          setError(null);
        }
      })
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [preset, level]);

  const choose = (id: string) => {
    setPreset(id);
    const want = id === DEFAULT_SWING_PRESET ? "#swing" : `#swing/${id}`;
    if (window.location.hash !== want) window.history.replaceState(null, "", want);
  };

  if (error) return <div className="an-error">Could not load the power swing: {error}</div>;
  if (!data) return <div className="swing-page mini">Loading the power swing…</div>;

  const d = data;
  const tMax = d.periodSeconds * d.periodsShown;
  const pMax = d.pHiWatts;
  const layerPeak = Math.max(...d.layers.map((l) => l.peakWatts));

  return (
    <div className="swing-page">
      <div className="an-hero">
        <h2>{d.introTitle}</h2>
        <p>{d.intro}</p>
      </div>

      <div className="swing-presets" role="group" aria-label="Load shape">
        {d.presets.map((p) => (
          <button
            key={p.id}
            className={p.id === d.preset.id ? "active" : ""}
            aria-pressed={p.id === d.preset.id}
            onClick={() => choose(p.id)}
          >
            {p.name}
          </button>
        ))}
      </div>
      <p className="swing-summary">{d.preset.summary}</p>

      <div className="swing-stats">
        <div className="stat">
          <span>the load swings</span>
          <span>{fmtW(d.loadPpWatts)}</span>
        </div>
        <div className="stat">
          <span>the grid still sees</span>
          <span className="swing-grid-pp">{fmtW(d.gridPpWatts)}</span>
        </div>
        <div className="stat">
          <span>all storage swings</span>
          <span>{fmtJ(d.totalSwingJoules)}</span>
        </div>
        <div className="stat">
          <span>to hide it all</span>
          <span>{fmtJ(d.fullSwingJoules)}</span>
        </div>
      </div>
      <p className="mini swing-identity">
        Storage energy is the time constant times the ripple it leaves:{" "}
        {fmtS(d.gridTauSeconds)} × {fmtW(d.gridPpWatts)} = {fmtJ(d.totalSwingJoules)}. Hiding the
        swing completely, with the grid drawing only the mean of{" "}
        {fmtW(d.meanWatts)}, would take {fmtJ(d.fullSwingJoules)}.
      </p>

      <div className="swing-charts">
        <LineChart
          className="swing-chart-power"
          title={`Load and grid over ${fmtS(tMax)}`}
          samples={d.samples}
          tMax={tMax}
          yMin={0}
          yMax={pMax}
          yFmt={fmtW}
          series={[
            { key: "load", label: "load at the rack", color: SERIES.load, value: (s) => s.loadWatts },
            { key: "grid", label: `grid, behind a ${fmtS(d.gridTauSeconds)} filter`, color: SERIES.grid, value: (s) => s.gridWatts },
          ]}
        />
        <LineChart
          className="swing-chart-layers"
          title="What each layer supplies (above zero) or absorbs (below)"
          samples={d.samples}
          tMax={tMax}
          yMin={-layerPeak}
          yMax={layerPeak}
          yFmt={fmtW}
          series={[
            { key: "capacitor", label: "capacitors", color: SERIES.capacitor, value: (s) => s.capacitorWatts },
            { key: "supercapacitor", label: "supercapacitors", color: SERIES.supercapacitor, value: (s) => s.supercapacitorWatts },
            { key: "battery", label: "batteries", color: SERIES.battery, value: (s) => s.batteryWatts, dashed: true },
          ]}
        />
        <LineChart
          className="swing-chart-volts"
          title="Bus voltage, set by the capacitor layer alone"
          samples={d.samples}
          tMax={tMax}
          yMin={d.vMin - (d.vMax - d.vMin) * 0.1}
          yMax={d.vMax + (d.vMax - d.vMin) * 0.1}
          yFmt={(v) => `${v.toFixed(0)} V`}
          guides={[
            { value: d.vMax, label: `${d.vMax.toFixed(0)} V` },
            { value: d.vMin, label: `${d.vMin.toFixed(0)} V` },
          ]}
          series={[{ key: "volts", label: "bus voltage", color: SERIES.volts, value: (s) => s.busVolts }]}
        />
      </div>

      <h3>The three layers</h3>
      <div className="swing-layers">
        {d.layers.map((l) => (
          <section key={l.kind} className={`an-panel swing-layer swing-layer-${l.kind}`}>
            <h4>{l.label}</h4>
            <div className="mini">
              {l.band} (NVIDIA's band) · time constant {fmtS(l.tauSeconds)} (the twin's)
            </div>
            <div className="stat">
              <span>energy swing</span>
              <span>{fmtJ(l.swingJoules)}</span>
            </div>
            <div className="stat">
              <span>peak power</span>
              <span>{fmtW(l.peakWatts)}</span>
            </div>
            <ul className="swing-sizing">
              {sizing(l, d.designYears).map((row) => (
                <li key={row}>{row}</li>
              ))}
            </ul>
            <p className="mini">{l.note}</p>
          </section>
        ))}
      </div>

      <div className="swing-tables">
        <figure>
          <figcaption className="swing-chart-title">One store behind one filter</figcaption>
          <table className="cmp swing-tau-table">
            <thead>
              <tr>
                <th>time constant</th>
                <th>grid still sees</th>
                <th>storage swings</th>
              </tr>
            </thead>
            <tbody>
              {d.tauTable.map((r) => (
                <tr key={r.tauSeconds}>
                  <td>{fmtS(r.tauSeconds)}</td>
                  <td>{fmtW(r.gridPpWatts)}</td>
                  <td>{fmtJ(r.storageSwingJoules)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </figure>
        <figure>
          <figcaption className="swing-chart-title">The load's lowest harmonics, and what reaches the grid</figcaption>
          <table className="cmp swing-harmonics">
            <thead>
              <tr>
                <th>frequency</th>
                <th>in the load</th>
                <th>at the grid</th>
              </tr>
            </thead>
            <tbody>
              {d.harmonics.map((h) => (
                <tr key={h.n}>
                  <td>{h.hertz < 0.1 ? `${(h.hertz * 1000).toFixed(1)} mHz` : `${h.hertz.toFixed(2)} Hz`}</td>
                  <td>{fmtW(h.loadWatts)}</td>
                  <td>{fmtW(h.gridWatts)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </figure>
      </div>

      <h3>Whose numbers these are</h3>
      <div className="swing-provenance">
        {d.provenance.map((p) => (
          <section key={p.basis} className={`an-panel swing-basis swing-basis-${p.basis}`}>
            <h4>{p.title}</h4>
            <p className="mini">{p.text}</p>
          </section>
        ))}
      </div>

      <h3>What the model leaves out</h3>
      <ul className="swing-limits mini">
        {d.limits.map((l) => (
          <li key={l}>{l}</li>
        ))}
      </ul>
    </div>
  );
}

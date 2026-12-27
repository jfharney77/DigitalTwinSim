import { useEffect, useMemo, useState } from "react";
import { fetchResiliency } from "../api";
import { useLevel } from "../level";
import {
  RATIO_MAX,
  RATIO_MIN,
  curve,
  evaluate,
  fitX,
  ratioY,
  verdictLine,
} from "../availability";
import type { ChartBox, Rates } from "../availability";
import type { ResiliencyResponse } from "../types";

// DCI-130: NVIDIA's ten-times resiliency claim held against a stated model.
// The rates and the part counts come from GET /api/resiliency; the model is
// recomputed here as a slider moves (src/availability.ts, the same closed
// forms as backend/app/availability.py). Every rate is an estimate.

// The chart's colours, read against its own #0d1420 panel like the map's.
const PANEL = "#0d1420";
const GRID = "#2a3442";
const NOTE = "#a4a9af";
const CURVE = "#87e8a2";
const PARITY = "#e0bf5a";
const TEN = "#a99bff";
const POINT = "#ffffff";

const W = 600;
const H = 268;
const BOX: ChartBox = { x: 58, y: 18, w: 520, h: 196 };
const Y_TICKS = [0.1, 1, 10, 30];

const f2 = (x: number) => x.toFixed(2);
const fit1 = (x: number | null) => (x === null ? "not reached" : `${x.toFixed(1)} FIT`);

function show(value: number, unit: string): string {
  const n = Number.isInteger(value) ? value.toLocaleString("en-US") : String(value);
  return `${n} ${unit.startsWith("FIT") ? "FIT" : unit}`;
}

interface Preset {
  label: string;
  change: Partial<Rates>;
}

const PRESETS: Preset[] = [
  { label: "Default estimates", change: {} },
  { label: "Pluggable electronics at 1,000 FIT", change: { module_fit: 1000 } },
  { label: "Engines at 10 FIT", change: { engine_fit: 10 } },
  { label: "Engine fault fixed in 24 h", change: { engine_fit: 10, osa_dark_hours: 24 } },
];

export function ResiliencyPanel() {
  const [data, setData] = useState<ResiliencyResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [rates, setRates] = useState<Rates | null>(null);
  const level = useLevel();

  useEffect(() => {
    fetchResiliency()
      .then((d) => {
        setData(d);
        // A level change brings new prose and the same numbers: keep the
        // reader's slider positions.
        setRates(
          (cur) =>
            cur ?? (Object.fromEntries(d.rates.map((r) => [r.id, r.value])) as unknown as Rates),
        );
      })
      .catch((e) => setError(String(e)));
  }, [level]);

  const defaults = useMemo(
    () =>
      data
        ? (Object.fromEntries(data.rates.map((r) => [r.id, r.value])) as unknown as Rates)
        : null,
    [data],
  );
  const units = useMemo(
    () => (data ? { hoursPerYear: data.hoursPerYear, fitHours: data.fitHours } : null),
    [data],
  );
  const res = useMemo(
    () => (data && rates && units ? evaluate(data.counts, rates, units) : null),
    [data, rates, units],
  );

  if (error) return <div className="an-card mini an-error">{error}</div>;
  if (!data || !rates || !units || !res || !defaults) return null;

  const engine = data.rates.find((r) => r.id === "engine_fit")!;
  const maxFit = engine.max;
  const path = curve(BOX, data.counts, rates, units, maxFit);
  const parity = res.engineFitForParity;
  const tenX = res.engineFitForTenX;
  const sliders = data.rates.filter((r) => r.slider);
  const fixed = data.rates.filter((r) => !r.slider);
  const pointX = fitX(BOX, rates.engine_fit, maxFit);
  const pointY = ratioY(BOX, res.ratio);
  const ratioText = `${res.ratio >= 100 ? res.ratio.toFixed(0) : f2(res.ratio)}×`;
  const chartSummary =
    `Ratio of port-hours lost, pluggable over co-packaged, against the optical engine's ` +
    `failure rate from 0 to ${maxFit} FIT. ${verdictLine(res)} ` +
    `The builds are level at ${fit1(parity)} per engine.`;

  return (
    <div className="an-card resiliency-panel">
      <h3>{data.title}</h3>
      <p className="uc-para">{data.summary}</p>
      <p className="mini resiliency-basis">
        Illustrative. Every failure rate and repair time below is an estimate,
        not a measurement, and every result depends on them.
      </p>

      <div className="resiliency-readout">
        <div className="stat">
          <span>pluggable, port-hours lost a year</span>
          <span className="resiliency-pluggable">{f2(res.pluggable)}</span>
        </div>
        <div className="stat">
          <span>co-packaged, laser modules</span>
          <span className="resiliency-faceplate">{f2(res.cpoFaceplate)}</span>
        </div>
        <div className="stat">
          <span>co-packaged, optical engines</span>
          <span>{f2(res.cpoEngines)}</span>
        </div>
        <div className="stat">
          <span>pluggable over co-packaged</span>
          <span className="resiliency-ratio">{ratioText}</span>
        </div>
        <div className="stat">
          <span>with engines that never fail</span>
          <span>{f2(res.ceilingRatio)}×</span>
        </div>
        <div className="stat">
          <span>builds level at</span>
          <span className="resiliency-parity">
            {parity === null ? "never: pluggable loses less" : `${fit1(parity)} per engine`}
          </span>
        </div>
        <div className="stat">
          <span>ten times needs engines at or under</span>
          <span className="resiliency-tenx">
            {tenX === null ? "not reached" : `${f2(tenX)} FIT`}
          </span>
        </div>
        <div className="stat">
          <span>counting failures, not port-hours</span>
          <span>{f2(res.incidentRatio)}×</span>
        </div>
      </div>
      <p className="resiliency-line">{verdictLine(res)}</p>

      <svg
        className="resiliency-chart"
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={chartSummary}
      >
        <rect x={0.5} y={0.5} width={W - 1} height={H - 1} rx={6} fill={PANEL} />
        {Y_TICKS.map((t) => (
          <g key={t}>
            <rect x={BOX.x} y={ratioY(BOX, t) - 0.5} width={BOX.w} height={1} fill={GRID} />
            <text x={BOX.x - 8} y={ratioY(BOX, t) + 4} textAnchor="end" fontSize={12} fill={NOTE}>
              {t}×
            </text>
          </g>
        ))}
        {[0, 0.25, 0.5, 0.75, 1].map((f) => (
          <text
            key={f}
            x={BOX.x + BOX.w * f}
            y={BOX.y + BOX.h + 18}
            textAnchor="middle"
            fontSize={12}
            fill={NOTE}
          >
            {maxFit * f}
          </text>
        ))}
        <text x={BOX.x + BOX.w / 2} y={H - 10} textAnchor="middle" fontSize={12} fill={NOTE}>
          optical engine failure rate, FIT (unpublished)
        </text>
        <rect
          className="resiliency-ten-line"
          x={BOX.x}
          y={ratioY(BOX, 10) - 1}
          width={BOX.w}
          height={2}
          fill={TEN}
        />
        <text x={BOX.x + BOX.w - 6} y={ratioY(BOX, 10) - 7} textAnchor="end" fontSize={12} fill={TEN}>
          ten times, the claim
        </text>
        <rect
          className="resiliency-parity-line"
          x={BOX.x}
          y={ratioY(BOX, 1) - 1}
          width={BOX.w}
          height={2}
          fill={PARITY}
        />
        <text x={BOX.x + BOX.w - 6} y={ratioY(BOX, 1) + 16} textAnchor="end" fontSize={12} fill={PARITY}>
          level with pluggable
        </text>
        {parity !== null && parity <= maxFit && (
          <g className="resiliency-parity-mark">
            <rect
              x={fitX(BOX, parity, maxFit) - 0.75}
              y={ratioY(BOX, 1)}
              width={1.5}
              height={BOX.y + BOX.h - ratioY(BOX, 1)}
              fill={PARITY}
            />
            <text
              x={fitX(BOX, parity, maxFit) + 6}
              y={BOX.y + BOX.h - 8}
              fontSize={12}
              fill={PARITY}
            >
              {parity.toFixed(1)} FIT
            </text>
          </g>
        )}
        {tenX !== null && tenX <= maxFit && (
          <rect
            className="resiliency-tenx-mark"
            x={fitX(BOX, tenX, maxFit) - 0.75}
            y={ratioY(BOX, 10)}
            width={1.5}
            height={BOX.y + BOX.h - ratioY(BOX, 10)}
            fill={TEN}
          />
        )}
        <path className="resiliency-curve" d={path} fill="none" stroke={CURVE} strokeWidth={2.5} />
        <circle cx={pointX} cy={pointY} r={5} fill={POINT} stroke={PANEL} strokeWidth={1.5} />
        <text
          x={Math.min(pointX + 10, BOX.x + BOX.w - 60)}
          y={Math.max(pointY - 10, BOX.y + 12)}
          fontSize={13}
          fontWeight={600}
          fill={POINT}
        >
          {ratioText}
        </text>
      </svg>
      <p className="mini">
        The curve is the ratio at the rates set below, for every engine rate
        from 0 to {maxFit} FIT. The vertical scale is logarithmic, from{" "}
        {RATIO_MIN}× to {RATIO_MAX}×. Above the lower line the co-packaged
        switch loses fewer port-hours than the pluggable one; the claim is the
        upper line.
      </p>

      <div className="resiliency-sliders">
        {sliders.map((r) => (
          <label className="field" key={r.id} title={r.basis}>
            <span className="resiliency-slider-head">
              <span>{r.label}</span>
              <span className="resiliency-slider-value">
                {show(rates[r.id as keyof Rates], r.unit)}
              </span>
            </span>
            <input
              type="range"
              min={r.min}
              max={r.max}
              step={r.step}
              value={rates[r.id as keyof Rates]}
              aria-label={`${r.label}, ${r.unit}, an estimate`}
              onChange={(e) => setRates({ ...rates, [r.id]: Number(e.target.value) })}
            />
            <span className="mini">{r.basis}</span>
          </label>
        ))}
      </div>
      <div className="btnrow resiliency-presets">
        {PRESETS.map((p) => (
          <button key={p.label} onClick={() => setRates({ ...defaults, ...p.change })}>
            {p.label}
          </button>
        ))}
      </div>

      <h3>Held fixed</h3>
      <table className="resiliency-table">
        <tbody>
          {fixed.map((r) => (
            <tr key={r.id}>
              <td>{r.label}</td>
              <td className="resiliency-num">{show(r.value, r.unit)}</td>
              <td className="uc-why">{r.basis}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <h3>At the default estimates</h3>
      <p className="uc-para resiliency-verdict">{data.verdict}</p>
      <table className="resiliency-table resiliency-breakeven">
        <thead>
          <tr>
            <th>Pluggable electronics</th>
            <th>Ports dark before the swap</th>
            <th>Best ratio</th>
            <th>Level at</th>
            <th>Ten times at or under</th>
          </tr>
        </thead>
        <tbody>
          {data.table.map((row) => (
            <tr key={`${row.moduleFit}-${row.osaDarkHours}`}>
              <td className="resiliency-num">{row.moduleFit.toLocaleString("en-US")} FIT</td>
              <td className="resiliency-num">{row.osaDarkHours} h</td>
              <td className="resiliency-num">{f2(row.ceilingRatio)}×</td>
              <td className="resiliency-num">{fit1(row.engineFitForParity)}</td>
              <td className="resiliency-num">
                {row.engineFitForTenX === null
                  ? "not reached"
                  : `${f2(row.engineFitForTenX)} FIT`}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">
        Engine rates, per engine. Each row changes two estimates and keeps the
        rest at their defaults.
      </p>

      <h3>What the model assumes</h3>
      <ul className="resiliency-list">
        {data.assumptions.map((a) => (
          <li key={a}>{a}</li>
        ))}
      </ul>

      <h3>What was read, and why none of it is a rate</h3>
      <ul className="resiliency-list resiliency-sources">
        {data.sources.map((s) => (
          <li key={s.url}>
            <a href={s.url} target="_blank" rel="noreferrer">
              {s.label}
            </a>
            . {s.says} {s.isNot}
          </li>
        ))}
      </ul>
    </div>
  );
}

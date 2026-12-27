import { useEffect, useState } from "react";
import { fetchSupply } from "../api";
import { useLevel } from "../level";
import {
  H, IH, IW, PAD, W, X_MAX, X_MIN, describe, inRange, lineLabels, linePath, offChart, one,
  plateSentence, x, y,
} from "../supplyChart";
import type { SupplyResponse } from "../types";

// How warm the coolant can be (backend/app/supply.py): the clock a GPU keeps
// against the supply temperature, with the leakage loop closed. Every number
// comes from the backend, and every input but the 1,000 W is an estimate.

const LAYOUTS = ["parallel", "series", "series-low-flow"] as const;
const X_TICKS = [20, 25, 30, 35, 40, 45, 50, 55, 60, 65];
const Y_TICKS = [0.5, 0.6, 0.7, 0.8, 0.9, 1];

export function SupplyPanel() {
  const level = useLevel();
  const [supplyC, setSupplyC] = useState(40);
  const [foul, setFoul] = useState(1);
  const [layout, setLayout] = useState<string>("parallel");
  const [cap, setCap] = useState(false);
  const [data, setData] = useState<SupplyResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    fetchSupply(supplyC, foul, layout, cap)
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
  }, [level, supplyC, foul, layout, cap]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;

  const { limits, plates, curve } = data;
  const last = plates[plates.length - 1];
  const paired = plates.length > 1 || data.layout !== "parallel";
  const labels = lineLabels(limits.fullClockLimitC, limits.runawaySupplyC);
  const off = [
    offChart("The full-clock limit", limits.fullClockLimitC),
    offChart("The runaway supply", limits.runawaySupplyC),
  ].filter((t): t is string => t !== null);
  const layoutLabel = (id: string) => data.layouts.find((l) => l.id === id)?.label ?? id;

  return (
    <section className="supply-panel" aria-label={data.title}>
      <h3>{data.title}</h3>
      <p>
        Full clocks hold up to {one(limits.fullClockLimitC)} °C supply in this model. Above{" "}
        {one(limits.runawaySupplyC)} °C there is no steady die temperature at full clock. Both figures are
        estimates: only the 1,000 W a GPU is Dell's.
      </p>

      <div className="supply-controls">
        <label>
          <span>Supply temperature: {supplyC} °C</span>
          <input
            type="range"
            min={X_MIN}
            max={X_MAX}
            step={1}
            value={supplyC}
            onChange={(e) => setSupplyC(Number(e.target.value))}
          />
        </label>
        <label>
          <span>
            Plate fouling: {foul === 1 ? "clean" : `${foul} times the clean convection resistance`}
          </span>
          <input
            type="range"
            min={1}
            max={3}
            step={0.25}
            value={foul}
            onChange={(e) => setFoul(Number(e.target.value))}
          />
        </label>
      </div>
      <div className="supply-buttons" role="group" aria-label="How the GPU plates are plumbed">
        {LAYOUTS.map((id) => (
          <button key={id} className={layout === id ? "primary" : ""} aria-pressed={layout === id} onClick={() => setLayout(id)}>
            {layoutLabel(id)}
          </button>
        ))}
      </div>
      <div className="supply-buttons" role="group" aria-label="Whether 1,000 W is a ceiling">
        <button className={!cap ? "primary" : ""} aria-pressed={!cap} onClick={() => setCap(false)}>
          1,000 W at a 65 °C die, more when hotter
        </button>
        <button className={cap ? "primary" : ""} aria-pressed={cap} onClick={() => setCap(true)}>
          1,000 W is a ceiling
        </button>
      </div>

      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={describe(data.supplyC, plates, limits.fullClockLimitC, limits.runawaySupplyC)}
      >
        {Y_TICKS.map((v) => (
          <g key={v}>
            <line x1={PAD.left} x2={PAD.left + IW} y1={y(v)} y2={y(v)} className="supply-grid" />
            <text x={PAD.left - 6} y={y(v) + 4} textAnchor="end" className="supply-tick">
              {Math.round(v * 100)} %
            </text>
          </g>
        ))}
        {X_TICKS.map((v) => (
          <text key={v} x={x(v)} y={PAD.top + IH + 16} textAnchor="middle" className="supply-tick">
            {v}
          </text>
        ))}
        <text x={PAD.left + IW / 2} y={PAD.top + IH + 32} textAnchor="middle" className="supply-tick">
          coolant supply, °C
        </text>
        {data.references.map((ref, i) =>
          inRange(ref.temperatureC) ? (
            <g key={ref.id}>
              <line
                x1={x(ref.temperatureC)}
                x2={x(ref.temperatureC)}
                y1={PAD.top + IH}
                y2={PAD.top + IH - 8}
                className="supply-ref"
              />
              <text
                x={x(ref.temperatureC) + (i === 0 ? -4 : 4)}
                y={H - 6}
                textAnchor={i === 0 ? "end" : "start"}
                className="supply-tick"
              >
                {ref.temperatureC} °C: {ref.basis}, another product
              </text>
            </g>
          ) : null,
        )}
        {labels.map((l) => (
          <g key={l.kind}>
            <line
              x1={l.x}
              x2={l.x}
              y1={PAD.top - (l.row === 0 ? 26 : 10)}
              y2={PAD.top + IH}
              className={l.kind === "limit" ? "supply-limit" : "supply-runaway"}
            />
            <text x={l.textX} y={PAD.top - (l.row === 0 ? 30 : 14)} textAnchor={l.anchor} className="supply-label">
              {l.text}
            </text>
          </g>
        ))}
        {paired && <path d={linePath(curve, (p) => p.firstClock)} className="supply-first" />}
        <path d={linePath(curve, (p) => p.clock)} className="supply-clock" />
        {inRange(data.supplyC) && <circle cx={x(data.supplyC)} cy={y(last.clock)} r={5} className="supply-now" />}
      </svg>
      <p className="mini supply-key">
        <span className="supply-key-clock">{paired ? "clock, second GPU on the path" : "clock, each GPU"}</span>
        {paired && <span className="supply-key-first">clock, first GPU on the path</span>}
        <span className="supply-key-limit">full-clock limit</span>
        <span className="supply-key-runaway">runaway supply at full clock</span>
      </p>

      <div className="supply-readout" aria-live="polite">
        {plates.map((p, i) => (
          <p key={i}>
            {plateSentence(p, plates.length === 1 ? "Each GPU" : i === 0 ? "First GPU on the path" : "Second GPU on the path")}
            {p.amplification !== null && ` Each extra watt counts ${p.amplification.toFixed(2)} times.`}
          </p>
        ))}
        {off.map((t) => (
          <p key={t}>{t}</p>
        ))}
      </div>

      {data.notes.map((n) => (
        <p className="mini" key={n.slice(0, 24)}>
          {n}
        </p>
      ))}

      <table className="share-table supply-table">
        <caption>What the answer rests on</caption>
        <thead>
          <tr>
            <th scope="col">Input</th>
            <th scope="col">Value</th>
            <th scope="col">From</th>
            <th scope="col">Note</th>
          </tr>
        </thead>
        <tbody>
          {data.constants.map((c) => (
            <tr key={c.id}>
              <th scope="row">{c.label}</th>
              <td>{c.value}</td>
              <td>{c.basis}</td>
              <td>{c.note}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <table className="share-table supply-table">
        <caption>One input changed at a time (estimates)</caption>
        <thead>
          <tr>
            <th scope="col">Change</th>
            <th scope="col">Full-clock limit</th>
            <th scope="col">Runaway supply</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">As set above</th>
            <td>{one(limits.fullClockLimitC)} °C</td>
            <td>{one(limits.runawaySupplyC)} °C</td>
          </tr>
          {data.sensitivity.map((r) => (
            <tr key={r.id}>
              <th scope="row">{r.label}</th>
              <td>{one(r.fullClockLimitC)} °C</td>
              <td>{one(r.runawaySupplyC)} °C</td>
            </tr>
          ))}
        </tbody>
      </table>

      <table className="share-table supply-table">
        <caption>Fouling and plumbing (estimates)</caption>
        <thead>
          <tr>
            <th scope="col">Case</th>
            <th scope="col">Full-clock limit</th>
            <th scope="col">Runaway supply</th>
          </tr>
        </thead>
        <tbody>
          {data.fouling.map((r) => (
            <tr key={r.foul}>
              <th scope="row">{r.foul === 1 ? "Clean plate" : `Fouled to ${r.foul} times`}</th>
              <td>{one(r.fullClockLimitC)} °C</td>
              <td>{one(r.runawaySupplyC)} °C</td>
            </tr>
          ))}
          {data.layouts.map((r) => (
            <tr key={r.id}>
              <th scope="row">
                {r.label} ({r.pathFlowLpm} L/min a path)
              </th>
              <td>{one(r.fullClockLimitC)} °C</td>
              <td>{one(r.runawaySupplyC)} °C</td>
            </tr>
          ))}
        </tbody>
      </table>
      {data.references.map((ref) => (
        <p className="mini" key={ref.id}>
          {ref.label}. {ref.note}
        </p>
      ))}
    </section>
  );
}

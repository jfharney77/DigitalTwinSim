import { useEffect, useRef, useState } from "react";
import { fetchLatency } from "../api";
import { fixedMs, frameWaitMs, km, networkMs, reachKm, stackRows, type LatencySettings } from "../latency";
import { useLevel } from "../level";
import type { LatencyResponse } from "../types";

// DCI-289: a key press split into work that costs the same anywhere and time
// in the fibre, so the network part reads as distance. Defaults, sources and
// prose come from GET /api/latency; the sliders redo the sum in ../latency.

const W = 640;
const H = 236;
const L = 12;
const R = 12;
const MS_MAX = 110;
const KM_MAX = 6000;
// Room for a label to the right of a mark at the far end of the km axis.
const KM_R = 170;
const BAR_Y = 40;
const BAR_H = 26;
const AXIS_Y = 178;

const ms = (v: number) => `${Number(v.toFixed(1))} ms`;

export function LatencyPanel() {
  const level = useLevel();
  const ref = useRef<HTMLElement>(null);
  const [data, setData] = useState<LatencyResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [distance, setDistance] = useState<number | null>(null);
  const [fps, setFps] = useState<number | null>(null);
  const [parts, setParts] = useState<number[] | null>(null);
  const [route, setRoute] = useState<number | null>(null);
  const [jitter, setJitter] = useState<number | null>(null);

  useEffect(() => {
    fetchLatency()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);

  // /#reach opens at this panel.
  useEffect(() => {
    if (!data) return;
    const go = () => {
      if (window.location.hash === "#reach") ref.current?.scrollIntoView();
    };
    go();
    window.addEventListener("hashchange", go);
    return () => window.removeEventListener("hashchange", go);
  }, [data]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;

  const s: LatencySettings = {
    partsMs: parts ?? data.parts.map((p) => p.ms),
    fps: fps ?? data.defaultFps,
    routeFactor: route ?? data.routeFactor,
    fibreMsPerKm: data.fibreMsPerKm,
  };
  const dKm = distance ?? data.defaultDistanceKm;
  const allowance = jitter ?? data.jitterMs;
  const fixed = fixedMs(s);
  const net = networkMs(dKm, s);
  const total = fixed + net;
  // The recorded figure is an average and takes no allowance.
  const budgets = data.budgets.map((b) => {
    const j = b.jitterMs === 0 ? 0 : allowance;
    return { ...b, jitter: j, reach: reachKm(b.ms, j, s) };
  });

  const xMs = (v: number) => L + (Math.min(v, MS_MAX) / MS_MAX) * (W - L - R);
  const xKm = (v: number) => L + (Math.min(v, KM_MAX) / KM_MAX) * (W - L - KM_R);
  const segments = [
    ...data.parts.map((p, i) => ({ id: p.id, label: p.label, v: s.partsMs[i] })),
    { id: "wait", label: "Wait for the next frame", v: frameWaitMs(s.fps) },
    { id: "fibre", label: "In the fibre, there and back", v: net },
  ];
  let at = 0;
  const bars = segments.map((g) => {
    const from = at;
    at += g.v;
    return { ...g, from, to: at };
  });
  const rows = stackRows(budgets.map((b) => xKm(b.reach)));
  const changed = parts !== null || route !== null || jitter !== null;

  return (
    <section className="reach-panel" ref={ref} aria-labelledby="reach-title">
      <h3 id="reach-title">Where can the desktop live?</h3>
      <p>{data.finding}</p>
      <div className="drops-controls">
        <label className="field">
          Distance on the map: {km(dKm)}
          <input
            type="range"
            aria-label="Distance to the desktop"
            min={0}
            max={KM_MAX}
            step={10}
            value={dKm}
            onChange={(e) => setDistance(Number(e.target.value))}
          />
        </label>
        <label className="field">
          Host frame rate
          <select value={s.fps} onChange={(e) => setFps(Number(e.target.value))}>
            {data.frameRates.map((f) => (
              <option key={f} value={f}>
                {f} frames a second
              </option>
            ))}
          </select>
        </label>
      </div>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`A key press at ${km(dKm)} takes ${ms(total)}: ${ms(fixed)} of fixed work and ${ms(net)} in the fibre. ${budgets
          .map((b) => `${b.ms} milliseconds reaches ${km(b.reach)}`)
          .join(", ")}.`}
      >
        <text className="drops-text reach-total" x={L} y={22}>
          {`Key press to changed pixel: ${ms(total)} (${ms(fixed)} fixed, ${ms(net)} fibre)`}
        </text>
        {bars.map((b, i) => (
          <rect
            key={b.id}
            className={`reach-seg reach-${b.id === "wait" || b.id === "fibre" ? b.id : `fixed reach-fixed-${i % 2}`}`}
            x={xMs(b.from)}
            y={BAR_Y}
            width={Math.max(0, xMs(b.to) - xMs(b.from) - 1)}
            height={BAR_H}
          >
            <title>{`${b.label}: ${ms(b.v)}`}</title>
          </rect>
        ))}
        {budgets.map((b) => (
          <g key={b.id}>
            <line className="drops-mark" x1={xMs(b.ms)} x2={xMs(b.ms)} y1={BAR_Y - 6} y2={BAR_Y + BAR_H + 6} />
            <text className="drops-tick" x={xMs(b.ms)} y={BAR_Y + BAR_H + 18} textAnchor="middle">
              {b.ms} ms
            </text>
          </g>
        ))}
        <text className="drops-tick" x={L} y={BAR_Y + BAR_H + 18}>
          0
        </text>
        <line className="reach-axis" x1={L} x2={W - KM_R} y1={AXIS_Y} y2={AXIS_Y} />
        {[0, 1000, 2000, 3000, 4000, 5000, 6000].map((v) => (
          <g key={v}>
            <line className="reach-axis" x1={xKm(v)} x2={xKm(v)} y1={AXIS_Y} y2={AXIS_Y + 5} />
            <text
              className="drops-tick"
              x={xKm(v)}
              y={AXIS_Y + 17}
              textAnchor={v === 0 ? "start" : "middle"}
            >
              {v.toLocaleString("en-US")}
            </text>
          </g>
        ))}
        <text className="drops-tick" x={(L + W - KM_R) / 2} y={H - 6} textAnchor="middle">
          map distance from the desk, km; not a map and not a route
        </text>
        {budgets.map((b, i) => {
          const x = xKm(b.reach);
          const y = AXIS_Y - 12 - rows[i] * 16;
          return (
            <g key={b.id}>
              <line className={`reach-ring reach-ring-${b.id}`} x1={x} x2={x} y1={y - 4} y2={AXIS_Y} />
              <text className="drops-text" x={x + 5} y={y}>
                {b.reach > KM_MAX ? `${b.ms} ms: past ${km(KM_MAX)}` : `${b.ms} ms: ${km(b.reach)}`}
              </text>
            </g>
          );
        })}
        <path
          className="reach-desk"
          d={`M${xKm(dKm)},${AXIS_Y} l-5,9 h10 z`}
        >
          <title>{`The desktop, ${km(dKm)} away`}</title>
        </path>
      </svg>
      <table className="drops-table reach-table">
        <thead>
          <tr>
            <th>Part of a key press</th>
            <th>Time</th>
            <th>Basis</th>
          </tr>
        </thead>
        <tbody>
          {data.parts.map((p, i) => (
            <tr key={p.id}>
              <td>
                <i className={`drops-swatch reach-fixed reach-fixed-${i % 2}`} />
                {p.label}
              </td>
              <td>{ms(s.partsMs[i])}</td>
              <td>estimate: {p.why}</td>
            </tr>
          ))}
          <tr>
            <td>
              <i className="drops-swatch reach-wait" />
              Wait for the next frame
            </td>
            <td>{ms(frameWaitMs(s.fps))}</td>
            <td>half a frame at {s.fps} frames a second, on average</td>
          </tr>
          <tr>
            <td>
              <i className="drops-swatch reach-fibre" />
              In the fibre, there and back
            </td>
            <td>{ms(net)}</td>
            <td>
              {km(dKm)} on the map, {km(dKm * s.routeFactor)} of cable at a route factor of {s.routeFactor.toFixed(1)}{" "}
              (estimate), 1 ms for every 100 km of cable
            </td>
          </tr>
        </tbody>
      </table>
      <table className="drops-table reach-budgets">
        <thead>
          <tr>
            <th>Budget</th>
            <th>Left for the network</th>
            <th>Reach on the map</th>
            <th>Rests on</th>
          </tr>
        </thead>
        <tbody>
          {budgets.map((b) => (
            <tr key={b.id}>
              <td>{b.label}</td>
              <td>{ms(Math.max(0, b.ms - fixed - b.jitter))}</td>
              <td>{b.reach === 0 ? "nowhere: the fixed work is already more" : km(b.reach)}</td>
              <td>
                {b.url ? (
                  <a href={b.url} target="_blank" rel="noreferrer">
                    {b.basis}
                  </a>
                ) : (
                  b.basis
                )}
                {b.jitter > 0 && `; ${ms(b.jitter)} kept back for slow packets`}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p>{data.defaultsNote}</p>
      <ul className="drops-sources">
        {data.vendorFrameRates.map((v) => (
          <li key={v.vendor}>
            {v.vendor}:{" "}
            {v.url ? (
              <a href={v.url} target="_blank" rel="noreferrer">
                {v.says}
              </a>
            ) : (
              v.says
            )}
          </li>
        ))}
        <li>
          Microsoft asks for a{" "}
          <a href={data.microsoftUrl} target="_blank" rel="noreferrer">
            network round trip under {data.microsoftNetworkRttMs} ms
          </a>{" "}
          to the Azure region. That is the network alone, {km(data.microsoftNetworkRttMs / (2 * s.fibreMsPerKm * s.routeFactor))} on
          this panel's route factor, and it is a ceiling for a usable session, not a typing budget.
        </li>
      </ul>
      <h4>Users {data.worked.distanceKm.toLocaleString("en-US")} km from the region: move the desktop, or raise the frame rate?</h4>
      <p>{data.worked.answer}</p>
      <details>
        <summary>Change the estimates</summary>
        <div className="drops-controls reach-estimates">
          {data.parts.map((p, i) => (
            <label className="field" key={p.id}>
              {p.label}: {ms(s.partsMs[i])}
              <input
                type="range"
                aria-label={p.label}
                min={0}
                max={20}
                step={0.5}
                value={s.partsMs[i]}
                onChange={(e) => setParts(s.partsMs.map((v, k) => (k === i ? Number(e.target.value) : v)))}
              />
            </label>
          ))}
          <label className="field">
            Kept back for slow packets: {ms(allowance)}
            <input
              type="range"
              aria-label="Jitter allowance"
              min={0}
              max={20}
              step={1}
              value={allowance}
              onChange={(e) => setJitter(Number(e.target.value))}
            />
          </label>
          <label className="field">
            Route factor, cable over map distance: {s.routeFactor.toFixed(1)}
            <input
              type="range"
              aria-label="Route factor"
              min={1}
              max={3}
              step={0.1}
              value={s.routeFactor}
              onChange={(e) => setRoute(Number(e.target.value))}
            />
          </label>
        </div>
        {changed && (
          <button
            onClick={() => {
              setParts(null);
              setRoute(null);
              setJitter(null);
            }}
          >
            Back to the twin's estimates
          </button>
        )}
      </details>
      <p className="mini">{data.caveat}</p>
    </section>
  );
}

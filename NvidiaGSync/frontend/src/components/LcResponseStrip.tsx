import { useEffect, useState } from "react";
import { fetchLcFit, fetchLcResponse } from "../api";
import { useLevel } from "../level";
import { cellText, ceilingSummary, fitCellText, levelAt, polyline, type LcMode } from "../lcStrip";
import type { LcFitModel, LcResponseModel } from "../types";

// A VA cell worked out from its director equation (DCI-313): the
// grey-to-grey table the overdrive strip's single time constant stands in
// for, and what one overdrive table does across a refresh range. All of it
// is the backend's (app/lcresponse.py, estimates); nothing is computed here.

const W = 320;
const H = 150;
const LEFT = 34;
const RIGHT = 10;
const TOP = 12;
const BOTTOM = 22;

export function LcResponseStrip() {
  const [model, setModel] = useState<LcResponseModel | null>(null);
  const [fit, setFit] = useState<LcFitModel | null>(null);
  const [mode, setMode] = useState<LcMode>("plain");
  const level = useLevel();

  useEffect(() => {
    let stale = false;
    fetchLcResponse()
      .then((m) => !stale && setModel(m))
      .catch(() => !stale && setModel(null)); // no strip; the trace still plays
    fetchLcFit()
      .then((m) => !stale && setFit(m))
      .catch(() => !stale && setFit(null)); // the strip without its check
    return () => {
      stale = true;
    };
  }, [level]);

  if (!model) return null;

  const shortMs = 1000 / model.shortHz;
  const longMs = 1000 / model.longHz;
  const held = model.held[0];
  const x = (t: number) => LEFT + (t / (longMs * 1.02)) * (W - LEFT - RIGHT);
  const y = (v: number) => TOP + (1 - v / 105) * (H - TOP - BOTTOM);
  const atShort = levelAt(model.curveShort, shortMs);
  const pair = (r: { start: number; end: number }) => `${r.start} to ${r.end}`;

  return (
    <section className="od-strip lc-strip">
      <h2>{model.title}</h2>
      <div className="od-inputs">
        <label>
          Drive
          <select value={mode} onChange={(e) => setMode(e.target.value as LcMode)}>
            <option value="plain">No overdrive</option>
            <option value="overdriven">One {model.shortHz} Hz frame of overdrive</option>
          </select>
        </label>
      </div>

      <table className="lc-table lc-matrix">
        <caption>
          {mode === "plain"
            ? "Time from 10% to 90% of each change, grey level to grey level (estimates)"
            : `After one ${shortMs.toFixed(2)} ms frame at the best voltage the drive allows (estimates)`}
        </caption>
        <thead>
          <tr>
            <th scope="col">From grey</th>
            {model.levels.map((g) => (
              <th key={g} scope="col">
                to {g}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {model.levels.map((a) => (
            <tr key={a}>
              <th scope="row">{a}</th>
              {model.levels.map((b) => (
                <td key={b}>{cellText(model, mode, a, b)}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>

      <h3>
        A voltage chosen for {model.shortHz} Hz, held for one {model.longHz} Hz frame
      </h3>
      <p className="od-reading lc-reading">
        Grey {held.start} to {held.end} lands after {shortMs.toFixed(2)} ms at{" "}
        {held.voltsShort.toFixed(2)} V. Held for {longMs.toFixed(1)} ms the pixel is at{" "}
        {held.reached.toFixed(1)}% of white; the target is {held.target.toFixed(1)}%. The voltage
        that is right for {model.longHz} Hz is {held.voltsLong.toFixed(2)} V.
      </p>
      <svg
        className="od-curve lc-curve"
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`Pixel level over ${longMs.toFixed(1)} milliseconds from grey ${held.start}. Driven at ${held.voltsShort.toFixed(2)} volts it crosses the ${held.target.toFixed(1)} percent target at ${shortMs.toFixed(2)} milliseconds and reaches ${held.reached.toFixed(1)} percent of white. Driven at ${held.voltsLong.toFixed(2)} volts it reaches the target only at the end.`}
      >
        {[0, 50, 100].map((v) => (
          <text key={v} x={LEFT - 4} y={y(v) + 3} textAnchor="end" className="od-tick">
            {v}%
          </text>
        ))}
        <line x1={x(0)} x2={x(longMs)} y1={y(0)} y2={y(0)} className="od-axis" />
        <line x1={x(0)} x2={x(longMs)} y1={y(held.target)} y2={y(held.target)} className="od-target" />
        <text x={x(0) + 3} y={y(held.target) - 4} className="od-tick">
          target, {held.target.toFixed(1)}%
        </text>
        <line x1={x(shortMs)} x2={x(shortMs)} y1={TOP} y2={y(0)} className="od-next" />
        <line x1={x(longMs)} x2={x(longMs)} y1={TOP} y2={y(0)} className="od-next" />
        <polyline points={polyline(model.curveLong, x, y)} className="od-line lc-long" />
        <polyline points={polyline(model.curveShort, x, y)} className="od-line" />
        <circle cx={x(shortMs)} cy={y(atShort)} r={3} className="od-dot" />
        <circle cx={x(longMs)} cy={y(held.reached)} r={3} className="od-dot" />
        <text x={x(longMs) - 6} y={y(held.reached) + 14} textAnchor="end" className="od-tick">
          {held.voltsShort.toFixed(2)} V: {held.reached.toFixed(1)}%
        </text>
        <text x={x(longMs) - 6} y={y(held.target) - 12} textAnchor="end" className="od-tick">
          {held.voltsLong.toFixed(2)} V lands here
        </text>
        <text x={x(0)} y={H - 6} className="od-tick">
          scan
        </text>
        <text x={x(shortMs)} y={H - 6} textAnchor="middle" className="od-tick">
          {model.shortHz} Hz, {shortMs.toFixed(1)} ms
        </text>
        <text x={x(longMs)} y={H - 6} textAnchor="end" className="od-tick">
          {model.longHz} Hz, {longMs.toFixed(1)} ms
        </text>
      </svg>

      <table className="lc-table">
        <caption>
          Worst miss anywhere from {model.longHz} to {model.shortHz} Hz, in percent of white, when
          the frame length is known (estimates)
        </caption>
        <thead>
          <tr>
            <th scope="col">Grey change</th>
            <th scope="col">Target</th>
            <th scope="col">{model.shortHz} Hz table</th>
            <th scope="col">Best one table</th>
            <th scope="col">Two tables</th>
            <th scope="col">Read between three rates</th>
          </tr>
        </thead>
        <tbody>
          {model.vrr.map((r) => (
            <tr key={pair(r)}>
              <th scope="row">{pair(r)}</th>
              <td>{r.target.toFixed(1)}</td>
              <td>{r.shortTableMiss.toFixed(1)}</td>
              <td>{r.oneTableMiss.toFixed(1)}</td>
              <td>{r.twoTableMiss.toFixed(1)}</td>
              <td>{r.threePointMiss.toFixed(1)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">{ceilingSummary(model)}</p>

      <table className="lc-table">
        <caption>How three refinements of the model move the figures (estimates)</caption>
        <thead>
          <tr>
            <th scope="col">Model</th>
            <th scope="col">Threshold</th>
            <th scope="col">Grey {model.levels[1]} at</th>
            <th scope="col">
              0 to {model.levels[1]}
            </th>
            <th scope="col">White to black</th>
            <th scope="col">Reached at {model.longHz} Hz</th>
          </tr>
        </thead>
        <tbody>
          {model.refinements.map((r) => (
            <tr key={r.key}>
              <th scope="row">{r.label}</th>
              <td>{r.thresholdVolts.toFixed(3)} V</td>
              <td>{r.darkGreyVolts.toFixed(3)} V</td>
              <td>{r.darkRiseMs.toFixed(0)} ms</td>
              <td>{r.fullFallMs.toFixed(2)} ms</td>
              <td>{r.heldReached.toFixed(1)}%</td>
            </tr>
          ))}
        </tbody>
      </table>

      {fit && (
        <div className="lc-fit">
          <h3>{fit.title}</h3>
          <p className="od-reading lc-fit-reading">
            {fit.fittedWithin} of {fit.transitions} measured times matched within{" "}
            {fit.withinPercent}% after fitting three values ({fit.publishedWithin} with the
            paper&apos;s values as published). Threshold {fit.fittedThresholdVolts.toFixed(2)} V
            fitted, {fit.measuredThresholdVolts} V measured.
          </p>
          <table className="lc-table">
            <caption>The three fitted values</caption>
            <thead>
              <tr>
                <th scope="col">Value</th>
                <th scope="col">Published</th>
                <th scope="col">Fitted</th>
              </tr>
            </thead>
            <tbody>
              {fit.params.map((p) => (
                <tr key={p.name}>
                  <th scope="row">{p.name}</th>
                  <td>{p.paper}</td>
                  <td>{p.fitted}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <table className="lc-table lc-fit-matrix">
            <caption>
              Model (measured), ms, 10% to 90%, between {fit.levels} levels of a laboratory cell
            </caption>
            <thead>
              <tr>
                <th scope="col">From</th>
                {Array.from({ length: fit.levels }, (_, i) => (
                  <th key={i} scope="col">
                    to {i + 1}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {Array.from({ length: fit.levels }, (_, a) => (
                <tr key={a}>
                  <th scope="row">{a + 1}</th>
                  {Array.from({ length: fit.levels }, (_, b) => (
                    <td key={b}>{fitCellText(fit.cells, a + 1, b + 1)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mini">
            {fit.note} {fit.limits}{" "}
            {fit.sources.map((s) => (
              <a key={s.url} href={s.url} target="_blank" rel="noreferrer">
                {s.label}.
              </a>
            ))}
          </p>
        </div>
      )}

      <p className="mini">
        {model.note} {model.limits}
      </p>
      <p className="mini">
        Estimated constants: {model.constants.map((c) => `${c.name.toLowerCase()} ${c.value}`).join("; ")}.
        Threshold {model.thresholdVolts.toFixed(3)} V, elastic time {model.elasticTimeMs.toFixed(1)} ms.
      </p>
      <p className="mini">
        {model.sources.map((s) => (
          <span key={s.url}>
            <a href={s.url} target="_blank" rel="noreferrer">
              {s.label}
            </a>
            .{" "}
          </span>
        ))}
      </p>
    </section>
  );
}

import { useState } from "react";
import type { ReadTailResponse } from "../types";
import {
  SLOW_LABELS,
  bars,
  frameLine,
  headline,
  loads,
  msLine,
  planFor,
} from "../readTailChart";

// DCI-138: the wide read's tail and the parity hedge. Shown on the get-wide
// step. All numbers are the backend's ReadTailResponse; the panel only picks
// which plan to show. T is one fragment's mean service time.

export function ReadTailPanel({ data }: { data: ReadTailResponse }) {
  const [load, setLoad] = useState(data.traceLoad);
  const [slow, setSlow] = useState("node");
  const choices = loads(data);
  const plan = planFor(data, load, slow);
  return (
    <section className="rt-panel" data-slow={slow} data-load={load}>
      <h3>The slowest fragment sets the read</h3>
      <div className="rt-controls">
        <label>
          Node load{" "}
          <input
            type="range"
            min={0}
            max={choices.length - 1}
            step={1}
            value={Math.max(0, choices.indexOf(load))}
            onChange={(e) => setLoad(choices[Number(e.target.value)])}
            aria-valuetext={`${Math.round(load * 100)}%`}
          />{" "}
          <span className="rt-load">{Math.round(load * 100)}%</span>
        </label>
        <fieldset className="rt-slow">
          <legend>Slowness</legend>
          {Object.entries(SLOW_LABELS).map(([id, text]) => (
            <label key={id}>
              <input
                type="radio"
                name="rt-slow"
                value={id}
                checked={slow === id}
                onChange={() => setSlow(id)}
              />{" "}
              {id === "node" ? `${text} (node ${data.slowNode}, ${data.slowFactor}× slower)` : text}
            </label>
          ))}
        </fieldset>
      </div>
      {plan && (
        <>
          <p className="rt-lead">{headline(plan)}</p>
          <table className="rt-table">
            <thead>
              <tr>
                <th>How the read is issued</th>
                <th>p99</th>
                <th>Node load</th>
              </tr>
            </thead>
            <tbody>
              {bars(plan).map((b) => (
                <tr
                  key={b.id}
                  data-option={b.id}
                  className={b.chosen ? "rt-own" : b.stable ? undefined : "rt-unstable"}
                >
                  <td>{b.label}</td>
                  <td>
                    <span className="rt-bar" style={{ width: `${b.share * 6}em` }} />
                    {b.value}
                  </td>
                  <td>{b.load}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mini">{msLine(data, plan)}</p>
        </>
      )}
      <p className="rt-lead">{frameLine(data)}</p>
      <p className="mini rt-note">{data.note}</p>
    </section>
  );
}

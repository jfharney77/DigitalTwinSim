import { useEffect, useState } from "react";
import { fetchUpdateWindow } from "../api";
import type { UpdateWindowResponse } from "../types";

// DCI-179: what the one update window costs a backup schedule, beside the
// trace's update step. Every number is the backend's /api/update-window answer.

const n = (x: number) => x.toLocaleString("en-US");

export function WindowPanel({ level }: { level: number }) {
  const [data, setData] = useState<UpdateWindowResponse | null>(null);
  const [overlap, setOverlap] = useState(0);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    fetchUpdateWindow(overlap)
      .then((d) => {
        if (!live) return;
        setData(d);
        setError(null);
      })
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [overlap, level]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;
  const both = data.plans[data.plans.length - 1];
  return (
    <section className="uw-panel">
      <h3>What the one update window costs</h3>
      <p className="uw-lead">
        {both.bestBreached + both.bestInterrupted === 0
          ? `One window of ${data.combinedMin} min fits between jobs: start it at ${both.bestStart} and nothing is missed.`
          : `One window of ${data.combinedMin} min fits nowhere. At its best start, ${both.bestStart}, ` +
            `${n(both.bestBreached)} jobs miss their objective and ${n(both.bestInterrupted)} are cut off.`}
      </p>
      <table className="uw-table">
        <thead>
          <tr>
            <th>Update plan</th>
            <th>Window</th>
            <th>Best start</th>
            <th>Best: missed / cut off</th>
            <th>Worst: missed / cut off</th>
            <th>Missed if jobs are spread evenly</th>
          </tr>
        </thead>
        <tbody>
          {data.plans.map((p) => (
            <tr key={p.id} className={p.id === "both" ? "uw-own" : undefined}>
              <td>{p.label}</td>
              <td>{p.windowMin} min</td>
              <td>{p.bestStart}</td>
              <td>{n(p.bestBreached)} / {n(p.bestInterrupted)}</td>
              <td>{n(p.worstBreached)} / {n(p.worstInterrupted)}</td>
              <td>{n(p.staggeredBreaches)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <label className="uw-overlap">
        Minutes both halves update at once{" "}
        <input
          type="range"
          min={0}
          max={Math.min(data.schedulerMin, data.storeMin)}
          step={5}
          value={overlap}
          onChange={(e) => setOverlap(Number(e.target.value))}
        />{" "}
        {overlap} min
      </label>
      <table className="uw-table">
        <thead>
          <tr>
            <th>Policy (illustrative)</th>
            <th>Policies</th>
            <th>Every</th>
            <th>Objective</th>
            <th>Job runs</th>
            <th>Longest hidden window</th>
          </tr>
        </thead>
        <tbody>
          {data.policies.map((p) => (
            <tr key={p.name} className={p.hiddenFromCombined ? undefined : "uw-over"}>
              <td>{p.name}</td>
              <td>{n(p.count)}</td>
              <td>{n(p.periodMin)} min</td>
              <td>{n(p.rpoMin)} min</td>
              <td>{p.runMin} min</td>
              <td>{n(p.longestInvisibleWindowMin)} min</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">{data.rule}</p>
      <p className="mini">{data.note}</p>
      <p className="mini">
        <a href={data.source.url} target="_blank" rel="noreferrer">
          {data.source.label}
        </a>
      </p>
    </section>
  );
}

import { useEffect, useState } from "react";
import { fetchWeek } from "../api";
import type { WeekResponse } from "../types";
import {
  axisHours,
  barRows,
  barsSummary,
  fmtGb,
  fmtH,
  pickPlan,
  planVerdict,
  scheduleResult,
  worstNightGap,
} from "../weekBars";

// DCI-373: which night each weekly full runs on, beside the trace's first
// full and its steady state. Every number is the backend's /api/week answer;
// the buttons only pick one of its nine plans.

const LEFT = 84;
const BAR_W = 440;
const ROW = 26;
const TOP = 34;
const WIDTH = 860;

export function WeekPanel({ level }: { level: number }) {
  const [data, setData] = useState<WeekResponse | null>(null);
  const [mode, setMode] = useState("every-asset");
  const [schedule, setSchedule] = useState("one-night");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    fetchWeek()
      .then((d) => {
        if (!live) return;
        setData(d);
        setError(null);
      })
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [level]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;
  const plan = pickPlan(data, mode, schedule);
  const modeRow = data.modes.find((m) => m.id === mode) ?? data.modes[0];
  const axis = axisHours(data);
  const rows = barRows(plan, axis, data.streams);
  const x = (fraction: number) => LEFT + fraction * BAR_W;
  const floorX = x(plan.floorH / axis);
  const windowX = x(data.windowH / axis);
  const bottom = TOP + rows.length * ROW;
  const verdict = planVerdict(plan, data.windowH);
  const ticks = Array.from({ length: Math.floor(axis / 2) + 1 }, (_, i) => i * 2);

  return (
    <section className="wk-panel">
      <h3>A week of fulls: which night, and how long</h3>
      <p className="wk-lead">
        The trace runs one first full and then nightly incrementals. If the
        policy also wants a full of every asset once a week, somebody has to
        choose the night for each. The estate below is illustrative:{" "}
        {data.kinds
          .map((k) => `${k.count} ${k.plural} (${(k.totalGb / 1000).toFixed(1)} TB, largest ${fmtGb(k.largestGb)})`)
          .join(", ")}
        , written through {data.streams} streams at {data.gbPerHour} GB an hour
        each, in a {data.windowH} h window. All of those are estimates.
      </p>
      <div className="wk-pick" role="group" aria-label="What moves a full each week">
        {data.modes.map((m) => (
          <button key={m.id} aria-pressed={m.id === mode} onClick={() => setMode(m.id)}>
            {m.label}
          </button>
        ))}
      </div>
      <p className="mini">{modeRow.basis}</p>
      <div className="wk-pick" role="group" aria-label="Schedule">
        {data.schedules.map((s) => (
          <button key={s.id} aria-pressed={s.id === schedule} onClick={() => setSchedule(s.id)}>
            {s.label}
          </button>
        ))}
      </div>
      <p className="wk-reading">{verdict}</p>
      <svg
        className="wk-bars"
        viewBox={`0 0 ${WIDTH} ${bottom + 26}`}
        role="img"
        aria-label={`${verdict} ${barsSummary(plan, data.streams)}`}
      >
        {rows.map((r, i) => {
          const y = TOP + i * ROW;
          return (
            <g key={r.night} className={r.overWindow ? "wk-row wk-over" : "wk-row"}>
              <text x={LEFT - 8} y={y + 14} textAnchor="end">
                {r.name}
              </text>
              <rect className="wk-work" x={LEFT} y={y + 3} width={r.work * BAR_W} height={ROW - 10} />
              <rect className="wk-span" x={LEFT} y={y + 3} width={r.makespan * BAR_W} height={ROW - 10} />
              <line className="wk-job" x1={x(r.job)} y1={y} x2={x(r.job)} y2={y + ROW - 4} />
              <text x={Math.max(x(r.makespan), windowX) + 10} y={y + 14}>
                {r.label}
              </text>
            </g>
          );
        })}
        <line className="wk-window" x1={windowX} y1={TOP - 6} x2={windowX} y2={bottom} />
        <text x={windowX} y={12} textAnchor="middle">
          Window {data.windowH} h
        </text>
        <line className="wk-floor" x1={floorX} y1={TOP - 6} x2={floorX} y2={bottom} />
        <text x={floorX} y={25} textAnchor="middle">
          Floor {fmtH(plan.floorH)}
        </text>
        {ticks.map((t) => (
          <text key={t} className="wk-tick" x={x(t / axis)} y={bottom + 16} textAnchor="middle">
            {t} h
          </text>
        ))}
      </svg>
      <svg className="wk-bars" viewBox={`0 0 ${WIDTH} 18`} role="img" aria-label="Key to the bars">
        <rect className="wk-span" x="4" y="2" width="22" height="14" />
        <text x="32" y="13">The night as scheduled</text>
        <rect className="wk-work" x="200" y="2" width="22" height="14" />
        <text x="228" y="13">Its work shared over all {data.streams} streams</text>
        <line className="wk-job" x1="490" y1="0" x2="490" y2="18" />
        <text x="498" y="13">Its longest job, alone on one stream</text>
      </svg>
      <table className="uw-table wk-table">
        <thead>
          <tr>
            <th>Schedule</th>
            <th>Busiest night</th>
            <th>Quietest night</th>
            <th>Floor</th>
            <th>Result</th>
            <th>In the {data.windowH} h window</th>
          </tr>
        </thead>
        <tbody>
          {data.schedules.map((s) => {
            const p = pickPlan(data, mode, s.id);
            return (
              <tr key={s.id} className={s.id === schedule ? "uw-own" : undefined}>
                <td>{s.label}</td>
                <td>{fmtH(p.busiestH)}</td>
                <td>{fmtH(p.quietestH)}</td>
                <td>{fmtH(p.floorH)}</td>
                <td>{scheduleResult(p)}</td>
                <td>{p.fitsWindow ? "Fits" : "Overruns"}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <p className="mini">
        {modeRow.fulls} fulls a week, {modeRow.fullTb.toFixed(1)} TB; nightly
        incrementals of the whole estate come to {data.incrementalTb.toFixed(2)} TB.
        Each night is scheduled longest job first, which is never more than{" "}
        {data.grahamFactor.toFixed(2)} times the best possible and here is within{" "}
        {fmtH(worstNightGap(data))} of a bound on it on every night of every plan. "At the floor" is a proof: the busiest night
        equals a bound no schedule can beat.
      </p>
      <p className="mini">{data.rule}</p>
      <p className="mini">{data.note}</p>
      {data.sources.map((s) => (
        <a key={s.url} href={s.url} target="_blank" rel="noreferrer">
          {s.label}
        </a>
      ))}
    </section>
  );
}

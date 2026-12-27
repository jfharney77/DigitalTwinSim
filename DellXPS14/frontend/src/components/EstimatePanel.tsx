import { useState } from "react";
import type { DayState } from "../types";
import { TYPICAL_TAU_MIN, daySteps, ewmaDraws, fmtRuntime, typicalHours } from "../estimate";

// DCI-375: time remaining two ways across the day, with the averaging time
// on a slider. Everything is computed here from the trace the page already
// holds (src/estimate.ts, the same arithmetic as backend/app/estimate.py).

const W = 760;
const H = 230;
const LEFT = 44;
const RIGHT = 16;
const TOP = 12;
const BOTTOM = 34;

const SHORT: Record<string, string> = {
  lid: "lid",
  boot: "boot",
  idle: "idle",
  call: "call",
  burst: "compile",
  settle: "video",
};

function fmtW(w: number): string {
  return w >= 10 ? `${w.toFixed(1)} W` : `${w.toFixed(2)} W`;
}

export function EstimatePanel({ trace, cursor }: { trace: DayState[]; cursor: number }) {
  const [tau, setTau] = useState(TYPICAL_TAU_MIN);
  const day = daySteps(trace);
  if (day.length < 2) return null;
  // The average runs over the whole trace so a night keeps its history; the
  // chart draws the day.
  const typical = typicalHours(trace, tau).slice(0, day.length);
  const draws = ewmaDraws(trace, tau).slice(0, day.length);
  const now = day.map((s) => (s.systemWatts > 0 ? s.hoursRemaining : null));
  const top = Math.max(10, Math.ceil(Math.max(...now.map((h) => h ?? 0), ...typical.map((h) => h ?? 0)) / 10) * 10);
  const x = (i: number) => LEFT + (i / (day.length - 1)) * (W - LEFT - RIGHT);
  const y = (h: number) => TOP + (1 - h / top) * (H - TOP - BOTTOM);
  const path = (hs: (number | null)[]) =>
    hs.map((h, i) => `${i ? "L" : "M"}${x(i).toFixed(1)} ${y(h ?? 0).toFixed(1)}`).join(" ");
  let bursts = 0;
  const names = day.map((s) => {
    if (s.phase !== "burst") return SHORT[s.phase] ?? s.phase;
    bursts += 1;
    return bursts === 1 ? "compile" : "base power";
  });
  const at = cursor < day.length ? cursor : null;
  const label = tau === 0 ? "no averaging" : `${tau} min`;
  return (
    <section className="estimate-panel">
      <h2>Time remaining, two ways</h2>
      <p>
        The figure at this load is the charge left divided by the draw right now. It is the one to
        use for the next task. The typical figure divides the same charge by a weighted average of
        the draw over about the last {TYPICAL_TAU_MIN} minutes. It is the one to use for the rest
        of the day. Move the averaging time to see the trade: a short one drops with every burst,
        a long one is slow to notice a quiet stretch. Both are estimates on this twin's
        illustrative watts, and neither is the figure Windows shows, whose averaging is not
        published.
      </p>
      <label className="estimate-tau">
        <span>Averaging time: {label}</span>
        <input
          type="range"
          min={0}
          max={60}
          step={5}
          value={tau}
          onChange={(e) => setTau(Number(e.target.value))}
          aria-valuetext={label}
        />
      </label>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`Hours left at the end of each stretch of the day. ${day
          .map((_, i) => `${names[i]}: ${fmtRuntime(now[i])} at this load, ${fmtRuntime(typical[i])} typical`)
          .join(". ")}.`}
      >
        {[0, top / 2, top].map((h) => (
          <text key={h} x={LEFT - 6} y={y(h) + 4} textAnchor="end">
            {h} h
          </text>
        ))}
        {names.map((n, i) => (
          <text key={i} x={x(i)} y={H - BOTTOM + 16} textAnchor={i === 0 ? "start" : i === day.length - 1 ? "end" : "middle"}>
            {n}
          </text>
        ))}
        <path className="axis" d={`M${LEFT} ${TOP}V${y(0)}H${W - RIGHT}`} />
        {at !== null && <path className="estimate-cursor" d={`M${x(at)} ${TOP}V${y(0)}`} />}
        <path className="estimate-line now" d={path(now)} />
        <path className="estimate-line typical" d={path(typical)} />
        {day.map((_, i) => (
          <g key={i}>
            <circle className="estimate-dot now" cx={x(i)} cy={y(now[i] ?? 0)} r={3} />
            <circle className="estimate-dot typical" cx={x(i)} cy={y(typical[i] ?? 0)} r={4} />
          </g>
        ))}
      </svg>
      <table>
        <thead>
          <tr>
            <th>End of stretch</th>
            <th>Draw</th>
            <th>
              <svg className="swatch" viewBox="0 0 28 8" aria-hidden="true">
                <path className="estimate-line now" d="M0 4H28" />
              </svg>{" "}
              At this load
            </th>
            <th>Averaged draw</th>
            <th>
              <svg className="swatch" viewBox="0 0 28 8" aria-hidden="true">
                <path className="estimate-line typical" d="M0 4H28" />
              </svg>{" "}
              Typical ({label})
            </th>
          </tr>
        </thead>
        <tbody>
          {day.map((s, i) => (
            <tr key={i} className={i === at ? "this" : undefined}>
              <td>{names[i]}</td>
              <td>{fmtW(s.systemWatts)}</td>
              <td>{fmtRuntime(now[i])}</td>
              <td>{fmtW(draws[i])}</td>
              <td>{fmtRuntime(typical[i])}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

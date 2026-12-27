import { useEffect, useState } from "react";
import { fetchOverdrive } from "../api";
import { useLevel } from "../level";
import type { FramesState, OverdriveModel, OverdrivePolicyRun } from "../types";

// One frame's pixel as a curve, and the worst error of each overdrive policy
// over the whole run (TI-028). The holds, drives and errors are the backend's
// (app/overdrive.py); only the exponential between two of them is drawn here.

const TAUS = [1, 2, 3, 5];
const W = 320;
const H = 130;
const LEFT = 34;
const RIGHT = 8;
const TOP = 8;
const BOTTOM = 20;

const signed = (v: number) => `${v > 0 ? "+" : ""}${v.toFixed(1)}%`;

export function OverdriveStrip({
  state,
  scenario,
}: {
  state: FramesState;
  scenario: string;
}) {
  const [model, setModel] = useState<OverdriveModel | null>(null);
  const [policy, setPolicy] = useState<OverdrivePolicyRun["policy"]>("fixed");
  const [tau, setTau] = useState(3);
  const [full, setFull] = useState(false);
  const [picked, setPicked] = useState<number | null>(null);
  const level = useLevel();

  useEffect(() => {
    let stale = false;
    fetchOverdrive(scenario, tau, full)
      .then((m) => !stale && setModel(m))
      .catch(() => !stale && setModel(null)); // no strip; the trace still plays
    return () => {
      stale = true;
    };
  }, [level, scenario, tau, full]);

  const run = model?.policies.find((p) => p.policy === policy);
  if (!model || !run) return null;

  const inStep = new Set(state.frames.map((f) => f.index));
  const rows = run.frames.filter((f) => inStep.has(f.index));
  const worstHere = rows.reduce<(typeof rows)[number] | null>(
    (a, b) => (a && Math.abs(a.errorPercent) >= Math.abs(b.errorPercent) ? a : b),
    null,
  );
  const frame = rows.find((f) => f.index === picked) ?? worstHere;

  const start = model.startLevel;
  const target = model.targetLevel;
  const span = frame ? Math.max(frame.holdMs, model.tunedHoldMs) * 1.08 : 1;
  const top = Math.max(1, frame?.drive ?? 1);
  const x = (t: number) => LEFT + (t / span) * (W - LEFT - RIGHT);
  const y = (v: number) => TOP + (1 - v / top) * (H - TOP - BOTTOM);
  const at = (t: number) =>
    frame ? frame.drive + (start - frame.drive) * Math.exp(-t / model.tauMs) : start;
  const curve = (until: number) =>
    Array.from({ length: 41 }, (_, i) => (i / 40) * until)
      .map((t) => `${x(t).toFixed(1)},${y(at(t)).toFixed(1)}`)
      .join(" ");

  const biggest = Math.max(1, ...model.policies.map((p) => Math.abs(p.worstPercent)));
  const MID = 215;
  const HALF = 65;

  return (
    <section className="od-strip">
      <h2>{model.title}</h2>
      <div className="od-inputs">
        <label>
          Overdrive
          <select value={policy} onChange={(e) => setPolicy(e.target.value as typeof policy)}>
            {model.policies.map((p) => (
              <option key={p.policy} value={p.policy}>
                {p.label}
              </option>
            ))}
          </select>
        </label>
        <label>
          Time constant (estimate)
          <select value={tau} onChange={(e) => setTau(Number(e.target.value))}>
            {TAUS.map((t) => (
              <option key={t} value={t}>
                {t} ms
              </option>
            ))}
          </select>
        </label>
        <label>
          Pixel change
          <select value={full ? "full" : "mid"} onChange={(e) => setFull(e.target.value === "full")}>
            <option value="mid">Mid grey step</option>
            <option value="full">Black to white</option>
          </select>
        </label>
        {rows.length > 0 && frame && (
          <label>
            Frame
            <select value={frame.index} onChange={(e) => setPicked(Number(e.target.value))}>
              {rows.map((f) => (
                <option key={f.index} value={f.index}>
                  {f.index + 1}: held {f.holdMs.toFixed(2)} ms, {signed(f.errorPercent)}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>

      {frame ? (
        <>
          <p className="od-reading">
            Frame {frame.index + 1} is held {frame.holdMs.toFixed(2)} ms
            {frame.expectedHoldMs !== null &&
              `, driven for ${frame.expectedHoldMs.toFixed(2)} ms`}
            {frame.clipped && ", drive clipped to the panel's range"}. At the
            next scan the pixel is <strong>{Math.abs(frame.errorPercent).toFixed(1)}%</strong>{" "}
            of the step {frame.errorPercent < 0 ? "short of" : "past"} its value.
          </p>
          <svg
            className="od-curve"
            viewBox={`0 0 ${W} ${H}`}
            role="img"
            aria-label={`Pixel level over ${frame.holdMs.toFixed(2)} milliseconds: from ${start} towards a drive of ${frame.drive.toFixed(3)}, target ${target}, ending ${signed(frame.errorPercent)} from target.`}
          >
            {[0, 0.5, 1].map((v) => (
              <text key={v} x={LEFT - 4} y={y(v) + 3} textAnchor="end" className="od-tick">
                {v * 100}%
              </text>
            ))}
            <line x1={x(0)} x2={x(span)} y1={y(0)} y2={y(0)} className="od-axis" />
            <line x1={x(0)} x2={x(span)} y1={y(target)} y2={y(target)} className="od-target" />
            <text x={x(0) + 3} y={y(target) - 3} className="od-tick">
              target
            </text>
            <line x1={x(frame.holdMs)} x2={x(frame.holdMs)} y1={TOP} y2={y(0)} className="od-next" />
            <polyline points={curve(frame.holdMs)} className="od-line" />
            <circle cx={x(frame.holdMs)} cy={y(at(frame.holdMs))} r={3} className="od-dot" />
            <text x={x(0)} y={H - 6} className="od-tick">
              scan
            </text>
            <text
              x={x(frame.holdMs)}
              y={H - 6}
              textAnchor={frame.holdMs > span * 0.6 ? "end" : "middle"}
              className="od-tick"
            >
              next scan, {frame.holdMs.toFixed(2)} ms
            </text>
          </svg>
        </>
      ) : (
        <p className="mini">No frame in this step is followed by another scan.</p>
      )}

      <h3>Worst error over the whole run</h3>
      <svg
        className="od-bars"
        viewBox={`0 0 ${W} ${model.policies.length * 18 + 14}`}
        role="img"
        aria-label={model.policies
          .map((p) => `${p.label}: ${signed(p.worstPercent)}`)
          .join("; ")}
      >
        <text x={MID - 4} y={9} textAnchor="end" className="od-tick">
          short
        </text>
        <text x={MID + 4} y={9} className="od-tick">
          past
        </text>
        {model.policies.map((p, i) => {
          const len = (Math.abs(p.worstPercent) / biggest) * HALF;
          const barX = p.worstPercent < 0 ? MID - len : MID;
          return (
            <g key={p.policy} transform={`translate(0, ${14 + i * 18})`}>
              <text x={0} y={9} className={p.policy === policy ? "od-name on" : "od-name"}>
                {p.label}
              </text>
              <rect x={barX} y={1} width={len} height={10} className={p.policy === policy ? "od-bar on" : "od-bar"} />
              <text x={W} y={9} textAnchor="end" className="od-name">
                {signed(p.worstPercent)}
              </text>
            </g>
          );
        })}
      </svg>
      <p className="mini">
        {model.note} {model.limits}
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

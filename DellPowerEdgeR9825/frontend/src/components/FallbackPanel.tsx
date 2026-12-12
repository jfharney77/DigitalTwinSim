import { useEffect, useRef, useState } from "react";
import { fetchFallback } from "../api";
import type { FallbackResponse, HoldInputs } from "../types";

// How long to keep the old row powered (DCI-195). The backend does the sums
// (app/fallback.py); this draws them and sends the reader's four figures.

type Mine = Pick<HoldInputs, "pNeed" | "thetaH" | "rollbackCost" | "pricePerKwh">;

interface Slider {
  key: keyof Mine;
  label: string;
  min: number;
  max: number;
  step: number;
  show: (v: number) => string;
}

const usd = (v: number) => `$${Math.round(v).toLocaleString("en-US")}`;
const hours = (v: number) => `${Math.round(v)} h`;

const SLIDERS: Slider[] = [
  { key: "pNeed", label: "Chance the old row is ever needed", min: 0.01, max: 0.3, step: 0.01, show: (v) => `${Math.round(v * 100)}%` },
  { key: "thetaH", label: "Problems surface over (time constant)", min: 12, max: 336, step: 12, show: hours },
  { key: "rollbackCost", label: "Cost of a rollback with the row gone", min: 0, max: 200_000, step: 5_000, show: usd },
  { key: "pricePerKwh", label: "Price of electricity per kWh", min: 0.04, max: 0.4, step: 0.01, show: (v) => `$${v.toFixed(2)}` },
];

const W = 640;
const H = 250;
const PAD = { l: 56, r: 12, t: 26, b: 34 };

function Curve({ data }: { data: FallbackResponse }) {
  const [at, setAt] = useState<number | null>(null);
  const end = data.curve[data.curve.length - 1].hours;
  const top = Math.max(...data.curve.map((p) => Math.max(p.cost, p.heavyTailCost)), 1) * 1.05;
  const x = (h: number) => PAD.l + (h / end) * (W - PAD.l - PAD.r);
  const y = (c: number) => H - PAD.b - (c / top) * (H - PAD.t - PAD.b);
  const line = (key: "cost" | "heavyTailCost") =>
    data.curve.map((p, i) => `${i ? "L" : "M"}${x(p.hours).toFixed(1)} ${y(p[key]).toFixed(1)}`).join("");
  const hover = at === null ? null : data.curve[at];
  const marks = [
    { h: data.bestHoldH, c: data.bestCost, label: `best ${hours(data.bestHoldH)}`, row: 11 },
    { h: data.traceHoldH, c: data.costAtTrace, label: `trace ${hours(data.traceHoldH)}`, row: 23 },
  ];
  return (
    <>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`Expected cost against hours held. Lowest ${usd(data.bestCost)} at ${hours(data.bestHoldH)}; ${usd(data.costAtTrace)} at the trace's ${hours(data.traceHoldH)}; ${usd(data.costRetireNow)} retiring at once.`}
        onMouseMove={(e) => {
          const box = e.currentTarget.getBoundingClientRect();
          const px = ((e.clientX - box.left) / box.width) * W;
          const share = (px - PAD.l) / (W - PAD.l - PAD.r);
          const i = Math.round(share * (data.curve.length - 1));
          setAt(Math.max(0, Math.min(data.curve.length - 1, i)));
        }}
        onMouseLeave={() => setAt(null)}
      >
        {[0, 0.5, 1].map((f) => (
          <g key={f}>
            <line x1={PAD.l} x2={W - PAD.r} y1={y(top * f)} y2={y(top * f)} stroke="var(--dell-track)" />
            <text x={PAD.l - 6} y={y(top * f) + 4} textAnchor="end" fontSize={11} fill="var(--dell-muted)">
              {usd(top * f)}
            </text>
          </g>
        ))}
        {[0, 0.25, 0.5, 0.75, 1].map((f) => (
          <text key={f} x={x(end * f)} y={H - 18} textAnchor={f === 1 ? "end" : "middle"} fontSize={11} fill="var(--dell-muted)">
            {hours(end * f)}
          </text>
        ))}
        <text x={(PAD.l + W) / 2} y={H - 3} textAnchor="middle" fontSize={11} fill="var(--dell-muted)">
          hours the old row is kept powered
        </text>
        <path d={line("heavyTailCost")} fill="none" stroke="var(--dell-muted)" strokeWidth={2} strokeDasharray="6 4" />
        <path d={line("cost")} fill="none" stroke="var(--dell-blue)" strokeWidth={2} />
        {marks.map((m) => {
          const flip = x(m.h) > W - 110;
          return (
            <g key={m.label}>
              <line x1={x(m.h)} x2={x(m.h)} y1={m.row + 4} y2={H - PAD.b} stroke="var(--dell-muted)" strokeDasharray="2 3" />
              <circle cx={x(m.h)} cy={y(m.c)} r={4.5} fill="var(--dell-blue)" stroke="var(--dell-surface)" strokeWidth={2} />
              <text x={x(m.h) + (flip ? -5 : 5)} y={m.row} textAnchor={flip ? "end" : "start"} fontSize={12} fill="var(--dell-text)">
                {m.label}
              </text>
            </g>
          );
        })}
        {hover && (
          <line x1={x(hover.hours)} x2={x(hover.hours)} y1={PAD.t} y2={H - PAD.b} stroke="var(--dell-text)" />
        )}
      </svg>
      <div className="fallback-key">
        <span><i />problems surface exponentially</span>
        <span><i className="dashed" />heavy tail: {usd(data.heavyTailCost)} at {hours(data.heavyTailHoldH)}</span>
        <span aria-live="polite">
          {hover && `${hours(hover.hours)}: ${usd(hover.cost)}, heavy tail ${usd(hover.heavyTailCost)}`}
        </span>
      </div>
    </>
  );
}

export function FallbackPanel({ level }: { level: number }) {
  const [mine, setMine] = useState<Partial<Mine>>({});
  const [data, setData] = useState<FallbackResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const latest = useRef(0);
  const box = useRef<HTMLElement>(null);

  useEffect(() => {
    const asked = ++latest.current;
    fetchFallback(Object.keys(mine).length ? mine : undefined)
      .then((d) => {
        if (asked === latest.current) {
          setData(d);
          setError(null);
        }
      })
      .catch((e) => asked === latest.current && setError(String(e)));
  }, [mine, level]);

  // #fallback opens here, on load and from the tour.
  const ready = !!data;
  useEffect(() => {
    const go = () => {
      if (window.location.hash === "#fallback") box.current?.scrollIntoView();
    };
    if (ready) go();
    window.addEventListener("hashchange", go);
    return () => window.removeEventListener("hashchange", go);
  }, [ready]);

  if (!data) return error ? <div className="mini an-error">{error}</div> : null;
  const rows = [
    ["Retire the moment the move ends", "0 h", data.costRetireNow],
    ["The trace's hold", hours(data.traceHoldH), data.costAtTrace],
    ["Best hold", hours(data.bestHoldH), data.bestCost],
    ["Switched off first, pulled later", `off at ${hours(data.coldHotH)}, pulled at ${hours(data.coldRackedH)}`, data.coldCost],
  ] as const;
  return (
    <section className="an-card fallback" id="fallback" ref={box}>
      <h2>{data.title}</h2>
      <p>{data.intro}</p>
      {error && <div className="mini an-error">{error}</div>}
      <Curve data={data} />
      <table>
        <thead>
          <tr><th>Choice</th><th>Hold</th><th>Expected cost</th></tr>
        </thead>
        <tbody>
          {rows.map(([what, hold, c]) => (
            <tr key={what}><td>{what}</td><td>{hold}</td><td>{usd(c)}</td></tr>
          ))}
        </tbody>
      </table>
      <p className="note">{data.coldNote} {data.tailNote}</p>
      <div className="fallback-sliders">
        {SLIDERS.map((s) => {
          const v = mine[s.key] ?? data.inputs[s.key];
          return (
            <label className="field" key={s.key}>
              <span>{s.label}: <strong>{s.show(v)}</strong></span>
              <input
                type="range"
                min={s.min}
                max={s.max}
                step={s.step}
                value={v}
                onChange={(e) => setMine((m) => ({ ...m, [s.key]: Number(e.target.value) }))}
              />
            </label>
          );
        })}
      </div>
      <p className="note">
        {data.provenance} Keeping the row costs ${data.hourlyCost.toFixed(3)} an hour:{" "}
        {data.inputs.idleKw} kW × ${data.inputs.pricePerKwh.toFixed(2)} × PUE {data.inputs.pue}. A rollback
        to a switched-off row is taken as {usd(data.inputs.coldRollbackCost)} and rack space as $
        {data.inputs.spacePerH.toFixed(2)} an hour.
      </p>
    </section>
  );
}

// What spare supply headroom costs (GET /api/energy): one block per supply
// under the fit matrix, and the efficiency curves behind the figures.
import { useEffect, useState } from "react";
import { fetchEnergy } from "../api";
import type { EnergyResponse, EnergyRow } from "../types";

const COLORS = ["#8a8f98", "#1f77d0", "#c97b00", "#8e4bc9"];

const n = (v: number, places = 1) =>
  v.toLocaleString("en-US", { minimumFractionDigits: places, maximumFractionDigits: places });
const signed = (v: number) => (v > 0 ? `+${n(v)}` : v < 0 ? `−${n(-v)}` : n(0));

// The same sum as engine.annual_kwh, on the wall watts the engine returned.
const kwh = (r: EnergyRow, idle: number, load: number, days: number) =>
  (days * (idle * (r.idleWallWatts ?? 0) + load * (r.loadWallWatts ?? 0))) / 1000;

const W = 280;
const H = 190;
const X_MAX = 1000;
const x = (w: number) => 30 + (w / X_MAX) * (W - 36);
const y = (pct: number) => 8 + ((95 - pct) / 25) * (H - 36);

function Curves({ data }: { data: EnergyResponse }) {
  return (
    <svg
      className="energy-curves"
      viewBox={`0 0 ${W} ${H}`}
      width="100%"
      role="img"
      aria-label="Supply efficiency against DC load for the four supplies. Below 20 percent load each curve is dashed, with a shaded band."
    >
      <defs>
        <clipPath id="energy-clip">
          <rect x={30} y={8} width={W - 36} height={H - 36} />
        </clipPath>
      </defs>
      {[70, 80, 90].map((p) => (
        <text key={p} x={26} y={y(p) + 3} textAnchor="end" fontSize={10} fill="currentColor">
          {p}%
        </text>
      ))}
      {[0, 500, 1000].map((w) => (
        <text key={w} x={x(w)} y={H - 17} textAnchor={w === X_MAX ? "end" : "middle"} fontSize={10} fill="currentColor">
          {w} W
        </text>
      ))}
      {([[data.idleDcWatts, "idle"], [data.loadDcWatts, "load"]] as const).map(([w, label]) => (
        <g key={label}>
          <line x1={x(w)} x2={x(w)} y1={8} y2={H - 28} stroke="currentColor" strokeOpacity={0.35} strokeDasharray="1 3" />
          <text x={x(w) + 3} y={H - 32} fontSize={10} fill="currentColor">
            {label}
          </text>
        </g>
      ))}
      <g clipPath="url(#energy-clip)">
        {data.rows.map((r, i) => {
          const low = r.curve.filter((p) => p.dcWatts <= 0.2 * r.psuRatingWatts + 0.5);
          const line = (pts: typeof r.curve) =>
            pts.map((p) => `${x(p.dcWatts)},${y(p.efficiencyPercent)}`).join(" ");
          const band = [
            ...low.map((p) => `${x(p.dcWatts)},${y(p.efficiencyHighPercent)}`),
            ...[...low].reverse().map((p) => `${x(p.dcWatts)},${y(p.efficiencyPercent)}`),
          ].join(" ");
          return (
            <g key={r.psuId}>
              <polygon points={band} fill={COLORS[i]} fillOpacity={0.14} />
              <polyline points={line(low)} fill="none" stroke={COLORS[i]} strokeWidth={1.4} strokeDasharray="4 3" />
              <polyline points={line(r.curve.filter((p) => p.certified))} fill="none" stroke={COLORS[i]} strokeWidth={1.6} />
            </g>
          );
        })}
      </g>
      {data.rows.map((r, i) => (
        <g key={r.psuId}>
          <rect x={30 + i * 63} y={H - 9} width={8} height={8} fill={COLORS[i]} />
          <text x={40 + i * 63} y={H - 2} fontSize={10} fill="currentColor">
            {r.psuRatingWatts} W
          </text>
        </g>
      ))}
    </svg>
  );
}

function NumberField({
  label,
  value,
  onChange,
  max,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  max?: number;
}) {
  return (
    <label className="stat">
      <span>{label}</span>
      <input type="number" min={0} max={max} step="any" value={value} onChange={(e) => onChange(e.target.value)} />
    </label>
  );
}

export function EnergyPanel({ level }: { level: number }) {
  const [cpu, setCpu] = useState("ultra9-285");
  const [gpu, setGpu] = useState("rtx-pro-4000");
  const [data, setData] = useState<EnergyResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [idleText, setIdle] = useState("6");
  const [loadText, setLoad] = useState("2");
  const [daysText, setDays] = useState("250");
  const [priceText, setPrice] = useState("");

  useEffect(() => {
    let live = true;
    fetchEnergy(cpu, gpu)
      .then((d) => {
        if (!live) return;
        setData(d);
        setError(null);
      })
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [cpu, gpu, level]);

  if (!data) return error ? <div className="mini an-error">{error}</div> : null;

  const idle = Number(idleText);
  const load = Number(loadText);
  const days = Number(daysText);
  const price = priceText.trim() === "" ? null : Number(priceText);
  const valid = idle >= 0 && load >= 0 && idle + load <= 24 && days >= 0 && days <= 366;
  const ref = data.rows.find((r) => r.reference);
  const gap = data.idleGap;
  const rating = (id: string) => n(data.rows.find((r) => r.psuId === id)?.psuRatingWatts ?? 0, 0);

  return (
    <section className="an-panel energy-panel">
      <h2>{data.title}</h2>
      <div className="mini">{data.intro}</div>
      <label className="energy-pick">
        <span>processor</span>
        <select value={cpu} onChange={(e) => setCpu(e.target.value)}>
          {data.cpus.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
      </label>
      <label className="energy-pick">
        <span>graphics card</span>
        <select value={gpu} onChange={(e) => setGpu(e.target.value)}>
          {data.gpus.map((g) => (
            <option key={g.id} value={g.id}>
              {g.name}
            </option>
          ))}
        </select>
      </label>
      <NumberField label="idle hours a day" value={idleText} onChange={setIdle} max={24} />
      <NumberField label="loaded hours a day" value={loadText} onChange={setLoad} max={24} />
      <NumberField label="days a year" value={daysText} onChange={setDays} max={366} />
      <NumberField label="price per kWh (optional)" value={priceText} onChange={setPrice} />
      <div className="mini">
        DC load: {data.idleDcWatts} W idle (illustrative), {n(data.loadDcWatts, 0)} W with the processor and card at
        their limits.
      </div>
      {!valid && (
        <div className="mini an-error">Hours must add to 24 or less, and days must be 366 or fewer.</div>
      )}
      {gap ? (
        <p className="energy-headline">
          At idle the {rating(gap.largePsuId)} W supply draws {n(gap.watts)} W more than the {rating(gap.smallPsuId)} W
          one on this page's estimate ({n(gap.lowWatts)} to {n(gap.highWatts)} W across the band).
          {valid && ` That is ${n((gap.watts * idle * days) / 1000)} kWh over ${n(idle * days, 0)} idle hours, and ${n((gap.watts * 8760) / 1000, 0)} kWh if left idle all year.`}
        </p>
      ) : (
        <p className="energy-headline">
          Only the {ref ? n(ref.psuRatingWatts, 0) : "largest"} W supply fits this build, so there is nothing to compare
          it with.
        </p>
      )}
      {data.rows.map((r) => (
        <div key={r.psuId} className="energy-row" data-psu={r.psuId}>
          <h3>
            {r.psuName}
            {r.reference ? " (smallest that fits)" : ""}
          </h3>
          {r.fits && r.idleWallWatts !== null && r.loadWallWatts !== null && ref ? (
            <>
              <div className="stat">
                <span>idle at the wall</span>
                <span>
                  {n(r.idleWallWatts)} W{!r.reference && ` (${signed(r.idleDiffWatts ?? 0)})`}
                </span>
              </div>
              <div className="stat">
                <span>loaded at the wall</span>
                <span>
                  {n(r.loadWallWatts)} W{!r.reference && ` (${signed(r.loadDiffWatts ?? 0)})`}
                </span>
              </div>
              {valid && (
                <div className="stat">
                  <span>kWh a year</span>
                  <span className="energy-kwh">
                    {n(kwh(r, idle, load, days), 0)}
                    {!r.reference && ` (${signed(kwh(r, idle, load, days) - kwh(ref, idle, load, days))})`}
                  </span>
                </div>
              )}
              {valid && price !== null && price >= 0 && (
                <div className="stat">
                  <span>cost a year</span>
                  <span>{n(kwh(r, idle, load, days) * price, 2)}</span>
                </div>
              )}
            </>
          ) : (
            <div className="stat">
              <span>does not fit</span>
              <span className="fit-no">over by {n(r.overBudgetWatts, 0)} W</span>
            </div>
          )}
          <div className="stat">
            <span>largest card later</span>
            <span>{r.largestCard ? r.largestCard.name : "none"}</span>
          </div>
        </div>
      ))}
      <Curves data={data} />
      <div className="mini">{data.notes}</div>
    </section>
  );
}

import { useEffect, useState } from "react";
import { fetchPlan } from "../api";
import type { PlanResponse, PlanYear } from "../types";

const num = (n: number) => Math.round(n).toLocaleString("en-US");

const W = 560;
const ROW = 17;
const LEFT = 130;
const RIGHT = 120;

interface Bar {
  label: string;
  used: number;
  idle: number;
}

// One resource over the years: two stacked bars a year (hyperconverged, then
// separate pools), needed capacity solid and idle capacity hatched. The idle
// figure is printed beside each bar, outside the fill, so no number depends on
// the colour behind it.
function Bars({ rows, unit, pick }: {
  rows: PlanYear[];
  unit: string;
  pick: (r: PlanYear) => [Bar, Bar];
}) {
  const pairs = rows.map(pick);
  const max = Math.max(...pairs.flat().map((b) => b.used + b.idle));
  const scale = (v: number) => (v / max) * (W - LEFT - RIGHT);
  const H = rows.length * (ROW * 2 + 10) + 4;
  return (
    <svg className="fy-svg" viewBox={`0 0 ${W} ${H}`} role="img"
      aria-label={`${unit} needed and idle in each year, hyperconverged against separate pools`}>
      <defs>
        <pattern id={`fy-hatch-${unit}`} width="6" height="6"
          patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <line x1="0" y1="0" x2="0" y2="6" className="fy-hatch" />
        </pattern>
      </defs>
      {pairs.map((pair, i) => {
        const y = i * (ROW * 2 + 10) + 2;
        return (
          <g key={rows[i].year}>
            <text className="fy-year" x={0} y={y + ROW + 4}>Year {rows[i].year}</text>
            {pair.map((b, j) => {
              const top = y + j * ROW;
              return (
                <g key={b.label}>
                  <text className="fy-label" x={LEFT - 6} y={top + 11} textAnchor="end">
                    {b.label}
                  </text>
                  <rect className={j ? "fy-pools" : "fy-hci"} x={LEFT} y={top + 2}
                    width={scale(b.used)} height={ROW - 4} />
                  <rect className="fy-idle" fill={`url(#fy-hatch-${unit})`}
                    x={LEFT + scale(b.used)} y={top + 2}
                    width={scale(b.idle)} height={ROW - 4} />
                  <text className="fy-value" x={LEFT + scale(b.used + b.idle) + 6} y={top + 11}>
                    {num(b.idle)} {unit} idle
                  </text>
                </g>
              );
            })}
          </g>
        );
      })}
    </svg>
  );
}

function Slider({ label, value, min, max, step, show, onChange }: {
  label: string;
  value: number;
  min: number;
  max: number;
  step: number;
  show: string;
  onChange: (v: number) => void;
}) {
  return (
    <label className="fy-slider">
      <span>{label}: <strong>{show}</strong></span>
      <input type="range" min={min} max={max} step={step} value={value}
        onChange={(e) => onChange(Number(e.target.value))} />
    </label>
  );
}

export function FiveYearPanel() {
  const [plan, setPlan] = useState<PlanResponse | null>(null);
  // null until the reader moves a slider: the default plan is a plain GET.
  const [inputs, setInputs] = useState<{ cores: number; tb: number; bays: number } | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    const t = window.setTimeout(() => {
      fetchPlan(
        inputs
          ? { coresGrowth: inputs.cores / 100, tbGrowth: inputs.tb / 100, hciBayHeadroom: inputs.bays }
          : undefined,
      )
        .then((p) => {
          if (!live) return;
          setPlan(p);
          setError(null);
        })
        .catch((e) => live && setError(String(e)));
    }, inputs ? 120 : 0);
    return () => {
      live = false;
      clearTimeout(t);
    };
  }, [inputs]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!plan) return null;

  const shown = inputs ?? {
    cores: Math.round(plan.inputs.coresGrowth * 100),
    tb: Math.round(plan.inputs.tbGrowth * 100),
    bays: plan.inputs.hciBayHeadroom,
  };
  const set = (patch: Partial<typeof shown>) => setInputs({ ...shown, ...patch });

  return (
    <div className="an-card fy">
      <h3>Five years</h3>
      <p className="mini">
        The same demand bought two ways, starting from this twin's estate:
        hyperconverged nodes that carry cores and storage together, or servers
        and storage bought separately.
      </p>
      <div className="fy-sliders">
        <Slider label="Core demand growth a year" value={shown.cores} min={0} max={50} step={5}
          show={`${shown.cores}%`} onChange={(cores) => set({ cores })} />
        <Slider label="Storage demand growth a year" value={shown.tb} min={0} max={50} step={5}
          show={`${shown.tb}%`} onChange={(tb) => set({ tb })} />
        <Slider label="Drive bay headroom" value={shown.bays} min={1} max={4} step={0.5}
          show={shown.bays === 1 ? "no spare bays" : `bays hold ${shown.bays}x a node's storage`}
          onChange={(bays) => set({ bays })} />
      </div>
      <p className="fy-verdict">{plan.verdict}</p>
      <h4>Cores</h4>
      <Bars rows={plan.rows} unit="cores" pick={(r) => [
        { label: `${num(r.hciNodes)} HCI nodes`, used: r.hciCores - r.hciIdleCores, idle: r.hciIdleCores },
        { label: `${num(r.poolsServers)} servers`, used: r.poolsCores - r.poolsIdleCores, idle: r.poolsIdleCores },
      ]} />
      <h4>Storage</h4>
      <Bars rows={plan.rows} unit="TB" pick={(r) => [
        { label: `${num(r.hciTb)} TB in nodes`, used: r.hciTb - r.hciIdleTb, idle: r.hciIdleTb },
        { label: `${num(r.poolsTb)} TB pooled`, used: r.poolsTb - r.poolsIdleTb, idle: r.poolsIdleTb },
      ]} />
      <p className="mini">
        Solid is needed, hatched is bought and idle. The upper bar of each year
        is hyperconverged, the lower one separate pools.
      </p>
      <ul className="mini">
        {plan.assumptions.map((a) => (
          <li key={a.label}>
            {a.label}: {a.value}
            {a.basis === "estimate" ? " (estimate)" : " (from this twin)"}
          </li>
        ))}
      </ul>
      {plan.notes.map((n) => (
        <p className="mini" key={n}>{n}</p>
      ))}
    </div>
  );
}

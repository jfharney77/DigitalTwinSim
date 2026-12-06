import { Gauge } from "./Gauge";
import type {
  Explain,
  FlashReadout,
  FlashSettings,
  SimState,
} from "../types";

// The flash write-amplification panel (PhysicsStorage/spec_flash_wear.md).
// Every number drawn here comes from the trace or from the response's
// `flash` read-out: the dials' defaults and ranges, the reference fill, the
// alert lines and the curve are all the backend's. This file holds layout
// and colours only.

// The instrument palette the other gauges and strips already use.
const OK = "#7fbf5a";
const WARN = "#e8c33d";
const HOT = "#e07b28";
const BAD = "#c8281e";
const NEUTRAL = "#8fa3bd";
const INK = "#e8edf4";
const DIM = "#8a95a5";
const ALERT_INK = [WARN, HOT, BAD];

function caveatFor(level: number): string {
  if (level <= 2)
    return (
      "This is a simple model of one idea: flash has to tidy up after " +
      "itself, and the fuller it is the more tidying each write causes. " +
      "It treats the whole array as a single layer of flash and assumes " +
      "every piece of data is equally likely to be rewritten. Real arrays " +
      "are cleverer than that. The spare-flash and rated-cycles sliders " +
      "are estimates that differ from drive to drive. None of these " +
      "numbers describes a particular product."
    );
  if (level >= 5)
    return (
      "Single FIFO-cleaned log, uniform overwrites. No second log layer, " +
      "no hot/cold separation. OP and P/E are estimates. Not a product's " +
      "behaviour."
    );
  return (
    "A mental model, not a product's behaviour: one log-structured layer, " +
    "cleaned oldest-first, under uniform random overwrites. Real arrays " +
    "stack an array log on each drive's own, and separate hot data from " +
    "cold. Over-provisioning and rated cycles are estimates and vary " +
    "widely by drive."
  );
}

function fmtYears(y: number | null): string {
  if (y === null) return "no writes";
  return y >= 100 ? `${y.toFixed(0)} y` : `${y.toFixed(1)} y`;
}

function Curve({
  readout,
  state,
  live,
}: {
  readout: FlashReadout;
  state: SimState | null;
  live: boolean;
}) {
  const W = 260;
  const H = 112;
  const L = 22;
  const R = 6;
  const T = 12;
  const B = 16;
  const pts = readout.curve;
  const yMax = Math.max(2, pts[pts.length - 1].writeAmplification);
  const x = (used: number) => L + (used / 100) * (W - L - R);
  const y = (wa: number) => H - B - ((wa - 1) / (yMax - 1)) * (H - T - B);
  const d = pts
    .map((p, i) => `${i === 0 ? "M" : "L"}${x(p.usedPct).toFixed(1)},${y(p.writeAmplification).toFixed(1)}`)
    .join(" ");
  const at = (used: number) =>
    pts.reduce((best, p) => (Math.abs(p.usedPct - used) < Math.abs(best.usedPct - used) ? p : best));
  const summary =
    `Write amplification against capacity used, at ${readout.overprovisionPct}% over-provisioning: ` +
    [readout.referenceUsedPct, ...readout.alertUsedPct]
      .map((u) => `×${at(u).writeAmplification.toFixed(2)} at ${u}% used`)
      .join(", ") +
    (live && state
      ? `. Now ×${state.writeAmplification.toFixed(2)} at ${state.usedPct.toFixed(0)}% used.`
      : ".");

  return (
    <div className="flash-curve">
      <div className="mini strip-title">
        <span>write amplification against fill</span>
        <span>{`×${at(readout.referenceUsedPct).writeAmplification.toFixed(2)} at ${readout.referenceUsedPct}%`}</span>
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={summary}>
        <rect x={0} y={0} width={W} height={H} fill="#0d1420" stroke="#1f2935" strokeWidth={0.5} />
        <line x1={L} y1={y(1)} x2={W - R} y2={y(1)} stroke="#1f2935" strokeWidth={0.6} />
        <line
          x1={x(readout.referenceUsedPct)} y1={T} x2={x(readout.referenceUsedPct)} y2={H - B}
          stroke={NEUTRAL} strokeWidth={0.7} strokeDasharray="1 3"
        />
        <text x={x(readout.referenceUsedPct)} y={H - 5} textAnchor="middle" fill={DIM}
          fontSize={7} fontFamily="monospace">
          {`${readout.referenceUsedPct}% ref`}
        </text>
        {readout.alertUsedPct.map((u, i) => (
          <g key={u}>
            <line
              x1={x(u)} y1={T} x2={x(u)} y2={H - B}
              stroke={ALERT_INK[Math.min(i, ALERT_INK.length - 1)]}
              strokeWidth={0.8} strokeDasharray="3 2"
            />
            <text x={x(u)} y={H - 5} textAnchor="middle" fill={DIM} fontSize={7}
              fontFamily="monospace">
              {u}
            </text>
          </g>
        ))}
        <text x={L - 3} y={y(1) + 2.5} textAnchor="end" fill={DIM} fontSize={7}
          fontFamily="monospace">×1</text>
        <text x={L - 3} y={y(yMax) + 2.5} textAnchor="end" fill={DIM} fontSize={7}
          fontFamily="monospace">{`×${yMax.toFixed(1)}`}</text>
        <text x={x(0)} y={H - 5} textAnchor="start" fill={DIM} fontSize={7}
          fontFamily="monospace">0% used</text>
        <path d={d} fill="none" stroke={HOT} strokeWidth={1.4} />
        {live && state && (
          <g className="flash-now">
            <circle cx={x(state.usedPct)} cy={y(Math.min(state.writeAmplification, yMax))}
              r={3.2} fill={INK} stroke="#0d1420" strokeWidth={1} />
            <text
              x={Math.min(x(state.usedPct) + 6, W - R - 30)}
              y={Math.max(y(Math.min(state.writeAmplification, yMax)) - 5, T + 6)}
              fill={INK} fontSize={8} fontFamily="monospace"
            >
              {`×${state.writeAmplification.toFixed(2)}`}
            </text>
          </g>
        )}
      </svg>
    </div>
  );
}

export function FlashPanel({
  state,
  trace,
  readout,
  flash,
  onChange,
  explains,
  explainOn,
  level,
}: {
  state: SimState | null;
  trace: SimState[];
  readout: FlashReadout | null;
  flash: FlashSettings | null;
  onChange: (f: FlashSettings | null) => void;
  explains: Explain[];
  explainOn: boolean;
  level: number;
}) {
  const on = flash !== null;
  const s = state;
  const live = on && !!readout?.flashPool && !!s?.flashModel;
  const explain = explains.find((e) => e.id === "flash-wear");
  const est = (key: string) => (readout?.estimated.includes(key) ? " · estimate" : "");

  // Gauge scales come from the data: the curve's top for write
  // amplification, the longest life in this run for years.
  const waMax = readout ? Math.max(2, readout.curve[readout.curve.length - 1].writeAmplification) : 2;
  const [waLow, waHigh] = readout?.waLogThresholds ?? [waMax, waMax];
  const yearsMax = Math.max(1, ...trace.map((t) => t.yearsToRatedWear ?? 0));
  const cfPct = s ? 100 * s.ceilingFactor : 100;
  const cfMax = Math.max(100, ...trace.map((t) => 100 * t.ceilingFactor)) * 1.1;

  return (
    <div className="an-panel flash-panel">
      <h2>Flash</h2>
      <label className="field flash-toggle">
        <input
          type="checkbox"
          checked={on}
          onChange={(e) =>
            onChange(e.target.checked ? { overprovisionPct: null, peCycles: null } : null)
          }
        />
        <span>Fill moves the write ceiling and wears the flash</span>
      </label>

      {readout && !readout.flashPool && (
        <div className="mini flash-note">
          This pool is HDD. A disk overwrites in place, so there is no write
          amplification to model and no flash to wear: the ceiling does not
          move with fill.
        </div>
      )}
      {readout && readout.flashPool && !on && (
        <div className="mini flash-note">
          Off: a full array performs like an empty one in this run. The curve
          shows what the model would apply.
        </div>
      )}

      {on && readout && readout.flashPool && (
        <>
          <label className="field">
            {`Over-provisioning ${flash.overprovisionPct ?? readout.overprovisionPct}%${est("overprovisionPct")}`}
            <input
              type="range"
              min={readout.overprovisionPctRange[0]}
              max={readout.overprovisionPctRange[1]}
              step={1}
              value={flash.overprovisionPct ?? readout.overprovisionPct}
              onChange={(e) => onChange({ ...flash, overprovisionPct: +e.target.value })}
            />
          </label>
          <label className="field">
            {`Rated program/erase cycles ${(flash.peCycles ?? readout.peCycles).toLocaleString("en-US")}${est("peCycles")}`}
            <input
              type="range"
              min={readout.peCyclesRange[0]}
              max={readout.peCyclesRange[1]}
              step={readout.peCyclesRange[0]}
              value={flash.peCycles ?? readout.peCycles}
              onChange={(e) => onChange({ ...flash, peCycles: +e.target.value })}
            />
          </label>
        </>
      )}

      {live && s && (
        <div className="gauge-row flash-gauges">
          <Gauge label="write amplification" unit="×" value={s.writeAmplification} min={1} max={waMax}
            bands={[{ to: waLow, color: OK }, { to: waHigh, color: WARN }, { to: waMax, color: BAD }]}
            ticks={[waLow, waHigh].filter((t) => t < waMax)}
            format={(v) => `×${v.toFixed(2)}`} />
          <Gauge label="ceiling vs reference" unit="%" value={cfPct} min={0} max={cfMax}
            bands={[{ to: cfMax, color: NEUTRAL }]} ticks={[100]}
            format={(v) => `${v.toFixed(0)}%`} />
          <Gauge label="years to rated wear" unit=" y" value={s.yearsToRatedWear ?? yearsMax}
            min={0} max={yearsMax}
            bands={[{ to: yearsMax, color: NEUTRAL }]}
            format={() => fmtYears(s.yearsToRatedWear)} />
        </div>
      )}

      {readout && readout.flashPool && <Curve readout={readout} state={s} live={live} />}

      {live && s && (
        <>
          <div className="stat"><span>live fraction of flash α</span><span>{`${(100 * s.liveFraction).toFixed(1)}%`}</span></div>
          <div className="stat"><span>flash writes per host write</span><span>{`×${s.writeAmplification.toFixed(2)}`}</span></div>
          <div className="stat">
            <span>{`write cost vs ${readout!.referenceUsedPct}% used`}</span>
            <span>{`×${s.writeCostFactor.toFixed(2)}`}</span>
          </div>
          <div className="stat">
            <span>ceiling vs reference</span>
            <span>{`${cfPct.toFixed(0)}% · ${s.iopsCapacityK.toFixed(0)}k IOPS`}</span>
          </div>
          <div className="stat"><span>host writes</span><span>{`${s.hostTbDay.toFixed(1)} TB/day`}</span></div>
          <div className="stat"><span>flash programmed</span><span>{`${s.flashTbDay.toFixed(1)} TB/day`}</span></div>
          <div className="stat"><span>years to rated wear</span><span>{fmtYears(s.yearsToRatedWear)}</span></div>
          <div className="stat"><span>rated cycles used this run</span><span>{`${s.wearPct.toFixed(3)}%`}</span></div>
        </>
      )}

      {explainOn && explain && (
        <div className="mini explain-card">
          <div className="explain-eq">{explain.equation}</div>
          {live && s && (
            <div className="explain-live">
              {`×${s.writeAmplification.toFixed(2)} at α = ${s.liveFraction.toFixed(2)}; ceiling × ${s.ceilingFactor.toFixed(2)}`}
            </div>
          )}
          <div>{explain.explanation}</div>
          <div className="explain-chain">{explain.inputs.join(" → ")}</div>
        </div>
      )}

      <div className="mini flash-caveat">{caveatFor(level)}</div>
    </div>
  );
}

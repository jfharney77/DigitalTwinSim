import { useState } from "react";
import { describe, strip, verdict } from "../coordStrip";
import type { Coordination, RackLoad, SimState } from "../types";

// DCI-389: the two breakers' instantaneous bands on one current axis, with
// the fault a short would draw marked on it. The bands are the standard's
// curve types; the fault current is the twin's estimate from the source
// impedance and the cord.

const W = 300;
const ROW_H = 16;
const TOP = 16;

export function CoordStrip({
  coordination,
  state,
  loads,
  onShort,
}: {
  coordination: Coordination;
  state: SimState | null;
  loads: RackLoad[];
  onShort?: (slot: number) => void;
}) {
  const c = coordination;
  const g = strip(c, W);
  const loaded = loads.map((ld, i) => ({ ld, i })).filter(({ ld }) => ld.powerW > 0);
  const [slot, setSlot] = useState(loaded[0]?.i ?? 0);
  const h = TOP + g.rows.length * (ROW_H + 6) + 16;
  const happened = state?.faultAmps !== undefined;
  const dark = (state?.feedOpen?.length ?? 0) > 0;

  return (
    <div className="coord-strip">
      <div className="mini strip-title">
        <span>Short circuit: which breaker opens</span>
        <span>{`about ${Math.round(c.prospectiveFaultAmps)} A (estimate)`}</span>
      </div>
      <svg
        className="coord-svg"
        viewBox={`0 0 ${W} ${h}`}
        role="img"
        aria-label={describe(c)}
      >
        <defs>
          <pattern id="coord-may" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <line className="coord-hatch" x1="0" y1="0" x2="0" y2="5" />
          </pattern>
        </defs>
        {g.rows.map((r, i) => {
          const y = TOP + i * (ROW_H + 6);
          return (
            <g key={r.role} className={`coord-row coord-${r.role}`}>
              <rect className="coord-track" x={0} y={y} width={W} height={ROW_H} />
              <rect className="coord-may" x={r.mayX} y={y} width={r.sureX - r.mayX} height={ROW_H} fill="url(#coord-may)" />
              <rect className="coord-sure" x={r.sureX} y={y} width={W - r.sureX} height={ROW_H} />
              <text className="coord-name" x={4} y={y + ROW_H - 4}>
                {r.role === "phase" ? `phase ${r.name}` : `feed ${r.name}`}
              </text>
            </g>
          );
        })}
        <line className="coord-needle" x1={g.needleX} x2={g.needleX} y1={TOP - 6} y2={h - 14} />
        <text
          className="coord-needle-label"
          x={g.needleX}
          y={8}
          textAnchor={g.needleX > W - 40 ? "end" : "middle"}
        >
          {`${Math.round(g.needleAmps)} A`}
        </text>
        {g.ticks.map((t) => (
          <text key={t.label} className="coord-tick" x={t.x} y={h - 3} textAnchor="middle">
            {t.label}
          </text>
        ))}
      </svg>
      <div className="mini coord-key">
        <span><i className="coord-key-may" /> may trip</span>
        <span><i className="coord-key-sure" /> sure to trip</span>
        <span><i className="coord-key-needle" /> the short</span>
      </div>
      <div className="mini coord-verdict">{verdict(c)}</div>
      {c.feed && c.limitAmps != null && c.limitLoopOhm != null && (
        <div className="stat">
          <span>selective below</span>
          <span>{`${Math.round(c.limitAmps)} A · loop of ${c.limitLoopOhm.toFixed(2)} Ω or more`}</span>
        </div>
      )}
      <div className="stat">
        <span>fault loop (estimate)</span>
        <span>{`${c.sourceOhm.toFixed(2)} Ω source + ${c.cableOhm.toFixed(3)} Ω cord`}</span>
      </div>
      {happened && (
        <div className="stat coord-outcome">
          <span>the short at the cursor</span>
          <span>
            {dark
              ? "feed breaker open: whole PDU dark"
              : state?.branchTrip === "no"
                ? "under the phase breaker's band: its thermal release decides"
                : "phase breaker open: one phase dark"}
          </span>
        </div>
      )}
      {onShort && loaded.length > 0 && (
        <div className="coord-short-row">
          <select
            aria-label="Which cord shorts"
            value={slot}
            onChange={(e) => setSlot(+e.target.value)}
          >
            {loaded.map(({ ld, i }) => (
              <option key={i} value={i}>{`${ld.label} (phase ${ld.phase})`}</option>
            ))}
          </select>
          <button onClick={() => onShort(slot)}>Short this cord now</button>
        </div>
      )}
      <div className="mini">
        The bands are the standard curve types: B trips instantly between 3
        and 5 times its rating, C between 5 and 10, D between 10 and 20. The
        source impedance and the cord are this twin's estimates. Only the
        instantaneous bands are compared; no maker's selectivity table is
        used, and a UPS inverter's fault limit is not modelled.
      </div>
    </div>
  );
}

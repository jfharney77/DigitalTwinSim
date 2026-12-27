import type { Explain, LoopPressure, NpshTables, SimEvent, SimState } from "../types";
import { DEFAULT_LOOP_PRESSURE } from "../types";
import { MARGIN_LINE, ladder, suctionSentence, suctionStatus } from "../suction";

// Suction pressure and cavitation (DCI-318). Off, the run carries no
// absolute pressure at all. On, the engine works out the pressure at the
// pumps' inlet from the expansion tank, the site's altitude, the strainer
// and the return temperature, and compares it with what the pumps need.
// Every pump, tank and vent figure is an estimate: Dell publishes none.

const W = 100;
const BAR_Y = 3;
const BAR_H = 5;

// The drawing carries marks only. Their names and values are HTML beside
// it (the key and the read-outs): in a 300 px side panel, text inside the
// drawing was under 8 px and the labels ran into each other.
function LadderView({ state, plain }: { state: SimState; plain: boolean }) {
  const l = ladder(state);
  const x = (f: number) => 2 + f * (W - 4);
  const status = suctionStatus(state);
  const sentence = suctionSentence(state, plain);
  return (
    <>
      <svg
        className={`suction-ladder suction-${status}`}
        viewBox={`0 0 ${W} 12`}
        role="img"
        aria-label={
          `Absolute pressure from 0 to ${l.max} kPa. Vapour pressure ${(state.vapourKpa ?? 0).toFixed(1)} kPa, ` +
          `the pumps need ${l.needKpa.toFixed(1)} kPa, pump inlet ${(state.suctionKpaAbs ?? 0).toFixed(1)} kPa, ` +
          `room ${(state.roomKpaAbs ?? 0).toFixed(1)} kPa, top of the rack ${(state.highPointKpaAbs ?? 0).toFixed(1)} kPa. ${sentence}`
        }
      >
        <rect className="suction-track" x={x(0)} y={BAR_Y} width={x(1) - x(0)} height={BAR_H} rx={0.6} />
        <rect className="suction-vapour" x={x(0)} y={BAR_Y} width={x(l.vapour) - x(0)} height={BAR_H} />
        <rect className="suction-need" x={x(l.vapour)} y={BAR_Y} width={Math.max(x(l.need) - x(l.vapour), 0)} height={BAR_H} />
        <line className="suction-room" x1={x(l.room)} x2={x(l.room)} y1={BAR_Y - 1.6} y2={BAR_Y + BAR_H + 1.6} />
        {/* Pump inlet: the mark the bands are read against. */}
        <line className="suction-inlet" x1={x(l.suction)} x2={x(l.suction)} y1={BAR_Y - 2.4} y2={BAR_Y + BAR_H + 1} />
        <path className="suction-top"
              d={`M ${x(l.top)} ${BAR_Y + BAR_H + 0.4} l -1.6 3 h 3.2 z`} />
      </svg>
      <div className="mini suction-scale"><span>0</span><span>{l.max} kPa absolute</span></div>
    </>
  );
}

export function SuctionPanel({
  loopPressure,
  state,
  level,
  tables,
  explains,
  explainOn,
  onChange,
  onEvent,
}: {
  loopPressure: LoopPressure | null;
  state: SimState | null;
  level: number;
  tables: NpshTables | null;
  explains: Explain[];
  explainOn: boolean;
  onChange: (p: LoopPressure | null) => void;
  onEvent: (e: SimEvent) => void;
}) {
  const p = loopPressure;
  const plain = level <= 2;
  const set = (patch: Partial<LoopPressure>) =>
    onChange({ ...(p ?? DEFAULT_LOOP_PRESSURE), ...patch });
  const live = state?.roomKpaAbs != null ? state : null;
  const status = live ? suctionStatus(live) : null;
  const explain = explains.find((e) => e.id === "npsh");
  const now = state?.t ?? 0;
  return (
    <div className="an-panel suction-panel">
      <h2>Suction pressure</h2>
      <label className="suction-toggle">
        <input
          type="checkbox"
          checked={p !== null}
          onChange={(e) => onChange(e.target.checked ? DEFAULT_LOOP_PRESSURE : null)}
        />
        Model the loop's pressure
      </label>
      <span className="mini">
        {plain
          ? "A pump can only pull liquid in if the liquid arriving is under enough pressure. Too little, and the warm liquid boils inside the pump (cavitation). In a sealed loop a small tank of gas sets that pressure. Switch this on to see whether the pumps have enough."
          : "Off: the run carries no absolute pressure. On: the expansion tank, the altitude, the strainer and the return temperature give NPSH available, compared with what each running pump needs."}
      </span>
      {p && (
        <>
          <label className="field">
            Site altitude {p.siteAltitudeM.toFixed(0)} m
            <input
              type="range" min={0} max={3000} step={100} value={p.siteAltitudeM}
              onChange={(e) => set({ siteAltitudeM: +e.target.value })}
            />
          </label>
          <label className="field">
            Tank fill pressure {p.tankFillKpaG.toFixed(0)} kPa gauge
            <input
              type="range" min={0} max={300} step={5} value={p.tankFillKpaG}
              onChange={(e) => set({ tankFillKpaG: +e.target.value })}
            />
          </label>
          <label className="field cfg-row">
            <span className="cfg-label">Tank joins at the</span>
            <select
              className="suction-side"
              value={p.tankLocation}
              onChange={(e) => set({ tankLocation: e.target.value as LoopPressure["tankLocation"] })}
            >
              <option value="suction">Pump suction</option>
              <option value="discharge">Pump discharge</option>
            </select>
          </label>
          <label className="field">
            Top of the rack {p.highPointM.toFixed(1)} m above the tank
            <input
              type="range" min={0} max={4} step={0.5} value={p.highPointM}
              onChange={(e) => set({ highPointM: +e.target.value })}
            />
          </label>
          <div className="btnrow suction-events">
            <button onClick={() => onEvent({ atS: now, action: "lose-tank-charge" })}>
              Lose the tank charge now
            </button>
            <button onClick={() => onEvent({ atS: now, action: "load-strainer", value: 4 })}>
              Load the strainer (4×) now
            </button>
          </div>
          {live && (
            <>
              <LadderView state={live} plain={plain} />
              <div className="mini suction-legend">
                <span><span className="suction-key suction-key-vapour" />{plain ? "boils below here" : "vapour pressure"}</span>
                <span><span className="suction-key suction-key-need" />{plain ? "what the pumps need on top" : "NPSH needed"}</span>
                <span><span className="suction-key suction-key-inlet" />{plain ? "pressure at the pumps" : "pump inlet"}</span>
                <span><span className="suction-key suction-key-room" />{plain ? "the room" : "room pressure"}</span>
                <span><span className="suction-key suction-key-top" />{plain ? "top of the rack" : "top of rack"}</span>
              </div>
              <div className={`mini suction-verdict${status === "cavitating" ? " rule-error" : status === "warning" ? " rule-warning" : ""}`}>
                {suctionSentence(live, plain)}
              </div>
              <div className="suction-readouts">
                <div className="stat"><span>{plain ? "tank gauge" : "tank, gauge"}</span><span>{live.tankKpaG?.toFixed(0)} kPa</span></div>
                <div className="stat"><span>{plain ? "pressure in front of the pumps" : "pump inlet, absolute"}</span><span>{live.suctionKpaAbs?.toFixed(1)} kPa</span></div>
                <div className="stat"><span>{plain ? "pressure at which the coolant boils" : "vapour pressure at the return"}</span><span>{live.vapourKpa?.toFixed(1)} kPa</span></div>
                <div className="stat"><span>{plain ? "spare pressure, as metres of liquid" : "NPSH available"}</span><span>{live.npshaM?.toFixed(1)} m</span></div>
                <div className="stat"><span>{plain ? "what each pump needs" : "NPSH needed (flow² law: " + (live.npshrQuadraticM ?? 0).toFixed(1) + " m)"}</span><span>{live.npshrM?.toFixed(1)} m</span></div>
                <div className="stat"><span>{plain ? "have ÷ need" : "ratio"}</span><span className="suction-ratio">{live.npshRatio != null ? live.npshRatio.toFixed(2) : "—"}</span></div>
                {live.npshLimitedLpm != null && (
                  <div className="stat"><span>{plain ? "flow the boiling pumps can still hold" : "flow held by cavitation"}</span><span>{live.npshLimitedLpm.toFixed(0)} L/min</span></div>
                )}
                <div className="stat"><span>{plain ? "top of the rack against the room" : "top of rack − room"}</span><span>{((live.highPointKpaAbs ?? 0) - (live.roomKpaAbs ?? 0)).toFixed(0)} kPa</span></div>
              </div>
            </>
          )}
          {explainOn && explain && (
            <div className="mini explain-card">
              <div className="explain-eq">{explain.equation}</div>
              <div>{explain.explanation}</div>
              <div className="explain-chain">{explain.inputs.join(" → ")}</div>
            </div>
          )}
          {tables && (
            <details className="suction-cases">
              <summary>Worked cases at the design flow</summary>
              <table className="mini manifold-table suction-table">
                <thead>
                  <tr><th>Case</th><th>Have m</th><th>Need m</th><th>Ratio</th><th>Flow² law</th></tr>
                </thead>
                <tbody>
                  {tables.cases.map((c) => (
                    <tr key={c.id} className={c.ratio < 1 ? "hottest" : ""}>
                      <td>{c.label}</td>
                      <td>{c.npshaM.toFixed(1)}</td>
                      <td>{c.npshrM.toFixed(1)}</td>
                      <td>{c.ratio.toFixed(2)}</td>
                      <td>{c.ratioSpec.toFixed(2)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <span className="mini">
                Tank pressure as stated in each case, strainer clean (15 kPa
                with the suction pipe) or at four times clean (45 kPa). The
                last column uses a need that grows with flow squared and no
                floor; a measured small-pump curve does not follow it.
              </span>
            </details>
          )}
          <span className="mini">
            Estimates: the pumps' need (2.0 m at the design point), the
            tank, the strainer and the {MARGIN_LINE} warning line. Dell
            publishes no C7000 suction data. Read from sources: the standard
            atmosphere, water's vapour pressure (NIST), the coolant's
            density (Dow) and the definition of the need as a 3% head drop
            (ANSI/HI 9.6.1). Vapour pressure is Raoult's law on the water;
            pure water would read about a tenth higher. Dissolved gas comes
            out of solution before vapour forms and is not modelled.
          </span>
        </>
      )}
    </div>
  );
}

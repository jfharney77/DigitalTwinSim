import type { Explain, FanBackflow, SimEvent, SimState, Summary } from "../types";
import { fanActions, fanStates, speedLine, stateLabel, wallAdvice, zoneLine } from "../fanWall";
import type { FanAction } from "../fanWall";
import { humidityLine, leansOn, percent, ratioLine, years } from "../siteAir";

// Two optional read-outs. The fan wall appears with the network airflow
// model (DCI-298), the site-air card with a humidity set (DCI-288). Both
// show the backend's numbers; the wording helpers are pure and tested.

function ExplainCard({ explain, on }: { explain?: Explain; on: boolean }) {
  if (!on || !explain) return null;
  return (
    <div className="mini explain-card">
      <div className="explain-eq">{explain.equation}</div>
      <div>{explain.explanation}</div>
      <div className="explain-chain">{explain.inputs.join(" → ")}</div>
    </div>
  );
}

export function FanWallPanel({
  state,
  events,
  fanCount,
  backflow,
  onFanAction,
  explain,
  explainOn = false,
}: {
  state: SimState | null;
  events: SimEvent[];
  fanCount: number;
  backflow: FanBackflow;
  onFanAction: (action: FanAction["action"], index: number) => void;
  explain?: Explain;
  explainOn?: boolean;
}) {
  if (!state || !state.zoneCfm) return null;
  const states = fanStates(events, state.t, fanCount, backflow);
  const shortfall = state.nearZoneShortfallPct ?? 0;
  const advice = wallAdvice(states, shortfall);
  return (
    <div className="an-panel fan-wall">
      <h2>Fan wall</h2>
      <div className="stat">
        <span>air through each duct</span>
        <span className="zone-flows">{zoneLine(state.zoneCfm)}</span>
      </div>
      {state.zoneRpmPct && (
        <div className="stat">
          <span>fan speed in each duct</span>
          <span className="zone-speeds">{speedLine(state.zoneRpmPct)}</span>
        </div>
      )}
      <div className="stat">
        <span>air coming back through dead fans</span>
        <span className="backflow">{(state.backflowCfm ?? 0).toFixed(1)} CFM</span>
      </div>
      <div className="stat">
        <span>worst duct, below a healthy wall</span>
        <span className="shortfall">{shortfall.toFixed(0)}%</span>
      </div>
      {advice && <div className="mini wall-advice">{advice}</div>}
      <ul className="fan-list">
        {states.map((st, i) => (
          <li key={i} className="mini">
            <span>Fan {i + 1}: {stateLabel(st)}</span>
            <span className="btnrow">
              {fanActions(st, i).map((a) => (
                <button key={a.action} onClick={() => onFanAction(a.action, i)}>
                  {a.label}
                </button>
              ))}
            </span>
          </li>
        ))}
      </ul>
      <div className="mini">
        Estimates: the fan curve, the duct resistances and what a dead fan
        lets through are ours, not Dell's. The order of the outcomes holds
        across the range we tried; the percentages do not.
        {state.zoneRpmPct && " Zone-first control is this twin's controller, not Dell's firmware."}
      </div>
      <ExplainCard explain={explain} on={explainOn} />
    </div>
  );
}

export function SiteAirPanel({
  state,
  summary,
  explain,
  explainOn = false,
}: {
  state: SimState | null;
  summary: Summary | null;
  explain?: Explain;
  explainOn?: boolean;
}) {
  const air = summary?.siteAir;
  if (!air) return null;
  const lean = leansOn(air);
  return (
    <div className="an-panel site-air">
      <h2>Site air</h2>
      {state?.condensing && (
        <div className="mini rule-error">
          Water is condensing: a part is colder than the dew point
        </div>
      )}
      <div className="stat">
        <span>air class (ISA-71.04)</span>
        <span className="air-class">{air.isaClass}</span>
      </div>
      <div className="stat">
        <span>humidity at the board, now</span>
        <span className="board-rh">
          {state?.boardRhPct !== undefined ? `${state.boardRhPct.toFixed(0)}%` : "—"}
          {state?.dewPointC != null ? ` · dew point ${state.dewPointC.toFixed(1)} °C` : ""}
        </span>
      </div>
      <div className="mini humidity-line">{humidityLine(air)}</div>
      {air.condensingSeconds > 0 && (
        <div className="stat">
          <span>time with a part below the dew point</span>
          <span className="condensing-seconds">{air.condensingSeconds.toFixed(0)} s</span>
        </div>
      )}
      {air.metals.map((m) => (
        <div key={m.metal} className="metal">
          <div className="stat">
            <span>{m.metal}, at the board</span>
            <span>{m.boardRateAMonth.toFixed(0)} Å/month · {m.severity} outside</span>
          </div>
          <div className="mini">{ratioLine(m)} · median life {years(m.medianYears)}</div>
        </div>
      ))}
      <div className="stat">
        <span>boards lost in five years</span>
        <span className="five-year-loss">{percent(air.lossFiveYearsPct)} · {air.bindingMetal} decides</span>
      </div>
      {lean && <div className="mini">Leans most on our {lean}</div>}
      <div className="mini">{air.note}</div>
      <ExplainCard explain={explain} on={explainOn} />
    </div>
  );
}

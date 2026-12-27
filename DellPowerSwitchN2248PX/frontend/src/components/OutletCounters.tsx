import type { Arithmetic, OutletPhase, OutletState } from "../types";
import { feedLabel, fmtW, portRuns } from "../ports";

const PHASE_LABEL: Record<OutletPhase, string> = {
  off: "off, cord not live",
  boot: "switch up, no devices",
  plug: "devices plugged in",
  "second-supply": "second supply added",
  "high-line": "moved to 240 V",
  fill: "every port in use",
  "supply-lost": "one supply pulled",
  restored: "supply replaced",
};

function fmtElapsed(s: number): string {
  if (s < 600) return `t+${s}s`;
  if (s < 7200) return `t+${Math.round(s / 6) / 10} min`;
  if (s < 2 * 86400) return `t+${Math.round(s / 360) / 10} h`;
  return `t+${Math.round(s / 86400)} days`;
}

export function OutletCounters({
  state,
  arithmetic,
  stepIndex,
  stepCount,
}: {
  state: OutletState | null;
  arithmetic: Arithmetic | null;
  stepIndex: number;
  stepCount: number;
}) {
  const on = !!state && state.switchOn;
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <div className="stat">
        <span>phase</span>
        <span>{state ? PHASE_LABEL[state.phase] : "—"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat">
        <span>closet circuit</span>
        <span className="line-voltage">{state ? feedLabel(state.lineVoltage, state.line) : "—"}</span>
      </div>
      <div className="stat">
        <span>supplies installed</span>
        <span>{state ? `${state.suppliesInstalled} of 2` : "—"}</span>
      </div>
      <div className="stat">
        <span>supplies deliver</span>
        <span>{on ? fmtW(state!.supplyOutputW) : "—"}</span>
      </div>
      <div className="stat">
        <span>switch itself, at most</span>
        <span>{on ? fmtW(state!.switchDrawW) : "—"}</span>
      </div>
      <div className="stat">
        <span>PoE budget (Dell)</span>
        <span className="poe-budget">{state ? fmtW(state.poeBudgetW) : "—"}</span>
      </div>
      <div className="stat">
        <span>reserved for powered ports</span>
        <span className="poe-reserved">{state ? fmtW(state.poeReservedW) : "—"}</span>
      </div>
      <div className="stat">
        <span>devices ask for</span>
        <span>{state ? fmtW(state.poeDemandW) : "—"}</span>
      </div>
      <div className="stat">
        <span>asked for beyond the budget</span>
        <span>{state ? fmtW(state.shortfallW) : "—"}</span>
      </div>
      <div className="stat">
        <span>drawn by devices (estimate)</span>
        <span>{state ? fmtW(state.poeDrawnW) : "—"}</span>
      </div>
      <table className="cmp-table">
        <thead>
          <tr>
            <th>{state ? `${state.devicesConnected} devices` : "devices"}</th>
            <th>cameras</th>
            <th>access points</th>
            <th>all</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>powered</td>
            <td>{state ? state.camerasPowered : "—"}</td>
            <td>{state ? state.apsPowered : "—"}</td>
            <td className="cmp-ours ports-powered">{state ? state.portsPowered : "—"}</td>
          </tr>
          <tr>
            <td>denied</td>
            <td />
            <td />
            <td className="cmp-ours">{state ? state.portsDenied : "—"}</td>
          </tr>
          <tr>
            <td>turned off on this step</td>
            <td />
            <td />
            <td className="cmp-ours ports-shed">{state ? state.portsShed : "—"}</td>
          </tr>
        </tbody>
      </table>
      {state && state.shedOrder.length > 0 && (
        <div className="mini shed-order">
          Turned off, {fmtW(state.shedW)}: ports {portRuns(state.shedOrder)}. The order was
          port {state.shedOrder[0]} first and port {state.shedOrder[state.shedOrder.length - 1]} last.
        </div>
      )}
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? fmtElapsed(state.elapsedSeconds) : "t+0s"}</span>
      </div>
      {arithmetic && (
        <div className="mini formula">
          One supply: {fmtW(arithmetic.psuLowW)} − {arithmetic.ownDrawW} on 100 to 120 V,{" "}
          {fmtW(arithmetic.psuHighW)} − {arithmetic.ownDrawW} on 200 to 240 V. Every port at
          full power: {arithmetic.type2Ports} × {arithmetic.type2W} + {arithmetic.type3Ports} ×{" "}
          {arithmetic.type3W} = {fmtW(arithmetic.portSumW)}.
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        The budget on each step is Dell's printed figure for that feed. What
        is reserved is that budget handed to the plugged-in ports in priority
        order, computed, not typed in. The low-line budgets were read from
        Dell on 2026-12-18; the high-line budgets are quoted and were not
        re-read. The school wing, its devices, their watts and the timings
        are illustrative.
      </div>
    </div>
  );
}

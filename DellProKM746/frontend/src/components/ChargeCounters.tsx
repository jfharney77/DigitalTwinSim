import type { CellFigures, CellMode, CellPhase, CellState } from "../types";
import { formatDay, formatDays, formatJoules, formatSeconds, formatVolts } from "../cellGeometry";

const PHASE_LABEL: Record<CellPhase, string> = {
  full: "full charge",
  typing: "in use, voltage falling",
  cutoff: "at the cut-off, off",
  turbo: "five seconds from the cut-off",
  day: "the day those seconds bought",
  drawer: "a year unused",
  "no-turbo": "five seconds from below the cut-off",
  recharge: "full charge from below the cut-off",
};

const MODE_LABEL: Record<CellMode, string> = {
  "in-use": "in use",
  off: "off, at the cut-off",
  charging: "on the charger",
  stored: "unused, below the cut-off",
};

export function ChargeCounters({
  state,
  stepIndex,
  stepCount,
  cell,
  estimateNote,
  drawerNote,
}: {
  state: CellState | null;
  stepIndex: number;
  stepCount: number;
  cell: CellFigures | null;
  estimateNote: string;
  drawerNote: string;
}) {
  return (
    <>
      <div className="an-panel">
        <h2>Telemetry</h2>
        <div className="stat">
          <span>phase</span>
          <span>{state ? PHASE_LABEL[state.phase] : "—"}</span>
        </div>
        <div className="stat">
          <span>step</span>
          <span>
            {stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}
            {state ? ` · ${formatDay(state.day)}` : ""}
          </span>
        </div>
        <div className="stat">
          <span>cell voltage</span>
          <span className="hero">{state ? formatVolts(state.cellV) : "—"}</span>
        </div>
        <div className="stat">
          <span>usable energy</span>
          <span>{state ? formatJoules(state.usableJ) : "—"}</span>
        </div>
        <div className="stat">
          <span>below the cut-off</span>
          <span>{state ? formatJoules(state.belowCutoffJ) : "—"}</span>
        </div>
        <div className="stat">
          <span>days of typing left</span>
          <span>{state ? formatDays(state.daysLeft) : "—"}</span>
        </div>
        <div className="stat">
          <span>keyboard</span>
          <span>{state ? MODE_LABEL[state.mode] : "—"}</span>
        </div>
        <div className="stat">
          <span>charge needed to reach the cut-off</span>
          <span>{state ? formatSeconds(state.secondsToCutoff) : "—"}</span>
        </div>
        <div className="stat">
          <span>this step's charge</span>
          <span>
            {state && state.stepChargeS > 0
              ? `${formatSeconds(state.stepChargeS)}: +${formatJoules(state.stepAddedJ)}, ${formatJoules(
                  state.stepUsableAddedJ,
                )} usable`
              : "none"}
          </span>
        </div>
        <div className="stat">
          <span>leaked so far</span>
          <span>{state ? formatJoules(state.leakedJ) : "—"}</span>
        </div>
        {state && (
          <div className="mini ledger-sum">
            {formatJoules(state.energyInJ)} in = {formatJoules(state.deliveredJ)} keys and radio +{" "}
            {formatJoules(state.converterLossJ)} converter + {formatJoules(state.leakedJ)} leaked +{" "}
            {formatJoules(state.usableJ)} usable + {formatJoules(state.belowCutoffJ)} below the cut-off
          </div>
        )}
        <div className="mini" style={{ marginTop: 8 }}>
          {estimateNote} {state?.phase === "drawer" || state?.phase === "no-turbo" ? drawerNote : ""}
        </div>
      </div>
      {cell && (
        <div className="an-panel">
          <h2>The cell this trace runs on</h2>
          <table className="km-table">
            <tbody>
              <tr>
                <td>Capacitance</td>
                <td>{Math.round(cell.capacitanceF)} F</td>
              </tr>
              <tr>
                <td>Full, cut-off</td>
                <td>
                  {cell.vMax.toFixed(1)} V, {cell.vCut.toFixed(1)} V
                </td>
              </tr>
              <tr>
                <td>Usable when full</td>
                <td>
                  {formatJoules(cell.usableFullJ)} ({cell.usableFullWh.toFixed(2)} Wh)
                </td>
              </tr>
              <tr>
                <td>Keyboard's average draw</td>
                <td>{Math.round(cell.loadUw)} µW</td>
              </tr>
              <tr>
                <td>Boost converter</td>
                <td>{Math.round(cell.boostEta * 100)}%</td>
              </tr>
              <tr>
                <td>Leak resistor</td>
                <td>{Math.round(cell.leakKohm)} kΩ</td>
              </tr>
              <tr>
                <td>Charger, into the cell</td>
                <td>
                  {cell.chargerW.toFixed(1)} W, up to {cell.chargerLimitA.toFixed(1)} A
                </td>
              </tr>
            </tbody>
          </table>
          <div className="mini" style={{ marginTop: 8 }}>
            Every row is the twin's estimate. The capacitance is the one at
            which Dell's 3 months comes out on the other rows. The charger is
            Dell's 820 mA read as current at a 5 V port, at an assumed 85%.{" "}
            <a href="#claims">Dell's claims and both readings</a>
          </div>
        </div>
      )}
    </>
  );
}

import { useState } from "react";
import type { DeskFigures, DeskPhase, DeskState, DeviceMode } from "../types";
import {
  deskLife,
  formatMah,
  formatMinutes,
  formatMonths,
  formatPct,
  formatUa,
  formatWhen,
} from "../life";

const PHASE_LABEL: Record<DeskPhase, string> = {
  unbox: "out of the box",
  pair: "switched on and connected",
  workday: "eight hours awake",
  evening: "sixteen hours asleep",
  weekend: "the first week, closed",
  months: "the same week, repeated",
  "mouse-low": "the mouse's cell is spent",
  "keyboard-low": "the keyboard's cells are spent",
};

const MODE_LABEL: Record<DeviceMode, string> = {
  off: "off",
  awake: "awake",
  asleep: "asleep",
  spent: "spent",
};

function verdict(months: number, claim: number): string {
  if (months >= claim) return `meets Dell's ${claim}`;
  return `${(claim - months).toFixed(1)} short of Dell's ${claim}`;
}

// The sliders: the two lives for a desk other than the trace's. The trace
// itself does not change; this is the same arithmetic on other inputs.
function OtherDesk({ figures }: { figures: DeskFigures }) {
  const [awakeH, setAwakeH] = useState(figures.awakeH);
  const [activeDays, setActiveDays] = useState(figures.activeDays);
  const [moveMin, setMoveMin] = useState(figures.moveH * 60);
  const moveCap = awakeH * 60;
  const life = deskLife(figures, {
    awakeH,
    keystrokes: figures.keystrokes,
    moveH: Math.min(moveMin, moveCap) / 60,
    activeDays,
  });
  const isDefault =
    awakeH === figures.awakeH &&
    activeDays === figures.activeDays &&
    moveMin === figures.moveH * 60;
  return (
    <div className="an-panel desk-sliders">
      <h2>Another desk</h2>
      <label className="field">
        Hours awake on an active day: {awakeH}
        <input
          type="range"
          className="desk-awake"
          min={1}
          max={24}
          step={0.5}
          value={awakeH}
          onChange={(e) => setAwakeH(Number(e.target.value))}
        />
      </label>
      <label className="field">
        Active days a week: {activeDays}
        <input
          type="range"
          className="desk-days"
          min={1}
          max={7}
          step={1}
          value={activeDays}
          onChange={(e) => setActiveDays(Number(e.target.value))}
        />
      </label>
      <label className="field">
        Mouse movement on an active day: {formatMinutes(Math.min(moveMin, moveCap))}
        <input
          type="range"
          className="desk-move"
          min={0}
          max={240}
          step={5}
          value={moveMin}
          onChange={(e) => setMoveMin(Number(e.target.value))}
        />
      </label>
      <div className="stat">
        <span>keyboard, 2 x AAA</span>
        <span className="desk-kb-months">
          {formatMonths(life.kbMonths)}, {verdict(life.kbMonths, figures.claimMonths)}
        </span>
      </div>
      <div className="stat">
        <span>mouse, 1 x AA</span>
        <span className="desk-mouse-months">
          {formatMonths(life.mouseMonths)}, {verdict(life.mouseMonths, figures.claimMonths)}
        </span>
      </div>
      <div className="stat">
        <span>runs out first</span>
        <span>{life.first === "together" ? "both together" : `the ${life.first}`}</span>
      </div>
      <div className="stat">
        <span>keystrokes' share of the keyboard's draw</span>
        <span>{formatPct(life.keystrokeShare * 100)}</span>
      </div>
      <div className="stat">
        <span>movement's share of the mouse's draw</span>
        <span>{formatPct(life.movementShare * 100)}</span>
      </div>
      <div className="btnrow" style={{ marginTop: 8 }}>
        <button
          disabled={isDefault}
          onClick={() => {
            setAwakeH(figures.awakeH);
            setActiveDays(figures.activeDays);
            setMoveMin(figures.moveH * 60);
          }}
        >
          Back to the trace's desk
        </button>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Months are the twin's estimates at {figures.keystrokes.toLocaleString("en-US")} keystrokes
        on each active day. The 36 months is Dell's, and Dell does not publish the desk it
        assumes. The sliders do not change the trace above.
      </div>
    </div>
  );
}

export function DeskCounters({
  state,
  stepIndex,
  stepCount,
  figures,
  estimateNote,
  averageNote,
}: {
  state: DeskState | null;
  stepIndex: number;
  stepCount: number;
  figures: DeskFigures | null;
  estimateNote: string;
  averageNote: string;
}) {
  const kbUsed = state ? state.kbCapacityMah - state.kbRemainingMah : 0;
  const mouseUsed = state ? state.mouseCapacityMah - state.mouseRemainingMah : 0;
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
            {state && figures ? ` · ${formatWhen(state.day, figures.daysPerMonth)}` : ""}
          </span>
        </div>
        <div className="stat">
          <span>keyboard</span>
          <span>{state ? MODE_LABEL[state.kbMode] : "—"}</span>
        </div>
        <div className="stat">
          <span>keyboard cells left</span>
          <span className="hero">{state ? formatPct(state.kbRemainingPct) : "—"}</span>
        </div>
        <div className="stat">
          <span>keystrokes' share so far</span>
          <span>{state ? formatPct(state.kbKeystrokeShare * 100) : "—"}</span>
        </div>
        <div className="stat">
          <span>keyboard average so far</span>
          <span>{state ? formatUa(state.kbAverageUa) : "—"}</span>
        </div>
        <div className="stat">
          <span>mouse</span>
          <span>
            {state
              ? state.mouseCellNumber > 1
                ? "awake, on its second AA"
                : MODE_LABEL[state.mouseMode]
              : "—"}
          </span>
        </div>
        <div className="stat">
          <span>mouse cell left</span>
          <span className="hero">{state ? formatPct(state.mouseRemainingPct) : "—"}</span>
        </div>
        <div className="stat">
          <span>mouse average so far</span>
          <span>{state ? formatUa(state.mouseAverageUa) : "—"}</span>
        </div>
        {state && (
          <div className="mini ledger-sum">
            Keyboard: {formatMah(state.kbCapacityMah)} = {formatMah(state.kbAwakeMah)} awake +{" "}
            {formatMah(state.kbAsleepMah)} asleep + {formatMah(state.kbKeystrokeMah)} keystrokes +{" "}
            {formatMah(state.kbRemainingMah)} left
          </div>
        )}
        {state && (
          <div className="mini ledger-sum">
            Mouse: {formatMah(state.mouseCapacityMah)} = {formatMah(state.mouseMovingMah)} moving +{" "}
            {formatMah(state.mouseIdleMah)} still + {formatMah(state.mouseAsleepMah)} asleep +{" "}
            {formatMah(state.mouseBoostLossMah)} converter + {formatMah(state.mouseRemainingMah)} left
          </div>
        )}
        {state && (
          <div className="mini">
            Drawn so far: keyboard {formatMah(kbUsed)}, mouse {formatMah(mouseUsed)}.
          </div>
        )}
        <div className="mini" style={{ marginTop: 8 }}>
          {estimateNote} {state && state.step >= 5 ? averageNote : ""}
        </div>
      </div>
      {figures && <OtherDesk figures={figures} />}
      {figures && (
        <div className="an-panel">
          <h2>The model this trace runs on</h2>
          <table className="km-table">
            <tbody>
              <tr className="km-dell-row">
                <td>Battery life (Dell)</td>
                <td>up to {figures.claimMonths} months</td>
              </tr>
              <tr className="km-dell-row">
                <td>Cells (Dell)</td>
                <td>
                  {figures.kbCells} x AAA, {figures.mouseCells} x AA
                </td>
              </tr>
              <tr>
                <td>Capacity</td>
                <td>
                  {formatMah(figures.kbCapacityMah)}, {formatMah(figures.mouseCapacityMah)}
                </td>
              </tr>
              <tr>
                <td>Average 36 months allows</td>
                <td>
                  {formatUa(figures.kbImpliedUa)}, {formatUa(figures.mouseImpliedUa)}
                </td>
              </tr>
              <tr>
                <td>Keyboard awake, asleep</td>
                <td>
                  {formatUa(figures.kbAwakeUa)}, {formatUa(figures.sleepUa)}
                </td>
              </tr>
              <tr>
                <td>One keystroke</td>
                <td>{figures.qKeyUc} µC</td>
              </tr>
              <tr>
                <td>Mouse moving, still (at {figures.railV} V)</td>
                <td>
                  {(figures.mouseMoveUa / 1000).toFixed(1)} mA, {formatUa(figures.mouseIdleUa)}
                </td>
              </tr>
              <tr>
                <td>Boost converter</td>
                <td>{Math.round(figures.boostEta * 100)}%</td>
              </tr>
              <tr>
                <td>This desk</td>
                <td>
                  {formatMonths(figures.kbMonths)}, {formatMonths(figures.mouseMonths)}
                </td>
              </tr>
            </tbody>
          </table>
          <div className="mini" style={{ marginTop: 8 }}>
            Rows marked Dell are from Dell's product page. Every other row is the twin's
            estimate, keyboard first and mouse second.{" "}
            <a href="#claims">Dell's claim and what it implies</a>
          </div>
        </div>
      )}
    </>
  );
}

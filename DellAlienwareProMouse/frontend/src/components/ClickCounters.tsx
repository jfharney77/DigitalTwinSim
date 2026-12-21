import { useState } from "react";
import type { ClickPhase, ClickState, MotionCell, MouseFigures, RateRow } from "../types";
import {
  distinct,
  formatBought,
  formatCounts,
  formatDrain,
  formatHours,
  formatMs,
  formatRate,
  pickMotion,
} from "../clickGeometry";

const PHASE_LABEL: Record<ClickPhase, string> = {
  idle: "at rest, reporting",
  press: "the press lands",
  switch: "optical switch",
  sample: "motion counted",
  report: "waiting for the next report",
  dongle: "2.4 GHz to the dongle",
  cable: "down the cable",
  host: "at the computer",
};

export function ClickCounters({
  state,
  stepIndex,
  stepCount,
  figures,
  rates,
  motion,
  estimateNote,
  widthNote,
}: {
  state: ClickState | null;
  stepIndex: number;
  stepCount: number;
  figures: MouseFigures | null;
  rates: RateRow[];
  motion: MotionCell[];
  estimateNote: string;
  widthNote: string;
}) {
  // The hand: a resolution and a speed, each one of the values the engine
  // tabulated. The trace itself runs at Dell's ceilings; this panel reads
  // the engine's table for the pair chosen.
  const dpis = distinct(motion.map((m) => m.dpi));
  const speeds = distinct(motion.map((m) => m.speedIps));
  const [dpi, setDpi] = useState<number | null>(null);
  const [speed, setSpeed] = useState<number | null>(null);
  const useDpi = dpi ?? figures?.maxDpi ?? null;
  const useSpeed = speed ?? figures?.maxSpeedIps ?? null;
  const cell = useDpi !== null && useSpeed !== null ? pickMotion(motion, useDpi, useSpeed) : null;
  const rateIndex = state ? rates.findIndex((r) => r.rateHz === state.rateHz) : -1;
  const counts = cell && rateIndex >= 0 ? cell.countsPerReport[rateIndex] : null;
  const clipped = cell && rateIndex >= 0 ? cell.clips[rateIndex] : null;
  const estimated = state?.runtimeSource === "estimate";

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
          <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
        </div>
        <div className="stat">
          <span>report rate</span>
          <span>{state ? `${formatRate(state.rateHz)} ${state.link}` : "—"}</span>
        </div>
        <div className="stat">
          <span>average wait for the next report</span>
          <span className="hero wait-average">{state ? formatMs(state.waitMs) : "—"}</span>
        </div>
        <div className="stat">
          <span>worst wait (the interval)</span>
          <span className="wait-worst">{state ? formatMs(state.worstWaitMs) : "—"}</span>
        </div>
        <div className="stat">
          <span>Dell's "response time" at this rate</span>
          <span>
            {state
              ? state.dellResponseMs !== null
                ? `${formatMs(state.dellResponseMs)}: the interval`
                : "none given"
              : "—"}
          </span>
        </div>
        <div className="stat">
          <span>the press's age on the twin's clock</span>
          <span>{state ? formatMs(state.clickAgeMs) : "—"}</span>
        </div>
        <div className="stat">
          <span>drain, against 1 kHz</span>
          <span>{state ? formatDrain(state.drainRelative) : "—"}</span>
        </div>
        <div className="stat">
          <span>
            {state?.link === "wired"
              ? "run time if this rate ran on the cell (estimate; not offered)"
              : estimated
                ? "run time (estimate from Dell's two figures)"
                : "run time (Dell)"}
          </span>
          <span className="runtime-value">
            {state ? formatHours(state.runtimeH, estimated) : "—"}
          </span>
        </div>
        <div className="stat">
          <span>average wait saved, against 1 kHz</span>
          <span>{state ? formatMs(state.waitSavedMs) : "—"}</span>
        </div>
        <div className="stat">
          <span>run time given up, against 1 kHz</span>
          <span>{state ? `${Math.round(state.hoursGivenUp).toLocaleString("en-US")} h` : "—"}</span>
        </div>
        <div className="stat">
          <span>wait bought per hour of battery</span>
          <span className="hero bought-per-hour">
            {state ? formatBought(state.msBoughtPerHourOfBattery) : "—"}
          </span>
        </div>
        {state && (
          <div className="mini ledger-sum">
            {formatDrain(state.drainRelative)} = {formatDrain(state.fixedDrain)} at any rate +{" "}
            {formatDrain(state.reportDrain)} reports
          </div>
        )}
        <div className="mini" style={{ marginTop: 8 }}>
          {estimateNote} No time is counted for the switch, the radio or the
          USB port, because Dell publishes none. <a href="#claims">Dell's figures and the working</a>
        </div>
      </div>

      <div className="an-panel width-panel">
        <h2>Can one report carry the motion</h2>
        <label className="field">
          Resolution
          <select
            aria-label="Resolution"
            value={useDpi ?? ""}
            onChange={(e) => setDpi(Number(e.target.value))}
          >
            {dpis.map((d) => (
              <option key={d} value={d}>
                {d.toLocaleString("en-US")} DPI{d === figures?.maxDpi ? " (Dell's top)" : ""}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          Hand speed
          <select
            aria-label="Hand speed"
            value={useSpeed ?? ""}
            onChange={(e) => setSpeed(Number(e.target.value))}
          >
            {speeds.map((v) => (
              <option key={v} value={v}>
                {v} in/s{v === figures?.maxSpeedIps ? " (Dell's top)" : ""}
              </option>
            ))}
          </select>
        </label>
        <div className="stat">
          <span>counts in one report{state ? ` at ${formatRate(state.rateHz)}` : ""}</span>
          <span className="width-counts">{counts !== null ? formatCounts(counts) : "—"}</span>
        </div>
        <div className="stat">
          <span>a 16-bit report holds (assumed width)</span>
          <span>{figures ? formatCounts(figures.reportFieldMax) : "—"}</span>
        </div>
        <div className="stat">
          <span>fits</span>
          <span className="width-verdict">
            {clipped === null ? "—" : clipped ? "no, if the report is 16 bits" : "yes"}
          </span>
        </div>
        <div className="stat">
          <span>slowest rate that fits this motion</span>
          <span>{cell ? `${formatCounts(Math.ceil(cell.minRateHz))} Hz` : "—"}</span>
        </div>
        <div className="mini" style={{ marginTop: 8 }}>
          {widthNote} The trace on the map runs at Dell's top resolution and
          top speed; this panel reads the same table for the pair chosen
          here.
        </div>
      </div>
    </>
  );
}

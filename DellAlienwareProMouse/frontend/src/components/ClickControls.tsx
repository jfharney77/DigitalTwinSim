import type { RateRow } from "../types";
import { formatRate } from "../clickGeometry";

// Playback, and the report rate the press is played at. Choosing a rate
// asks the backend for that rate's trace; nothing is recomputed here.
export function ClickControls({
  speed,
  running,
  done,
  phaseLabel,
  rates,
  rateHz,
  onRate,
  onSpeed,
  onRun,
  onPause,
  onStep,
  onReset,
}: {
  speed: number;
  running: boolean;
  done: boolean;
  phaseLabel: string;
  rates: RateRow[];
  rateHz: number | null;
  onRate: (scenario: string | null) => void;
  onSpeed: (s: number) => void;
  onRun: () => void;
  onPause: () => void;
  onStep: () => void;
  onReset: () => void;
}) {
  return (
    <>
      <div className="an-panel rate-panel">
        <h2>Report rate</h2>
        <div className="btnrow rate-row" role="group" aria-label="Report rate">
          {rates.map((r) => (
            <button
              key={r.rateHz}
              className={r.rateHz === rateHz ? "rate-btn active" : "rate-btn"}
              aria-pressed={r.rateHz === rateHz}
              onClick={() => onRate(r.scenario)}
            >
              {formatRate(r.rateHz)}
              {r.link === "wired" ? " wired" : ""}
            </button>
          ))}
        </div>
        <div className="mini rate-note">
          Dell lists 1, 4 and 8 kHz. 8 kHz wireless is not offered: Dell's
          page says "4KHz wireless" and "8KHz wired". 125 Hz, 500 Hz and
          2 kHz are not on Dell's page and are here to show the line.
        </div>
      </div>
      <div className="an-panel">
        <h2>Playback</h2>
        <div className="btnrow tw-controls-bar">
          {running ? (
            <button className="primary" onClick={onPause}>
              Pause
            </button>
          ) : (
            <button className="primary" onClick={onRun}>
              Run
            </button>
          )}
          <button onClick={onStep}>Step</button>
          <button onClick={onReset}>Reset</button>
        </div>
        <label className="field" style={{ marginTop: 10 }}>
          Speed
          <input
            type="range"
            min={1}
            max={20}
            value={speed}
            onChange={(e) => onSpeed(Number(e.target.value))}
          />
        </label>
        <div className="phase">
          {done ? "✓ " : ""}
          {phaseLabel}
        </div>
        <div className="mini" style={{ marginTop: 8 }}>
          The trace is fixed and computed by the backend; Run only plays it
          back. Step walks one moment at a time. Playback lingers longest on
          the wait for the next report.
        </div>
      </div>
    </>
  );
}

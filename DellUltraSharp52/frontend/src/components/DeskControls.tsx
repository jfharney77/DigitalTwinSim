import type { MonitorId, MonitorInfo } from "../types";

export function DeskControls({
  monitor,
  monitors,
  onMonitor,
  speed,
  running,
  done,
  phaseLabel,
  onSpeed,
  onRun,
  onPause,
  onStep,
  onReset,
}: {
  monitor: MonitorId;
  monitors: MonitorInfo[];
  onMonitor: (id: MonitorId) => void;
  speed: number;
  running: boolean;
  done: boolean;
  phaseLabel: string;
  onSpeed: (s: number) => void;
  onRun: () => void;
  onPause: () => void;
  onStep: () => void;
  onReset: () => void;
}) {
  return (
    <div className="an-panel">
      <h2>Playback</h2>
      {monitors.length > 0 && (
        <div className="btnrow monitor-chips" role="group" aria-label="Monitor">
          {monitors.map((m) => (
            <button
              key={m.id}
              className={m.id === monitor ? "active" : ""}
              aria-pressed={m.id === monitor}
              onClick={() => onMonitor(m.id)}
            >
              {m.short}
            </button>
          ))}
        </div>
      )}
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
        The desk is a fixed trace computed by the backend; Run only plays
        it back. Step walks one moment at a time. Playback lingers longest
        where a person at the desk would actually wait:{" "}
        {monitor === "u3225qe"
          ? "the split, while both computers re-detect their share of the panel."
          : "the four-way split, while every computer re-detects its share of the panel."}
      </div>
    </div>
  );
}

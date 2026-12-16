import type { TenantSplit, TrafficPattern } from "../types";

export function PowerOnControls({
  speed,
  running,
  done,
  phaseLabel,
  onSpeed,
  onRun,
  onPause,
  onStep,
  onReset,
  patterns,
  patternId,
  meshed,
  onPattern,
  splits,
}: {
  speed: number;
  running: boolean;
  done: boolean;
  phaseLabel: string;
  onSpeed: (s: number) => void;
  onRun: () => void;
  onPause: () => void;
  onStep: () => void;
  onReset: () => void;
  patterns: TrafficPattern[];
  patternId: string | null;
  // The 28 links are trained at this step; before that no pattern can run.
  meshed: boolean;
  onPattern: (id: string | null) => void;
  // Shares the selection with the patterns: the map draws one at a time.
  splits: TenantSplit[];
}) {
  return (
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
        The power-on sequence is a fixed trace computed by the backend; Run
        only plays it back. Step walks one event at a time — longer
        real-world stages (waking the eight GPUs and training their
        HBM) stay on screen longer.
      </div>
      <h2 style={{ marginTop: 14 }}>Traffic on the mesh</h2>
      <div className="btnrow pattern-picker" role="group" aria-label="Traffic pattern">
        {patterns.map((p) => {
          const on = meshed && p.id === patternId;
          return (
            <button
              key={p.id}
              className={on ? "primary" : ""}
              aria-pressed={on}
              disabled={!meshed}
              onClick={() => onPattern(on ? null : p.id)}
            >
              {p.label}
            </button>
          );
        })}
      </div>
      <div className="mini" style={{ marginTop: 6 }}>
        {meshed
          ? "Pick a pattern to see which links it uses; pick it again to clear."
          : "Not available yet: the links train at the mesh step."}
      </div>
      <h2 style={{ marginTop: 14 }}>Jobs sharing the node</h2>
      <div className="btnrow split-picker" role="group" aria-label="Job sizes in GPUs">
        {splits.map((s) => {
          const on = meshed && s.id === patternId;
          return (
            <button
              key={s.id}
              className={on ? "primary" : ""}
              aria-pressed={on}
              disabled={!meshed}
              onClick={() => onPattern(on ? null : s.id)}
            >
              {s.label}
            </button>
          );
        })}
      </div>
      <div className="mini" style={{ marginTop: 6 }}>
        GPUs per job. Each job's links take its colour; links between jobs fade.
      </div>
    </div>
  );
}

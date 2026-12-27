import type { Scenario } from "../types";

// The network paths the jitter buffer can be sized for (backend/app/jitter.py,
// DCI-140). Mean jitter per path is an estimate.
const PATHS: { id: string; name: string }[] = [
  { id: "none", name: "No jitter (the trace as it always was)" },
  { id: "wired", name: "Wired, clean (2 ms mean jitter, estimate)" },
  { id: "wifi-busy", name: "Wi-Fi, busy (6 ms mean jitter, estimate)" },
];

export function StreamControls({
  scenarios,
  scenario,
  onScenario,
  path,
  onPath,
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
  scenarios: Scenario[];
  scenario: string;
  onScenario: (id: string) => void;
  // null hides the picker (failure scenario, side-by-side view).
  path: string | null;
  onPath: (id: string) => void;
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
      {scenarios.length > 1 && (
        <label className="field" style={{ marginBottom: 10 }}>
          Scenario
          <select
            className="scenario-picker"
            value={scenario}
            onChange={(e) => onScenario(e.target.value)}
          >
            {scenarios.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name}
              </option>
            ))}
          </select>
        </label>
      )}
      {path !== null && (
        <label className="field" style={{ marginBottom: 10 }}>
          Network path
          <select
            className="path-picker"
            value={path}
            onChange={(e) => onPath(e.target.value)}
          >
            {PATHS.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
        </label>
      )}
      {scenarios
        .filter((s) => s.id === scenario && s.id !== "healthy")
        .map((s) => (
          <div key={s.id} className="mini" style={{ marginBottom: 10 }}>
            {s.summary}
          </div>
        ))}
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
        The stream is a fixed trace computed by the backend; Run only
        plays it back. Step walks one moment at a time. The downlink stays
        on screen longest, because it is the largest entry in the round
        trip.
      </div>
    </div>
  );
}

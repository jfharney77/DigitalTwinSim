import type { Scenario } from "../types";

export function LightpathControls({
  scenarios,
  scenario,
  onScenario,
  causes,
  cause,
  onCause,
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
  // The one-port-dark scenario's true causes; empty elsewhere.
  causes: { id: string; label: string }[];
  cause: string;
  onCause: (id: string) => void;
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
      {causes.length > 0 && (
        <label className="field" style={{ marginBottom: 10 }}>
          True cause, hidden from the procedure
          <select className="cause-picker" value={cause} onChange={(e) => onCause(e.target.value)}>
            {causes.map((c) => (
              <option key={c.id} value={c.id}>
                {c.label}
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
        {scenarios.find((s) => s.id === scenario)?.playbackHint ||
          "The trace is fixed and computed by the backend; Run only plays it back. Step walks one event at a time. The step with no faceplate repair, the optical sub-assembly fault, stays on screen longest."}
      </div>
    </div>
  );
}

import type { ScenarioInfo } from "../types";

export function FrameControls({
  scenarios,
  scenarioId,
  onScenario,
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
  scenarios: ScenarioInfo[];
  scenarioId: string;
  onScenario: (id: string) => void;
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
      {scenarios.length > 1 && (
        <label className="field" style={{ marginTop: 10 }}>
          Scenario
          <select
            value={scenarioId}
            onChange={(event) => onScenario(event.target.value)}
          >
            {scenarios.map((sc) => (
              <option key={sc.id} value={sc.id}>
                {sc.name}
              </option>
            ))}
          </select>
        </label>
      )}
      <div className="phase">
        {done ? "✓ " : ""}
        {phaseLabel}
      </div>
      {scenarios.length > 1 && scenarioId !== scenarios[0].id ? (
        <div className="mini" style={{ marginTop: 8 }}>
          This is the failure scenario: a second fixed trace computed by the
          backend. Run only plays it back, and Step walks one step at a
          time. Choose the first entry under Scenario to return to the
          happy path.
        </div>
      ) : (
        <div className="mini" style={{ marginTop: 8 }}>
          The sequence is a fixed trace computed by the backend; Run only plays
          it back. Step walks one stage at a time. Longer stages stay on screen
          longer, and the longest is the heartbeat window: the wait before a
          separate watcher can be sure the AI stack has hung.
        </div>
      )}
    </div>
  );
}

import type { ScenarioInfo } from "../types";

export function BatchControls({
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
  labRun = false,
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
  // True while the trace is a reader's lab scenario.
  labRun?: boolean;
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
      {labRun ? (
        <div className="mini" style={{ marginTop: 8 }}>
          This trace is your lab scenario, computed by the backend from the
          inputs above. Run plays it back and Step walks one snapshot at a
          time, one per phase. Each snapshot reads both configurations at
          the same instant; the clock under Telemetry says when.
        </div>
      ) : scenarios.length > 1 && scenarioId !== scenarios[0].id ? (
        <div className="mini" style={{ marginTop: 8 }}>
          This is the failure scenario: a second fixed trace computed by the
          backend. Run only plays it back, and Step walks one step at a
          time. Choose the first entry under Scenario to return to the
          happy path.
        </div>
      ) : (
        <div className="mini" style={{ marginTop: 8 }}>
          The trace is fixed and computed by the backend; Run only plays it
          back. Step walks one snapshot at a time. Each snapshot reads both
          configurations at the same instant. The longest stage, a lone
          request held while the GPU sits free, stays on screen longest.
          The snapshots are not evenly spaced in time: the clock under
          Telemetry says when each one is taken.
        </div>
      )}
    </div>
  );
}

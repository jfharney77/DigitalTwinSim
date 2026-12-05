import type { ScenarioInfo } from "../types";

export function SliceControls({
  speed,
  running,
  done,
  phaseLabel,
  onSpeed,
  onRun,
  onPause,
  onStep,
  onReset,
  scenarios,
  scenarioId,
  onScenario,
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
  scenarios: ScenarioInfo[];
  scenarioId: string;
  onScenario: (id: string) => void;
}) {
  const current = scenarios.find((sc) => sc.id === scenarioId);
  const failure = scenarios.length > 0 && current && current.id !== scenarios[0].id;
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
      {scenarios.length > 1 && (
        <label className="field" style={{ marginTop: 10 }}>
          Scenario
          <select
            className="scenario-select"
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
      {failure && current && (
        <div className="mini scenario-note" style={{ marginTop: 8 }}>
          <strong>When it goes wrong: {current.name}.</strong> {current.summary}
          <br />
          <strong>What still holds.</strong> {current.holds}
          <br />
          <strong>What is sourced.</strong> {current.basis}{" "}
          {current.sources.map((src, i) => (
            <span key={src.url}>
              {i > 0 ? " · " : ""}
              <a href={src.url} target="_blank" rel="noreferrer">
                {src.label}
              </a>
            </span>
          ))}
        </div>
      )}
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
        The sequence is a fixed trace computed by the backend; Run only
        plays it back. Step walks one event at a time, and the longest
        stage (instance 2 working through a backlog its idle neighbours cannot
        help with) stays on screen longer.
      </div>
    </div>
  );
}

import type { ScenarioInfo } from "../types";

export function LoopControls({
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
  const current = scenarios.find((sc) => sc.id === scenarioId);
  const failure = current && scenarios.length > 0 && current.id !== scenarios[0].id;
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
      {!failure && current && (
        <div className="mini basis-note" style={{ marginTop: 8 }}>
          <strong>{current.name}.</strong> {current.basis}
        </div>
      )}
      {failure && current && (
        <div className="mini scenario-note" style={{ marginTop: 8 }}>
          <strong>{current.name}.</strong> {current.summary} Watch:{" "}
          {current.heroMetric}. {current.basis}
          {current.sources.map((src) => (
            <a key={src.url} href={src.url} target="_blank" rel="noreferrer">
              {src.label}
            </a>
          ))}
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        The cycle is a fixed trace computed by the backend; Run only plays it
        back, far slower than the 50 milliseconds it stands for. Step walks
        one stage at a time. The longest stage (the model's action head on the GPU) stays
        on screen longest, because that is where the period goes.
      </div>
    </div>
  );
}

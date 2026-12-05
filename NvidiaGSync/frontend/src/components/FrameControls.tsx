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
      {labRun && (
        <div className="mini" style={{ marginTop: 8 }}>
          This trace is your lab scenario, computed by the backend from the
          inputs above. Run plays it back and Step walks one batch of frames
          at a time. The telemetry totals are for the run up to the step
          shown.
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }} hidden={labRun}>
        The frames are a fixed trace computed by the backend; Run only plays
        it back. Step walks one batch of frames at a time. The batch below
        the panel&apos;s minimum refresh stays on screen longest, because it
        is where the display can no longer wait for the GPU.
      </div>
    </div>
  );
}

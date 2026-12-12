import { FIXED_SHARE_SCENARIO } from "../api";
import type { ScenarioInfo } from "../types";

export function PixelControls({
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
          <strong>
            {current.id === FIXED_SHARE_SCENARIO ? "What if" : "When it goes wrong"}:{" "}
            {current.name}.
          </strong>{" "}
          {current.summary}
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
        The second is a fixed trace computed by the backend; Run only plays
        it back. Step walks one stage at a time. Playback lingers longest on
        the latency step, because that is the part of this a player waits
        through.
      </div>
    </div>
  );
}

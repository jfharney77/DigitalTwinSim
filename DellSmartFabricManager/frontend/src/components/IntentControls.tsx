import type { DriftPolicy, ScenarioInfo } from "../types";

export function IntentControls({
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
  scenario,
  policy,
  onChoose,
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
  scenario: string;
  policy: DriftPolicy;
  onChoose: (scenario: string, policy: DriftPolicy) => void;
}) {
  const policies = scenarios.find((s) => s.id === scenario)?.policies ?? [];
  const chosen = policies.find((p) => p.id === policy);
  return (
    <div className="an-panel">
      <h2>Playback</h2>
      {scenarios.length > 0 && (
        <label className="field">
          Scenario
          <select
            className="scenario-picker"
            value={scenario}
            onChange={(e) => onChoose(e.target.value, policy)}
          >
            {scenarios.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name}
              </option>
            ))}
          </select>
        </label>
      )}
      {policies.length > 0 && (
        <>
          <label className="field">
            What happens to the typed line
            <select
              className="policy-picker"
              value={policy}
              onChange={(e) => onChoose(scenario, e.target.value as DriftPolicy)}
            >
              {policies.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
          </label>
          {chosen && (
            <div className="mini" style={{ marginBottom: 10 }}>
              {chosen.summary}
            </div>
          )}
        </>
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
        The trace is fixed and computed by the backend; Run only plays it
        back. Step walks one event at a time.
        {policies.length > 0
          ? " Changing the policy keeps your place, so the same step can be compared."
          : " The longest real-world stage, the first cabling validation, stays on screen longest."}
      </div>
    </div>
  );
}

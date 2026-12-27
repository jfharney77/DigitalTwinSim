import type { ArbitingRule, ScenarioInfo } from "../types";

export function DriveControls({
  scenarios,
  scenarioId,
  onScenario,
  rules,
  ruleId,
  onRule,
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
  // Only the silent-wrong-answer scenario has arbiting rules.
  rules?: ArbitingRule[];
  ruleId: string;
  onRule: (id: string) => void;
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
  const chosen = rules?.find((r) => r.id === ruleId);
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
      {rules && chosen && (
        <>
          <label className="field" style={{ marginTop: 10 }}>
            Arbiting rule (illustrative)
            <select
              className="rule-select"
              value={ruleId}
              onChange={(event) => onRule(event.target.value)}
            >
              {rules.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.name}
                </option>
              ))}
            </select>
          </label>
          <div className="mini rule-note" style={{ marginTop: 6 }}>
            <p>{chosen.how}</p>
            <p>
              <strong>{chosen.locates ? "Decides after" : "Drops both after"}</strong>{" "}
              {chosen.detectMs} ms (estimate).{" "}
              <strong>What it cannot catch.</strong> {chosen.cannotCatch}
            </p>
          </div>
        </>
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
          The sequence is a fixed trace computed by the backend; Run only
          plays it back. Step walks one stretch of the drive at a time, and
          the longest stage (the minimal-risk manoeuvre that stops the
          vehicle) stays on screen longer.
        </div>
      )}
    </div>
  );
}

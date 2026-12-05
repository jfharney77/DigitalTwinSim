import { ControlPanel } from "@twinsim/twin-ui";
import type { ScenarioInfo } from "../types";

/**
 * ComposeControls — the shared {@link ControlPanel} with this twin's own note.
 */
export function ComposeControls({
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
    <ControlPanel
      running={running}
      done={done}
      speed={speed}
      status={phaseLabel}
      onRun={onRun}
      onPause={onPause}
      onStep={onStep}
      onReset={onReset}
      onSpeed={onSpeed}
      note={
        <>
          {failure && current && (
            <span className="scenario-note">
              <strong>{current.name}.</strong> {current.summary} Watch:{" "}
              {current.heroMetric}. {current.basis}
              {current.sources.map((src) => (
                <a key={src.url} href={src.url} target="_blank" rel="noreferrer">
                  {src.label}
                </a>
              ))}
              <br />
            </span>
          )}
          The sequence is a fixed trace computed by the backend; Run only
          plays it back. Each step dwells in proportion to the work the
          resolver did to compose the stage, so the step where the override
          joins the stack is the slowest. That is the cost of the approach,
          stated plainly: the value is written in no single file, so reading
          it means consulting every layer.
        </>
      }
    >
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
    </ControlPanel>
  );
}

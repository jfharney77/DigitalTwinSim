import { ControlPanel } from "@twinsim/twin-ui";
import type { ScenarioInfo } from "../types";
import { DEFAULT_SCENARIO } from "../scenarioHash";

/**
 * JoinControls — the shared {@link ControlPanel} with this twin's own note,
 * and the scenario picker (DCI-314: the join with the copy paced from the
 * service floor).
 */
export function JoinControls({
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
          {current && current.id !== DEFAULT_SCENARIO && (
            <span className="scenario-note">
              {current.summary} {current.basis}{" "}
              {current.sources.map((src) => (
                <a
                  key={src.url}
                  href={src.url}
                  target="_blank"
                  rel="noreferrer"
                  className="scenario-source"
                >
                  {src.label}
                </a>
              ))}
              <br />
            </span>
          )}
          The sequence is a fixed trace computed by the backend; Run only plays
          it back. Step walks one event at a time — the live rebalance dwells
          longest, because moving petabytes takes hours even when it never
          takes an outage.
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

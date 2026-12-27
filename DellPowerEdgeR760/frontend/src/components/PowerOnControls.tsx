import { ControlPanel } from "@twinsim/twin-ui";
import type { ScenarioInfo } from "../types";

/**
 * PowerOnControls — the shared {@link ControlPanel} with this twin's own note.
 *
 * The buttons, the speed slider and the phase line were identical in thirteen
 * frontends; only the parenthetical naming this twin's slow stages differed.
 */
export function PowerOnControls({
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
  const current = scenarios.find((s) => s.id === scenarioId);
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
          {current && current.id !== "cold-boot" && (
            <span className="scenario-note">
              {current.basis}{" "}
              {current.sources.map((src) => (
                <a key={src.url} href={src.url} target="_blank" rel="noreferrer">
                  {src.label}
                </a>
              ))}
            </span>
          )}
          The sequence is a fixed trace computed by the backend; Run only plays
          it back. Step walks one event at a time — and Run holds the longer
          steps on screen longer, in the order the seconds the counter prints
          put them, so{" "}
          {scenarioId === "warm-reboot" ? "the OS shutdown" : "memory training"}{" "}
          sits there while the short stages flick past. The dwell is a rank, not a scale: a step that takes ten times
          as long does not sit there ten times as long.
        </>
      }
    >
      {scenarios.length > 1 && (
        <label className="field scenario-field">
          Scenario
          <select
            value={scenarioId}
            onChange={(event) => onScenario(event.target.value)}
          >
            {scenarios.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name}
              </option>
            ))}
          </select>
        </label>
      )}
    </ControlPanel>
  );
}

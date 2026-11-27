import { ControlPanel } from "@twinsim/twin-ui";

/**
 * ComposeControls — the shared {@link ControlPanel} with this twin's own note.
 */
export function ComposeControls({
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
          The sequence is a fixed trace computed by the backend; Run only
          plays it back. Each step dwells in proportion to the work the
          resolver did to compose the stage, so the step where the override
          joins the stack is the slowest. That is the cost of the approach,
          stated plainly: the value is written in no single file, so reading
          it means consulting every layer.
        </>
      }
    />
  );
}

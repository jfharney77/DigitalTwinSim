import { ControlPanel } from "@twinsim/twin-ui";

/**
 * ExtendControls — the shared {@link ControlPanel} with this twin's own note.
 *
 * The buttons, the speed slider and the phase line were identical in thirteen
 * frontends; only the parenthetical naming this twin's slow stages differed.
 */
export function ExtendControls({
  speed,
  running,
  done,
  phaseLabel,
  onSpeed,
  onRun,
  onPause,
  onStep,
  onReset,
  failover = false,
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
  failover?: boolean;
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
        failover ? (
          <>
            The sequence is a fixed trace computed by the backend; Run only
            plays it back. Watch who can write, then how long the copy home
            takes.
          </>
        ) : (
        <>
          The sequence is a fixed trace computed by the backend; Run only
          plays it back. Step walks one event at a time. Note which stage
          dwells longest: the first full sync. The data is never converted,
          but it still has to cross the WAN link, and the link sets the
          pace whatever sits at either end.
        </>
        )
      }
    />
  );
}

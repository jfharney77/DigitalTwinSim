import { ControlPanel } from "@twinsim/twin-ui";

/**
 * NamespaceControls — the shared {@link ControlPanel} with this twin's own note.
 *
 * The buttons, the speed slider and the phase line were identical in thirteen
 * frontends; only the parenthetical naming this twin's slow stages differed.
 */
export function NamespaceControls({
  speed,
  running,
  done,
  phaseLabel,
  onSpeed,
  onRun,
  onPause,
  onStep,
  onReset,
  trackingOff = false,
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
  trackingOff?: boolean;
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
          plays it back. Step walks one event at a time.{" "}
          {trackingOff
            ? "The stage that dwells longest is the months the file is read every day on the H710 pool while the cluster records none of it."
            : "The stage that dwells longest is the six months the file sits unread on the H710 pool. Nothing happens in it, and that is what the access-time rule is waiting for."}
        </>
      }
    />
  );
}

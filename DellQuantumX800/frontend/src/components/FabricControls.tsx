import { useLevel } from "../level";

export function FabricControls({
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
  const level = useLevel();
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
      <div className="phase">
        {done ? "✓ " : ""}
        {phaseLabel}
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        {level <= 2 ? (
          <>
            The sequence is worked out in advance by the backend, and Run
            only plays it back. Step moves one event at a time. The stage
            that stays on screen longest is the one where the manager
            works out every route, because on a network this size that is
            genuinely the slow part of starting up.
          </>
        ) : level === 3 ? (
          <>
            The fabric sequence is a fixed trace computed by the backend;
            Run only plays it back. Step walks one event at a time — the
            central route computation dwells on screen longest, because at
            fabric scale it is genuinely the slow part of bring-up.
          </>
        ) : (
          <>
            Fixed backend trace; Run replays it. Central route computation
            holds the longest dwell.
          </>
        )}
      </div>
    </div>
  );
}

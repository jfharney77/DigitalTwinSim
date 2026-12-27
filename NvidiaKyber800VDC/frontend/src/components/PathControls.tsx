export function PathControls({
  speed,
  running,
  done,
  phaseLabel,
  onSpeed,
  onRun,
  onPause,
  onStep,
  onReset,
  labRun = false,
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
  // True while the trace is a reader's lab scenario.
  labRun?: boolean;
}) {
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
      {labRun ? (
        <div className="mini" style={{ marginTop: 8 }}>
          This trace is your lab scenario, computed by the backend from the
          inputs above on the same energisation sequence. Run plays it back
          and Step walks one event at a time.
        </div>
      ) : (
      <div className="mini" style={{ marginTop: 8 }}>
        The energisation sequence is a fixed trace computed by the backend;
        Run only plays it back. Step walks one event at a time. The longest
        real-world stage, the insulation check and precharge of the 800 V
        bus, stays on screen longer.
      </div>
      )}
    </div>
  );
}

import type { ReturnsMode } from "../rewriteView";

export function QueryControls({
  speed,
  running,
  done,
  phaseLabel,
  onSpeed,
  onRun,
  onPause,
  onStep,
  onReset,
  returnsAs,
  onReturnsAs,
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
  // DCI-304: which returns table the trace reads. Absent, no switch is drawn.
  returnsAs?: ReturnsMode;
  onReturnsAs?: (mode: ReturnsMode) => void;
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
      {returnsAs && onReturnsAs && (
        <fieldset className="rw-switch">
          <legend>Returns table read by the query</legend>
          <label>
            <input
              type="radio"
              name="returns-as"
              checked={returnsAs === "csv"}
              onChange={() => onReturnsAs("csv")}
            />{" "}
            CSV files, as traced
          </label>
          <label>
            <input
              type="radio"
              name="returns-as"
              checked={returnsAs === "iceberg"}
              onChange={() => onReturnsAs("iceberg")}
            />{" "}
            Iceberg, by reason (estimate)
          </label>
        </fieldset>
      )}
      <div className="phase">
        {done ? "✓ " : ""}
        {phaseLabel}
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        The trace is fixed and computed by the backend; Run only plays it
        back. Step walks one event at a time. The longest stage, the scan
        of the source that cannot filter for itself, stays on screen
        longest. The three scans are drawn one after another; a real
        engine runs them at the same time.
      </div>
    </div>
  );
}

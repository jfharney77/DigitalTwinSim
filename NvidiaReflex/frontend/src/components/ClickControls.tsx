export function ClickControls({
  speed,
  running,
  done,
  phaseLabel,
  onSpeed,
  onRun,
  onPause,
  onStep,
  onReset,
  monitors,
  monitor,
  onMonitor,
  mouseRates,
  mouseRate,
  onMouseRate,
}: {
  // The monitor and mouse what-if (GET /api/ledger). The trace Run plays is
  // the same whatever is chosen here.
  monitors?: { id: string; label: string }[];
  monitor?: string;
  onMonitor?: (id: string) => void;
  mouseRates?: number[];
  mouseRate?: number;
  onMouseRate?: (hz: number) => void;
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
      {monitors && monitors.length > 0 && (
        <label className="field scenario-pick monitor-pick">
          Monitor
          <select value={monitor} onChange={(e) => onMonitor?.(e.target.value)}>
            {monitors.map((m) => (
              <option key={m.id} value={m.id}>
                {m.label}
              </option>
            ))}
          </select>
        </label>
      )}
      {mouseRates && mouseRates.length > 0 && (
        <label className="field scenario-pick mouse-pick">
          Mouse report rate
          <select value={mouseRate} onChange={(e) => onMouseRate?.(Number(e.target.value))}>
            {mouseRates.map((hz) => (
              <option key={hz} value={hz}>
                {hz.toLocaleString("en-US")} Hz
              </option>
            ))}
          </select>
        </label>
      )}
      <div className="phase">
        {done ? "✓ " : ""}
        {phaseLabel}
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        The click is a fixed trace computed by the backend; Run only plays
        it back. Step walks one stage at a time. Playback lingers on each
        stage in proportion to its milliseconds, so it waits longest on the
        GPU render, which Reflex does not shorten. Monitor and mouse do not
        change the trace: they recompute the click's ledger in the panel
        under the map.
      </div>
    </div>
  );
}

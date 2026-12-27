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
  linkPorts,
  onLinkPorts,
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
  linkPorts: number;
  onLinkPorts: (n: number) => void;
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
      <label className="field" style={{ marginTop: 10 }}>
        Pair-link width (QSFP28 ports per switch)
        <select
          className="link-ports"
          value={linkPorts}
          onChange={(e) => onLinkPorts(Number(e.target.value))}
        >
          <option value={1}>1 port: 200 Gb/s up, 1.5:1</option>
          <option value={2}>2 ports: 100 Gb/s up, 3:1</option>
        </select>
      </label>
      <div className="phase">
        {done ? "✓ " : ""}
        {phaseLabel}
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        The trace is fixed and computed by the backend; Run only plays it
        back. Step walks one event at a time. The longest real-world
        stage, switch A carrying the room alone while the replacement is on
        its way, stays on screen longest. The pair-link width is a design
        choice, not Dell guidance; changing it reruns the same trace.
      </div>
    </div>
  );
}

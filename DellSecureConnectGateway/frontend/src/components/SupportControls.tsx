import type { ApprovalVariant } from "../types";

// The request times, coverage presets and timeouts the backend's
// coverage.py offers; every one is an estimate or the reader's choice.
export const COVERAGE_NAMES: Record<string, string> = {
  office: "weekday office hours",
  extended: "extended hours and weekend days",
  rota: "24-hour rota",
};
const REQUEST_TIMES: [string, string][] = [
  ["tue-1000", "Tuesday 10:00"],
  ["tue-1750", "Tuesday 17:50"],
  ["fri-1900", "Friday 19:00"],
  ["sun-0300", "Sunday 03:00"],
];
const DEFAULT: ApprovalVariant = { coverage: "office", requestAt: "tue-1000", timeout: null };

export function SupportControls({
  speed,
  running,
  done,
  phaseLabel,
  onSpeed,
  onRun,
  onPause,
  onStep,
  onReset,
  variant,
  onVariant,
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
  variant: ApprovalVariant | null;
  onVariant: (v: ApprovalVariant | null) => void;
}) {
  const current = variant ?? DEFAULT;
  const change = (patch: Partial<ApprovalVariant>) => {
    const next = { ...current, ...patch };
    const usual =
      next.coverage === DEFAULT.coverage &&
      next.requestAt === DEFAULT.requestAt &&
      next.timeout === null;
    onVariant(usual ? null : next);
  };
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
        The fault's life is a fixed trace computed by the backend; Run only
        plays it back. Step walks one moment at a time. The approval stays
        on screen longest, because waiting for a person is where this
        design costs something.
      </div>
      <h2 className="approval-h">The request for a session</h2>
      <label className="field">
        When the engineer asks
        <select value={current.requestAt} onChange={(e) => change({ requestAt: e.target.value })}>
          {REQUEST_TIMES.map(([id, name]) => (
            <option key={id} value={id}>
              {name}
            </option>
          ))}
        </select>
      </label>
      <label className="field">
        Who can approve (estimate)
        <select value={current.coverage} onChange={(e) => change({ coverage: e.target.value })}>
          {Object.entries(COVERAGE_NAMES).map(([id, name]) => (
            <option key={id} value={id}>
              {name}
            </option>
          ))}
        </select>
      </label>
      <label className="field">
        Policy pending timeout (your choice)
        <select
          value={current.timeout ?? ""}
          onChange={(e) => change({ timeout: e.target.value ? Number(e.target.value) : null })}
        >
          <option value="">not applied</option>
          <option value="60">1 hour</option>
          <option value="1440">24 hours</option>
        </select>
      </label>
    </div>
  );
}

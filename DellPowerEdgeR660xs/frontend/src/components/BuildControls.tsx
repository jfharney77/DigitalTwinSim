import type { BuildRequest, Options } from "../types";
import { TWIN } from "../twin";

// The build picker and the playback buttons. Every field and choice comes
// from GET /api/options, so the page hard-codes none of them.
export function BuildControls({
  options,
  build,
  onBuild,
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
  options: Options | null;
  build: BuildRequest;
  onBuild: (b: BuildRequest) => void;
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
    <>
      <div className="an-panel order-panel">
        <h2>{TWIN.buildHeading}</h2>
        {options?.fields.map((f) => (
          <label className="field" key={f.id}>
            {f.label}
            <select
              aria-label={f.label}
              value={build[f.id] ?? options.defaults[f.id]}
              onChange={(e) => onBuild({ ...build, [f.id]: e.target.value })}
            >
              {/* A build opened from the room grid may sit at any altitude. */}
              {build[f.id] !== undefined && !f.choices.some((c) => c.id === build[f.id]) && (
                <option value={build[f.id]}>
                  {f.id === "altitudeM" ? `${Number(build[f.id]).toLocaleString("en-US")} m` : build[f.id]}
                </option>
              )}
              {f.choices.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.label}
                </option>
              ))}
            </select>
          </label>
        ))}
      </div>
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
          {TWIN.playbackNote}
        </div>
      </div>
    </>
  );
}

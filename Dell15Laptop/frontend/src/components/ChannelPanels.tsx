import type { ChannelState, Scenario } from "../types";

export function ChannelControls({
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
        The steps are a fixed trace computed by the backend; Run only plays
        it back.
      </div>
    </div>
  );
}

export function ScenarioPicker({
  scenarios,
  scenario,
  onPick,
}: {
  scenarios: Scenario[];
  scenario: string;
  onPick: (id: string) => void;
}) {
  if (scenarios.length === 0) return null;
  return (
    <section className="an-panel">
      <h2>Scenario</h2>
      <div className="btnrow scenario-chips" role="group" aria-label="Scenario">
        {scenarios.map((s) => (
          <button
            key={s.id}
            className={s.id === scenario ? "primary" : ""}
            aria-pressed={s.id === scenario}
            onClick={() => onPick(s.id)}
          >
            {s.name}
          </button>
        ))}
      </div>
      <div className="mini scenario-summary" style={{ marginTop: 8 }}>
        {scenarios.find((s) => s.id === scenario)?.summary}
      </div>
    </section>
  );
}

const n = (x: number) => (Number.isInteger(x) ? `${x}` : x.toFixed(1));

export function ChannelCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: ChannelState | null;
  stepIndex: number;
  stepCount: number;
}) {
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat">
        <span>bandwidth left on the table</span>
        <span className="hero left-on-table">
          {state ? `${n(state.bandwidthLeftOnTheTableGbps)} GB/s` : "—"}
        </span>
      </div>
      {state && (
        <div className="mini runtime-sum">
          {n(state.peakGbps)} GB/s installed + {n(state.bandwidthLeftOnTheTableGbps)} GB/s
          left = {n(state.maxGbps)} GB/s on two channels at {state.speedMts} MT/s. Peak
          figures, derived.
        </div>
      )}
      <div className="stat">
        <span>modules</span>
        <span>{state ? `${state.moduleLayout}, ${state.memoryWidthBits} bit` : "—"}</span>
      </div>
      <div className="stat">
        <span>graphics name</span>
        <span className="brand-name">{state?.graphicsBrand ?? "—"}</span>
      </div>
      <div className="mini runtime-sum">
        Intel's rule: Iris Xe on 128-bit memory, UHD otherwise. 96 execution
        units under either name.
      </div>
      <div className="stat">
        <span>the pass on this layout</span>
        <span className="hero">{state ? `${n(state.attainableGflops)} GFLOP/s` : "—"}</span>
      </div>
      {state && (
        <div className="mini runtime-sum">
          {n(state.workloadFlopPerByte)} operations a byte, an illustrative workload;{" "}
          {state.bound}-bound. Ceiling {n(state.peakGflops)} GFLOP/s and ridge point{" "}
          {n(state.ridgeFlopPerByte)} operations a byte, both estimates.
          {state.rendering ? " Running now." : ""}
        </div>
      )}
      <div className="stat">
        <span>panel scan-out</span>
        <span>
          {state ? `${(state.scanoutShare * 100).toFixed(1)}% of ${n(state.peakGbps)} GB/s` : "—"}
        </span>
      </div>
    </div>
  );
}

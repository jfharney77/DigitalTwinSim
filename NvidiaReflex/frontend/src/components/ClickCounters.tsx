import type { ClickPhase, ClickState, ModeRow } from "../types";

const PHASE_LABEL: Record<ClickPhase, string> = {
  idle: "before the click",
  peripheral: "mouse",
  sample: "waiting to be sampled",
  simulate: "simulation",
  submit: "render submission",
  driver: "driver",
  queue: "hand-off to the GPU",
  render: "GPU render",
  scanout: "scanout",
  photons: "display",
  warp: "Frame Warp (announced)",
};

function ms(n: number): string {
  return `${Number.isInteger(n) ? n : n.toFixed(1)} ms`;
}

export function ClickCounters({
  state,
  trace,
  stepIndex,
  modes,
}: {
  state: ClickState | null;
  trace: ClickState[];
  stepIndex: number;
  modes: ModeRow[];
}) {
  // The ledger's lines are the trace's own stages: everything between the
  // idle step and the Frame Warp epilogue.
  const lines = trace.filter((s) => s.phase !== "idle" && s.phase !== "warp");
  return (
    <>
      <div className="an-panel">
        <h2>Telemetry</h2>
        <div className="stat">
          <span>stage</span>
          <span>{state ? PHASE_LABEL[state.phase] : "—"}</span>
        </div>
        <div className="stat">
          <span>step</span>
          <span>{trace.length > 0 ? `${stepIndex + 1} / ${trace.length}` : "—"}</span>
        </div>
        <div className="stat">
          <span>waiting in render queue</span>
          <span className="hero">{state ? ms(state.msWaitingInRenderQueue) : "0 ms"}</span>
        </div>
        <div className="stat">
          <span>same, Reflex off</span>
          <span>{state ? ms(state.cfMsWaitingInRenderQueue) : "0 ms"}</span>
        </div>
        <div className="stat">
          <span>blocked by back pressure</span>
          <span>
            {state
              ? `${ms(state.msBlockedByBackPressure)} · off ${ms(state.cfMsBlockedByBackPressure)}`
              : "—"}
          </span>
        </div>
        <div className="stat">
          <span>click age</span>
          <span className="hero">{state ? ms(state.clickAgeMs) : "0 ms"}</span>
        </div>
        <div className="stat">
          <span>click age, Reflex off</span>
          <span>{state ? ms(state.cfClickAgeMs) : "0 ms"}</span>
        </div>
        <div className="stat">
          <span>Reflex sleep before the sample</span>
          <span>{state ? `${ms(state.pacerSleepMs)} per frame` : "—"}</span>
        </div>
        <div className="stat">
          <span>frame rate (on / off)</span>
          <span>
            {state ? `${state.framesPerSecond} / ${state.cfFramesPerSecond} fps` : "—"}
          </span>
        </div>
        <div className="stat">
          <span>Frame Warp</span>
          <span>
            {state && state.aimAgeMsWithFrameWarp !== null
              ? `not released · modelled aim age ${ms(state.aimAgeMsWithFrameWarp)}`
              : "announced, not released"}
          </span>
        </div>
        <div className="mini" style={{ marginTop: 8 }}>
          Time in the render queue stays at zero with Reflex on. The second
          figure is the same frame loop run with Reflex off, not an authored
          number. The frame rate is the same in both. Every stage time is
          illustrative.
        </div>
      </div>
      {lines.length > 0 && state && (
        <div className="an-panel">
          <h2>The click's ledger</h2>
          <table className="ledger-table">
            <thead>
              <tr>
                <th>Stage</th>
                <th>Reflex on</th>
                <th>Reflex off</th>
              </tr>
            </thead>
            <tbody>
              {lines.map((s) => (
                <tr
                  key={s.step}
                  className={
                    s.step === state.step
                      ? "ledger-now"
                      : s.step > state.step
                        ? "ledger-future"
                        : undefined
                  }
                >
                  <td>{PHASE_LABEL[s.phase]}</td>
                  <td>{ms(s.stageMs)}</td>
                  <td>{ms(s.cfStageMs)}</td>
                </tr>
              ))}
              <tr className="ledger-total">
                <td>click age so far</td>
                <td>{ms(state.clickAgeMs)}</td>
                <td>{ms(state.cfClickAgeMs)}</td>
              </tr>
            </tbody>
          </table>
          <div className="mini" style={{ marginTop: 8 }}>
            Lines not yet reached are greyed. The total is the sum of the
            lines above it, with no rounding: the two columns agree until the
            hand-off and differ only there.
          </div>
        </div>
      )}
      {modes.length > 0 && (
        <div className="an-panel">
          <h2>Same click, other settings</h2>
          <table className="contract-table">
            <thead>
              <tr>
                <th>Setting</th>
                <th>Queue + blocked</th>
                <th>Click to photons</th>
              </tr>
            </thead>
            <tbody>
              {modes.map((m) => (
                <tr key={m.id} title={m.basis}>
                  <td>
                    {m.label}
                    <span className="contract-terms">
                      CPU {ms(m.cpuMs)}, GPU {ms(m.gpuMs)} · {m.framesPerSecond} fps
                    </span>
                  </td>
                  <td>{ms(m.queueMs + m.backPressureMs)}</td>
                  <td>
                    {ms(m.endToEndMs)}
                    <span className="contract-terms">
                      {m.savedMs > 0 ? `saves ${ms(m.savedMs)}` : "saves nothing"}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="mini" style={{ marginTop: 8 }}>
            Every row comes from the same frame-loop model. The driver's own
            setting removes the queue wait and leaves the back pressure.
            With the CPU as the bottleneck no queue forms, so Reflex has
            nothing to remove; NVIDIA says the mode is most effective when
            the PC is GPU bottlenecked.
          </div>
        </div>
      )}
    </>
  );
}

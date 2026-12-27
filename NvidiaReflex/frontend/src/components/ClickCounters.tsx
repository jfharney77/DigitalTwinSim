import { TraceHeroCounters } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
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

function num(n: number): string {
  return Number.isInteger(n) ? `${n}` : n.toFixed(1);
}

function ms(n: number): string {
  return `${num(n)} ms`;
}

// A stage as the clock saw it: when it started and ended, with its length
// and any time it ran alongside the stage before it.
function Span({ start, end, overlap }: { start: number; end: number; overlap: number }) {
  if (end === start) {
    return (
      <>
        no wait
        <span className="contract-terms">0 ms</span>
      </>
    );
  }
  return (
    <>
      {num(start)} to {num(end)}
      <span className="contract-terms">
        {ms(end - start)}
        {overlap > 0 ? `, ${num(overlap)} overlapping` : ""}
      </span>
    </>
  );
}

export function ClickCounters({
  state,
  trace,
  stepIndex,
  viz,
  modes,
  chosen,
  onChoose,
}: {
  state: ClickState | null;
  trace: ClickState[];
  stepIndex: number;
  viz?: Viz | null;
  modes: ModeRow[];
  // The setting the clock strip under the map is drawing, and how to change it.
  chosen: string | null;
  onChoose: (id: string) => void;
}) {
  // The ledger's lines are the trace's own stages: everything between the
  // idle step and the Frame Warp epilogue.
  const lines = trace.filter((s) => s.phase !== "idle" && s.phase !== "warp");
  // Under a display ceiling Reflex lowers the frame rate, so the usual notes
  // ("the frame rate is the same") would be wrong.
  const ceiling = modes.some((m) => m.bottleneck === "display-bound");

  return (
    <>
      <div className="an-panel">
        <h2>Telemetry</h2>
        <TraceHeroCounters specs={viz?.heroCounters} trace={trace ?? []} cursor={stepIndex} />
        <div className="stat">
          <span>stage</span>
          <span>{state ? PHASE_LABEL[state.phase] : "—"}</span>
        </div>
        <div className="stat">
          <span>step</span>
          <span>{trace.length > 0 ? `${stepIndex + 1} / ${trace.length}` : "—"}</span>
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
          <span>stage times added (not the age)</span>
          <span>
            {state ? `${ms(state.stageSumMs)} · off ${ms(state.cfStageSumMs)}` : "—"}
          </span>
        </div>
        <div className="stat">
          <span>Reflex sleep before the sample</span>
          <span>{state ? `${ms(state.pacerSleepMs)} per frame` : "—"}</span>
        </div>
        <div className="stat">
          <span>frame rate (on / off)</span>
          <span>
            {state ? `${num(state.framesPerSecond)} / ${num(state.cfFramesPerSecond)} fps` : "—"}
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
          number. {ceiling
            ? "Here Reflex's cap makes the frame rate lower than with it off."
            : "The frame rate is the same in both."}{" "}
          The click's age is
          read off one clock. It is not the stage times added together:
          NVIDIA says the stages overlap. Every stage time and overlap amount
          is illustrative.
        </div>
      </div>
      {lines.length > 0 && state && (
        <div className="an-panel">
          <h2>The click's timeline</h2>
          <table className="ledger-table">
            <thead>
              <tr>
                <th>Stage, ms since the click</th>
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
                  <td>
                    <Span start={s.stageStartMs} end={s.stageEndMs} overlap={s.overlapMs} />
                  </td>
                  <td>
                    <Span start={s.cfStageStartMs} end={s.cfStageEndMs} overlap={s.cfOverlapMs} />
                  </td>
                </tr>
              ))}
              <tr className="ledger-total">
                <td>click age so far, on the clock</td>
                <td>{ms(state.clickAgeMs)}</td>
                <td>{ms(state.cfClickAgeMs)}</td>
              </tr>
              <tr className="ledger-sum-row">
                <td>stage times added so far</td>
                <td>{ms(state.stageSumMs)}</td>
                <td>{ms(state.cfStageSumMs)}</td>
              </tr>
            </tbody>
          </table>
          <div className="mini" style={{ marginTop: 8 }}>
            Stages not yet reached are greyed. Each stage has a start and an
            end on one clock, and the click's age is the latest end so far.
            Adding the stage times gives more, because some stages start
            before the one in front has finished. That stages overlap is
            NVIDIA's statement; how much they overlap here is the twin's
            illustrative figure.{" "}
            {ceiling
              ? "The columns part at the wait to be sampled, where the capped frame is a little longer."
              : "The two columns agree until the hand-off."}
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
                <tr
                  key={m.id}
                  title={m.basis}
                  className={m.id === chosen ? "mode-chosen" : undefined}
                  onClick={() => onChoose(m.id)}
                >
                  <td>
                    <button
                      type="button"
                      className="mode-pick"
                      // The click bubbles to the row, which selects it.
                      aria-pressed={m.id === chosen}
                    >
                      {m.label}
                    </button>
                    <span className="contract-terms">
                      CPU {ms(m.cpuMs)}, GPU {ms(m.gpuMs)} · {num(m.framesPerSecond)} fps
                    </span>
                  </td>
                  <td>{ms(m.queueMs + m.backPressureMs)}</td>
                  <td>
                    {ms(m.endToEndMs)}
                    <span className="contract-terms">
                      {m.savedMs > 0 ? `saves ${ms(m.savedMs)}` : "saves nothing"}
                      {` · stages add to ${num(m.stageSumMs)}`}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="mini" style={{ marginTop: 8 }}>
            Every row comes from the same frame-loop model, and click to
            photons is an interval on its clock, not the stage times added.
            CPU is the clock time the three CPU stages span. The driver's own
            setting removes the queue wait and leaves the back pressure.
            With the CPU as the bottleneck no queue forms, so Reflex has
            nothing to remove; NVIDIA says the mode is most effective when
            the PC is GPU bottlenecked. Choose a row to draw it on the clock
            under the map.
          </div>
        </div>
      )}
    </>
  );
}

import { TraceHeroCounters } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import type { ModeRow, PixelPhase, PixelState } from "../types";

const PHASE_LABEL: Record<PixelPhase, string> = {
  native: "every pixel rendered",
  render: "a quarter rendered",
  upscale: "upscaled to 4K",
  generate: "frames generated",
  pace: "frames paced",
  display: "on the panel",
  latency: "cost: latency",
  cost: "cost: GPU time and memory",
  shift: "shifted to 6X",
  steady: "Dynamic mode, panel full",
  heavier: "heavier, panel still full",
  ceiling: "last multiplier, panel short",
  starved: "panel far short",
  "share-0": "nothing fixed (illustrative)",
  "share-20": "20% fixed (illustrative)",
  "share-40": "40% fixed (illustrative)",
  "share-60": "60% fixed (illustrative)",
};

function n(v: number): string {
  return v.toLocaleString("en-US");
}

function ms(us: number): string {
  return `${n(us / 1000)} ms`;
}

function hz(v: number): string {
  return `${Number.isInteger(v) ? v : v.toFixed(1)} Hz`;
}

export function PixelCounters({
  state,
  stepIndex,
  viz,
  trace,
  stepCount,
  modes,
}: {
  state: PixelState | null;
  stepIndex: number;
  viz?: Viz | null;
  trace?: readonly object[];
  stepCount: number;
  modes: ModeRow[];
}) {
  return (
    <>
      <div className="an-panel">
        <h2>Telemetry</h2>
        <TraceHeroCounters specs={viz?.heroCounters} trace={trace ?? []} cursor={stepIndex} />
        <div className="stat">
          <span>phase</span>
          <span>{state ? PHASE_LABEL[state.phase] : "—"}</span>
        </div>
        <div className="stat">
          <span>step</span>
          <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
        </div>
        <div className="stat">
          <span>rendered share of displayed pixels</span>
          <span className="hero">
            {state ? `1 in ${state.renderedShareDen / state.renderedShareNum}` : "—"}
          </span>
        </div>
        <div className="stat">
          <span>render resolution</span>
          <span>
            {state ? `${state.renderWidthPx} × ${state.renderHeightPx}` : "—"}
          </span>
        </div>
        <div className="stat">
          <span>frames: rendered + generated</span>
          <span>
            {state
              ? `${state.renderedFrames} + ${state.generatedFrames} = ${state.framesOut}`
              : "—"}
          </span>
        </div>
        <div className="stat">
          <span>frames for the panel's refresh slots</span>
          <span>
            {state ? `${state.framesOut} for ${state.displaySlots} a second` : "—"}
          </span>
        </div>
        <div className="stat">
          <span>pixels displayed this second</span>
          <span>{state ? n(state.displayedPixels) : "—"}</span>
        </div>
        {state && (
          <div className="mini ledger-sum">
            Pixels: {n(state.renderedPixels)} rendered + {n(state.upscaledPixels)}{" "}
            upscaled + {n(state.generatedPixels)} generated ={" "}
            {n(state.displayedPixels)}
          </div>
        )}
        <div className="stat">
          <span>short of the panel's {state ? n(state.panelPixelsPerSecond) : ""}</span>
          <span>{state ? n(state.pixelsShortOfPanel) : "—"}</span>
        </div>
        <div className="stat">
          <span>input read / picture shown</span>
          <span>
            {state ? `${hz(state.inputSampleHz)} / ${hz(state.displayedHz)}` : "—"}
          </span>
        </div>
        <div className="stat">
          <span>input interval (if every frame were rendered)</span>
          <span>
            {state
              ? `${state.inputIntervalMs} ms (${state.cfInputIntervalMs} ms)`
              : "—"}
          </span>
        </div>
        <div className="stat">
          <span>newest rendered frame held back</span>
          <span>
            {state
              ? `${state.holdBackIntervals} frame intervals · ${state.holdBackMs} ms`
              : "—"}
          </span>
        </div>
        <div className="stat">
          <span>same renderer, every pixel rendered</span>
          <span>{state ? `${Number(state.cfNativeFps.toFixed(3))} frames a second` : "—"}</span>
        </div>
        <div className="stat">
          <span>multiple of that: frames / pixels</span>
          <span>
            {state ? `${state.frameRateMultiple}× / ${state.pixelMultiple}×` : "—"}
          </span>
        </div>
        {state && (
          <div className="mini ledger-sum">
            GPU second: {ms(state.renderUs)} render + {ms(state.upscaleUs)}{" "}
            upscale + {ms(state.generateUs)} generate + {ms(state.unspentUs)}{" "}
            unspent = 1,000 ms
          </div>
        )}
        <div className="stat">
          <span>video memory held by the models</span>
          <span>{state ? `${n(state.modelVramMb)} MB` : "—"}</span>
        </div>
        <div className="mini" style={{ marginTop: 8 }}>
          The pixel and frame counts are exact arithmetic on 3840 × 2160 at
          240 Hz, and the three kinds of pixel always sum to what is
          displayed. NVIDIA states the 1 in 16 for DLSS 4 as 15 of every 16
          pixels generated, and the 1 in 24 for DLSS 4.5 as 23 of every 24.
          The Super Resolution and frame generation times are the GeForce
          RTX 5090 rows at 4K in NVIDIA's programming guides, and at those
          costs the scene fits fewer rendered frames than the panel's 240
          slots need; the frames it is short are counted above. NVIDIA
          publishes generation times for 2X and 4X only, so the 5X and 6X
          times are this twin's straight line through those two. The
          scene's render time is illustrative; the video memory is NVIDIA's
          approximate 4K figure from its programming guides. NVIDIA documents that the rendered
          frame is held back behind the generated ones; the hold-back in
          milliseconds is this twin's arithmetic, not a figure from NVIDIA.
        </div>
      </div>
      {modes.length > 0 && (
        <div className="an-panel">
          <h2>Same second, seven settings</h2>
          <table className="contract-table">
            <thead>
              <tr>
                <th>Setting</th>
                <th>Rendered</th>
                <th>Input / hold-back</th>
              </tr>
            </thead>
            <tbody>
              {modes.map((r) => (
                <tr key={r.id} title={r.basis}>
                  <td>
                    {r.label}
                    <span className="contract-terms">
                      {r.renderWidthPx} × {r.renderHeightPx}, {r.renderedFrames}{" "}
                      rendered frames
                    </span>
                  </td>
                  <td>
                    {r.shareNum} in {r.shareDen}
                    <span className="contract-terms">{n(r.renderedPixels)} px</span>
                  </td>
                  <td>
                    {hz(r.inputSampleHz)}
                    <span className="contract-terms">
                      {r.holdBackMs > 0 ? `${r.holdBackMs} ms held back` : "nothing held back"}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="mini" style={{ marginTop: 8 }}>
            Every row fills the same 240 slots and sums to 1,990,656,000
            displayed pixels. The rendered frame rate each row needs is 240
            divided by its multiplier; whether a card reaches it is not in
            this table, and at NVIDIA's model costs the trace beside it
            falls a few frames short. Shares are exact; the hold-back is the twin's
            arithmetic.
          </div>
        </div>
      )}
    </>
  );
}

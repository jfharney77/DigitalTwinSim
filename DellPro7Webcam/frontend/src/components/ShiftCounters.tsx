import type { ShiftPhase, ShiftState } from "../types";

const PHASE_LABEL: Record<ShiftPhase, string> = {
  join: "joining the call",
  daylight: "daylight",
  dusk: "dusk",
  evening: "evening",
  end: "the call ends",
};

// A grey swatch with noise at the tick's SNR, drawn from a fixed seed so
// the same step always looks the same. Noise sigma is mean / SNR.
function NoisePatch({ snr, seed }: { snr: number; seed: number }) {
  const N = 24;
  let x = (seed * 2654435761) >>> 0 || 1;
  const rand = () => {
    x ^= x << 13;
    x >>>= 0;
    x ^= x >>> 17;
    x ^= x << 5;
    x >>>= 0;
    return x / 4294967296;
  };
  const cells = [];
  for (let i = 0; i < N * N; i++) {
    // Box-Muller: one standard normal per cell.
    const u = Math.max(rand(), 1e-9);
    const v = rand();
    const z = Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
    const g = Math.max(0, Math.min(255, Math.round(128 * (1 + z / Math.max(snr, 0.1)))));
    cells.push(
      <rect key={i} x={i % N} y={Math.floor(i / N)} width={1} height={1} fill={`rgb(${g},${g},${g})`} />,
    );
  }
  return (
    <svg className="noise-patch" viewBox={`0 0 ${N} ${N}`} width={96} height={96} role="img" aria-label={`grey patch at SNR ${snr.toFixed(1)}`}>
      {cells}
    </svg>
  );
}

export function ShiftCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: ShiftState | null;
  stepIndex: number;
  stepCount: number;
}) {
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <div className="stat">
        <span>phase</span>
        <span>{state ? PHASE_LABEL[state.phase] : "—"}</span>
      </div>
      <div className="stat">
        <span>minute</span>
        <span>{stepCount > 0 ? `${state?.minute ?? 0} (step ${stepIndex + 1} / ${stepCount})` : "—"}</span>
      </div>
      <div className="stat">
        <span>SNR</span>
        <span className="hero">{state ? state.snr.toFixed(1) : "—"}</span>
      </div>
      <div className="stat">
        <span>{state?.antiFlicker ? "exposure at its cap" : "exposure at the frame time"}</span>
        <span className="hero">{state ? (state.frameTimeLimited ? "yes" : "no") : "—"}</span>
      </div>
      <div className="stat">
        <span>mode</span>
        <span>
          {state ? `${state.mode}, ${state.sensorPixelsPerOutput} sensor px per output px${state.hdr ? ", DOL-HDR" : ""}` : "—"}
        </span>
      </div>
      <div className="stat">
        <span>light on the face</span>
        <span>{state ? `${state.sceneLux.toFixed(0)} lux${state.lamp ? " (lamp on)" : ""}` : "—"}</span>
      </div>
      <div className="stat">
        <span>exposure</span>
        <span>{state ? `${state.exposureMs.toFixed(1)} of ${state.exposureLimitMs.toFixed(1)} ms` : "—"}</span>
      </div>
      <div className="stat">
        <span>gain</span>
        <span>{state ? `${state.gainDb.toFixed(1)} dB` : "—"}</span>
      </div>
      {state?.antiFlicker && (
        <>
          <div className="stat">
            <span>anti-flicker {state.antiFlicker} Hz</span>
            <span>
              {state.banding
                ? "banding cannot be avoided"
                : `whole ${state.flickerPeriodMs?.toFixed(2)} ms periods`}
            </span>
          </div>
          <div className="stat">
            <span>SNR with it off</span>
            <span>{state.snrFlickerOff?.toFixed(1)}</span>
          </div>
        </>
      )}
      {state && (
        <div className="mini runtime-sum">
          {state.electrons.toFixed(0)} e- signal · shot noise {state.shotNoiseE.toFixed(1)} e- · read noise{" "}
          {state.readNoiseE.toFixed(1)} e- · SNR = {state.electrons.toFixed(0)} / √({state.electrons.toFixed(0)} +{" "}
          {(state.readNoiseE ** 2).toFixed(0)}) = {state.snr.toFixed(1)}
        </div>
      )}
      {state && (
        <div className="stat">
          <span>what a grey face looks like</span>
          <NoisePatch snr={state.snr} seed={state.step + 1} />
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        f/2.0, 90°, the STARVIS sensor and the modes are Dell's. Pixel pitch,
        quantum efficiency, read noise, lens transmission, the auto-exposure
        target and the DOL-HDR timing are not published by Dell: the twin's
        values are illustrative. Real webcams also apply noise reduction,
        which trades noise for smear; this SNR is the raw sensor's.
      </div>
    </div>
  );
}

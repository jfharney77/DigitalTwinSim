import { TraceHeroCounters } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import type {
  FixedRefreshRow,
  FramePhase,
  FrameRecord,
  FramesState,
  PathTotals,
} from "../types";

const PHASE_LABEL: Record<FramePhase, string> = {
  idle: "desktop, nothing rendered",
  matched: "frames that fit the refresh",
  uneven: "uneven frames, in range",
  low: "below the minimum refresh",
  ceiling: "above the maximum refresh",
  pulsar: "in range, backlight strobing",
  falling: "falling, still in range",
  crossing: "crossing the minimum refresh",
  held: "held below the minimum, 30 fps",
  deep: "held below the minimum, 15 fps",
  sharp: "just above 90 fps, strobed",
  straddle: "either side of 90 fps",
  smeared: "just under 90 fps, held",
};

// A lab run's panel is the reader's, so "low" and "ceiling" name the frames,
// not where they fall against the range.
const RUN_PHASE_LABEL: Partial<Record<FramePhase, string>> = {
  matched: "evenly paced frames",
  uneven: "uneven frames",
  low: "slow frames",
  ceiling: "fast frames",
  pulsar: "frames with the backlight strobing",
};

function fmtMs(ms: number): string {
  return `${ms.toFixed(ms >= 100 ? 1 : 2)} ms`;
}

// The current batch of frames as three lanes on one time scale. Each frame is
// a bar as long as its render time. Lane 1 marks torn frames, lane 2 adds
// the time each frame waited for a refresh, lane 3 adds waits (only outside
// the range) and a dot for each repeat scan.
export function Lanes({ frames }: { frames: FrameRecord[] }) {
  if (frames.length === 0) {
    return <div className="mini">No frames in this step.</div>;
  }
  const render = frames.reduce((a, f) => a + f.renderTicks, 0);
  const total = Math.max(
    render + frames.reduce((a, f) => a + f.vsyncWaitTicks, 0),
    render + frames.reduce((a, f) => a + f.variableWaitTicks, 0),
  );
  const W = 100;
  const k = W / total;
  const lanes: {
    name: string;
    wait: (f: FrameRecord) => number;
    kind: "tear" | "vsync" | "variable";
  }[] = [
    { name: "fixed · V-SYNC off", wait: () => 0, kind: "tear" },
    { name: "fixed · V-SYNC on", wait: (f) => f.vsyncWaitTicks, kind: "vsync" },
    { name: "variable refresh", wait: (f) => f.variableWaitTicks, kind: "variable" },
  ];
  return (
    <svg
      className="frame-lanes"
      viewBox={`0 0 ${W} 27`}
      role="img"
      aria-label="This step's frames presented three ways: torn frames marked on the first lane, time waited on the second, and neither on the third inside the panel's range."
    >
      {lanes.map((lane, li) => {
        let x = 0;
        const y = li * 9 + 3;
        return (
          <g key={lane.name}>
            <text x={0} y={y - 0.6} fontSize={2} fill="#8a9ab5">
              {lane.name}
            </text>
            {frames.map((f) => {
              const w = f.renderTicks * k;
              const wait = lane.wait(f) * k;
              const x0 = x;
              x += w + wait;
              const torn = lane.kind === "tear" && f.tearFraction !== null;
              return (
                <g key={f.index}>
                  <rect
                    x={x0}
                    y={y}
                    width={Math.max(w - 0.15, 0.1)}
                    height={3.6}
                    fill={torn ? "#7a3030" : "#2e5666"}
                  />
                  {torn && (
                    <line
                      x1={x0}
                      x2={x0 + Math.max(w - 0.15, 0.1)}
                      y1={y + 3.6 * (f.tearFraction ?? 0)}
                      y2={y + 3.6 * (f.tearFraction ?? 0)}
                      stroke="#ff9a8a"
                      strokeWidth={0.25}
                    />
                  )}
                  {wait > 0 && (
                    <rect
                      x={x0 + w}
                      y={y}
                      width={Math.max(wait - 0.05, 0.05)}
                      height={3.6}
                      fill="#e0a030"
                    />
                  )}
                  {lane.kind === "variable" &&
                    Array.from({ length: f.variableRepeats }, (_, i) => (
                      <circle
                        key={i}
                        cx={x0 + (w * (i + 1)) / (f.variableRepeats + 1)}
                        cy={y + 1.8}
                        r={0.45}
                        fill="#c9d4e4"
                      />
                    ))}
                </g>
              );
            })}
          </g>
        );
      })}
    </svg>
  );
}

function PathRow({ name, totals }: { name: string; totals: PathTotals | null }) {
  return (
    <tr>
      <th scope="row">{name}</th>
      <td>{totals ? totals.stepTornFrames : "—"}</td>
      <td>{totals ? fmtMs(totals.stepMsWaited) : "—"}</td>
      <td>{totals ? totals.tornFrames : "—"}</td>
      <td>{totals ? fmtMs(totals.msWaited) : "—"}</td>
    </tr>
  );
}

export function FrameCounters({
  state,
  stepIndex,
  viz,
  trace,
  stepCount,
  maxHz,
  minHz,
  table,
  scanTicks,
  labRun = false,
}: {
  state: FramesState | null;
  stepIndex: number;
  viz?: Viz | null;
  trace?: readonly object[];
  stepCount: number;
  maxHz: number;
  minHz: number;
  table: FixedRefreshRow[];
  // Ticks one scan takes at the panel's maximum rate, from the backend.
  scanTicks: number;
  // True while the trace is a reader's lab scenario, not the fixed one.
  labRun?: boolean;
}) {
  const v = state?.variable ?? null;
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <TraceHeroCounters specs={viz?.heroCounters} trace={trace ?? []} cursor={stepIndex} />
      <div className="stat">
        <span>phase</span>
        <span>
          {state
            ? ((labRun ? RUN_PHASE_LABEL[state.phase] : undefined) ?? PHASE_LABEL[state.phase])
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="mini runtime-sum">
        Variable refresh, frames that arrived inside the panel&apos;s{" "}
        {minHz} to {maxHz} Hz range: {state ? state.framesInRange : 0} so far.
      </div>

      <table className="limiter-table path-table">
        <caption>The same frames, three ways</caption>
        <thead>
          <tr>
            <th scope="col">Presentation</th>
            <th scope="col">Torn, this step</th>
            <th scope="col">Waited, this step</th>
            <th scope="col">Torn, total</th>
            <th scope="col">Waited, total</th>
          </tr>
        </thead>
        <tbody>
          <PathRow name="Fixed, V-SYNC off" totals={state?.fixedTearing ?? null} />
          <PathRow name="Fixed, V-SYNC on" totals={state?.fixedVsync ?? null} />
          <PathRow name="Variable refresh" totals={v} />
        </tbody>
      </table>


      <div className="stat">
        <span>frames this step</span>
        <span>
          {state && state.stepFrames > 0
            ? `${state.stepFrames} at ${state.stepSlowestFps} to ${state.stepFastestFps} fps`
            : "none"}
        </span>
      </div>
      <div className="stat">
        <span>in range · below · above</span>
        <span>
          {state
            ? `${state.framesInRange} · ${state.framesBelowRange} · ${state.framesAboveRange}`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>repeat scans below the floor</span>
        <span>{state ? state.repeatedScans : "—"}</span>
      </div>
      <div className="stat">
        <span>waited outside the range</span>
        <span>{state ? fmtMs(state.msWaitedOutsideRange) : "—"}</span>
      </div>
      <div className="stat">
        <span>frames that arrived mid-scan</span>
        <span>
          {state
            ? `${state.tornFramesIfCeilingTears} (tears if V-SYNC is off)`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>backlight</span>
        <span>
          {state
            ? state.pulsarEnabled
              ? `Pulsar: ${state.strobedScans} strobed scans, lit 25%`
              : "lit continuously"
            : "—"}
        </span>
      </div>
      {v && (
        <div className="mini runtime-sum">
          Time ledger, variable refresh: {v.renderTicks} ticks rendering +{" "}
          {v.waitTicks} ticks waiting = {v.elapsedTicks} ticks (
          {fmtMs(v.elapsedMs)}). One tick is 1/72,000 s; a {maxHz} Hz scan is{" "}
          {scanTicks} ticks.
        </div>
      )}

      {table.length > 0 && (
        <table className="limiter-table">
          <caption>
            All {trace && trace.length > 0
              ? (trace[trace.length - 1] as FramesState).framesRendered
              : 0}{" "}
            frames on a fixed-refresh display
          </caption>
          <thead>
            <tr>
              <th scope="col">Refresh</th>
              <th scope="col">Torn, V-SYNC off</th>
              <th scope="col">Waited, V-SYNC on</th>
              <th scope="col">Worst wait</th>
            </tr>
          </thead>
          <tbody>
            {table.map((r) => (
              <tr key={r.refreshHz}>
                <td>{r.refreshHz} Hz</td>
                <td>{r.tornFrames}</td>
                <td>{fmtMs(r.msWaited)}</td>
                <td>{fmtMs(r.worstWaitMs)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        The two in-range counters are computed from the variable-refresh run
        and read zero on every step.{" "}
        {labRun
          ? `The ${minHz} to ${maxHz} Hz range is the one you set for this lab and describes no shipped monitor. The 90 frames a second from which Pulsar strobes and its 25% pulse are NVIDIA's figures. The frame times and the rule that places repeat scans are illustrative.`
          : `The 360 Hz maximum, the 90 frames a second from which Pulsar strobes and its 25% pulse are NVIDIA's figures. The frame times, the ${minHz} Hz floor and the rule that places repeat scans are illustrative.`}
      </div>
    </div>
  );
}

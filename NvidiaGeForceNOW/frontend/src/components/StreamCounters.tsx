import { TraceHeroCounters } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import type {
  Arithmetic,
  JitterResponse,
  SessionStatus,
  StreamPhase,
  StreamState,
} from "../types";

const PHASE_LABEL: Record<StreamPhase, string> = {
  idle: "idle in the launcher",
  connect: "rig being assigned",
  launch: "game launching in the cloud",
  input: "click sent",
  render: "rig rendering",
  encode: "frame encoding",
  downlink: "frame crossing the network",
  decode: "device decoding",
  photon: "round trip closed",
  steady: "steady stream",
  degrade: "path narrowed — frames late",
  adapt: "stream adapted",
  starve: "frames being dropped",
  end: "session ended",
};

const STATUS_LABEL: Record<SessionStatus, string> = {
  none: "no session",
  starting: "starting",
  streaming: "streaming",
  ended: "ended",
};

// Microseconds on the wire, milliseconds on the page.
function ms(us: number): string {
  return `${parseFloat((us / 1000).toFixed(2))} ms`;
}

const STAGES: { key: keyof StreamState; label: string }[] = [
  { key: "inputUs", label: "input: sample and send" },
  { key: "uplinkUs", label: "uplink: network, outbound" },
  { key: "renderUs", label: "render: simulate and draw" },
  { key: "encodeUs", label: "encode: capture and compress" },
  { key: "downlinkUs", label: "downlink: network, return" },
  { key: "decodeUs", label: "decode: on the device" },
  { key: "displayUs", label: "display: refresh and pixels" },
];

export function StreamCounters({
  state,
  stepIndex,
  viz,
  trace,
  stepCount,
  arithmetic,
  jitter = null,
}: {
  state: StreamState | null;
  stepIndex: number;
  viz?: Viz | null;
  trace?: readonly object[];
  stepCount: number;
  arithmetic: Arithmetic | null;
  jitter?: JitterResponse | null;
}) {
  const chosen = jitter?.paths.find((p) => p.id === jitter.path) ?? null;
  const share =
    state && state.roundTripUs > 0
      ? Math.round((100 * state.networkUs) / state.roundTripUs)
      : null;
  return (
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
        <span>session</span>
        <span className="cluster">
          {state ? STATUS_LABEL[state.sessionStatus] : "—"}
        </span>
      </div>
      <div className="stat">
        <span>stream</span>
        <span>
          {state && state.streamFps > 0
            ? `${state.streamWidth} x ${state.streamHeight} at ${state.streamFps} fps`
            : "—"}
        </span>
      </div>
      {STAGES.map((s) => (
        <div className="stat" key={s.key}>
          <span>{s.label}</span>
          <span>{state ? ms(state[s.key] as number) : "—"}</span>
        </div>
      ))}
      <div className="stat">
        <span>round trip, click to photon</span>
        <span className="hero">{state ? ms(state.roundTripUs) : "0 ms"}</span>
      </div>
      <div className="stat">
        <span>of which network</span>
        <span>
          {state ? ms(state.networkUs) : "—"}
          {share !== null ? ` · ${share}%` : ""}
        </span>
      </div>
      <div className="stat">
        <span>waiting in the queue</span>
        <span>{state ? ms(state.queueDelayUs) : "—"}</span>
      </div>
      <div className="stat">
        <span>raw pixels</span>
        <span>
          {state && state.rawMbps > 0
            ? `${state.rawMbps.toLocaleString("en-US")} Mbit/s`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>encoded stream · path capacity</span>
        <span>
          {state
            ? `${state.bitrateMbps.toFixed(0)} · ${state.linkCapacityMbps.toFixed(0)} Mbit/s`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>compression ratio</span>
        <span>
          {state && state.compressionRatio > 0
            ? `${state.compressionRatio.toLocaleString("en-US")} : 1`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>input up</span>
        <span>{state ? `${state.inputUpKbps.toFixed(0)} kbit/s` : "—"}</span>
      </div>
      <div className="stat">
        <span>frames counted</span>
        <span>{state ? state.framesSent : 0}</span>
      </div>
      {jitter && chosen && (
        <div className="stat jitter-late">
          <span>late from jitter, expected</span>
          <span data-expected={state?.expectedLateFrames ?? 0}>
            {state
              ? `+${(state.expectedLateFrames ?? 0).toFixed(2)} beside ${state.framesPastDeadline} from the queue`
              : "—"}
          </span>
        </div>
      )}
      <div className="stat">
        <span>frames dropped at the sender</span>
        <span className={state && state.framesDropped > 0 ? "stat-bad" : undefined}>
          {state ? state.framesDropped : 0}
        </span>
      </div>
      <div className="stat">
        <span>game data in the cloud</span>
        <span>{state ? `${state.gameDataInCloudGb.toFixed(2)} GB` : "—"}</span>
      </div>
      <div className="stat">
        <span>watts at the rig</span>
        <span>{state ? `${state.cloudWatts.toFixed(0)} W` : "—"}</span>
      </div>
      <div className="stat">
        <span>frame held on the device</span>
        <span>{state ? `${state.deviceFrameMb.toFixed(1)} MB` : "0.0 MB"}</span>
      </div>
      {jitter && chosen && (
        <div className="mini jitter-panel">
          <strong>Jitter buffer: {ms(chosen.slackUs)}</strong>, {chosen.slackFrames}{" "}
          frames at {jitter.fps} fps, for {ms(chosen.meanJitterUs)} of mean
          jitter (an estimate) and one late frame in{" "}
          {Math.round(1 / jitter.target).toLocaleString("en-US")}. It adds{" "}
          {ms(chosen.extraDisplayUs)} to the display stage over today’s{" "}
          {ms(jitter.todaySlackUs)}.
          <table className="jitter-table">
            <thead>
              <tr>
                <th>mean jitter</th>
                <th>late at {ms(jitter.todaySlackUs)}</th>
                <th>buffer at {jitter.fps} fps</th>
                <th>at 360 fps</th>
              </tr>
            </thead>
            <tbody>
              {jitter.table.map((r) => (
                <tr key={r.meanJitterUs}>
                  <td>{ms(r.meanJitterUs)}</td>
                  <td>
                    {r.latePerSecondAtToday >= 1
                      ? `${r.latePerSecondAtToday.toFixed(1)} a second`
                      : r.secondsBetweenLateAtToday >= 3600
                        ? `one every ${(r.secondsBetweenLateAtToday / 3600).toFixed(0)} h`
                        : `one every ${r.secondsBetweenLateAtToday.toFixed(1)} s`}
                  </td>
                  <td>
                    {r.frames120} · {ms(r.slack120Us)}
                  </td>
                  <td>
                    {r.frames360} · {ms(r.slack360Us)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {jitter.note}
        </div>
      )}
      {arithmetic && (
        <div className="mini runtime-sum">
          Same ledger, other inputs: a local gaming PC{" "}
          {ms(arithmetic.localRoundTripUs)} · at NVIDIA’s{" "}
          {ms(arithmetic.networkLimitUs)} network limit{" "}
          {ms(arithmetic.roundTripAtLimitUs)} · the degraded second without
          adapting: {arithmetic.lateFramesWithoutAdapting} of 120 frames
          late, {ms(arithmetic.stallWithoutAdaptingUs)} behind
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        The round trip is the exact sum of the seven stages above it, kept
        in whole microseconds. Frames past deadline is counted by a queue
        model: frames arrive at the frame rate, the path drains at its
        capacity, and a frame is late when the bits queued ahead of it take
        more than {arithmetic ? ms(arithmetic.slackUs) : "16 ms"} to clear.
        The two device counters are ledgered and read zero on every step;
        the decoded frame on the device is volatile and is not game data.
        NVIDIA publishes the connection it asks for per mode and a limit of
        80 ms of network latency. It does not publish a stage split, a
        stream bitrate, a power figure or its adaptation rules, so the
        milliseconds, megabits, watts and reaction time here are
        illustrative.
      </div>
    </div>
  );
}

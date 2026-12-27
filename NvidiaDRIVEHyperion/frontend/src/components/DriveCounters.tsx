import { TraceHeroCounters } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import type { Authority, ChannelState, DrivePhase, DriveState, Stat } from "../types";

const PHASE_LABEL: Record<DrivePhase, string> = {
  parked: "parked, computers off",
  selftest: "both computers self-testing",
  ready: "two verified channels",
  engage: "A drives, B shadows",
  cruise: "cruising on A",
  fault: "A down, command held",
  handover: "B in authority",
  mrm: "minimal-risk manoeuvre",
  stopped: "stopped and secured",
  "wrong-output": "A wrong, still talking",
  disagree: "two commands, no verdict",
  decide: "A named, command held",
  "second-fault": "A and B down, command held",
  fallback: "last-resort stop in lane",
};

const CHANNEL_LABEL: Record<ChannelState, string> = {
  off: "off",
  selftest: "self-test",
  standby: "ready, computing unused",
  driving: "in authority",
  faulted: "FAULT",
};

const AUTHORITY_LABEL: Record<Authority, string> = {
  none: "nobody (not driving itself)",
  a: "channel A",
  b: "channel B",
  held: "last command held",
  vehicle: "the vehicle's own brake controller",
};

const secs = (ms: number) => `${(ms / 1000).toFixed(2)} s`;

export function DriveCounters({
  state,
  stepIndex,
  viz,
  trace,
  stepCount,
  counterfactuals,
}: {
  state: DriveState | null;
  stepIndex: number;
  viz?: Viz | null;
  trace?: readonly object[];
  stepCount: number;
  counterfactuals: Stat[];
}) {
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <TraceHeroCounters specs={viz?.heroCounters} trace={trace ?? []} cursor={stepIndex} />
      <div className="stat">
        <span>phase</span>
        <span>
          {!state
            ? "—"
            : state.authority === "vehicle" && state.phase === "stopped"
              ? state.disagreeMs !== undefined
                ? "stopped out of lane, both set aside"
                : "stopped in lane, computers down"
              : state.phase === "fallback" && state.disagreeMs !== undefined
                ? "blind stop, both set aside"
                : PHASE_LABEL[state.phase]}
        </span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat">
        <span>safe controllers aboard</span>
        <span>{state ? `${state.safeControllers} / 2` : "0 / 2"}</span>
      </div>
      {[0, 1].map((i) => (
        <div className="stat" key={i}>
          <span>channel {i === 0 ? "A" : "B"}</span>
          <span>
            {!state
              ? "off"
              : state.disagreeMs !== undefined && state.authority === "vehicle"
                ? "set aside, still running"
                : CHANNEL_LABEL[state.channelStates[i]]}
          </span>
        </div>
      ))}
      {state?.disagreeMs !== undefined && (
        <>
          <div className="stat">
            <span>heartbeats, A and B</span>
            <span>{state.heartbeats!.map((h) => (h ? "good" : "lost")).join(" · ")}</span>
          </div>
          <div className="stat">
            <span>wrong command obeyed for</span>
            <span>{state.disagreeMs} ms</span>
          </div>
          <div className="stat">
            <span>drift while obeyed (a t²/2)</span>
            <span>{state.commandErrorMm!.toLocaleString("en-US")} mm</span>
          </div>
          <div className="stat">
            <span>furthest from the path</span>
            <span>{state.peakOffsetMm!.toLocaleString("en-US")} mm</span>
          </div>
        </>
      )}
      <div className="stat">
        <span>actuators follow</span>
        <span>{state ? AUTHORITY_LABEL[state.authority] : AUTHORITY_LABEL.none}</span>
      </div>
      <div className="stat">
        <span>speed</span>
        <span>{state ? `${state.speedKph} km/h` : "0 km/h"}</span>
      </div>
      <div className="stat">
        <span>command hold at the fault</span>
        <span>
          {state
            ? `${state.handoverGapMs} ms · ${state.handoverGapMetres.toFixed(1)} m`
            : "0 ms · 0.0 m"}
        </span>
      </div>
      <div className="stat">
        <span>standby compute, unused</span>
        <span>{secs(state?.shadowMs ?? 0)}</span>
      </div>
      <div className="stat">
        <span>authority: A</span>
        <span>{secs(state?.authorityMsA ?? 0)}</span>
      </div>
      <div className="stat">
        <span>authority: B</span>
        <span>{secs(state?.authorityMsB ?? 0)}</span>
      </div>
      <div className="stat">
        <span>authority: held</span>
        <span>{secs(state?.authorityMsHeld ?? 0)}</span>
      </div>
      <div className="stat">
        <span>authority: nobody</span>
        <span>{secs(state?.authorityMsNobody ?? 0)}</span>
      </div>
      {state?.authorityMsVehicle !== undefined && (
        <>
          <div className="stat">
            <span>authority: vehicle (last resort)</span>
            <span>{secs(state.authorityMsVehicle)}</span>
          </div>
          <div className="stat">
            <span>distance of the last-resort stop</span>
            <span>{(state.fallbackStopMetres ?? 0).toFixed(1)} m</span>
          </div>
        </>
      )}
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{secs(state?.elapsedMs ?? 0)}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        The two counters at the top exist to be zero. The first is counted
        from the authority ledger: time the vehicle drove itself with no
        healthy, verified, computing channel aboard. The second is counted
        from the map: regions whose loss alone would leave no channel able
        to drive. The {state?.authorityMsVehicle !== undefined ? "five" : "four"}{" "}
        authority lines add up to the elapsed time exactly. The command hold is not zero and is shown: it is the time
        the actuators kept the last valid command. The two computers and
        the sensor counts are NVIDIA's. The handover, the speed and every
        duration are illustrative; NVIDIA does not publish them.
      </div>
      {counterfactuals.length > 0 && (
        <>
          <h2 style={{ marginTop: 14 }}>The same ledger, other designs</h2>
          {counterfactuals.map((s) => (
            <div className="stat" key={s.label}>
              <span>{s.label}</span>
              <span>{s.value}</span>
            </div>
          ))}
        </>
      )}
    </div>
  );
}

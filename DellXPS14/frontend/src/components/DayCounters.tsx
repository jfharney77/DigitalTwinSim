import type { Cluster, DayPhase, DayState, MachineId, MachineInfo } from "../types";
import { TYPICAL_TAU_MIN, fmtRuntime, typicalHours } from "../estimate";

const PHASE_LABEL: Record<DayPhase, string> = {
  lid: "lid opening",
  boot: "boot — a burst",
  idle: "idle on the island",
  call: "video call on the island",
  burst: "burst on the big cores",
  settle: "playback on the island",
  standby: "Modern Standby",
};

const CLUSTER_LABEL: Record<Cluster, string> = {
  none: "nothing in the foreground",
  "lp-island": "low-power island (LP E-cores)",
  "e-cores": "E-cores",
  "p-cores": "P-cores",
};

function fmtW(w: number): string {
  return w >= 10 ? `${w.toFixed(1)} W` : `${w.toFixed(2)} W`;
}

function fmtDuration(s: number): string {
  if (s < 120) return `${s} s`;
  if (s < 7200) return `${Math.round(s / 60)} min`;
  return `${Math.round(s / 360) / 10} h`;
}

function fmtClock(s: number): string {
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  return `${h}:${String(m).padStart(2, "0")}`;
}

export function DayCounters({
  state,
  trace,
  stepIndex,
  stepCount,
  batteryWhFull,
  ceilingWatts,
  machine,
  info,
  onMachine,
}: {
  state: DayState | null;
  // The whole day, for the averaged estimate (DCI-375).
  trace: DayState[];
  stepIndex: number;
  stepCount: number;
  batteryWhFull: number;
  ceilingWatts: number;
  machine: MachineId;
  info: MachineInfo | null;
  onMachine: (m: MachineId) => void;
}) {
  const p = info?.pCores ?? 4;
  const e = info?.eCores ?? 8;
  const lp = info?.lpCores ?? 4;
  const typical = typicalHours(trace, TYPICAL_TAU_MIN)[stepIndex] ?? null;
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <div className="machine-switch" role="group" aria-label="Which laptop">
        {(["xps14", "xps13"] as const).map((id) => (
          <button
            key={id}
            className={machine === id ? "active" : ""}
            aria-pressed={machine === id}
            onClick={() => onMachine(id)}
          >
            {id === "xps14" ? "XPS 14" : "XPS 13"}
          </button>
        ))}
      </div>
      {info && (
        <div className="mini runtime-sum claim-line">
          Streams at about {info.claimWatts.toFixed(2)} W (Dell's claim,{" "}
          {info.batteryWh} Wh ÷ {info.claimHours} h).
        </div>
      )}
      <div className="stat">
        <span>phase</span>
        <span>{state ? PHASE_LABEL[state.phase] : "—"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat">
        <span>foreground work on</span>
        <span className="cluster">
          {state ? CLUSTER_LABEL[state.foregroundCluster] : "—"}
        </span>
      </div>
      <div className="stat">
        <span>P-cores awake</span>
        <span className="hero">{`${state?.pCoresAwake ?? 0} / ${p}`}</span>
      </div>
      <div className="stat">
        <span>E-cores awake</span>
        <span>{e === 0 ? "none on this chip" : `${state?.eCoresAwake ?? 0} / ${e}`}</span>
      </div>
      <div className="stat">
        <span>LP E-cores awake</span>
        <span>{`${state?.lpCoresAwake ?? 0} / ${lp}`}</span>
      </div>
      <div className="stat">
        <span>package power</span>
        <span>{state ? fmtW(state.packageWatts) : "0 W"}</span>
      </div>
      <div className="stat">
        <span>platform power</span>
        <span>{state ? fmtW(state.platformWatts) : "0 W"}</span>
      </div>
      <div className="stat">
        <span>battery left</span>
        <span>
          {state
            ? `${state.batteryWhRemaining.toFixed(2)} / ${batteryWhFull} Wh`
            : `${batteryWhFull} Wh`}
        </span>
      </div>
      <div className="stat">
        <span>time left at this load</span>
        <span className="hero runtime-now">
          {state && state.systemWatts > 0 ? fmtRuntime(state.hoursRemaining) : "—"}
        </span>
      </div>
      <div className="stat">
        <span>typical (last {TYPICAL_TAU_MIN} min)</span>
        <span className="runtime-typical">
          {state && state.systemWatts > 0 ? fmtRuntime(typical) : "—"}
        </span>
      </div>
      {state && state.systemWatts > 0 && (
        <div className="mini runtime-sum runtime-rule">
          At this load is for the next task. Typical is for the rest of the day. Both are
          estimates.
        </div>
      )}
      {state && state.systemWatts === 0 && (
        <div className="mini runtime-sum">The pack is empty and nothing is drawn.</div>
      )}
      {state && state.systemWatts > 0 && (
        <div className="mini runtime-sum">
          {state.batteryWhRemaining.toFixed(2)} Wh ÷ (
          {fmtW(state.packageWatts)} + {fmtW(state.platformWatts)}) ={" "}
          {state.hoursRemaining.toFixed(1)} h
        </div>
      )}
      {state && (
        <div className="mini runtime-sum">
          This stretch: {fmtW(state.systemWatts)} × {fmtDuration(state.durationSeconds)}{" "}
          = {((state.systemWatts * state.durationSeconds) / 3600).toFixed(3)} Wh
          drawn
        </div>
      )}
      <div className="stat">
        <span>time of day (from lid open)</span>
        <span>{state ? `+${fmtClock(state.elapsedSeconds)}` : "+0:00"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        P-cores awake reads zero in every light stretch: the low-power cores
        carry the work and the big cores are power-gated. In light stretches
        the package stays under {ceilingWatts} W. The battery falls by watts
        times time. Time left at this load is the charge left divided by the
        draw right now; the typical figure divides it by
        a {TYPICAL_TAU_MIN}-minute weighted average of the draw. The watts are illustrative
        {machine === "xps13" ? ", except where a step names Dell or Intel" : ""};
        the {batteryWhFull} Wh pack is Dell's figure.
      </div>
    </div>
  );
}

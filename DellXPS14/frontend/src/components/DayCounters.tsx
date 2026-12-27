import type { Cluster, DayPhase, DayState } from "../types";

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
  stepIndex,
  stepCount,
  batteryWhFull,
  ceilingWatts,
}: {
  state: DayState | null;
  stepIndex: number;
  stepCount: number;
  batteryWhFull: number;
  ceilingWatts: number;
}) {
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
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
        <span className="hero">{state ? `${state.pCoresAwake} / 4` : "0 / 4"}</span>
      </div>
      <div className="stat">
        <span>E-cores awake</span>
        <span>{state ? `${state.eCoresAwake} / 8` : "0 / 8"}</span>
      </div>
      <div className="stat">
        <span>LP E-cores awake</span>
        <span>{state ? `${state.lpCoresAwake} / 4` : "0 / 4"}</span>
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
        <span>hours left at this draw</span>
        <span className="hero">
          {state ? `${state.hoursRemaining.toFixed(1)} h` : "—"}
        </span>
      </div>
      {state && (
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
        P-cores awake reads zero in every light stretch: the low-power island
        carries the work and the big cores are power-gated. In light stretches
        the package stays under {ceilingWatts} W. The battery falls by watts
        times time, and the hours figure is the charge left divided by the
        draw right now. The watts are illustrative; the 70 Wh pack is Dell's
        figure.
      </div>
    </div>
  );
}

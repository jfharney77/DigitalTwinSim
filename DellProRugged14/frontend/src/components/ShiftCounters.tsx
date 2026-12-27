import type { Bay, ShiftPhase, ShiftState } from "../types";

const PHASE_LABEL: Record<ShiftPhase, string> = {
  seated: "two packs seated, off",
  boot: "boot",
  work: "work on the left pack",
  handover: "load moves to the right pack",
  pull: "left bay open, one pack alone",
  insert: "spare seated",
  carry: "work on the right pack",
  secondswap: "second swap",
  end: "end of shift",
};

const BAY_LABEL: Record<Bay, string> = {
  left: "left bay",
  right: "right bay",
  none: "nothing (bus unfed)",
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

function bayText(pack: string | null, wh: number): string {
  return pack === null ? "open" : `pack ${pack} · ${wh.toFixed(2)} Wh`;
}

export function ShiftCounters({
  state,
  stepIndex,
  stepCount,
  packWhFull,
  installedWhAtStart,
  phaseText,
  note,
}: {
  state: ShiftState | null;
  stepIndex: number;
  stepCount: number;
  packWhFull: number;
  installedWhAtStart: number;
  // For another build or the cold, where the default wording does not apply.
  phaseText?: string;
  note?: string;
}) {
  const supplyingWh = state
    ? state.supplyingBay === "left"
      ? state.leftBayWh
      : state.supplyingBay === "right"
        ? state.rightBayWh
        : 0
    : 0;
  const stretchWh = state
    ? (state.systemWatts * state.durationSeconds) / 3600
    : 0;
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <div className="stat">
        <span>phase</span>
        <span>{state ? (phaseText ?? PHASE_LABEL[state.phase]) : "—"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat">
        <span>power interruptions</span>
        <span className="hero">{state ? state.powerInterruptions : 0}</span>
      </div>
      <div className="stat">
        <span>batteries present</span>
        <span className="hero">{state ? `${state.batteriesPresent} / 2` : "2 / 2"}</span>
      </div>
      <div className="stat">
        <span>swaps completed</span>
        <span>{state ? state.swapsCompleted : 0}</span>
      </div>
      <div className="stat">
        <span>bus fed from</span>
        <span>{state ? BAY_LABEL[state.supplyingBay] : "—"}</span>
      </div>
      <div className="stat">
        <span>left bay</span>
        <span>{state ? bayText(state.leftBayPack, state.leftBayWh) : "—"}</span>
      </div>
      <div className="stat">
        <span>right bay</span>
        <span>{state ? bayText(state.rightBayPack, state.rightBayWh) : "—"}</span>
      </div>
      <div className="stat">
        <span>load on the bus</span>
        <span>{state ? fmtW(state.systemWatts) : "0 W"}</span>
      </div>
      {state && (
        <div className="mini runtime-sum">
          {fmtW(state.computeWatts)} computing + {fmtW(state.displayWatts)}{" "}
          panel + {fmtW(state.radioWatts)} radio = {fmtW(state.systemWatts)}
        </div>
      )}
      {state && (
        <div className="mini runtime-sum">
          This stretch: {fmtW(state.systemWatts)} × {fmtDuration(state.durationSeconds)}{" "}
          = {stretchWh.toFixed(3)} Wh, drawn {state.leftBayDrawnWh.toFixed(3)} from
          the left bay and {state.rightBayDrawnWh.toFixed(3)} from the right
        </div>
      )}
      <div className="stat">
        <span>supplying pack alone would last</span>
        <span>{state ? `${state.supplyingHours.toFixed(1)} h` : "—"}</span>
      </div>
      {state && (
        <div className="mini runtime-sum">
          {supplyingWh.toFixed(2)} Wh ÷ {fmtW(state.systemWatts)} ={" "}
          {state.supplyingHours.toFixed(1)} h
        </div>
      )}
      <div className="stat">
        <span>delivered since boot</span>
        <span>
          {state ? `${state.deliveredWhTotal.toFixed(1)} Wh` : "0 Wh"} (
          {installedWhAtStart} Wh installed at start)
        </span>
      </div>
      <div className="stat">
        <span>shift clock</span>
        <span>{state ? `+${fmtClock(state.elapsedSeconds)}` : "+0:00"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        {note ?? (
          <>
            Power interruptions is computed at every step: it counts each time
            no seated pack could cover the load. Batteries present goes 2, 1, 2
            around each swap. Each pack holds {packWhFull} Wh (Dell); the watts,
            the durations and the one-pack-at-a-time discharge are the twin's
            illustrative reading, and no Dell battery-life figure is quoted.
          </>
        )}
      </div>
    </div>
  );
}

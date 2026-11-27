import type { DayPhase, DayState } from "../types";

const PHASE_LABEL: Record<DayPhase, string> = {
  off: "unplugged",
  standby: "standby power only",
  poweron: "main rails up",
  post: "self-test",
  idle: "idle",
  work: "office hours",
  warm: "warm room, idle",
  cordpull: "one cord out",
  settled: "settled for the night",
};

const CATEGORY_NAME: Record<number, string> = {
  1: "1 · table-top in office",
  2: "2 · floor-standing in office",
  3: "3 · general use space",
  4: "4 · attended data center",
  5: "5 · unattended data center",
  6: "beyond category 5",
};

function clock(minutes: number): string {
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  return h > 0 ? `t+${h}h ${String(m).padStart(2, "0")}m` : `t+${m}m`;
}

export function DayCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: DayState | null;
  stepIndex: number;
  stepCount: number;
}) {
  const sound = !state
    ? "—"
    : state.soundBels !== null
      ? `${state.soundBels.toFixed(1)} B · ${state.soundDba} dB(A)`
      : state.soundMode === "silent"
        ? "fans stopped"
        : "not published by Dell";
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
        <span>data-hall requirements</span>
        <span>{state ? state.dataHallRequirements : 0}</span>
      </div>
      <div className="stat">
        <span>wall socket</span>
        <span>{state && state.wallVolts > 0 ? `${state.wallVolts} V` : "unplugged"}</span>
      </div>
      <div className="stat">
        <span>wall current</span>
        <span>{state ? `${state.wallAmps.toFixed(2)} A of 12 A` : "0.00 A of 12 A"}</span>
      </div>
      <div className="stat">
        <span>wall power = room heat</span>
        <span>{state ? `${state.wallWatts} W` : "0 W"}</span>
      </div>
      <div className="stat">
        <span>supply A · supply B</span>
        <span>
          {state ? `${state.supplyAWatts} W · ${state.supplyBWatts} W` : "0 W · 0 W"}
        </span>
      </div>
      <div className="stat">
        <span>DC: standby · host · rest</span>
        <span>
          {state
            ? `${state.standbyWatts} · ${state.hostWatts} · ${state.peripheralWatts} W`
            : "0 · 0 · 0 W"}
        </span>
      </div>
      <div className="stat">
        <span>sound power (Dell)</span>
        <span>{sound}</span>
      </div>
      <div className="stat">
        <span>Dell acoustical category</span>
        <span>
          {state && state.acousticCategory > 0
            ? CATEGORY_NAME[state.acousticCategory]
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>room</span>
        <span>{state ? `${state.roomTempC} °C` : "—"}</span>
      </div>
      <div className="stat">
        <span>fans</span>
        <span>{state ? `${state.fanPercent}%` : "0%"}</span>
      </div>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? clock(state.elapsedMinutes) : "t+0m"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Data-hall requirements counts what the build needs that an office
        lacks: a 200-240 V circuit, a circuit above 15 A, a room nobody sits
        in, or air kept below 35 °C. It is computed on every step from the
        lines beneath it. Sound figures are Dell&apos;s for its quietest
        tested build; placing them in a category is this twin&apos;s
        arithmetic. The 12 A limit is 80% of a 15 A breaker, North American
        practice. Watts, fan duty and times are illustrative.
      </div>
    </div>
  );
}

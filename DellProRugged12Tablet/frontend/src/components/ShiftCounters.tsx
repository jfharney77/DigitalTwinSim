import type { Limit, ShiftPhase, ShiftState } from "../types";

const PHASE_LABEL: Record<ShiftPhase, string> = {
  cab: "in the truck",
  shade: "outside, in shade",
  sun: "direct sun",
  rain: "rain shower",
  return: "back in the truck",
};

const LIMIT_LABEL: Record<Limit, string> = {
  none: "nothing binds",
  skin: "skin temperature",
  junction: "processor junction",
  battery: "battery empty",
};

const w = (x: number) => `${x.toFixed(1)} W`;

function fmtClock(s: number): string {
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  return `${h}:${String(m).padStart(2, "0")}`;
}

export function ShiftCounters({
  state,
  stepIndex,
  stepCount,
  batteryWhInstalled,
}: {
  state: ShiftState | null;
  stepIndex: number;
  stepCount: number;
  batteryWhInstalled: number;
}) {
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <div className="stat">
        <span>stretch</span>
        <span>{state ? PHASE_LABEL[state.phase] : "—"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat">
        <span>what binds</span>
        <span className="hero limit-reading">{state ? LIMIT_LABEL[state.limit] : "—"}</span>
      </div>
      <div className="stat">
        <span>processor watts</span>
        <span className="hero">
          {state ? `${w(state.cpuW)} of ${w(state.cpuWantedW)}` : "—"}
        </span>
      </div>
      <div className="stat">
        <span>screen</span>
        <span className="hero">
          {state ? `${Math.round(state.nitsGiven)} of ${Math.round(state.nitsWanted)} nits` : "—"}
        </span>
      </div>
      <div className="stat">
        <span>ambient contrast ratio</span>
        <span>{state ? `${state.acr.toFixed(2)} (${state.readable ? "readable" : "below 3"})` : "—"}</span>
      </div>
      <div className="stat">
        <span>shell</span>
        <span>{state ? `${state.shellC.toFixed(1)} °C (limit ${state.skinLimitC} °C)` : "—"}</span>
      </div>
      <div className="stat">
        <span>air</span>
        <span>{state ? `${state.ambientC} °C · ${state.sceneLux.toLocaleString()} lux` : "—"}</span>
      </div>
      {state && (
        <div className="mini runtime-sum">
          In: {w(state.solarW)} sun + {w(state.cpuW)} processor + {w(state.backlightW)} backlight
          + {w(state.platformW)} platform = {w(state.heatInW)}. Out: {w(state.convectionW)}{" "}
          convection + {w(state.radiationW)} radiation = {w(state.heatOutW)}.
        </div>
      )}
      <div className="stat">
        <span>clock (illustrative)</span>
        <span>{state ? `${state.clockGhz.toFixed(2)} GHz` : "—"}</span>
      </div>
      <div className="stat">
        <span>battery left</span>
        <span>
          {state ? `${state.batteryWhLeft.toFixed(1)} of ${batteryWhInstalled.toFixed(1)} Wh` : "—"}
        </span>
      </div>
      <div className="stat">
        <span>shift clock</span>
        <span>{state ? `+${fmtClock(state.elapsedSeconds)}` : "+0:00"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Each stretch is the steady state the shell settles to. The 1,200 nits,
        35.6 Wh packs and box size are Dell's; the processor's 17 W base and
        8 W floor are Intel's. Absorptance, convection, the 48 °C skin limit
        and the panel's efficacy are estimates, and Dell does not publish which
        way its firmware trades brightness against clock.
      </div>
    </div>
  );
}

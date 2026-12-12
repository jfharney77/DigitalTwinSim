import type { LimiterPoint, Mode, SessionPhase, SessionState } from "../types";

const PHASE_LABEL: Record<SessionPhase, string> = {
  off: "soft-off",
  dark: "dark scene",
  bright: "full white scene",
  fast: "330 Hz mode",
  hud: "static HUD",
  standby: "standby",
  compensate: "compensation cycle",
};

const MODE_LABEL: Record<Mode, string> = {
  off: "panel dark",
  "5k-165": "5120 × 2160 at 165 Hz",
  "fhd-330": "2560 × 1080 at 330 Hz",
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

function fmtInt(n: number): string {
  return n.toLocaleString("en-US");
}

export function SessionCounters({
  state,
  stepIndex,
  stepCount,
  wattsPerNit,
  wearBudget,
  limiter,
}: {
  state: SessionState | null;
  stepIndex: number;
  stepCount: number;
  wattsPerNit: number;
  wearBudget: number;
  limiter: LimiterPoint[];
}) {
  const leadWear =
    state && state.leadZone ? state.zoneWear[state.leadZone] : 0;
  const litZones = state
    ? Object.values(state.zoneNits).filter((n) => n > 0).length
    : 0;
  const zoneCount = state ? Object.keys(state.zoneNits).length : 12;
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
        <span>backlight power</span>
        <span className="hero">{state ? `${state.backlightWatts} W` : "0 W"}</span>
      </div>
      <div className="stat">
        <span>light-making power</span>
        <span className="hero">{state ? fmtW(state.emissionWatts) : "0 W"}</span>
      </div>
      <div className="stat">
        <span>electronics</span>
        <span>{state ? fmtW(state.electronicsWatts) : "0 W"}</span>
      </div>
      <div className="stat">
        <span>panel total</span>
        <span>{state ? fmtW(state.panelWatts) : "0 W"}</span>
      </div>
      {state && (
        <div className="mini runtime-sum">
          {wattsPerNit} W per nit × {state.averageNits.toFixed(1)} nits average ={" "}
          {fmtW(state.emissionWatts)} of light, from {litZones} of {zoneCount}{" "}
          zones lit
        </div>
      )}
      <div className="stat">
        <span>brightest pixel: asked / delivered</span>
        <span>
          {state
            ? `${Math.round(state.requestedPeakNits)} / ${Math.round(state.peakNits)} nits`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>limiter</span>
        <span>
          {state
            ? state.limiterActive
              ? `dimming to ${Math.round(state.limiterCeilingNits)} nits`
              : "not limiting"
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>mode</span>
        <span>{state ? MODE_LABEL[state.mode] : "—"}</span>
      </div>
      <div className="stat">
        <span>pixels addressed per frame</span>
        <span>{state ? fmtInt(state.addressedPixels) : "—"}</span>
      </div>
      <div className="stat">
        <span>emitters per addressed pixel</span>
        <span>{state ? state.emittersPerAddressedPixel : "—"}</span>
      </div>
      <div className="stat">
        <span>most-worn zone</span>
        <span>
          {state && state.leadZone
            ? `${state.leadZone} · ${Math.round(leadWear)} nit-h`
            : "none yet"}
        </span>
      </div>
      <div className="stat">
        <span>uneven wear not yet compensated</span>
        <span>{state ? `${Math.round(state.uncompensatedSpread)} nit-h` : "—"}</span>
      </div>
      <div className="stat">
        <span>years to the lead zone's compensation limit</span>
        <span className="years-to-limit">
          {state && state.yearsToLimit !== null && state.leadZone
            ? `${state.yearsToLimit} y at 4 h/day`
            : "—"}
        </span>
      </div>
      {state && state.yearsToLimit !== null && state.leadZone && state.zoneNits[state.leadZone] > 0 && (
        <div className="mini">
          Linear ledger says{" "}
          {(
            (wearBudget - leadWear) /
            (state.zoneNits[state.leadZone] * 4 * 365)
          ).toFixed(2)}{" "}
          y. The aging model (estimates) wears by brightness to the 1.7
          power, so dim zones outlast the ledger and bright ones do not.
        </div>
      )}
      <div className="stat">
        <span>panel care</span>
        <span>
          {state
            ? state.compensationRunning
              ? "compensation cycle running"
              : state.pixelShiftActive
                ? "pixel shift on"
                : "idle"
            : "—"}
        </span>
      </div>
      {state && (
        <div className="mini runtime-sum">
          Light emitted so far: {state.emissionWh.toFixed(1)} Wh of{" "}
          {state.wallWh.toFixed(1)} Wh drawn. Most-worn zone has used{" "}
          {((leadWear / wearBudget) * 100).toFixed(3)}% of an illustrative{" "}
          {fmtInt(wearBudget)} nit-hour budget.
        </div>
      )}
      <div className="stat">
        <span>session clock · this stretch</span>
        <span>
          {state
            ? `+${fmtClock(state.elapsedSeconds)} · ${fmtDuration(state.durationSeconds)}`
            : "+0:00"}
        </span>
      </div>
      {limiter.length > 0 && (
        <table className="limiter-table">
          <caption>Brightness limiter: white window size and its ceiling</caption>
          <thead>
            <tr>
              <th scope="col">Window</th>
              <th scope="col">Ceiling</th>
              <th scope="col">Basis</th>
            </tr>
          </thead>
          <tbody>
            {limiter.map((p) => (
              <tr key={p.windowPercent}>
                <td>{p.windowPercent}%</td>
                <td>{fmtInt(p.ceilingNits)} nits</td>
                <td>{p.basis}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Backlight power reads zero on every step: the panel has no backlight.
        Light-making power is summed over the lit zones, so a black zone adds
        nothing, and the wear counters grow only where the screen is lit. The
        resolution, refresh rates, 1,300-nit peak and 300-nit typical figure
        are reported ones. The watts, the middle of the limiter curve and the
        wear rates are illustrative.
      </div>
    </div>
  );
}

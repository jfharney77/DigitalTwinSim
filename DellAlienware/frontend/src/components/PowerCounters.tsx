import { LIMITER_LABEL } from "./DiagnosticReadout";
import { elapsedText, shortDuration } from "../duration";
import type {
  ChargeStage,
  HybridRow,
  PowerState,
  Regime,
  Summary,
} from "../types";

const CHARGE_STAGE_LABEL: Record<ChargeStage, string> = {
  idle: "idle (not charging)",
  precharge: "precharge (gentle)",
  cc: "constant current",
  cv: "constant voltage taper",
  full: "full — hold band",
};

const REGIME_LABEL: Record<Regime, string> = {
  "adapter-limited": "adapter-limited (hybrid power used)",
  "within-budget": "within adapter budget",
  throttled: "throttled (adapter not recognized)",
};

function w(v: number | undefined): string {
  return v === undefined ? "—" : `${Math.round(v * 10) / 10} W`;
}

export function PowerCounters({
  state,
  summary,
  heroLabel,
  stepIndex,
  stepCount,
  hybridTable = [],
  startBatteryPct,
}: {
  state: PowerState | null;
  summary: Summary | null;
  heroLabel: string | null; // set on a failure trace
  stepIndex: number;
  stepCount: number;
  hybridTable?: HybridRow[];
  startBatteryPct: number;
}) {
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      {heroLabel && (
        <div className="stat hero-stat">
          <span>{heroLabel}</span>
          <span
            className={(state?.failedRegions ?? []).length > 0 ? "diag-bad" : ""}
          >
            {state ? LIMITER_LABEL[state.chargeLimiter ?? "none"] : "—"}
          </span>
        </div>
      )}
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      {state?.elapsedS != null && (
        <div className="stat pp-elapsed">
          <span>elapsed</span>
          <span>{elapsedText(state.elapsedS)}</span>
        </div>
      )}
      <div className="stat">
        <span>AC draw</span>
        <span>{w(state?.acW)}</span>
      </div>
      <div className="stat">
        <span>system (CPU+GPU+rest)</span>
        <span>{w(state?.systemW)}</span>
      </div>
      <div className="stat">
        <span>charging into battery</span>
        <span>{w(state?.chargeW)}</span>
      </div>
      <div className="stat">
        <span>battery supplement</span>
        <span>
          {state?.hybrid ? `${w(state?.batteryW)} (hybrid)` : w(state?.batteryW)}
        </span>
      </div>
      <div className="stat">
        <span>battery level</span>
        <span>{state ? `${Math.round(state.batteryPct * 10) / 10}%` : "—"}</span>
      </div>
      {state?.hybrid && state.minutesToFloor != null && (
        <>
          <div className="stat">
            <span>pack drain</span>
            <span>{Math.round(state.drainPctPerHour ?? 0)}% an hour</span>
          </div>
          <div className="stat">
            <span>{state.elapsedS != null ? "hybrid power left" : "time to the 20% floor"}</span>
            <span>
              {state.elapsedS != null && state.minutesToFloor > 0
                ? `about ${shortDuration(state.minutesToFloor)}`
                : shortDuration(state.minutesToFloor)}
            </span>
          </div>
        </>
      )}
      <div className="stat">
        <span>charge stage</span>
        <span>{state ? CHARGE_STAGE_LABEL[state.chargeStage] : "—"}</span>
      </div>
      {heroLabel && (
        <div className="stat">
          <span>battery temperature</span>
          <span>{state?.packTempC !== undefined ? `${state.packTempC} °C` : "—"}</span>
        </div>
      )}
      <div className="stat">
        <span>CPU package</span>
        <span>{w(state?.cpuW)}</span>
      </div>
      <div className="stat">
        <span>GPU package</span>
        <span>{w(state?.gpuW)}</span>
      </div>
      <div className="stat">
        <span>fans</span>
        <span>{state ? `${Math.round(state.fanPct)}%` : "—"}</span>
      </div>

      {summary && (
        <>
          <h2 style={{ marginTop: 16 }}>Summary</h2>
          <div className="stat">
            <span>regime</span>
            <span>{REGIME_LABEL[summary.regime]}</span>
          </div>
          <div className="stat">
            <span>adapter rating</span>
            <span>{summary.adapterW} W</span>
          </div>
          <div className="stat">
            <span>peak system draw</span>
            <span>{w(summary.peakSystemW)}</span>
          </div>
          <div className="stat">
            <span>peak hybrid supplement</span>
            <span>{summary.hybridUsed ? w(summary.peakHybridW) : "not used"}</span>
          </div>
          <div className="stat">
            <span>battery at end</span>
            <span>{Math.round(summary.endBatteryPct * 10) / 10}%</span>
          </div>
          {heroLabel === null && (
            <div className="stat">
              <span>time to 80%</span>
              <span>
                {summary.minutesTo80Pct === null
                  ? "not charging"
                  : `≈${Math.round(summary.minutesTo80Pct)} min`}
              </span>
            </div>
          )}
          {summary.hybridMinutesToFloor !== undefined && (
            <>
              <div className="stat">
                <span>energy from the pack to 20%</span>
                <span>{summary.hybridWhToFloor} Wh</span>
              </div>
              <div className="stat">
                <span>hybrid power lasted</span>
                <span>{Math.round(summary.hybridMinutesToFloor)} min</span>
              </div>
              <div className="stat">
                <span>with no discharge loss</span>
                <span>{Math.round(summary.hybridMinutesIdeal ?? 0)} min</span>
              </div>
              <div className="stat">
                <span>CPU and GPU after the floor</span>
                <span>{((summary.throttleScale ?? 1) * 100).toFixed(1)}% of before</span>
              </div>
              <div className="mini">
                The minutes assume {Math.round((summary.etaDischarge ?? 1) * 100)}% of
                the energy leaving the cells reaches the system, and the pack's
                rated watt-hours. Both efficiencies in this run (charging and
                discharging) are the twin's estimates, not Dell figures.
              </div>
            </>
          )}
          {summary.notes.length > 0 && (
            <ul className="notes">
              {summary.notes.map((n, i) => (
                <li className="mini" key={i}>
                  {n}
                </li>
              ))}
            </ul>
          )}
        </>
      )}

      {hybridTable.some((r) => r.batteryW > 0) && (
        <>
          <h2 style={{ marginTop: 16 }}>This workload on each adapter</h2>
          <table className="hybrid-table">
            <thead>
              <tr>
                <th>adapter</th>
                <th>from the pack</th>
                <th>{startBatteryPct}% to 20%</th>
              </tr>
            </thead>
            <tbody>
              {hybridTable.map((r) => (
                <tr key={r.adapterId}>
                  <td>{r.adapterName}</td>
                  <td>
                    {r.drainPctPerHour == null
                      ? r.recognized
                        ? "none"
                        : "none (throttled)"
                      : `${Math.round(r.batteryW)} W, ${Math.round(r.drainPctPerHour)}%/h`}
                  </td>
                  <td>
                    {r.minutesToFloor == null ? "—" : shortDuration(r.minutesToFloor)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="mini">
            Peak draw for the chosen thermal mode and workload, held steady from
            your start level. Real firmware may trim GPU power before the pack
            gets to 20%.
          </div>
        </>
      )}

      <div className="mini" style={{ marginTop: 8 }}>
        Watts and timings show shape and order of magnitude for this
        configuration — illustrative, not a measurement of your machine.
      </div>
    </div>
  );
}

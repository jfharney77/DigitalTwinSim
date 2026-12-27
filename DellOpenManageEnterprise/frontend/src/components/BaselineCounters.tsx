import type { BaselinePhase, BaselineState, ReportStatus } from "../types";

const PHASE_LABEL: Record<BaselinePhase, string> = {
  unmanaged: "unmanaged",
  discover: "discovery",
  inventory: "first inventory",
  catalog: "catalog chosen",
  baseline: "baseline declared",
  check: "compliance report",
  stage: "updates staged",
  window: "maintenance window",
  reinventory: "fresh inventory",
  compliant: "compliant",
};

const REPORT_LABEL: Record<ReportStatus, string> = {
  none: "not run",
  drift: "drift found",
  stale: "stale: servers changed since",
  compliant: "compliant",
};

function fmtElapsed(m: number): string {
  if (m < 60) return `t+${m} min`;
  if (m < 1440) return `t+${Math.round(m / 6) / 10} h`;
  return `t+${Math.round(m / 144) / 10} days`;
}

const orDash = (x: number | null | undefined) => (x == null ? "—" : String(x));

export function BaselineCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: BaselineState | null;
  stepIndex: number;
  stepCount: number;
}) {
  const total = state?.devices.length ?? 0;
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
      <div className="stat hero-stat">
        <span>servers out of baseline (console's view)</span>
        <span>{state ? orDash(state.devicesOutOfBaseline) : "—"}</span>
      </div>
      <div className="stat">
        <span>servers out of baseline (on the metal)</span>
        <span>{state ? orDash(state.devicesActuallyDrifted) : "—"}</span>
      </div>
      <div className="stat hero-stat">
        <span>unplanned reboots</span>
        <span>{state ? state.unplannedReboots : 0}</span>
      </div>
      <div className="stat">
        <span>planned reboots</span>
        <span>{state ? state.plannedReboots : 0}</span>
      </div>
      <div className="stat">
        <span>servers serving</span>
        <span>{state ? `${state.serversServing} / ${total}` : "—"}</span>
      </div>
      <div className="stat">
        <span>discovered / inventoried</span>
        <span>
          {state ? `${state.devicesDiscovered} / ${state.devicesInventoried}` : "0 / 0"}
        </span>
      </div>
      <div className="stat">
        <span>compliance report</span>
        <span>{state ? REPORT_LABEL[state.reportStatus] : "—"}</span>
      </div>
      <div className="stat">
        <span>inventory matches servers</span>
        <span>
          {state && state.devicesInventoried > 0
            ? state.inventoryCurrent
              ? "yes"
              : "no"
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>updates in job queues</span>
        <span>{state ? state.updatesStaged : 0}</span>
      </div>
      <div className="stat">
        <span>packages sent so far</span>
        <span>{state ? state.packagesWritten : 0}</span>
      </div>
      <div className="stat">
        <span>maintenance window</span>
        <span>{state?.windowOpen ? "open" : "closed"}</span>
      </div>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? fmtElapsed(state.elapsedMinutes) : "t+0 min"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Every number here is computed from the fleet table under the map. The
        console's count compares its last inventory with the baseline, so it
        cannot fall until a new inventory is taken. The second row is what
        this twin can see and the console cannot: the firmware on the servers
        themselves. Unplanned reboots cannot be anything but 0: the data
        model refuses another value. Versions and timings are illustrative.
      </div>
    </div>
  );
}

import type {
  DriftState,
  IntentPhase,
  IntentState,
  ValidationStatus,
} from "../types";

const PHASE_LABEL: Record<IntentPhase, string> = {
  racked: "racked and cabled",
  blueprint: "blueprint chosen",
  intent: "intent stated",
  derive: "configuration derived",
  discover: "switches discovered",
  validate: "cabling validation",
  recable: "cables moved by hand",
  revalidate: "validation re-run",
  deploy: "configuration pushed",
  fabric: "fabric up",
  operate: "in operation",
};

const VALIDATION_LABEL: Record<ValidationStatus, string> = {
  "not-run": "not run",
  failed: "failed: mismatches found",
  stale: "stale: cables moved since",
  passed: "passed",
};

function fmtElapsed(m: number): string {
  if (m < 60) return `t+${m} min`;
  return `t+${Math.round(m / 6) / 10} h`;
}

const orDash = (x: number | null | undefined) => (x == null ? "—" : String(x));

// The hand-fix scenario's telemetry (TI-053).
export function DriftCounters({
  state,
  stepIndex,
  stepCount,
  note,
}: {
  state: DriftState | null;
  stepIndex: number;
  stepCount: number;
  note: string;
}) {
  const rows: [string, string | number][] = state
    ? [
        ["switches configured by hand", state.switchesConfiguredByHand],
        ["intent revision", state.intentRevision],
        ["revisions live on switches", state.intentRevisionsLive],
        ["switches held from pushes", state.heldSwitches.map((s) => s.replace("-", " ")).join(", ") || "none"],
        ["leaf 2 port to spine 1", state.portState],
        ["links carrying traffic", `${state.linksCarryingTraffic} / ${state.links.length}`],
        ["leaves one spine failure from isolation", state.leavesOneFailureFromIsolation],
        ["when (illustrative)", state.when],
      ]
    : [];
  return (
    <div className="an-panel drift-counters">
      <h2>Telemetry</h2>
      <div className="stat">
        <span>step</span>
        <span>{state ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat hero-stat">
        <span>lines drifted (on the switches)</span>
        <span>{state ? state.linesDrifted : "—"}</span>
      </div>
      <div className="stat hero-stat">
        <span>lines drifted (manager's last reading)</span>
        <span>{state ? state.linesDriftKnown : "—"}</span>
      </div>
      {rows.map(([k, v]) => (
        <div className="stat" key={k}>
          <span>{k}</span>
          <span>{v}</span>
        </div>
      ))}
      <div className="mini" style={{ marginTop: 8 }}>
        {note}
      </div>
    </div>
  );
}

export function IntentCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: IntentState | null;
  stepIndex: number;
  stepCount: number;
}) {
  const switches = state?.switches.length ?? 0;
  const links = state?.links.length ?? 0;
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
        <span>switches configured by hand</span>
        <span>{state ? state.switchesConfiguredByHand : 0}</span>
      </div>
      <div className="stat hero-stat">
        <span>miscabled links carrying traffic</span>
        <span>{state ? state.miscabledLinksCarryingTraffic : 0}</span>
      </div>
      <div className="stat">
        <span>values stated by the operator</span>
        <span>{state ? state.operatorInputs : 0}</span>
      </div>
      <div className="stat">
        <span>config lines derived / pushed</span>
        <span>
          {state ? `${state.configLinesDerived} / ${state.configLinesPushed}` : "0 / 0"}
        </span>
      </div>
      <div className="stat">
        <span>switches discovered / configured</span>
        <span>
          {state
            ? `${state.switchesDiscovered} / ${state.switchesConfigured} of ${switches}`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>cabling validation</span>
        <span>{state ? VALIDATION_LABEL[state.validationStatus] : "—"}</span>
      </div>
      <div className="stat">
        <span>links mismatched (manager's last reading)</span>
        <span>{state ? orDash(state.linksMismatched) : "—"}</span>
      </div>
      <div className="stat">
        <span>links miscabled (on the cables)</span>
        <span>{state ? state.linksActuallyMiscabled : "—"}</span>
      </div>
      <div className="stat">
        <span>deploy gate</span>
        <span>{state?.deployAllowed ? "open" : "shut"}</span>
      </div>
      <div className="stat">
        <span>links carrying traffic</span>
        <span>{state ? `${state.linksCarryingTraffic} / ${links}` : "—"}</span>
      </div>
      <div className="stat">
        <span>leaves one spine failure from isolation</span>
        <span>{state ? state.leavesOneFailureFromIsolation : "—"}</span>
      </div>
      <div className="stat">
        <span>cable ends moved by hand</span>
        <span>{state ? state.cablesMovedByHand : 0}</span>
      </div>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? fmtElapsed(state.elapsedMinutes) : "t+0 min"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Every number here is computed from the two tables under the map. The
        manager's mismatch count compares its last reading with the
        blueprint, so it cannot fall until the switches are read again. The
        row beneath it is what this twin can see and the manager cannot:
        where the cables really are. The two hero counters cannot be
        anything but 0: the data model refuses another value, and the
        backend tests run the case where each would not be. The fabric, the
        counts and the timings are illustrative.
      </div>
    </div>
  );
}

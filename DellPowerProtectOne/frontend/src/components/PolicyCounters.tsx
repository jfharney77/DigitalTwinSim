import type { PolicyPhase, PolicyState, Seam } from "../types";

const PHASE_LABEL: Record<PolicyPhase, string> = {
  racked: "racked — dark",
  setup: "day-one setup",
  identity: "identity set once",
  assets: "assets added",
  policy: "policy written",
  provision: "storage unit provisioned",
  protect: "first full backup",
  open: "open to a third-party tool",
  watch: "dashboard and anomaly",
  change: "policy changed",
  update: "one update",
  steady: "steady",
};

const n = (x: number) => x.toLocaleString("en-US");

function fmtElapsed(m: number): string {
  if (m < 60) return `t+${m} min`;
  if (m < 1440) return `t+${Math.round(m / 6) / 10} h`;
  return `t+${Math.round(m / 144) / 10} days`;
}

export function PolicyCounters({
  state,
  seams,
  stepIndex,
  stepCount,
}: {
  state: PolicyState | null;
  seams: Seam[];
  stepIndex: number;
  stepCount: number;
}) {
  const up = !!state && state.controlPlanes > 0;
  const crossed = state ? seams.slice(0, state.cfHandoffs) : [];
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
      <table className="cmp-table">
        <thead>
          <tr>
            <th>so far</th>
            <th>PowerProtect One</th>
            <th>two products</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>control planes / consoles</td>
            <td className="cmp-ours">{up ? state!.controlPlanes : "—"}</td>
            <td>{up ? state!.cfConsoles : "—"}</td>
          </tr>
          <tr>
            <td>manual hand-offs</td>
            <td className="cmp-ours">{up ? state!.manualHandoffs : "—"}</td>
            <td>{up ? state!.cfHandoffs : "—"}</td>
          </tr>
        </tbody>
      </table>
      <div className="stat">
        <span>assets protected / found</span>
        <span>
          {state ? `${n(state.assetsProtected)} / ${n(state.assetsDiscovered)}` : "0 / 0"}
        </span>
      </div>
      <div className="stat">
        <span>policy</span>
        <span>
          {state && state.policiesDefined > 0
            ? `${state.policiesDefined}, revision ${state.policyRevision}`
            : "none"}
        </span>
      </div>
      <div className="stat">
        <span>storage units</span>
        <span>{state ? state.storageUnits : 0}</span>
      </div>
      <div className="stat">
        <span>third-party writers</span>
        <span>{state ? state.thirdPartyWriters : 0}</span>
      </div>
      <div className="stat">
        <span>anomalies flagged</span>
        <span>{state ? state.anomaliesFlagged : 0}</span>
      </div>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? fmtElapsed(state.elapsedMinutes) : "t+0 min"}</span>
      </div>
      {crossed.length > 0 && (
        <div className="mini formula">
          Hand-offs the two-product version has made so far:
          <ul className="seam-list">
            {crossed.map((s) => (
              <li key={s.id}>{s.title}</li>
            ))}
          </ul>
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        The two-product column is computed from a list of {seams.length || 6}{" "}
        seams between a separately deployed Data Manager and Data Domain. That
        list is this twin's reading, not a figure Dell has published; Dell's
        own claim is 50% less management overhead, from an internal analysis.
        The hand-off count on the left cannot be anything but 0: the data
        model refuses another value. Asset counts and timings are
        illustrative.
      </div>
    </div>
  );
}

import type { OutageState } from "../types";

export function OutageCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: OutageState | null;
  stepIndex: number;
  stepCount: number;
}) {
  const rows: [string, string][] = state
    ? [
        ["step", `${stepIndex + 1} / ${stepCount}`],
        ["policy engine", state.engineUp ? "answering" : "not answering"],
        ["seconds since it stopped", `${state.elapsedSeconds}`],
        ["sessions on a live grant", `${state.sessionsLive}`],
        ["held open by the rule", `${state.sessionsOnRule}`],
        ["implicit trust grants", `${state.implicitTrustGrants}`],
        ["grants issued by the engine", `${state.engineGrantsIssued}`],
        ["longest grant remaining", state.trustTtlSeconds > 0 ? `${state.trustTtlSeconds}s` : "none"],
      ]
    : [];
  return (
    <div className="an-panel outage-counters">
      <h2>Access</h2>
      {rows.map(([k, v]) => (
        <div className="stat" key={k}>
          <span>{k}</span>
          <span>{v}</span>
        </div>
      ))}
      <div className="mini" style={{ marginTop: 8 }}>
        Implicit trust is access given for position alone, with no ruling on
        the request. Session count, lifetime and timings are illustrative.
      </div>
    </div>
  );
}

import type { IncidentPhase, IncidentState } from "../types";

const PHASE_LABEL: Record<IncidentPhase, string> = {
  steady: "steady",
  intrusion: "stolen account signs in",
  encrypt: "encrypting, unnoticed",
  signal: "event opened",
  snapshot: "protective snapshots",
  lockout: "account locked out",
  vaulthold: "vault sync held",
  triage: "triage",
  restore: "restore from snapshots",
  reinstate: "account reinstated",
  vaultsync: "vault sync",
  resumed: "steady again",
};

const n = (x: number) => x.toLocaleString("en-US");

function fmtElapsed(s: number): string {
  if (s < 60) return `t+${s} s`;
  if (s < 3600) return `t+${Math.floor(s / 60)} min ${s % 60} s`;
  return `t+${Math.round(s / 360) / 10} h`;
}

export function IncidentCounters({
  state,
  userLabels,
  stepIndex,
  stepCount,
}: {
  state: IncidentState | null;
  // Region id -> label, so a denied account is named as the map names it.
  userLabels: Record<string, string>;
  stepIndex: number;
  stepCount: number;
}) {
  const denied = state?.deniedUsers ?? [];
  const restored = state
    ? state.filesRestoredFromEventSnapshot +
      state.filesRestoredFromScheduledSnapshot
    : 0;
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
            <th>count</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>other users interrupted</td>
            <td className="cmp-ours">
              {state ? state.unaffectedUsersInterrupted : "—"}
            </td>
          </tr>
          <tr>
            <td>files encrypted before the lock</td>
            <td className="cmp-ours">{state ? n(state.filesEncrypted) : "—"}</td>
          </tr>
        </tbody>
      </table>
      <div className="stat">
        <span>accounts with access</span>
        <span>
          {state ? `${state.usersWithAccess} / ${state.usersTotal}` : "—"}
        </span>
      </div>
      <div className="stat">
        <span>locked out</span>
        <span>
          {denied.length > 0
            ? denied.map((id) => userLabels[id] ?? id).join(", ")
            : "nobody"}
        </span>
      </div>
      <div className="stat">
        <span>cluster</span>
        <span>{state?.clusterServing ? "serving" : "—"}</span>
      </div>
      <div className="stat">
        <span>event severity</span>
        <span>{state ? state.severity : "none"}</span>
      </div>
      <div className="stat">
        <span>protective snapshots</span>
        <span>{state ? state.protectiveSnapshots : 0}</span>
      </div>
      <div className="stat">
        <span>files awaiting restore</span>
        <span>{state ? n(state.filesAwaitingRestore) : 0}</span>
      </div>
      <div className="stat">
        <span>vault link</span>
        <span>
          {state?.vaultLinkOpen
            ? "open (syncing)"
            : state?.vaultReplicationHeld
              ? "closed, sync held"
              : "closed"}
        </span>
      </div>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? fmtElapsed(state.elapsedSeconds) : "t+0 s"}</span>
      </div>
      {state && restored > 0 && (
        <div className="mini formula">
          Restore ledger: {n(state.filesRestoredFromEventSnapshot)} from the
          protective snapshots (seconds old) +{" "}
          {n(state.filesRestoredFromScheduledSnapshot)} from the last scheduled
          snapshot (hours old, edits since lost) = {n(restored)} of{" "}
          {n(state.filesEncrypted)} encrypted.
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Other users interrupted is computed from the list of locked-out
        accounts and cannot be anything but 0: the data model refuses another
        value. Files encrypted is the honest cost of a detector that reads the
        audit stream after each operation: 8 files a second until the lock
        lands. Every count, rate and time here is illustrative; Dell
        publishes no detection or lockout timings for the suite.
      </div>
    </div>
  );
}

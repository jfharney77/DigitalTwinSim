import type {
  CaseStatus,
  PartStatus,
  RestartState,
  SessionStatus,
  SupportPhase,
  SupportState,
} from "../types";

const PHASE_LABEL: Record<SupportPhase, string> = {
  watch: "watching",
  alert: "alert inside the site",
  forward: "connect home",
  case: "case opened",
  dispatch: "part dispatched",
  request: "session requested",
  policy: "customer policy deciding",
  tunnel: "gateway dialling out",
  session: "remote session",
  closed: "closed and audited",
};

const SESSION_LABEL: Record<SessionStatus, string> = {
  none: "none",
  requested: "requested, nothing opened",
  approved: "approved by the customer",
  open: "open, through the gateway",
  ended: "ended",
  denied: "denied, nothing opened",
};

const CASE_LABEL: Record<CaseStatus, string> = {
  none: "no case",
  open: "open",
  closed: "closed",
};

const PART_LABEL: Record<PartStatus, string> = {
  none: "none",
  dispatched: "in transit",
  installed: "fitted",
};

function fmtElapsed(minutes: number): string {
  if (minutes < 120) return `${minutes} min`;
  return `${(minutes / 60).toFixed(0)} h`;
}

export function SupportCounters({
  state,
  stepIndex,
  stepCount,
  coverageName,
}: {
  state: SupportState | null;
  stepIndex: number;
  stepCount: number;
  // Who can approve, when the reader has chosen a request time (estimate).
  coverageName: string | null;
}) {
  const restart = state && "alertsSent" in state ? (state as RestartState) : null;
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
      {restart && (
        <>
          <div className="stat">
            <span>gateway</span>
            <span>{restart.gatewayRestarting ? "restarting" : "up"}</span>
          </div>
          <div className="stat">
            <span>drive alerts sent · received · lost</span>
            <span className="hero restart-ledger">
              {`${restart.alertsSent} · ${restart.alertsReceived} · ${restart.alertsLost}`}
            </span>
          </div>
          <div className="stat">
            <span>degraded and unreported</span>
            <span>
              {restart.minutesDegradedUnreported >= 1440
                ? `${(restart.minutesDegradedUnreported / 1440).toFixed(0)} days (estimate)`
                : `${restart.minutesDegradedUnreported} min`}
            </span>
          </div>
        </>
      )}
      <div className="stat">
        <span>inbound connections from Dell</span>
        <span className="hero">{state ? state.inboundConnectionsFromDell : 0}</span>
      </div>
      <div className="stat">
        <span>inbound firewall ports opened</span>
        <span className="hero">{state ? state.inboundFirewallPortsOpened : 0}</span>
      </div>
      <div className="stat">
        <span>outbound connections open</span>
        <span className="hero">{state ? state.outboundConnectionsOpen : 0}</span>
      </div>
      <div className="stat">
        <span>outbound ports used so far</span>
        <span>
          {state && state.outboundPortsUsed.length > 0
            ? state.outboundPortsUsed.join(", ")
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>sessions without policy approval</span>
        <span className="hero">
          {state ? state.sessionsWithoutPolicyApproval : 0}
        </span>
      </div>
      <div className="stat">
        <span>sessions requested · approved · opened</span>
        <span>
          {state
            ? `${state.sessionsRequested} · ${state.sessionsApproved} · ${state.sessionsOpened}`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>remote session</span>
        <span className="cluster">
          {state ? SESSION_LABEL[state.sessionStatus] : "—"}
        </span>
      </div>
      <div className="stat">
        <span>
          waiting for customer approval
          {coverageName ? ` (${coverageName}, estimate)` : ""}
        </span>
        <span className="hero">
          {state ? `${state.approvalWaitMinutes} min` : "0 min"}
        </span>
      </div>
      <div className="stat">
        <span>support case</span>
        <span>{state ? CASE_LABEL[state.caseStatus] : "—"}</span>
      </div>
      <div className="stat">
        <span>replacement drive</span>
        <span>{state ? PART_LABEL[state.partStatus] : "—"}</span>
      </div>
      <div className="stat">
        <span>alerts forwarded</span>
        <span>{state ? state.alertsForwarded : 0}</span>
      </div>
      <div className="stat">
        <span>system data sent out</span>
        <span>{state ? `${state.telemetrySentMb.toFixed(1)} MB` : "—"}</span>
      </div>
      <div className="stat">
        <span>audit records on the customer's side</span>
        <span>{state ? state.auditRecords : 0}</span>
      </div>
      <div className="stat">
        <span>time on the clock</span>
        <span>{state ? fmtElapsed(state.elapsedMinutes) : "—"}</span>
      </div>
      {state && (
        <div className="mini runtime-sum">
          Across the firewall now: {state.outboundConnectionsOpen} opened by
          the gateway, {state.inboundConnectionsFromDell} opened by Dell
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Inbound connections from Dell reads zero on every step. It is
        computed, not fixed: each connection in use is classified by which
        side of the firewall opened it, and all of them were opened by the
        gateway. Sessions without policy approval is a subtraction, opened
        minus approved. It is zero because this trace assumes Policy
        Manager with an ask-for-approval rule; Policy Manager is optional,
        and without it a session is audited and nobody is asked. The
        approval wait is the counter that is allowed to move. That the
        backend can never open a connection to the gateway is Dell's
        statement; the minutes and megabytes here are illustrative.
      </div>
    </div>
  );
}

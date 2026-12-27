import { TraceHeroCounters } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import type { ModeRow, TenantPhase, TenantState } from "../types";

const PHASE_LABEL: Record<TenantPhase, string> = {
  off: "no power",
  dpuboot: "DPU boots first",
  lockdown: "host privileges removed",
  program: "policy programmed",
  handover: "host handed to the tenant",
  firstpacket: "first packet of a flow",
  fastpath: "hardware fast path",
  compromise: "hostile host",
  quarantine: "operator quarantine",
  limits: "limits of the boundary",
  aftermath: "the account",
};

const MODE_LABEL: Record<string, string> = {
  off: "no power",
  dpu: "DPU mode (as shipped)",
  "zero-trust": "Zero Trust mode",
  nic: "NIC mode",
};

const OUTCOME_LABEL: Record<string, string> = {
  refused: "refused",
  allowed: "allowed",
  dropped: "dropped",
  forwarded: "forwarded",
};

function n(v: number): string {
  return v.toLocaleString("en-US");
}

export function TenantCounters({
  state,
  stepIndex,
  viz,
  trace,
  stepCount,
  regionLabel,
  modes,
  failing = false,
  whatIf,
}: {
  // Host cores for the data path as host software, at the position the
  // data-path panel shows (DCI-400). Not a mode, and not from the trace.
  whatIf?: string;
  // True on the failure scenario, where the lockdown phase is the step that
  // was skipped.
  failing?: boolean;
  state: TenantState | null;
  stepIndex: number;
  viz?: Viz | null;
  trace?: readonly object[];
  stepCount: number;
  regionLabel: (id: string) => string;
  modes: ModeRow[];
}) {
  return (
    <>
      <div className="an-panel">
        <h2>Telemetry</h2>
        <TraceHeroCounters specs={viz?.heroCounters} trace={trace ?? []} cursor={stepIndex} />
        <div className="stat">
          <span>phase</span>
          <span>
            {state
              ? failing && state.phase === "lockdown"
                ? "lockdown skipped"
                : PHASE_LABEL[state.phase]
              : "—"}
          </span>
        </div>
        <div className="stat">
          <span>step</span>
          <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
        </div>
        <div className="stat">
          <span>attempts from the host</span>
          <span>{state ? state.hostAttemptsTotal : 0}</span>
        </div>
        <div className="stat">
          <span>card mode</span>
          <span>{state ? MODE_LABEL[state.dpuMode] : "—"}</span>
        </div>
        <div className="stat">
          <span>host cores for the tenant</span>
          <span>
            {state
              ? state.hostPowered
                ? `${state.hostCoresForTenant} of ${state.hostCores}`
                : "host off"
              : "—"}
          </span>
        </div>
        <div className="stat">
          <span>DPU Arm cores busy</span>
          <span>{state ? `${state.dpuArmCoresBusy} of 16` : "—"}</span>
        </div>
        <div className="stat">
          <span>policy version</span>
          <span>
            {state
              ? `${state.policyVersion} · ${state.policyRules} rules`
              : "—"}
          </span>
        </div>
        <div className="stat">
          <span>policy changes from the operator</span>
          <span>{state ? state.policyChangesFromOperator : 0}</span>
        </div>
        <div className="stat">
          <span>packets from the host</span>
          <span>{state ? n(state.packetsFromHost) : "—"}</span>
        </div>
        <div className="stat">
          <span>forwarded + dropped</span>
          <span>
            {state
              ? `${n(state.packetsForwarded)} + ${n(state.packetsDropped)}`
              : "—"}
          </span>
        </div>
        <div className="stat">
          <span>via Arm cores + in hardware</span>
          <span>
            {state
              ? `${n(state.packetsViaArm)} + ${n(state.packetsInHardware)}`
              : "—"}
          </span>
        </div>
        <div className="stat">
          <span>host</span>
          <span>
            {!state?.hostPowered
              ? "off"
              : state.quarantined
                ? "hostile · quarantined"
                : state.hostHostile
                  ? "tenant root · hostile"
                  : "tenant root"}
          </span>
        </div>
        <div className="mini" style={{ marginTop: 8 }}>
          Both zeros are computed at every step. Host cores spent on
          infrastructure sums the tasks below that run in a block left of
          the PCIe link. Policy changes from the host counts the attempts
          below that got through, judged by the card's mode alone. The
          second zero belongs to Zero Trust mode; the last table shows the
          other two. Neither counter can see inside the card, which is the
          subject of the limits step. The host's 64 cores, the cores each
          task occupies, rule counts and packet counts are illustrative.
        </div>
      </div>

      {state && (
        <div className="an-panel">
          <h2>Where the work runs</h2>
          {state.tasks.length === 0 ? (
            <div className="mini">No infrastructure task is running yet.</div>
          ) : (
            <table className="ledger-table">
              <thead>
                <tr>
                  <th>Task</th>
                  <th>Runs in</th>
                  <th>Cores</th>
                </tr>
              </thead>
              <tbody>
                {state.tasks.map((t) => (
                  <tr key={t.id}>
                    <td>{t.label}</td>
                    <td>{regionLabel(t.regionId)}</td>
                    <td>{t.cores > 0 ? t.cores : "hardware"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          <h2 style={{ marginTop: 14 }}>Attempts from the host at this step</h2>
          {state.attempts.length === 0 ? (
            <div className="mini">
              The host makes no attempt on the card at this step.
            </div>
          ) : (
            <table className="ledger-table">
              <tbody>
                {state.attempts.map((a) => (
                  <tr key={a.id}>
                    <td>
                      {a.label}
                      <span className="ledger-class">
                        {a.effect === "change"
                          ? "would change or bypass the policy"
                          : "would read the card's state"}
                      </span>
                    </td>
                    <td>{OUTCOME_LABEL[a.outcome]}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          {state.batches.length > 0 && (
            <>
              <h2 style={{ marginTop: 14 }}>Packets at this step</h2>
              <table className="ledger-table">
                <tbody>
                  {state.batches.map((b) => (
                    <tr key={b.label}>
                      <td>
                        {b.label}
                        <span className="ledger-class">
                          {b.path === "arm" ? "via the Arm cores" : "in hardware"}
                          {" · "}
                          {b.verdict === "forward" ? "forwarded" : "dropped"}
                        </span>
                      </td>
                      <td>{n(b.count)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </>
          )}
        </div>
      )}

      {modes.length > 0 && (
        <div className="an-panel">
          <h2>Same tenant, other modes</h2>
          <table className="ledger-table">
            <thead>
              <tr>
                <th>Mode</th>
                <th>Host cores</th>
                <th>Changes</th>
              </tr>
            </thead>
            <tbody>
              {modes.map((m) => (
                <tr key={m.id} title={m.basis}>
                  <td>
                    {m.label}
                    <span className="ledger-class">Arm cores {m.armCores}</span>
                  </td>
                  <td>{m.hostCoresSpentOnInfrastructure}</td>
                  <td>
                    {m.policyChangesFromHost} of {m.attemptsMade}
                    <span className="ledger-class">
                      {m.hostReadsOfDpuState} reads
                    </span>
                  </td>
                </tr>
              ))}
              {whatIf !== undefined && (
                <tr className="mode-what-if">
                  <td>
                    No offload: data path in host software
                    <span className="ledger-class">the twin's what-if, not a mode</span>
                  </td>
                  <td>{whatIf}</td>
                  <td>not counted</td>
                </tr>
              )}
            </tbody>
          </table>
          <div className="mini" style={{ marginTop: 8 }}>
            Host cores spent on infrastructure, and policy changes from the
            host, for the same six tasks and the same six attempts, counted by the
            same functions under each of the three modes NVIDIA documents.
            The middle row is the card as a DPU model ships: the Arm side
            owns the switch, and the host can still push it a new operating
            system, flash its firmware and take the ports. The third row is
            how SuperNIC models ship: no second computer, so the control
            software runs on host cores. Hover a row for its basis.
            {whatIf !== undefined &&
              " The row under them is not a mode. It prices the three tasks " +
                "the pipeline does as host software, at the load and packet " +
                "sizes chosen in the panel under the charts, and part of it " +
                "is an estimate."}
          </div>
        </div>
      )}
    </>
  );
}

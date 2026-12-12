import type { VerifyPhase, VerifyState } from "../types";

const PHASE_LABEL: Record<VerifyPhase, string> = {
  idle: "idle — nothing checked",
  measure: "measuring the BIOS",
  send: "sending the measurement",
  compare: "comparing, off-host",
  verdict: "pass recorded",
  tamper: "firmware altered",
  selfreport: "blind — waiting for the next check",
  offline: "check offline — code 13, no verdict",
  remeasure: "scheduled re-check",
  mismatch: "comparison failed, off-host",
  capture: "capturing the image",
  notify: "console told",
};

function hours(minutes: number): string {
  if (minutes < 60) return `${minutes} min`;
  return `${(minutes / 60).toFixed(1)} h`;
}

export function VerifyCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: VerifyState | null;
  stepIndex: number;
  stepCount: number;
}) {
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
        <span>verdicts decided on the host</span>
        <span>{state ? state.verdictsDecidedOnHost : 0}</span>
      </div>
      <div className="stat">
        <span>firmware&apos;s own report</span>
        <span>{state ? state.localSelfReport : "—"}</span>
      </div>
      <div className="stat">
        <span>off-host verdict</span>
        <span>
          {state
            ? state.offHostVerdict === "none"
              ? "none yet"
              : `${state.offHostVerdict} · ${hours(state.verdictAgeMinutes)} old`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>bytes altered (ground truth)</span>
        <span>{state ? `${state.tamperedBytes} / 544` : "0 / 544"}</span>
      </div>
      <div className="stat">
        <span>measured digest</span>
        <span>{state && state.measuredDigest ? `${state.measuredDigest}…` : "—"}</span>
      </div>
      <div className="stat">
        <span>known-good digest (Dell)</span>
        <span>{state ? `${state.referenceDigest}…` : "—"}</span>
      </div>
      <div className="stat">
        <span>measurements sent / verdicts</span>
        <span>
          {state ? `${state.measurementsSent} / ${state.verdictsIssued}` : "0 / 0"}
        </span>
      </div>
      <div className="stat">
        <span>altered and undetected</span>
        <span>{state ? hours(state.undetectedTamperMinutes) : "0 min"}</span>
      </div>
      <div className="stat">
        <span>images captured</span>
        <span>{state ? state.imagesCaptured : 0}</span>
      </div>
      <div className="stat">
        <span>console alerts</span>
        <span>{state ? state.consoleAlerts : 0}</span>
      </div>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? `t+${hours(state.elapsedMinutes)}` : "t+0 min"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Verdicts decided on the host counts verdicts whose decider is a
        block on the device; both verdicts here were decided in
        Dell&apos;s cloud, so it reads zero throughout. The digests are the
        first twelve hex digits of a real SHA-512 over a small modelled
        image. The device never holds the known-good digest; it is shown
        here for the reader. The attack, the byte counts and every timing
        are illustrative. Dell documents the 24-hour default interval, the
        capture on failure and where results go.
      </div>
    </div>
  );
}

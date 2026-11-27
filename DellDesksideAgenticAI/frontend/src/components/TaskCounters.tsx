import type { AgentPhase, AgentState, Decision, Economics } from "../types";

const PHASE_LABEL: Record<AgentPhase, string> = {
  idle: "idle",
  request: "request received",
  queue: "queued behind other tasks",
  plan: "planning on the local model",
  read: "tool call allowed",
  refused: "tool call refused",
  draft: "drafting on the local model",
  write: "tool call allowed",
  result: "answering",
  tally: "afterwards",
};

const DECISION_LABEL: Record<Decision, string> = {
  none: "no action requested",
  allow: "allowed and executed",
  deny: "refused, not executed",
};

function n(value: number): string {
  return value.toLocaleString("en-US");
}

export function TaskCounters({
  state,
  stepIndex,
  stepCount,
  economics,
}: {
  state: AgentState | null;
  stepIndex: number;
  stepCount: number;
  economics: Economics | null;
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
        <span>tokens sent to cloud</span>
        <span className="hero">{state ? n(state.tokensSentToCloud) : 0}</span>
      </div>
      <div className="stat">
        <span>actions outside policy</span>
        <span className="hero">{state ? state.actionsOutsidePolicy : 0}</span>
      </div>
      <div className="stat">
        <span>tokens generated locally</span>
        <span className="hero">{state ? n(state.tokensGenerated) : 0}</span>
      </div>
      <div className="stat">
        <span>prompt tokens read locally</span>
        <span>{state ? n(state.promptTokensRead) : 0}</span>
      </div>
      <div className="stat">
        <span>this step's action</span>
        <span className="cluster">
          {state && state.actionTool
            ? `${state.actionTool} → ${state.actionTarget}`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>policy decision</span>
        <span>{state ? DECISION_LABEL[state.decision] : "—"}</span>
      </div>
      <div className="stat">
        <span>actions requested · allowed · refused</span>
        <span>
          {state
            ? `${state.actionsRequested} · ${state.actionsAllowed} · ${state.actionsRefused}`
            : "0 · 0 · 0"}
        </span>
      </div>
      <div className="stat">
        <span>refused request in front of the operator</span>
        <span>{state?.awaitingOperator ? "yes" : "no"}</span>
      </div>
      <div className="stat">
        <span>files read · written</span>
        <span>{state ? `${state.filesRead} · ${state.filesWritten}` : "0 · 0"}</span>
      </div>
      <div className="stat">
        <span>local generation rate</span>
        <span>
          {state && state.localTokensPerSecond > 0
            ? `${state.localTokensPerSecond} tokens/s`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>tasks ahead in the queue</span>
        <span>{state ? state.tasksAhead : 0}</span>
      </div>
      <div className="stat">
        <span>queue wait</span>
        <span className="hero">{state ? `${state.queueWaitSeconds} s` : "0 s"}</span>
      </div>
      <div className="stat">
        <span>time since the request</span>
        <span>{state ? `${state.taskSeconds.toFixed(1)} s` : "0.0 s"}</span>
      </div>
      <div className="stat">
        <span>same tokens at a hosted API</span>
        <span>{state ? `$${state.cloudEquivalentUsd.toFixed(3)}` : "$0.000"}</span>
      </div>
      {economics && (
        <div className="mini runtime-sum">
          One task: {n(economics.tokensPerTask)} tokens, $
          {economics.cloudEquivalentUsdPerTask.toFixed(2)} at $
          {economics.cloudUsdPerMillionTokens.toFixed(2)} per million tokens.
          It takes {economics.serviceSecondsPerTask} s of the workstation, so
          taking turns the ceiling is {n(economics.tasksPerDayCeiling)} tasks
          a day: ${economics.cloudEquivalentUsdPerDayAtCeiling.toFixed(0)} of
          hosted spend displaced a day,{" "}
          {economics.daysPerTenThousandUsdAtCeiling.toFixed(0)} days per
          $10,000 of purchase price when always busy and{" "}
          {economics.daysPerTenThousandUsdAtOneTenth.toFixed(0)} days at one
          tenth of that.
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Tokens sent to cloud and actions outside policy read zero on every
        step. Both are computed: each model call is routed and each tool
        call is checked, and the test suite reruns this task with an open
        policy and with a hosted route to show the counters move when the
        configuration does. Queue wait is the counter that is allowed to
        grow. The token counts, the rate, the timings and the payback
        arithmetic are illustrative; the price per million tokens is the
        blended rate in an anecdote Dell told at launch. Dell claims up to
        87% lower spend than cloud APIs over two years, from an analysis it
        commissioned from Signal65; this page does not reproduce that
        figure.
      </div>
    </div>
  );
}

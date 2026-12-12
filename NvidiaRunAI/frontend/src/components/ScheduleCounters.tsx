import { TraceHeroCounters } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import type { SchedulePhase, ScheduleState } from "../types";

const PHASE_LABEL: Record<SchedulePhase, string> = {
  quotas: "quotas declared",
  inquota: "inside quota",
  borrow: "borrowing over quota",
  return: "owner returns",
  reclaim: "reclaim",
  resume: "resume from checkpoint",
  steady: "evening ledger",
  waits: "waiting beside idle GPUs",
  unhurt: "owner starts, no eviction",
  admitted: "admitted inside quota",
  open: "the day opens",
  morning: "morning submissions",
  midday: "demand passes the quotas",
  request: "afternoon request",
  settled: "one minute later",
  evening: "capacity comes back",
  close: "end of day",
};

const hours = (gpuMinutes: number) => (gpuMinutes / 60).toFixed(1);
const n = (value: number) => value.toLocaleString("en-US");

export function ScheduleCounters({
  state,
  stepIndex,
  viz,
  trace,
  stepCount,
  labRun = false,
}: {
  state: ScheduleState | null;
  stepIndex: number;
  viz?: Viz | null;
  trace?: readonly object[];
  stepCount: number;
  // True while the trace is a reader's lab scenario, not a fixed one.
  labRun?: boolean;
}) {
  // The failure scenario is the run in which the first counter leaves 0.
  const leavesZero = (trace ?? []).some(
    (s) => ((s as ScheduleState).gpusIdleWhileJobsWait ?? 0) > 0,
  );
  const unused = state ? state.projects.reduce((n, p) => n + p.unusedQuota, 0) : 0;
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <TraceHeroCounters specs={viz?.heroCounters} trace={trace ?? []} cursor={stepIndex} />
      <div className="stat">
        <span>phase</span>
        <span>{state ? PHASE_LABEL[state.phase] : "—"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat">
        <span>time of day (illustrative)</span>
        <span>{state ? state.clock : "—"}</span>
      </div>
      <div className="stat">
        <span>allocated + idle = pool</span>
        <span>
          {state ? `${state.gpusAllocated} + ${state.gpusIdle} = ${state.poolGpus}` : "—"}
        </span>
      </div>
      <div className="stat">
        <span>borrowed + idle = unused quota</span>
        <span>{state ? `${state.gpusBorrowed} + ${state.gpusIdle} = ${unused}` : "—"}</span>
      </div>
      <div className="stat">
        <span>jobs waiting</span>
        <span>{state ? state.jobsPending : 0}</span>
      </div>
      <div className="stat">
        <span>GPUs held by a job told to stop</span>
        <span>{state ? state.gpusTerminating : 0}</span>
      </div>
      <div className="stat">
        <span>evictions</span>
        <span>{state ? state.evictions : 0}</span>
      </div>
      <div className="stat hero-stat">
        <span>work lost since last checkpoint</span>
        <span>{state ? `${state.lostGpuMinutes} GPU-min` : "0 GPU-min"}</span>
      </div>
      {state && state.checkpointingGpuMinutes !== undefined && (
        <>
          <div className="stat">
            <span>spent writing checkpoints</span>
            <span>{state.checkpointingGpuMinutes} GPU-min</span>
          </div>
          <div className="stat checkpoint-ledger" style={{ display: "block" }}>
            <span style={{ display: "block" }}>
              useful + lost + stopping + writing = allocated (GPU-min)
            </span>
            <span style={{ display: "block", textAlign: "left" }}>
              {`${n(state.usefulGpuMinutes)} + ${n(state.lostGpuMinutes)} + ${n(
                state.terminatingGpuMinutes,
              )} + ${n(state.checkpointingGpuMinutes)} = ${n(state.allocatedGpuMinutes)}`}
            </span>
          </div>
        </>
      )}
      <div className="stat">
        <span>waited for own quota</span>
        <span>{state ? `${state.ownerWaitMinutes} min` : "0 min"}</span>
      </div>
      <div className="stat">
        <span>useful GPU-hours so far</span>
        <span>{state ? hours(state.usefulGpuMinutes) : "0.0"}</span>
      </div>
      <div className="stat">
        <span>idle GPU-hours so far</span>
        <span>{state ? hours(state.idleGpuMinutes) : "0.0"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Every number here is computed from the tables the trace carries: one
        row per GPU, per workload and per project.{" "}
        {labRun
          ? "This run follows the policy and quotas you set in the lab, so the first two counters may leave 0: a fence strands GPUs, and borrowing without reclaim breaks a guarantee."
          : leavesZero
          ? "In this scenario the first counter leaves 0 while a job that cannot be interrupted waits over quota. The second still cannot be anything but 0: the data model refuses another value."
          : "The first two cannot be anything but 0 in this run: the data model refuses another value."}{" "}
        {labRun
          ? "The table under the map runs the same day under the other two policies."
          : "The table under the map runs the same day under a static partition and under borrowing with no reclaim, where they are not 0."}{" "}
        The pool, the workloads and the times are illustrative.
      </div>
    </div>
  );
}

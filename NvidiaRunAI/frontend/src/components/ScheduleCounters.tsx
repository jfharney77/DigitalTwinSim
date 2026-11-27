import type { SchedulePhase, ScheduleState } from "../types";

const PHASE_LABEL: Record<SchedulePhase, string> = {
  quotas: "quotas declared",
  inquota: "inside quota",
  borrow: "borrowing over quota",
  return: "owner returns",
  reclaim: "reclaim",
  resume: "resume from checkpoint",
  steady: "evening ledger",
};

const hours = (gpuMinutes: number) => (gpuMinutes / 60).toFixed(1);

export function ScheduleCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: ScheduleState | null;
  stepIndex: number;
  stepCount: number;
}) {
  const unused = state ? state.projects.reduce((n, p) => n + p.unusedQuota, 0) : 0;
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
        <span>time of day (illustrative)</span>
        <span>{state ? state.clock : "—"}</span>
      </div>
      <div className="stat hero-stat">
        <span>idle GPUs a waiting job would fit on</span>
        <span>{state ? state.gpusIdleWhileJobsWait : 0}</span>
      </div>
      <div className="stat hero-stat">
        <span>guarantees violated</span>
        <span>{state ? state.guaranteesViolated : 0}</span>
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
        row per GPU, per workload and per project. The first two cannot be
        anything but 0 in this run: the data model refuses another value.
        The table under the map runs the same day under a static partition
        and under borrowing with no reclaim, where they are not 0. The pool,
        the workloads and the times are illustrative.
      </div>
    </div>
  );
}

import type { PolicyCounters, PoolInfo, ScheduleState } from "../types";

// Two tables under the map, both read straight from the trace step.
//   1. The same demand under three policies. Run:ai's row is the trace; the
//      other two are counterfactual runs of the same engine.
//   2. The workloads at this step: where each one is and what it holds.

const hours = (gpuMinutes: number) => (gpuMinutes / 60).toFixed(1);

const STATUS_LABEL: Record<string, string> = {
  unsubmitted: "not submitted yet",
  pending: "pending",
  running: "running",
  terminating: "told to stop",
  done: "done",
};

export function LedgerTable({ state, pool }: { state: ScheduleState; pool: PoolInfo }) {
  // The fixed traces follow Run:ai's policy; a lab run names its own.
  const followed = state.policy ?? "reclaim";
  const mine: PolicyCounters = {
    policy: followed,
    gpusAllocated: state.gpusAllocated,
    gpusIdle: state.gpusIdle,
    jobsPending: state.jobsPending,
    gpusIdleWhileJobsWait: state.gpusIdleWhileJobsWait,
    guaranteesViolated: state.guaranteesViolated,
    ownerWaitMinutes: state.ownerWaitMinutes,
    evictions: state.evictions,
    lostGpuMinutes: state.lostGpuMinutes,
    usefulGpuMinutes: state.usefulGpuMinutes,
    idleGpuMinutes: state.idleGpuMinutes,
  };
  const rows = [mine, ...state.counterfactuals];
  const name = (id: string) => pool.policies.find((p) => p.id === id)?.name ?? id;
  const over = new Map<string, number>();
  for (const g of state.gpus) {
    if (g.jobId && g.overQuota) over.set(g.jobId, (over.get(g.jobId) ?? 0) + 1);
  }
  return (
    <div className="fleet-wrap">
      <table className="fleet-table policy-table">
        <caption>
          The same day's demand under three policies, at {state.clock}. The
          first row is the trace above. GPU-hours are cumulative since 07:00.
          All figures are illustrative.
        </caption>
        <thead>
          <tr>
            <th scope="col">policy</th>
            <th scope="col">allocated / idle</th>
            <th scope="col">jobs waiting</th>
            <th scope="col">idle GPUs a waiting job would fit on</th>
            <th scope="col">guarantees violated</th>
            <th scope="col">waited for own quota</th>
            <th scope="col">useful GPU-hours</th>
            <th scope="col">lost GPU-min</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((c) => (
            <tr key={c.policy} className={c.policy === followed ? "fleet-this" : ""}>
              <th scope="row">{name(c.policy)}</th>
              <td>
                {c.gpusAllocated} / {c.gpusIdle}
              </td>
              <td>{c.jobsPending}</td>
              <td className={c.gpusIdleWhileJobsWait > 0 ? "fleet-bad" : "fleet-ok"}>
                {c.gpusIdleWhileJobsWait}
              </td>
              <td className={c.guaranteesViolated > 0 ? "fleet-bad" : "fleet-ok"}>
                {c.guaranteesViolated}
              </td>
              <td className={c.ownerWaitMinutes > 60 ? "fleet-bad" : ""}>
                {c.ownerWaitMinutes} min
              </td>
              <td>{hours(c.usefulGpuMinutes)}</td>
              <td className={c.lostGpuMinutes > 0 ? "fleet-drift" : ""}>{c.lostGpuMinutes}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <table className="fleet-table job-table" style={{ marginTop: 18 }}>
        <caption>
          The workloads at this step under{" "}
          {state.policy ? "the policy this run follows" : "Run:ai's policy"}. Saved is the work
          a checkpoint holds; a workload that is evicted keeps only that.
        </caption>
        <thead>
          <tr>
            <th scope="col">workload</th>
            <th scope="col">project</th>
            <th scope="col">GPUs</th>
            <th scope="col">priority</th>
            <th scope="col">status</th>
            <th scope="col">work done / saved (min)</th>
            <th scope="col">waited (min)</th>
          </tr>
        </thead>
        <tbody>
          {state.jobs.map((j) => {
            const borrowed = over.get(j.id) ?? 0;
            return (
              <tr key={j.id}>
                <th scope="row">{j.name}</th>
                <td>{j.project}</td>
                <td>
                  {j.gpus}
                  {borrowed > 0 && <div className="fleet-note">{borrowed} over quota</div>}
                </td>
                <td>
                  {j.priority}
                  <div className="fleet-note">
                    {j.preemptible ? "preemptible" : "non-preemptible"}
                  </div>
                </td>
                <td
                  className={
                    j.status === "terminating" ? "fleet-down" : j.status === "pending" ? "fleet-drift" : ""
                  }
                >
                  {STATUS_LABEL[j.status]}
                  {j.status === "pending" && (
                    <div className="fleet-note">
                      {j.entitled ? "inside its quota" : "would be over quota"}
                    </div>
                  )}
                  {j.evictions > 0 && (
                    <div className="fleet-note">
                      evicted {j.evictions}×, lost {j.lostGpuMinutes} GPU-min
                    </div>
                  )}
                </td>
                <td>
                  {j.status === "unsubmitted" ? "—" : `${j.progressMinutes} / ${j.checkpointedMinutes}`}
                  {j.checkpointIntervalMinutes && j.status !== "unsubmitted" && (
                    <div className="fleet-note">
                      checkpoint every {j.checkpointIntervalMinutes} min
                    </div>
                  )}
                </td>
                <td>{j.status === "unsubmitted" ? "—" : j.waitedMinutes}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

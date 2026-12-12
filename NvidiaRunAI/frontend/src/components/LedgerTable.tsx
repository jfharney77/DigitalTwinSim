import type {
  CheckpointModel,
  JobState,
  PolicyCounters,
  PoolInfo,
  QuotaState,
  ScheduleState,
} from "../types";

// Two tables under the map, both read straight from the trace step.
//   1. The same demand under three policies. Run:ai's row is the trace; the
//      other two are counterfactual runs of the same engine.
//   2. The workloads at this step: where each one is and what it holds.
// With the checkpoint switch on (DCI-104) the trace carries each workload's
// interval and waste rate, the policy rows carry what was spent writing, and
// a third table shows the interval each workload state calls for.

const hours = (gpuMinutes: number) => (gpuMinutes / 60).toFixed(1);

const STATUS_LABEL: Record<string, string> = {
  unsubmitted: "not submitted yet",
  pending: "pending",
  running: "running",
  terminating: "told to stop",
  done: "done",
};

const percent = (rate: number) =>
  `${(rate * 100).toFixed(rate < 0.01 ? 2 : 1)} %`;

// An interruption interval in the unit a reader would say it in.
const every = (meanMinutes: number) =>
  meanMinutes < 6000
    ? `${Math.round(meanMinutes).toLocaleString("en-US")} min`
    : `${Math.round(meanMinutes / 60).toLocaleString("en-US")} h`;

const span = (intervalMinutes: number) =>
  intervalMinutes < 600
    ? `${intervalMinutes.toFixed(1)} min`
    : `${(intervalMinutes / 60).toFixed(1)} h`;

const STATE_LABEL: Record<QuotaState, string> = {
  borrowing: "borrowing",
  inquota: "inside quota",
};

function IntervalCell({ job }: { job: JobState }) {
  if (!job.quotaState || job.checkpointIntervalMinutes == null) return <td>—</td>;
  return (
    <td>
      {job.periodicWrites
        ? `every ${job.checkpointIntervalMinutes} min`
        : "none before it finishes"}
      <div className="fleet-note">
        {STATE_LABEL[job.quotaState]}:{" "}
        {job.quotaState === "borrowing" ? "a reclaim" : "a hardware fault"} about every{" "}
        {every(job.interruptMeanMinutes ?? 0)}
      </div>
    </td>
  );
}

export function LedgerTable({
  state,
  pool,
  checkpointing = null,
}: {
  state: ScheduleState;
  pool: PoolInfo;
  // The interval model, when the trace is the checkpointing one.
  checkpointing?: CheckpointModel | null;
}) {
  const young = state.checkpointingGpuMinutes !== undefined;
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
    checkpointingGpuMinutes: state.checkpointingGpuMinutes,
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
            {young && <th scope="col">GPU-min writing checkpoints</th>}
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
              {young && <td>{c.checkpointingGpuMinutes ?? 0}</td>}
            </tr>
          ))}
        </tbody>
      </table>

      <table className="fleet-table job-table" style={{ marginTop: 18 }}>
        <caption>
          The workloads at this step under{" "}
          {state.policy ? "the policy this run follows" : "Run:ai's policy"}. Saved is the work
          a checkpoint holds; a workload that is evicted keeps only that.
          {young &&
            " The interval is the one the workload's current state calls for, and the waste rate is the first-order share of its GPU time that goes on writing checkpoints and on work it expects to lose."}
        </caption>
        <thead>
          <tr>
            <th scope="col">workload</th>
            <th scope="col">project</th>
            <th scope="col">GPUs</th>
            <th scope="col">priority</th>
            <th scope="col">status</th>
            <th scope="col">work done / saved (min)</th>
            {young && <th scope="col">checkpoint interval</th>}
            {young && <th scope="col">waste rate</th>}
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
                  {!young && j.checkpointIntervalMinutes && j.status !== "unsubmitted" && (
                    <div className="fleet-note">
                      checkpoint every {j.checkpointIntervalMinutes} min
                    </div>
                  )}
                  {young && (j.checkpointWrites ?? 0) > 0 && (
                    <div className="fleet-note">
                      {j.checkpointWrites} writes, {j.checkpointingGpuMinutes} GPU-min
                    </div>
                  )}
                </td>
                {young && <IntervalCell job={j} />}
                {young && <td>{j.wasteRate == null ? "—" : percent(j.wasteRate)}</td>}
                <td>{j.status === "unsubmitted" ? "—" : j.waitedMinutes}</td>
              </tr>
            );
          })}
        </tbody>
      </table>

      {young && checkpointing && (
        <table className="fleet-table interval-table" style={{ marginTop: 18 }}>
          <caption>
            The interval each workload state calls for, at{" "}
            {checkpointing.writeMinutes} minutes a write. Waste is the share
            of GPU time spent writing plus the share expected to be lost, to
            first order. The write time, the reclaim interval and the GPU
            failure interval are estimates, and the day contains{" "}
            {checkpointing.reclaimsObserved} reclaim.
          </caption>
          <thead>
            <tr>
              <th scope="col">workload state</th>
              <th scope="col">interrupted about every</th>
              <th scope="col">best interval</th>
              {checkpointing.habitMinutes.map((h) => (
                <th scope="col" key={h}>
                  waste at a fixed {h} min
                </th>
              ))}
              <th scope="col">waste at the best interval</th>
            </tr>
          </thead>
          <tbody>
            {checkpointing.rows.map((r) => (
              <tr key={`${r.quotaState}-${r.gpus}`}>
                <th scope="row">
                  {STATE_LABEL[r.quotaState]}, {r.gpus} GPUs
                </th>
                <td>{every(r.interruptMeanMinutes)}</td>
                <td>
                  {span(r.optimalIntervalMinutes)}
                  <div className="fleet-note">
                    {r.approximation === "daly" ? "Daly's interval" : "Young's interval"}
                  </div>
                </td>
                {r.wasteAtHabits.map((w, i) => (
                  <td key={checkpointing.habitMinutes[i]}>{percent(w)}</td>
                ))}
                <td className="fleet-ok">{percent(r.wasteAtOptimum)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

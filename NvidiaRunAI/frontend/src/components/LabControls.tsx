import type { PolicyInfo, RunSummary, Scenario } from "../types";

// The lab's inputs: the policy, two of the three quotas, the sweep's
// checkpoint interval and which workloads are submitted. Each change is a
// new scenario; the page runs it through the backend's scheduler and plays
// the result on the map. The bounds mirror the backend's Scenario model,
// which is what enforces them. Robotics' quota is not an input: the three
// must add up to the pool, so the backend gives it what the others leave.

const POOL = 32; // the Scenario model's bound on the two quotas together
const hours = (gpuMinutes: number) => (gpuMinutes / 60).toFixed(1);

export function LabControls({
  scenario,
  summary,
  policies,
  jobs,
  onChange,
}: {
  scenario: Scenario;
  summary: RunSummary | null;
  policies: PolicyInfo[];
  jobs: { id: string; name: string }[];
  onChange: (next: Scenario) => void;
}) {
  const int = (raw: string, min: number, max: number): number | null => {
    const v = Math.round(Number(raw));
    return Number.isFinite(v) ? Math.min(max, Math.max(min, v)) : null;
  };
  const submitted = new Set(scenario.workloads);
  return (
    <>
      <div className="lab-controls">
        <label className="field">
          Policy
          <select
            className="lab-input-policy"
            value={scenario.policy}
            onChange={(e) =>
              onChange({ ...scenario, policy: e.target.value as Scenario["policy"] })
            }
          >
            {policies.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          Vision quota, GPUs
          <input
            type="number"
            className="lab-input-visionQuota"
            min={0}
            max={POOL - scenario.nlpQuota}
            value={scenario.visionQuota}
            onChange={(e) => {
              const v = int(e.target.value, 0, POOL - scenario.nlpQuota);
              if (v !== null) onChange({ ...scenario, visionQuota: v });
            }}
          />
        </label>
        <label className="field">
          NLP quota, GPUs
          <input
            type="number"
            className="lab-input-nlpQuota"
            min={0}
            max={POOL - scenario.visionQuota}
            value={scenario.nlpQuota}
            onChange={(e) => {
              const v = int(e.target.value, 0, POOL - scenario.visionQuota);
              if (v !== null) onChange({ ...scenario, nlpQuota: v });
            }}
          />
        </label>
        <label className="field">
          Sweep checkpoint interval, minutes
          <input
            type="number"
            className="lab-input-sweepCheckpointMinutes"
            min={15}
            max={120}
            step={5}
            value={scenario.sweepCheckpointMinutes}
            onChange={(e) => {
              const v = int(e.target.value, 15, 120);
              if (v !== null) onChange({ ...scenario, sweepCheckpointMinutes: v });
            }}
          />
        </label>
      </div>
      {jobs.length > 0 && (
        <fieldset className="lab-workloads">
          <legend>Workloads submitted</legend>
          {jobs.map((j) => (
            <label key={j.id}>
              <input
                type="checkbox"
                checked={submitted.has(j.id)}
                onChange={(e) =>
                  onChange({
                    ...scenario,
                    // Keep the day's own order, which is the submission order.
                    workloads: jobs
                      .map((x) => x.id)
                      .filter((id) => (id === j.id ? e.target.checked : submitted.has(id))),
                  })
                }
              />{" "}
              {j.name}
            </label>
          ))}
        </fieldset>
      )}
      {summary && (
        <p className="lab-run-stats">
          This run: quotas Vision <strong>{summary.visionQuota}</strong>, NLP{" "}
          <strong>{summary.nlpQuota}</strong>, Robotics{" "}
          <strong>{summary.roboticsQuota}</strong> (what the other two leave).{" "}
          <strong>{hours(summary.usefulGpuMinutes)}</strong> useful GPU-hours,{" "}
          <strong>{hours(summary.idleGpuMinutes)}</strong> idle,{" "}
          <strong>{summary.lostGpuMinutes}</strong> GPU-minutes lost in{" "}
          <strong>{summary.evictions}</strong> evictions. Minutes waited: Vision{" "}
          <strong>{summary.visionWaitMinutes}</strong>, NLP{" "}
          <strong>{summary.nlpWaitMinutes}</strong>, Robotics{" "}
          <strong>{summary.roboticsWaitMinutes}</strong>.
        </p>
      )}
    </>
  );
}

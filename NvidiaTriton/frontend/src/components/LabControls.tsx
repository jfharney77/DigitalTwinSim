import type { RunSummary, Scenario } from "../types";

// The lab's inputs: the three model settings and the arrival sequence. Each
// change is a new scenario; the page runs it through the backend's scheduler
// and plays the result on the map. The bounds mirror the backend's Scenario
// model, which is what enforces them.

type Key = keyof Scenario;

const FIELDS: { key: Key; label: string; min: number; max: number; step: number }[] = [
  { key: "maxBatchSize", label: "Batch limit (max_batch_size)", min: 1, max: 32, step: 1 },
  { key: "maxQueueDelayUs", label: "Queue delay, microseconds", min: 0, max: 20000, step: 250 },
  { key: "maxQueueSize", label: "Queue limit (0 is no limit)", min: 0, max: 256, step: 1 },
  { key: "loneRequests", label: "Lone requests", min: 0, max: 4, step: 1 },
  { key: "streamRequests", label: "Stream requests", min: 0, max: 256, step: 1 },
  { key: "streamSpacingUs", label: "Stream spacing, microseconds", min: 250, max: 20000, step: 250 },
  { key: "burstRequests", label: "Burst requests", min: 0, max: 64, step: 1 },
];

const ms = (us: number) =>
  `${(us / 1000).toLocaleString("en-US", { maximumFractionDigits: 2 })} ms`;
const n = (x: number) => x.toLocaleString("en-US");

export function LabControls({
  scenario,
  summary,
  onChange,
}: {
  scenario: Scenario;
  summary: RunSummary | null;
  onChange: (next: Scenario) => void;
}) {
  return (
    <>
      <div className="lab-controls">
        {FIELDS.map((f) => (
          <label className="field" key={f.key}>
            {f.label}
            <input
              type="number"
              className={`lab-input-${f.key}`}
              min={f.min}
              max={f.max}
              step={f.step}
              value={scenario[f.key]}
              onChange={(e) => {
                const v = Math.round(Number(e.target.value));
                if (!Number.isFinite(v)) return;
                onChange({ ...scenario, [f.key]: Math.min(f.max, Math.max(f.min, v)) });
              }}
            />
          </label>
        ))}
      </div>
      {summary && (
        <p className="lab-run-stats">
          This run: <strong>{n(summary.served)}</strong> of {n(summary.arrived)} answered,{" "}
          <strong>{n(summary.rejected)}</strong> rejected,{" "}
          <strong>{n(summary.executions)}</strong> executions,{" "}
          <strong>{ms(summary.gpuBusyUs)}</strong> of GPU time. Slowest answer: lone{" "}
          <strong>{ms(summary.loneLatencyUs)}</strong>, stream{" "}
          <strong>{ms(summary.streamMaxLatencyUs)}</strong>, burst{" "}
          <strong>{ms(summary.burstMaxLatencyUs)}</strong>.
        </p>
      )}
    </>
  );
}

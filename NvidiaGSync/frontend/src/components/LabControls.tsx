import type { RunResponse, Scenario } from "../types";

// The lab's inputs: the panel's variable-refresh range, a frame-rate cap and
// how many frames of each kind the GPU produces. Each change is a new
// scenario; the page runs it through the backend's engine and plays the
// result on the map. The choices for the three rates come from the backend
// with each run; the frame counts are bounded by the backend's Scenario
// model, which is what enforces them.

type Key = keyof Scenario;

const COUNTS: { key: Key; label: string; max: number }[] = [
  { key: "matchedFrames", label: "Evenly paced frames", max: 12 },
  { key: "unevenFrames", label: "Uneven frames", max: 16 },
  { key: "lowFrames", label: "Slow frames", max: 8 },
  { key: "fastFrames", label: "Fast frames", max: 16 },
  { key: "pulsarFrames", label: "Strobed frames", max: 16 },
];

const ms = (x: number) =>
  `${x.toLocaleString("en-US", { maximumFractionDigits: 2 })} ms`;

function Choice({
  label,
  cls,
  value,
  choices,
  unit,
  zero,
  onChange,
}: {
  label: string;
  cls: string;
  value: number;
  choices: number[];
  unit: string;
  zero?: string;
  onChange: (v: number) => void;
}) {
  // Until the first run answers, the only choice known is the current one.
  const options = choices.includes(value) ? choices : [value, ...choices];
  return (
    <label className="field">
      {label}
      <select className={cls} value={value} onChange={(e) => onChange(Number(e.target.value))}>
        {options.map((c) => (
          <option key={c} value={c}>
            {c === 0 && zero ? zero : `${c} ${unit}`}
          </option>
        ))}
      </select>
    </label>
  );
}

export function LabControls({
  scenario,
  run,
  onChange,
}: {
  scenario: Scenario;
  run: RunResponse | null;
  onChange: (next: Scenario) => void;
}) {
  const summary = run?.summary ?? null;
  return (
    <>
      <div className="lab-controls">
        <Choice
          label="Panel minimum refresh"
          cls="lab-input-minRefreshHz"
          value={scenario.minRefreshHz}
          choices={run?.minHzChoices ?? []}
          unit="Hz"
          onChange={(v) => onChange({ ...scenario, minRefreshHz: v })}
        />
        <Choice
          label="Panel maximum refresh"
          cls="lab-input-maxRefreshHz"
          value={scenario.maxRefreshHz}
          choices={run?.maxHzChoices ?? []}
          unit="Hz"
          onChange={(v) => onChange({ ...scenario, maxRefreshHz: v })}
        />
        <Choice
          label="Frame-rate cap"
          cls="lab-input-frameCapFps"
          value={scenario.frameCapFps}
          choices={run?.capFpsChoices ?? []}
          unit="frames a second"
          zero="No cap"
          onChange={(v) => onChange({ ...scenario, frameCapFps: v })}
        />
        {COUNTS.map((f) => (
          <label className="field" key={f.key}>
            {f.label}
            <input
              type="number"
              className={`lab-input-${f.key}`}
              min={0}
              max={f.max}
              step={1}
              value={scenario[f.key]}
              onChange={(e) => {
                const v = Math.round(Number(e.target.value));
                if (!Number.isFinite(v)) return;
                onChange({ ...scenario, [f.key]: Math.min(f.max, Math.max(0, v)) });
              }}
            />
          </label>
        ))}
      </div>
      {summary && (
        <p className="lab-run-stats">
          This run, with variable refresh: <strong>{summary.frames}</strong> frames at{" "}
          <strong>{summary.framesPerSecond}</strong> a second.{" "}
          <strong>{summary.framesInRange}</strong> in range,{" "}
          <strong>{summary.framesBelowRange}</strong> below,{" "}
          <strong>{summary.framesAboveRange}</strong> above.{" "}
          <strong>{summary.repeatedScans}</strong> repeat scans,{" "}
          <strong>{summary.repeatCollisions}</strong> arrivals during a repeat,{" "}
          <strong>{ms(summary.msWaitedOutsideRange)}</strong> waited outside the range. The
          range and every frame time are illustrative.
        </p>
      )}
    </>
  );
}

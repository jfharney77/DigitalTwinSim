import { previewMs } from "../labHelpers";
import type { LatencyLabInputs } from "../types";

// The lab's inputs: the reach panel's sliders as number fields, and the sum
// they make. The panel only edits the inputs; grading is the backend's.
const FIELDS: { key: keyof LatencyLabInputs; label: string; step: number; min: number; max: number }[] = [
  { key: "distanceKm", label: "Desk to the desktop, map km", step: 0.1, min: 0, max: 20000 },
  { key: "fps", label: "Host frame rate, frames a second", step: 1, min: 0, max: 240 },
  { key: "inputMs", label: "Input sampling, ms (estimate)", step: 0.5, min: 0, max: 100 },
  { key: "renderMs", label: "Host application and render, ms (estimate)", step: 0.5, min: 0, max: 100 },
  { key: "encodeMs", label: "Capture and encode, ms (estimate)", step: 0.5, min: 0, max: 100 },
  { key: "decodeMs", label: "Decode, ms (estimate)", step: 0.5, min: 0, max: 100 },
  { key: "jitterMs", label: "Allowance for slow packets, ms (estimate)", step: 0.5, min: 0, max: 100 },
  { key: "routeFactor", label: "Cable length over map distance (estimate)", step: 0.05, min: 1, max: 4 },
];

export function LabControls({
  inputs,
  onChange,
}: {
  inputs: LatencyLabInputs;
  onChange: (x: LatencyLabInputs) => void;
}) {
  const ms = previewMs(inputs);
  return (
    <div className="lab-controls">
      {FIELDS.map((f) => (
        <label className="field" key={f.key}>
          {f.label}
          <input
            type="number"
            className={`lab-${f.key}`}
            min={f.min}
            max={f.max}
            step={f.step}
            value={inputs[f.key]}
            onChange={(e) => {
              const v = Number(e.target.value);
              if (Number.isFinite(v)) onChange({ ...inputs, [f.key]: v });
            }}
          />
        </label>
      ))}
      <p className="lab-run-stats">
        Key press to changed pixel, slow packets included:{" "}
        <strong className="lab-preview">{ms === null ? "never shown" : `${ms.toFixed(2)} ms`}</strong>
      </p>
    </div>
  );
}

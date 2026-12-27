import { useState } from "react";
import { FlowLayer, FlowLegend } from "../../src/components/flowpath";
import type { FlowPathData } from "../../src/components/flowpath";

// A toy loop: the paths and the trace are data, as they are in a twin. The
// buttons step the trace; step 0 has no flow, so no markers are drawn.
const PATHS: FlowPathData[] = [
  { id: "supply", kind: "coolant", label: "Coolant loop", unit: "L/min", rateField: "flow_lpm", rateKey: "flowLpm",
    points: [[10, 44], [10, 12], [90, 12]] },
  { id: "return", kind: "coolant", label: "Coolant loop", unit: "L/min", rateField: "flow_lpm", rateKey: "flowLpm",
    points: [[90, 12], [90, 44], [10, 44]] },
  { id: "power", kind: "power", label: "Busbar", unit: "A", rateField: "amps", rateKey: "amps",
    points: [[20, 28], [80, 28]] },
  { id: "data", kind: "data", label: "Uplink", unit: "Gb/s", rateField: "gbps", rateKey: "gbps",
    points: [[20, 36], [50, 20], [80, 36]] },
];
const TRACE = [
  { flowLpm: 0, amps: 0, gbps: 0 },
  { flowLpm: 80, amps: 0, gbps: 100 },
  { flowLpm: 225, amps: 375, gbps: 400 },
  { flowLpm: 395, amps: 1250, gbps: 800 },
];

export function FlowPathDemo() {
  const [step, setStep] = useState(2);
  return (
    <div>
      <svg viewBox="0 0 100 56" style={{ width: "100%", maxWidth: 640, display: "block" }} role="img"
        aria-label="A toy map with a coolant loop, a busbar and an uplink">
        <rect x={0.5} y={0.5} width={99} height={55} rx={1.5} fill="#0d1420" stroke="#1f2935" strokeWidth={0.6} />
        <FlowLayer paths={PATHS} state={TRACE[step]} trace={TRACE} />
      </svg>
      <FlowLegend paths={PATHS} state={TRACE[step]} trace={TRACE} />
      <div style={{ display: "flex", gap: 8, marginTop: 8 }}>
        {TRACE.map((_, i) => (
          <button key={i} className={i === step ? "primary" : ""} onClick={() => setStep(i)}>
            Step {i}
          </button>
        ))}
      </div>
    </div>
  );
}

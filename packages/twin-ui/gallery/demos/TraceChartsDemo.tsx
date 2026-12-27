import { useState } from "react";
import { TraceCharts } from "../../src";

const TRACE = [0, 20, 45, 80, 132, 132, 132].map((kw, step) => ({
  step,
  itLoadKw: kw,
  liquidKw: Math.round(kw * 0.7),
  airKw: kw - Math.round(kw * 0.7),
  flowLpm: kw === 0 ? 0 : 40 + kw,
  supplyC: 32,
  cycleCost: step === 1 ? 9 : 1,
}));

/** Sparklines, a stacked group that sums to a total, and a constant field collapsed to text. */
export function TraceChartsDemo() {
  const [cursor, setCursor] = useState(4);
  return (
    <div style={{ maxWidth: 420 }}>
      <TraceCharts
        trace={TRACE}
        cursor={cursor}
        onCursor={setCursor}
        costs={TRACE.map((s) => s.cycleCost)}
        specs={[
          { fields: ["liquidKw", "airKw"], kind: "stack", unit: "kW", total: "itLoadKw", title: "Heat by path", labels: ["liquid", "air"] },
          { fields: ["flowLpm", "supplyC"], kind: "line", unit: "", labels: ["coolant flow (L/min)", "supply temperature (°C)"] },
        ]}
      />
    </div>
  );
}

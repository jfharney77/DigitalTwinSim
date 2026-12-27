import { useState } from "react";
import { LedgerFlow } from "../../src";

const LOADS = [250_000, 600_000, 1_000_000];

function ledger(busbar: number, lossShares: [string, number][]) {
  const rows = lossShares.map(([to, share]) => ({ from: "Grid", to, value: Math.round(busbar * share) }));
  return [{ from: "Grid", to: "Silicon", value: busbar }, ...rows];
}

/** One megawatt's ledger and its counterfactual on one scale, with a loss small enough to need the minimum band. */
export function LedgerFlowDemo() {
  const [step, setStep] = useState(2);
  const rows = ledger(LOADS[step], [["Rectifier loss", 0.02], ["Busbar loss", 0.0009], ["Board converters", 0.04]]);
  const cf = ledger(LOADS[step], [["UPS loss", 0.04], ["Power shelves", 0.045], ["Busbar loss", 0.012], ["Board converters", 0.05]]);
  const total = (r: { value: number }[]) => r.reduce((s, x) => s + x.value, 0);
  return (
    <div style={{ maxWidth: 620 }}>
      <div className="btnrow" style={{ marginBottom: 8 }}>
        {LOADS.map((w, i) => (
          <button key={w} type="button" aria-pressed={i === step} onClick={() => setStep(i)}>
            {(w / 1000).toLocaleString("en-US")} kW
          </button>
        ))}
      </div>
      <LedgerFlow
        title="Power from the grid to the silicon"
        unit="W"
        label="800 V DC"
        rows={rows}
        totals={[{ node: "Grid", side: "source", value: total(rows) }]}
        maxTotal={1_150_000}
        counterfactual={{ label: "54 V today", rows: cf, totals: [{ node: "Grid", side: "source", value: total(cf) }] }}
      />
    </div>
  );
}

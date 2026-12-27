import type { LicenceState } from "../types";
import { usd } from "../licenceCurve";

// The trace step's counters: the licence, the part it picks, and where the
// winning build's yearly cost goes.
export function LicenceCounters({
  state,
  stepIndex,
  stepCount,
  unit,
}: {
  state: LicenceState | null;
  stepIndex: number;
  stepCount: number;
  unit: string;
}) {
  const s = state;
  return (
    <div className="an-panel licence-counters">
      <h2>
        Step {stepCount ? stepIndex + 1 : 0} of {stepCount}
      </h2>
      <div className="stat"><span>licence per core per year</span><span className="licence-value">{s ? usd(s.licencePerCoreYear).replace(/\.00$/, "") : "—"}</span></div>
      <div className="stat"><span>cheapest per unit of work</span><span className="best-part">{s ? `${s.bestModel}, ${s.bestCores} cores` : "—"}</span></div>
      <div className="stat"><span>cost per {unit} per year</span><span>{s ? usd(s.bestCostPerWork) : "—"}</span></div>
      <div className="stat"><span>hardware per year</span><span>{s ? usd(s.hardwareYearUsd) : "—"}</span></div>
      <div className="stat"><span>licences per year</span><span>{s ? usd(s.licenceYearUsd) : "—"}</span></div>
      <div className="stat"><span>licence share of the yearly cost</span><span className="licence-share">{s ? `${s.licenceSharePct}%` : "—"}</span></div>
      <div className="stat"><span>160-core 9845</span><span>{s ? usd(s.mostCoresCostPerWork) : "—"}</span></div>
      <div className="stat"><span>16-core 9175F</span><span>{s ? usd(s.fewestFastCoresCostPerWork) : "—"}</span></div>
      <div className="stat">
        <span>default heat sink (240 W or less)</span>
        <span className="heatsink-fit">{s ? (s.fitsDefaultHeatsink ? "fits" : `does not fit: ${s.bestTdpW} W`) : "—"}</span>
      </div>
      <div className="mini">
        {s?.estimate
          ? "Estimate: per-core speed from the cube-root rule and $20,000 for every build. Not Dell's or AMD's figures."
          : "Work is cores x AMD's all-core boost clock: the twin's model, not a benchmark. Prices are Dell's page, 2026-12-19."}
      </div>
    </div>
  );
}

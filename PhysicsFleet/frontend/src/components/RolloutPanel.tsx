import type { RolloutReport } from "../types";

// DCI-083: the bad release's plan n(t) beside the instant-patching optimum
// for the same days, with the stop and the expected blast radius of each.
// Every number rests on an illustrative hazard, and the panel says so.

const W = 260;
const H = 90;

function pathD(points: [number, number][], tMax: number, nMax: number): string {
  return points
    .map(([t, n], i) => {
      const x = (Math.min(t, tMax) / tMax) * W;
      const y = H - 2 - (n / nMax) * (H - 4);
      return `${i === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");
}

export function RolloutPanel({ report, nodes }: { report: RolloutReport; nodes: number }) {
  const tMax = Math.max(report.durationD, ...report.optimumPath.map(([t]) => t), 0.1);
  const plan = [...report.planPath];
  if (plan.length && plan[plan.length - 1][1] < nodes) plan.push([plan[plan.length - 1][0], nodes]);
  const stopX = report.stopD !== null ? (Math.min(report.stopD, tMax) / tMax) * W : null;
  return (
    <div className="an-panel rollout-panel">
      <h2>Bad release: nodes on it over the rollout</h2>
      <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" role="img"
        aria-label={`Rollout plan over ${report.durationD} days against the optimum for the same days`}>
        <rect x={0} y={0} width={W} height={H} fill="#0d1420" stroke="#1f2935" strokeWidth={0.5} />
        <path d={pathD(report.optimumPath, tMax, nodes)} fill="none" stroke="#8b6cc9"
          strokeWidth={1.2} strokeDasharray="4 3" />
        <path d={pathD(plan, tMax, nodes)} fill="none" stroke="#2596be" strokeWidth={1.4} />
        {stopX !== null && (
          <line x1={stopX} x2={stopX} y1={0} y2={H} stroke="#c8281e" strokeWidth={1} />
        )}
      </svg>
      <div className="mini strip-title">
        <span>solid, this plan: {report.planBlastExpected} nodes expected</span>
        <span>dashed, optimum with instant patching: {report.optimumBlast}</span>
      </div>
      <div className="mini">
        Over {report.durationD} days ({report.patchWindowD} days is the team's patch window).
        A constant rate over the same days would expose {report.constantRateBlast}.
        {report.stopD !== null
          ? ` The red line is this run's first symptom, placed at the median exposure (${report.medianExposureNodeDays} node-days).`
          : " No stop rule: the whole fleet gets the release."}
        {report.budgetBound
          ? " No plan this short can beat the constant rate: the patch budget already sets the pace."
          : ""}
      </div>
      <div className="mini">
        Illustrative: the hazard is not measured, nodes are assumed independent,
        and the trace shows one outcome where the expected value averages them all.
      </div>
    </div>
  );
}

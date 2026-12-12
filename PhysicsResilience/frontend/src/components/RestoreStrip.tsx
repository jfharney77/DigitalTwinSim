// DCI-090: the recovery curve for the chosen restore order, with today's
// single step (everything back at the end) as a dashed ghost, and the four
// ways to spend the same pipe side by side. All numbers are the engine's.
import {
  POLICY_LABEL,
  againstOneBlock,
  curveSteps,
  describeCurve,
  policyOutcome,
  shareAt,
  stepPath,
  verdict,
} from "../restore";
import type { RestorePlan, SimState } from "../types";

const W = 260;
const H = 64;
const whole = (v: number) => Math.round(v).toLocaleString("en-US");

export function RestoreStrip({ plan, state }: { plan: RestorePlan; state: SimState }) {
  // A little room past the last hour, so the final step is not on the edge.
  const xMax = plan.lastBackAtH * 1.05;
  const chosen = policyOutcome(plan, plan.policy);
  const block = policyOutcome(plan, "one-block");
  const steps = chosen ? curveSteps(chosen.backAtH, plan) : [];
  const ghost = block ? curveSteps(block.backAtH, plan) : [];
  const ordered = plan.orderedAtH >= 0;
  const sinceOrder = ordered ? state.tH - plan.orderedAtH : -1;
  const showCursor = sinceOrder >= 0 && sinceOrder <= plan.lastBackAtH;
  // The engine counts a system on the first whole hour at or after it lands.
  const live = state.recoveredWeightPct ?? (sinceOrder >= 0 ? shareAt(steps, sinceOrder) : 0);

  return (
    <div className="ro-strip" data-policy={plan.policy}>
      <div className="mini strip-title">
        <span>Recovery curve · share of hourly cost back</span>
        <span className="ro-now">{live.toFixed(0)}%</span>
      </div>
      <svg
        className="ro-curve"
        viewBox={`0 0 ${W} ${H}`}
        preserveAspectRatio="none"
        role="img"
        aria-label={describeCurve(plan)}
      >
        <rect x={0} y={0} width={W} height={H} fill="#0d1420" stroke="#1f2935" strokeWidth={0.5} />
        <path className="ro-ghost" d={stepPath(ghost, xMax, W, H)} fill="none"
          stroke="#8fa3bd" strokeWidth={1.1} strokeDasharray="4 3" />
        <path className="ro-line" d={stepPath(steps, xMax, W, H)} fill="none"
          stroke="#7fbf5a" strokeWidth={1.5} />
        {showCursor && (
          <rect className="ro-cursor" x={(sinceOrder / xMax) * W - 0.5} y={0}
            width={1} height={H} fill="#e8c33d" />
        )}
      </svg>
      <div className="mini ro-axis">
        <span>{ordered ? `restore ordered, h+${plan.orderedAtH}` : "restore order"}</span>
        <span>last system back {plan.lastBackAtH.toFixed(1)} h later</span>
      </div>
      <div className="mini">
        Solid: {POLICY_LABEL[plan.policy].toLowerCase()}. Dashed: one block,
        nothing back until everything is. Both end at the same hour.
        {!ordered && " No restore has been ordered in this run, so these are the planned hours."}
        {plan.failedFirstAttempt &&
          ` The first restore was corrupt, so the order ran again from ${plan.moveStartsAfterH.toFixed(0)} h after the restore order.`}
      </div>
      {plan.systems.map((sys) => (
        <div key={sys.id} className="stat ro-system" data-system={sys.id}>
          <span>
            {sys.name} · {sys.tb.toFixed(sys.tb >= 10 ? 0 : 1)} TB · cost {sys.costPerH}/h
          </span>
          <span>back at {sys.backAtH.toFixed(1)} h</span>
        </div>
      ))}
      <div className="mini ro-sum-title">
        Weighted downtime: your cost per hour × hours until each system is
        back, added up, in unit-hours from the restore order.
      </div>
      {plan.policies.map((p) => (
        <div
          key={p.policy}
          className="stat ro-policy"
          data-policy={p.policy}
          data-chosen={p.policy === plan.policy ? "yes" : "no"}
        >
          <span>
            {POLICY_LABEL[p.policy]}
            {p.policy === plan.policy ? " · this run" : ""}
          </span>
          <span>{whole(p.weightedDowntime)}</span>
        </div>
      ))}
      <div className="mini ro-against">This run: {againstOneBlock(plan)}.</div>
      <div className="mini ro-verdict" data-optimal={String(plan.greedyIsOptimal)}>
        {verdict(plan)}
      </div>
      <div className="mini ro-note">{plan.weightsNote}</div>
    </div>
  );
}

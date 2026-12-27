import { useEffect, useMemo, useState } from "react";
import { fetchPlan } from "../api";
import {
  describeMove,
  describeShed,
  shedEvents,
  ladderSummary,
  rungEvents,
  rungTitle,
  samePlan,
  scenarioFromNow,
  scriptedMovesAhead,
  withoutEvents,
} from "../planMoves";
import type {
  FailoverPlan,
  PlanResponse,
  PlanRung,
  RackConfig,
  Scenario,
  ShedPlan,
  SimEvent,
} from "../types";

// DCI-069: the phase-balance planner. The backend tries every way of
// plugging the eight slots into the three feeds and returns the best layout
// reachable in one move, two moves, and so on; this panel lists that ladder
// and queues a rung's moves as move-load events at the playback cursor.

const watts = (w: number) => `${Math.round(w).toLocaleString("en-US")} W`;

function Ladder({
  rungs,
  config,
  atPeak,
  onApply,
}: {
  rungs: PlanRung[];
  config: RackConfig;
  atPeak: boolean; // the figures are for peak watts, not the watts drawn now
  onApply?: (rung: PlanRung) => void;
}) {
  const scale = Math.max(...rungs.map((r) => r.neutralAmps), 0.01);
  return (
    <ol className="plan-ladder">
      {rungs.map((r) => (
        <li key={r.moves.length} className="plan-rung" data-moves={r.moves.length}>
          <div className="plan-rung-head">
            <span className="plan-rung-title">{rungTitle(r)}</span>
            <span className="plan-rung-figures">
              neutral {r.neutralAmps.toFixed(2)} A · fullest phase{" "}
              {r.worstPhasePct.toFixed(1)}%
            </span>
          </div>
          <div
            className="plan-bar"
            role="img"
            aria-label={`Neutral current ${r.neutralAmps.toFixed(2)} amps`}
          >
            <div
              className="plan-bar-fill"
              style={{ width: `${Math.max(1, (100 * r.neutralAmps) / scale)}%` }}
            />
          </div>
          {!r.feasible && (
            <div className="mini rule-warning">
              {atPeak
                ? "Over the 80% line once the scheduled load changes arrive."
                : "Over the 80% line as it stands."}
            </div>
          )}
          {r.moves.length > 0 && (
            <div className="plan-rung-moves">
              <span className="mini">
                {r.moves.map((m) => describeMove(m, config)).join(", ")}
              </span>
              {onApply && (
                <button className="plan-apply" onClick={() => onApply(r)}>
                  Apply
                </button>
              )}
            </div>
          )}
        </li>
      ))}
    </ol>
  );
}

// TI-046: with two PDUs the question is what has to change for either one to
// be lost. No ladder: the neutral search is a one-PDU search.
function Failover({
  plan,
  config,
  onApply,
}: {
  plan: FailoverPlan;
  config: RackConfig;
  onApply: (shed: ShedPlan) => void;
}) {
  const safe = plan.worstFailoverPct <= plan.linePct;
  const options: [string, ShedPlan][] = [
    ["Keeping every server on its phase", plan.keepingPhases],
    ["Re-plugging phases too", plan.replugging],
  ];
  return (
    <>
      <p className="plan-summary">
        Lose a PDU now and the fullest breaker left carries{" "}
        {plan.worstFailoverPct.toFixed(0)}% of its rating.
        {safe && ` That is within the ${plan.linePct.toFixed(0)}% line: nothing to do.`}
      </p>
      {!safe &&
        options.map(([title, shed], i) => (
          <div className="plan-shed" key={title} data-option={i}>
            <div className="plan-rung-title">{title}</div>
            <div className="mini">{describeShed(shed, config)}</div>
            <div className="plan-rung-moves">
              <span className="mini">
                worst case after: {shed.worstFailoverPct.toFixed(0)}%
              </span>
              <button className="plan-apply" onClick={() => onApply(shed)}>
                Apply
              </button>
            </div>
          </div>
        ))}
      <div className="mini plan-notes">
        The fewest servers to take off so that, with either PDU gone, every
        breaker left is at or under {plan.linePct.toFixed(0)}%. Peak watts over
        the rest of the scenario; cords and each single cord's PDU stay as they
        are.
      </div>
    </>
  );
}

export function PlanPanel({
  scenario,
  t,
  onApply,
}: {
  scenario: Scenario;
  t: number; // trace second at the playback cursor
  onApply: (events: SimEvent[]) => void;
}) {
  // The rack as it stands at the cursor, with what is still scheduled.
  const fromNow = useMemo(() => scenarioFromNow(scenario, t), [scenario, t]);
  const key = JSON.stringify(fromNow);
  const [plan, setPlan] = useState<PlanResponse | null>(null);
  const [nowPlan, setNowPlan] = useState<PlanResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let stale = false;
    const body = JSON.parse(key) as Scenario;
    const id = window.setTimeout(() => {
      fetchPlan(body)
        .then(async (p) => {
          // A load change still to come raised a slot: also plan for the
          // watts drawn right now, to show when the two differ.
          const other = p.usesPeak ? await fetchPlan(withoutEvents(body)) : null;
          if (stale) return;
          setPlan(p);
          setNowPlan(other);
          setError(null);
        })
        .catch((e) => {
          if (!stale) setError(String(e));
        });
    }, 250);
    return () => {
      stale = true;
      clearTimeout(id);
    };
  }, [key]);

  const ahead = scriptedMovesAhead(scenario, t);
  const differs = plan && nowPlan && !samePlan(plan.rungs, nowPlan.rungs);

  return (
    <div className="an-panel plan-panel">
      <h2>Plan the moves</h2>
      {error && <div className="mini an-error">{error}</div>}
      {!plan && !error && <div className="mini">Planning…</div>}
      {plan?.failover && (
        <Failover
          plan={plan.failover}
          config={fromNow.config}
          onApply={(shed) => onApply(shedEvents(shed, t))}
        />
      )}
      {plan && !plan.failover && (
        <>
          <p className="plan-summary">{ladderSummary(plan.rungs)}</p>
          {!plan.anyFeasible && (
            <div className="mini rule-warning plan-none">
              {plan.peakTotalW > plan.ceilingW
                ? `These servers peak at ${watts(plan.peakTotalW)}. Three phases at the 80% line carry ${watts(plan.ceilingW)} (${watts(plan.lineW)} each), so no layout fits.`
                : `These servers peak at ${watts(plan.peakTotalW)}, under the ${watts(plan.ceilingW)} that three phases carry at the 80% line, but they cannot be split so that every phase stays under ${watts(plan.lineW)}.`}
            </div>
          )}
          {differs && (
            <div className="mini plan-basis">At each slot's peak watts</div>
          )}
          <Ladder
            rungs={plan.rungs}
            config={fromNow.config}
            atPeak={plan.usesPeak}
            onApply={(r) => onApply(rungEvents(r, t))}
          />
          {differs && nowPlan && (
            <div className="plan-now">
              <div className="mini plan-basis">
                At the watts drawn now. These plans are not safe once the
                scheduled load changes arrive, so they cannot be applied here.
              </div>
              <Ladder rungs={nowPlan.rungs} config={fromNow.config} atPeak={false} />
            </div>
          )}
          <div className="mini plan-notes">
            Every way of plugging these servers into the three feeds was
            tried. Each row is the smallest neutral current reachable in at most that
            many moves, with every phase at or under the 80% line of{" "}
            {plan.lineAmps.toFixed(1)} A.{" "}
            {plan.usesPeak
              ? "The plan uses each slot's peak watts over the rest of the scenario, so it holds after the scheduled load changes. "
              : "The plan uses each slot's peak watts over the rest of the scenario. "}
            Amps come from watts at a power factor of 0.98, which is an
            estimate. A move is a power cycle unless the server has a second
            cord; this plan is for one PDU, so every server has one cord.
            {ahead > 0 &&
              ` This scenario still has ${ahead} scripted ${ahead === 1 ? "move" : "moves"} ahead, which will fire after any plan applied here.`}
          </div>
        </>
      )}
    </div>
  );
}

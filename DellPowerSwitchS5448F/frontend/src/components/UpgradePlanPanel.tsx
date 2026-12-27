import { useState } from "react";
import {
  BASIS_LABEL,
  againstDefault,
  bars,
  chartSummary,
  fmtCost,
  fmtPercent,
  fmtSeconds,
  fmtTimes,
  hourLabel,
  secondLeaf,
  timerReason,
} from "../planMarks";
import type { PlanResponse } from "../types";

const W = 720;
const BAR_H = 150;
const TOP = 18;
const H = TOP + BAR_H + 44;

// DCI-378: which hour to upgrade a leaf in, and how long to hold its ports.
// Everything drawn is the backend's answer; planMarks turns it into numbers.
export function UpgradePlanPanel({ plan }: { plan: PlanResponse }) {
  const [hour, setHour] = useState(plan.peakHour);
  const row = plan.rows[hour];
  const geometry = bars(plan, W, BAR_H);
  const base = TOP + BAR_H;
  const dflt = fmtSeconds(plan.defaultDelayS);

  return (
    <div className="an-card uc-build plan-panel">
      <h3>{plan.title}</h3>
      <p className="uc-para">{plan.note}</p>

      <svg
        className="plan-chart"
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={chartSummary(plan)}
      >
        {geometry.map((b) => (
          <g
            key={b.hour}
            className={`plan-hour${b.hour === hour ? " selected" : ""}`}
            onClick={() => setHour(b.hour)}
          >
            <rect className="plan-slot" x={b.x - b.w * 0.2} y={0} width={b.w * 1.4} height={H} />
            {b.hour === hour && (
              <rect className="plan-mark" x={b.x - b.w * 0.1} y={H - 4} width={b.w * 1.2} height={4} />
            )}
            <rect
              className="plan-bar-default"
              x={b.x}
              y={base - b.atDefault}
              width={b.w}
              height={b.atDefault}
            />
            <rect
              className="plan-bar-best"
              x={b.x + b.w * 0.2}
              y={base - Math.max(b.atBest, 1)}
              width={b.w * 0.6}
              height={Math.max(b.atBest, 1)}
            />
            <text className="plan-timer" x={b.x + b.w / 2} y={base + 16} textAnchor="middle">
              {Math.round(plan.rows[b.hour].delayRestoreS)}
            </text>
            {b.hour % 3 === 0 && (
              <text className="plan-tick" x={b.x + b.w / 2} y={base + 34} textAnchor="middle">
                {hourLabel(b.hour)}
              </text>
            )}
            {b.best && (
              <text className="plan-best" x={b.x + b.w / 2} y={base - b.atDefault - 6} textAnchor="middle">
                cheapest
              </text>
            )}
          </g>
        ))}
      </svg>
      <p className="mini plan-legend">
        <span className="plan-key plan-key-default" /> cost at Dell's {dflt}
        <span className="plan-key plan-key-best" /> cost at the timer worked out for that hour,
        which is the number under each bar, in seconds. Cost is terabits that waited plus{" "}
        {plan.kappa} times the terabits dropped (estimate).
      </p>

      <label className="plan-pick">
        <span>Hour the upgrade starts</span>
        <input
          type="range"
          min={0}
          max={23}
          step={1}
          value={hour}
          onChange={(e) => setHour(Number(e.target.value))}
          aria-valuetext={hourLabel(hour)}
        />
        <strong className="plan-hour-value">{hourLabel(hour)}</strong>
      </label>

      <table className="plan-table plan-detail">
        <thead>
          <tr>
            <th>At {hourLabel(hour)} (estimates)</th>
            <th>Worked-out timer</th>
            <th>Dell's default</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>Delay-restore</td>
            <td className="plan-delay">{fmtSeconds(row.delayRestoreS)}</td>
            <td>{dflt}</td>
          </tr>
          <tr>
            <td>Chance the ports open before leaf B is ready</td>
            <td>{fmtPercent(row.pBlackhole)}</td>
            <td>{fmtPercent(plan.defaultPBlackhole)}</td>
          </tr>
          <tr>
            <td>Traffic that waited on one leaf</td>
            <td>{fmtCost(row.deferredTb)} Tb</td>
            <td>{fmtCost(row.defaultDeferredTb)} Tb</td>
          </tr>
          <tr>
            <td>Traffic dropped</td>
            <td>{fmtCost(row.blackholedTb)} Tb</td>
            <td>{fmtCost(row.defaultBlackholedTb)} Tb</td>
          </tr>
          <tr>
            <td>Cost</td>
            <td>{fmtCost(row.weightedCost)}</td>
            <td>{fmtCost(row.defaultCost)}</td>
          </tr>
        </tbody>
      </table>
      <p className="mini plan-reason">
        {timerReason(row, plan)} {againstDefault(row, plan)} Mean demand at this hour is{" "}
        {row.demandTbps.toFixed(2)} Tb/s against {plan.oneLeafTbps} Tb/s on one leaf.
      </p>

      <h4>What the hour buys, and what the timer buys</h4>
      <p className="mini">
        With Dell's {dflt} at both hours, {hourLabel(plan.peakHour)} costs{" "}
        {fmtTimes(plan.peakOverBestAtDefault)} what {hourLabel(plan.bestHour)} does. With each
        hour's own timer the gap is about {fmtTimes(plan.peakOverBest)}, and that figure rests
        on the far tail of the demand estimate and on the {fmtSeconds(plan.delayMaxS)} ceiling,
        so read it as "very large".{" "}
        {plan.defaultOptimalKappaAtPeak !== null && (
          <>
            At {hourLabel(plan.peakHour)}, {dflt} is the balance point only if a dropped bit is
            priced at {plan.defaultOptimalKappaAtPeak.toFixed(1)} waiting bits, not {plan.kappa}.
          </>
        )}
      </p>

      <h4>The second leaf</h4>
      <p className="mini">
        Leaf A follows by the same rule, after {plan.soakHours} h on the new version
        (estimate). {secondLeaf(plan).join(" ")}
      </p>

      <h4>If the estimates are wrong</h4>
      <div className="plan-strips">
        <table className="plan-table">
          <thead>
            <tr>
              <th>Weight on a dropped bit</th>
              <th>Timer at {hourLabel(plan.peakHour)}</th>
              <th>Cheapest hour</th>
            </tr>
          </thead>
          <tbody>
            {plan.kappaStrip.map((k) => (
              <tr key={k.kappa} className={k.kappa === plan.kappa ? "plan-current" : ""}>
                <td>{k.kappa}</td>
                <td>{fmtSeconds(k.peakDelayS)}</td>
                <td>{hourLabel(k.bestHour)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <table className="plan-table">
          <thead>
            <tr>
              <th>Median time to be ready</th>
              <th>Timer at {hourLabel(plan.peakHour)}</th>
              <th>Not ready at {dflt}</th>
            </tr>
          </thead>
          <tbody>
            {plan.medianStrip.map((m) => (
              <tr key={m.medianS} className={m.medianS === plan.readiness.medianS ? "plan-current" : ""}>
                <td>{fmtSeconds(m.medianS)}</td>
                <td>{fmtSeconds(m.peakDelayS)}</td>
                <td>{fmtPercent(m.defaultPBlackhole)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h4>What the numbers rest on</h4>
      <table className="plan-table plan-constants">
        <tbody>
          {plan.constants.map((c) => (
            <tr key={c.id} data-basis={c.basis}>
              <td>{c.label}</td>
              <td>{c.value}</td>
              <td className="plan-basis">{BASIS_LABEL[c.basis]}</td>
              <td className="uc-why">{c.why}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

import type { RebalancePlan } from "../types";
import {
  CHART,
  DASH,
  chartSummary,
  curvePoints,
  gridLines,
  headline,
  hourMarks,
  hours,
  percentOfJob,
  polyline,
  rule,
} from "../rebalanceChart";

// The rebalance as a job (DCI-124): how much moves, how long that takes at an
// illustrative rate, and what three orders of moving it cost. Shown beside
// the trace from the rebalance step on. All numbers are the backend's
// RebalancePlan; labels are HTML so they wrap and stay readable.

function Swatch({ id, own }: { id: string; own: boolean }) {
  return (
    <svg className="rb-swatch" viewBox="0 0 28 8" aria-hidden="true">
      <line
        className={own ? "rb-line rb-line-own" : "rb-line"}
        x1={1}
        y1={4}
        x2={27}
        y2={4}
        strokeDasharray={DASH[id] || undefined}
      />
    </svg>
  );
}

export function RebalancePanel({ plan }: { plan: RebalancePlan }) {
  const marks = hourMarks(plan);
  return (
    <section className="rb-panel" data-order={plan.order}>
      <h3>The rebalance takes time, and its order matters</h3>
      <p className="rb-lead">{headline(plan)}</p>
      <p className="rb-lead">{rule(plan)}</p>
      <div className="rb-body">
        <table className="rb-table">
          <thead>
            <tr>
              <th>Order of the moves</th>
              <th>Mean wait per chunk</th>
              <th>Share of the job</th>
            </tr>
          </thead>
          <tbody>
            {plan.orders.map((o) => (
              <tr
                key={o.id}
                data-order={o.id}
                className={o.id === plan.order ? "rb-own" : undefined}
              >
                <td>
                  <Swatch id={o.id} own={o.id === plan.order} />
                  {o.label}
                  {o.id === plan.order ? " (this trace)" : ""}
                </td>
                <td>{hours(o.exposureHours)} h</td>
                <td>{percentOfJob(o)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <figure className="rb-figure">
          <figcaption>
            Chunks that survive {plan.toleranceAfter} node losses, from none
            to all, against hours into the move
          </figcaption>
          <svg
            className="rb-chart"
            viewBox={`0 0 ${CHART.width} ${CHART.height}`}
            role="img"
            aria-label={chartSummary(plan)}
          >
            {gridLines().map((g) => (
              <line
                key={g.share}
                className="rb-grid"
                x1={CHART.left}
                x2={CHART.width - CHART.right}
                y1={g.y}
                y2={g.y}
              />
            ))}
            {plan.orders.map((o) => (
              <polyline
                key={o.id}
                data-order={o.id}
                className={o.id === plan.order ? "rb-line rb-line-own" : "rb-line"}
                points={polyline(curvePoints(o))}
                strokeDasharray={DASH[o.id] || undefined}
              />
            ))}
          </svg>
          <div className="rb-axis" aria-hidden="true">
            {marks.map((m) => (
              <span key={m}>{m}</span>
            ))}
          </div>
        </figure>
      </div>
      <p className="mini rb-note">{plan.note}</p>
    </section>
  );
}

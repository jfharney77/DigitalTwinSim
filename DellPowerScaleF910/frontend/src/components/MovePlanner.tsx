import { useEffect, useState } from "react";
import { fetchMovePlan } from "../api";
import { useLevel } from "../level";
import {
  CHART_H,
  CHART_W,
  PLOT_H,
  PLOT_Y,
  STRIP_H,
  STRIP_Y,
  chartSummary,
  clock,
  finishText,
  finishX,
  hourCells,
  hourTicks,
  latencyCeiling,
  latencySegments,
  latencyY,
} from "../movePlanStrip";
import type { MovePlan, MovePlanResponse, Provenance } from "../types";

// The start hours and targets the page offers. The hosted build holds one
// snapshot for each pair (frontend/static.json), so keep the two in step.
const STARTS = [20, 22, 0];
const TARGETS = [4, 5, 8];
const DELL_DEFAULT_START = 22;

const PROVENANCE: Record<Provenance, string> = {
  sourced: "Dell",
  "twin's": "this twin",
  assumption: "assumed",
};

const LEVEL_CLASS: Record<string, string> = {
  LOW: "mp-low",
  MEDIUM: "mp-medium",
  HIGH: "mp-high",
  PAUSED: "mp-paused",
  DONE: "mp-done",
};

function PlanChart({ plan, data }: { plan: MovePlan; data: MovePlanResponse }) {
  const rate = (phi: number) => phi * data.rMaxGbps * 3.6;
  const cells = hourCells(plan, rate);
  const ceiling = latencyCeiling(plan, data.targetP99Ms);
  const targetY = latencyY(data.targetP99Ms, ceiling);
  const end = finishX(plan);
  const padL = 9;
  const padR = 3;
  return (
    <svg
      className="mp-chart"
      viewBox={`${-padL} 0 ${CHART_W + padL + padR} ${CHART_H}`}
      role="img"
      aria-label={chartSummary(plan, data.targetP99Ms)}
    >
      <text className="mp-axis" x={-padL} y={STRIP_Y + STRIP_H / 2 + 0.8}>
        level
      </text>
      {cells.map((c, i) => (
        <g key={i}>
          <title>{c.title}</title>
          <rect className="mp-cell mp-track" x={c.x + 0.12} y={STRIP_Y} width={c.w - 0.24} height={STRIP_H} />
          {c.share > 0 && (
            <rect
              className={`mp-cell ${LEVEL_CLASS[c.level] ?? "mp-paused"}${c.over ? " mp-over" : ""}`}
              x={c.x + 0.12}
              y={STRIP_Y}
              width={(c.w - 0.24) * c.share}
              height={STRIP_H}
            />
          )}
        </g>
      ))}
      <text className="mp-axis" x={-padL} y={PLOT_Y + 1.6}>
        {ceiling} ms
      </text>
      <text className="mp-axis" x={-padL} y={PLOT_Y + PLOT_H}>
        0 ms
      </text>
      <line className="mp-frame" x1={0} x2={CHART_W} y1={PLOT_Y + PLOT_H} y2={PLOT_Y + PLOT_H} />
      <line className="mp-target" x1={0} x2={CHART_W} y1={targetY} y2={targetY} />
      <text className="mp-axis mp-target-label" x={CHART_W} y={targetY - 0.8} textAnchor="end">
        target {data.targetP99Ms} ms
      </text>
      {latencySegments(plan, ceiling).map((s, i) => (
        <line
          key={i}
          className={s.over ? "mp-p99 mp-p99-over" : "mp-p99"}
          x1={s.x1}
          x2={s.x2}
          y1={s.y}
          y2={s.y}
        />
      ))}
      {end !== null && (
        <g className="mp-finish">
          <line x1={end} x2={end} y1={STRIP_Y - 1.2} y2={PLOT_Y + PLOT_H} />
          <text x={end + 0.8} y={STRIP_Y - 1.6} textAnchor={end > CHART_W - 14 ? "end" : "start"}>
            done {plan.finishesAt}
          </text>
        </g>
      )}
      {hourTicks(plan).map((t) => (
        <text key={t.x} className="mp-axis" x={t.x} y={PLOT_Y + PLOT_H + 3.2}>
          {t.label}
        </text>
      ))}
    </svg>
  );
}

export function MovePlanner() {
  const level = useLevel();
  const [start, setStart] = useState(DELL_DEFAULT_START);
  const [target, setTarget] = useState(5);
  const [planId, setPlanId] = useState("greedy");
  const [data, setData] = useState<MovePlanResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchMovePlan(start, target)
      .then((d) => {
        setError(null);
        setData(d);
      })
      .catch((e) => setError(String(e)));
  }, [level, start, target]);

  const plan = data?.plans.find((p) => p.id === planId) ?? data?.plans[0] ?? null;

  return (
    <div className="mp-page">
      <div className="an-hero">
        <h2>When can the 90 TB move run?</h2>
        <p>{data?.reading ?? "Working out the plan."}</p>
        <p className="mp-caveat">{data?.caveat}</p>
        <div className="mp-controls">
          <div className="scenario-switch" role="group" aria-label="Start hour">
            {STARTS.map((h) => (
              <button key={h} aria-pressed={start === h} onClick={() => setStart(h)}>
                Start {clock(h)}
                {h === DELL_DEFAULT_START ? " (Dell's default)" : ""}
              </button>
            ))}
          </div>
          <div className="scenario-switch" role="group" aria-label="Read latency target">
            {TARGETS.map((t) => (
              <button key={t} aria-pressed={target === t} onClick={() => setTarget(t)}>
                Target {t} ms
              </button>
            ))}
          </div>
        </div>
      </div>
      {error && <div className="mini an-error">{error}</div>}
      {data && plan && (
        <div className="mp-body">
          <section className="an-card">
            <div className="scenario-switch mp-plans" role="group" aria-label="Plan">
              {data.plans.map((p) => (
                <button key={p.id} aria-pressed={plan.id === p.id} onClick={() => setPlanId(p.id)}>
                  {p.title}
                </button>
              ))}
            </div>
            <p className="mp-rule">{plan.rule}</p>
            <PlanChart plan={plan} data={data} />
            <ul className="mp-key mini">
              <li><span className="mp-swatch mp-low" /> LOW</li>
              <li><span className="mp-swatch mp-medium" /> MEDIUM</li>
              <li><span className="mp-swatch mp-high" /> HIGH</li>
              <li><span className="mp-swatch mp-track" /> paused or done</li>
              <li><span className="mp-swatch mp-line" /> readers' 99th-percentile latency while the move runs</li>
            </ul>
            <table className="pool-table mp-table mp-plan-table">
              <caption className="mini">
                The six plans from {clock(data.startHour)} at a {data.targetP99Ms} ms target (estimates)
              </caption>
              <thead>
                <tr>
                  <th scope="col">Plan</th>
                  <th scope="col">Hours</th>
                  <th scope="col">Ends</th>
                  <th scope="col">Worst p99</th>
                  <th scope="col">Keeps the target</th>
                </tr>
              </thead>
              <tbody>
                {data.plans.map((p) => (
                  <tr key={p.id} className={p.id === plan.id ? "mp-current" : ""}>
                    <th scope="row">{p.title}</th>
                    <td>{p.totalH ?? "none"}</td>
                    <td>{finishText(p)}</td>
                    <td>
                      {p.saturated ? "overloaded" : p.worstP99Ms === null ? "none" : `${p.worstP99Ms} ms`}
                    </td>
                    <td>{p.breaksTarget ? "no" : "yes"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <table className="pool-table mp-table mp-band-table">
              <caption className="mini">
                What fits beside the readers, by time of day (client load is assumed)
              </caption>
              <thead>
                <tr>
                  <th scope="col">Hours</th>
                  <th scope="col">Client load</th>
                  <th scope="col">Largest share for the job</th>
                  <th scope="col">Highest level that fits</th>
                  <th scope="col">p99 at that level</th>
                </tr>
              </thead>
              <tbody>
                {data.bands.map((b) => (
                  <tr key={b.id}>
                    <th scope="row">{b.label}, {b.hours}</th>
                    <td>{Math.round(b.clientLoad * 100)}%</td>
                    <td>{b.phiMax <= 0 ? "none" : b.phiMax.toFixed(3)}</td>
                    <td>{b.bestLevel === "PAUSED" ? "none, pause" : b.bestLevel}</td>
                    <td>
                      {b.p99Ms} ms{b.bestLevel === "PAUSED" ? " with no job" : ""}
                      {b.p99Ms > data.targetP99Ms ? ", over the target already" : ""}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <table className="pool-table mp-table mp-level-table">
              <caption className="mini">
                Impact levels as shares of the {data.boundBy}-bound {data.rMaxGbps} GB/s
              </caption>
              <thead>
                <tr>
                  <th scope="col">Level</th>
                  <th scope="col">Share</th>
                  <th scope="col">Rate</th>
                  <th scope="col">{data.moveTb} TB takes</th>
                  <th scope="col">Where the share comes from</th>
                </tr>
              </thead>
              <tbody>
                {data.levels.map((l) => (
                  <tr key={l.id}>
                    <th scope="row">{l.id}</th>
                    <td>{l.phi}</td>
                    <td>{l.rateGbps} GB/s</td>
                    <td>{l.hoursForMove} h</td>
                    <td>{l.note}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
          <aside className="controls">
            <section className="an-panel">
              <h2>What is assumed</h2>
              {data.constants.map((c) => (
                <div className="mp-constant" key={c.id}>
                  <div className="stat">
                    <span>{c.label}</span>
                    <span>
                      {c.value} {c.unit}
                    </span>
                  </div>
                  <p className="mini">
                    {PROVENANCE[c.provenance]}. {c.note}
                  </p>
                </div>
              ))}
            </section>
            <section className="an-panel">
              <h2>If reads are burstier</h2>
              <p className="mini">
                The plan treats the bottleneck as the simplest queue. With a
                service time four times as variable, the same {data.targetP99Ms} ms
                target reads differently:
              </p>
              {data.brackets.map((b) => (
                <div className="stat" key={b.cv2}>
                  <span>{b.cv2 === 1 ? "as planned" : `variability ${b.cv2}x`}</span>
                  <span>
                    {!b.attainable
                      ? `idle p99 is ${b.idleP99Ms} ms: no level fits`
                      : b.nightLevel === "PAUSED"
                        ? "nothing fits by night"
                        : `${b.nightLevel} by night, ${b.nightsForMove} ${b.nightsForMove === 1 ? "night" : "nights"}`}
                  </span>
                </div>
              ))}
              <p className="mini">
                The second row is exact for one bursty read pattern, not a
                measurement. Dell publishes no service-time figures, so
                which row is nearer a real cluster is not known.
              </p>
            </section>
            <section className="an-panel">
              <h2>What Dell says</h2>
              <ul className="mini heal-sources">
                {data.sources.map((s) => (
                  <li key={s.quote}>
                    <a href={s.url} target="_blank" rel="noreferrer">
                      {s.label}
                    </a>
                    : "{s.quote}" {s.settles}
                  </li>
                ))}
              </ul>
            </section>
          </aside>
        </div>
      )}
    </div>
  );
}

// When render times wobble (DCI-353): the pace step with the render interval
// made a random variable. Every number comes from GET /api/pacing, which is
// a seeded simulation and its closed forms in backend/app/pacing.py; this
// page draws them and computes nothing.
import { useEffect, useState } from "react";
import { fetchPacing } from "../api";
import { useLevel } from "../level";
import {
  fmtDifference,
  fmtMs,
  fmtPair,
  fmtShare,
  linePath,
  niceMax,
  ticks,
  xAt,
  yAt,
} from "../pacingChart";
import type { PacingCurve, PacingResponse } from "../types";

// One look per pacer: a chrome token and a dash pattern, so the lines read
// apart without relying on colour.
const LOOK: Record<string, { stroke: string; dash?: string }> = {
  every: { stroke: "var(--dell-error)" },
  short: { stroke: "var(--dell-warning)", dash: "5 2" },
  drop: { stroke: "var(--dell-muted)", dash: "1.5 2" },
  cap: { stroke: "var(--dell-blue)", dash: "7 2 1.5 2" },
};

const BOX = { left: 20, top: 8, width: 132, height: 66 };

function LineChart({
  title,
  curves,
  pick,
}: {
  title: string;
  curves: PacingCurve[];
  pick: (p: PacingCurve["points"][number]) => number;
}) {
  const xMax = Math.max(...curves.flatMap((c) => c.points.map((p) => p.cv)));
  const yMax = niceMax(curves.flatMap((c) => c.points.map(pick)));
  const steps = curves[0]?.points.map((p) => p.cv) ?? [];
  return (
    <figure className="pacing-chart">
      <figcaption>{title}</figcaption>
      <svg
        viewBox="0 0 160 92"
        role="img"
        aria-label={
          `${title}, by render-time wobble. ` +
          curves
            .map(
              (c) =>
                `${c.label}: ` +
                c.points
                  .map((p) => `${pick(p)} ms at ${Math.round(p.cv * 100)}%`)
                  .join(", "),
            )
            .join(". ")
        }
      >
        {ticks(yMax, 4).map((t) => (
          <g key={t}>
            <line
              x1={BOX.left}
              x2={BOX.left + BOX.width}
              y1={yAt(t, yMax, BOX)}
              y2={yAt(t, yMax, BOX)}
              stroke="var(--dell-border)"
              strokeWidth={0.4}
            />
            <text
              x={BOX.left - 2.5}
              y={yAt(t, yMax, BOX) + 1.8}
              fontSize={5}
              textAnchor="end"
              fill="var(--dell-text)"
            >
              {t}
            </text>
          </g>
        ))}
        {steps.map((cv) => (
          <text
            key={cv}
            x={xAt(cv, xMax, BOX)}
            y={BOX.top + BOX.height + 7}
            fontSize={5}
            textAnchor="middle"
            fill="var(--dell-text)"
          >
            {Math.round(cv * 100)}%
          </text>
        ))}
        <text
          x={BOX.left + BOX.width / 2}
          y={90}
          fontSize={5}
          textAnchor="middle"
          fill="var(--dell-text)"
        >
          render-time wobble (estimate)
        </text>
        {curves.map((c) => (
          <g key={c.id} className={`pacing-line pacing-line-${c.id}`}>
            <path
              d={linePath(
                c.points.map((p) => ({ x: p.cv, y: pick(p) })),
                xMax,
                yMax,
                BOX,
              )}
              fill="none"
              stroke={LOOK[c.id]?.stroke ?? "var(--dell-text)"}
              strokeWidth={1.3}
              strokeDasharray={LOOK[c.id]?.dash}
            />
            {c.points.map((p) => (
              <circle
                key={p.cv}
                cx={xAt(p.cv, xMax, BOX)}
                cy={yAt(pick(p), yMax, BOX)}
                r={1.3}
                fill={LOOK[c.id]?.stroke ?? "var(--dell-text)"}
              />
            ))}
          </g>
        ))}
      </svg>
    </figure>
  );
}

export function PacingPage() {
  const [data, setData] = useState<PacingResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    fetchPacing()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) {
    return (
      <div className="an-hero">
        <h2>When render times wobble</h2>
        <p>Running the pacing model.</p>
      </div>
    );
  }

  const i = data.inputs;
  const wobble = Math.round(i.cv * 100);

  return (
    <>
      <div className="an-hero">
        <h2>{data.title}</h2>
        <p>{data.intro}</p>
      </div>

      <div className="stage pacing">
        <section className="an-card">
          <h2>Latency and judder at a {wobble}% wobble</h2>
          <p className="mini">
            Estimates from the twin's model, seed {i.seed},{" "}
            {i.frames.toLocaleString("en-US")} rendered frames. Variable
            refresh with a {i.panelHz} Hz ceiling first, fixed {i.panelHz} Hz
            in brackets. Latency is the mean time from a frame's content
            instant to its display, and judder is the spread of that time
            about its mean. Pixels are judder at a pan of{" "}
            {i.panPxPerS.toLocaleString("en-US")} pixels a second.
          </p>
          <div className="pacing-scroll">
            <table className="contract-table pacing-table">
              <thead>
                <tr>
                  <th>Operating point</th>
                  <th>Pacer</th>
                  <th>Panel busy</th>
                  <th>Latency, ms</th>
                  <th>Judder, ms</th>
                  <th>Judder, px</th>
                  <th>Dropped</th>
                  <th>Shown a second</th>
                </tr>
              </thead>
              <tbody>
                {data.rows.map((r) => (
                  <tr key={r.id} data-row={r.id}>
                    <td>
                      {r.label}
                      <span className="contract-terms">{r.basis}</span>
                    </td>
                    <td>{r.pacer}</td>
                    <td>{(r.utilisation * 100).toFixed(1)}%</td>
                    <td className="num">
                      {fmtPair(r.vrr.latencyMs, r.fixed.latencyMs)}
                    </td>
                    <td className="num">
                      {fmtPair(r.vrr.judderMs, r.fixed.judderMs)}
                    </td>
                    <td className="num">
                      {fmtPair(r.vrr.judderPx, r.fixed.judderPx, 1)}
                    </td>
                    <td>{fmtShare(r.vrr.droppedShare)}</td>
                    <td>{r.vrr.shownPerS.toFixed(1)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="an-card">
          <h2>Against the wobble</h2>
          <div className="pacing-charts">
            <LineChart
              title="Latency, ms"
              curves={data.curves}
              pick={(p) => p.latencyMs}
            />
            <LineChart
              title="Judder, ms"
              curves={data.curves}
              pick={(p) => p.judderMs}
            />
          </div>
          <ul className="pacing-legend">
            {data.curves.map((c) => (
              <li key={c.id}>
                <svg viewBox="0 0 30 6" aria-hidden="true">
                  <line
                    x1={1}
                    x2={29}
                    y1={3}
                    y2={3}
                    stroke={LOOK[c.id]?.stroke}
                    strokeWidth={1.6}
                    strokeDasharray={LOOK[c.id]?.dash}
                  />
                </svg>
                {c.label}
              </li>
            ))}
          </ul>
          <p className="mini">
            Variable refresh, 4X, the trace's {i.meanMs} ms mean interval
            except on the capped line. The {wobble}% points are the table's
            rows.
          </p>
        </section>

        <section className="an-card pacing-lessons">
          <h2>236 for 240 is the edge of the cliff</h2>
          {data.lessons.map((text) => (
            <p key={text}>{text}</p>
          ))}
          <p>{data.runLengthNote}</p>
          <table className="contract-table pacing-runs">
            <thead>
              <tr>
                <th>Rendered frames in the run</th>
                <th>Show every frame, ms</th>
                <th>Plan 5% short, ms</th>
              </tr>
            </thead>
            <tbody>
              {data.runLengths.map((r) => (
                <tr key={r.frames}>
                  <td>{r.frames.toLocaleString("en-US")}</td>
                  <td>{r.everyMs.toFixed(2)}</td>
                  <td>{r.shortMs.toFixed(2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>

        <section className="an-card">
          <h2>Formulas against the simulation</h2>
          <div className="pacing-scroll">
            <table className="contract-table pacing-checks">
              <thead>
                <tr>
                  <th>What</th>
                  <th>Formula gives</th>
                  <th>Simulation gives</th>
                  <th>Formula is off by</th>
                </tr>
              </thead>
              <tbody>
                {data.checks.map((c) => (
                  <tr key={c.id} data-check={c.id}>
                    <td>
                      {c.label}
                      <span className="contract-terms">{c.formula}</span>
                      <span className="contract-terms">{c.note}</span>
                    </td>
                    <td className="num">
                      {fmtMs(c.closed)} {c.unit}
                    </td>
                    <td className="num">
                      {fmtMs(c.simulated)} {c.unit}
                    </td>
                    <td>{fmtDifference(c.difference)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      </div>

      <aside className="controls">
        <section className="an-panel">
          <h2>What goes in</h2>
          <table className="contract-table">
            <tbody>
              <tr>
                <td>Render, the twin's standard scene</td>
                <td>{i.renderMs} ms</td>
              </tr>
              <tr>
                <td>Super Resolution (NVIDIA)</td>
                <td>{i.upscaleMs} ms</td>
              </tr>
              <tr>
                <td>Frame generation {i.multiplier}X (NVIDIA)</td>
                <td>{i.generateMs} ms</td>
              </tr>
              <tr>
                <td>Mean interval between rendered frames</td>
                <td>{i.meanMs} ms</td>
              </tr>
              <tr>
                <td>Frames to show a second</td>
                <td>
                  {i.shownPerS} of {i.panelHz}
                </td>
              </tr>
              <tr>
                <td>Panel's minimum interval</td>
                <td>{i.slotMs} ms</td>
              </tr>
              <tr>
                <td>
                  Held back with no wobble ({i.holdBackIntervals} intervals)
                </td>
                <td>{i.holdBackMs.toFixed(2)} ms</td>
              </tr>
              <tr>
                <td>Wobble (estimate)</td>
                <td>{wobble}%</td>
              </tr>
              <tr>
                <td>Predictor weight (estimate)</td>
                <td>{i.alpha}</td>
              </tr>
              <tr>
                <td>Cap (estimate)</td>
                <td>{i.capFps} a second</td>
              </tr>
            </tbody>
          </table>
        </section>
        <section className="an-panel">
          <h2>What is assumed</h2>
          <p className="an-desc">{data.assumptions}</p>
        </section>
        <section className="an-panel">
          <h2>If render times are correlated</h2>
          <table className="contract-table pacing-correlated">
            <thead>
              <tr>
                <th>Correlation with the frame before</th>
                <th>Latency, ms</th>
                <th>Judder, ms</th>
              </tr>
            </thead>
            <tbody>
              {data.correlated.map((p) => (
                <tr key={p.cv}>
                  <td>{p.cv === 0 ? "none (the table)" : p.cv}</td>
                  <td>{p.latencyMs.toFixed(2)}</td>
                  <td>{p.judderMs.toFixed(2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mini">
            Plan 5% short, {wobble}% wobble, variable refresh. Estimates.
          </p>
        </section>
        <section className="an-panel">
          <h2>Sources for the three times</h2>
          <ul className="pacing-sources">
            {data.sources.map((s) => (
              <li key={s.url}>
                <a href={s.url} target="_blank" rel="noreferrer">
                  {s.label}
                </a>
              </li>
            ))}
          </ul>
        </section>
      </aside>
    </>
  );
}

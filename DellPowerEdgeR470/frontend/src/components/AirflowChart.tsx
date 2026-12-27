import type { AirflowCurve } from "../types";

// The illustrative drawing: one fan curve, two chassis curves. Normalised
// units, fitted so the crossings carry Dell's 250 W and 225 W notes. It
// explains the shape; it decides no verdict.
export function AirflowChart({ curves }: { curves: AirflowCurve[] }) {
  if (curves.length === 0) return null;
  const W = 320;
  const H = 180;
  const pad = 30;
  const x = (q: number) => pad + q * (W - pad - 10);
  const y = (dp: number) => H - pad - Math.min(dp, 1.2) / 1.2 * (H - pad - 10);
  const fan = curves[0].points.map((p) => `${x(p.q)},${y(p.fanDp)}`).join(" ");
  const colours = ["var(--accent, #4fa3ff)", "var(--warn, #f0a030)"];
  return (
    <section className="an-card rule-airflow">
      <h2>Why the front matters (illustrative)</h2>
      <svg viewBox={`0 0 ${W} ${H}`} width="100%" role="img" aria-label="Fan curve crossing two chassis curves">
        <line x1={pad} y1={H - pad} x2={W - 10} y2={H - pad} stroke="currentColor" strokeOpacity={0.4} />
        <line x1={pad} y1={10} x2={pad} y2={H - pad} stroke="currentColor" strokeOpacity={0.4} />
        <text x={W - 10} y={H - 10} textAnchor="end" fontSize={10} fill="currentColor">airflow</text>
        <text x={4} y={16} fontSize={10} fill="currentColor">pressure</text>
        <polyline points={fan} fill="none" stroke="currentColor" strokeWidth={2} />
        {curves.map((c, i) => (
          <g key={c.cage}>
            <polyline
              points={c.points.map((p) => `${x(p.q)},${y(p.systemDp)}`).join(" ")}
              fill="none"
              stroke={colours[i % 2]}
              strokeWidth={2}
              strokeDasharray={i ? "5 3" : undefined}
            />
            <circle cx={x(c.crossingQ)} cy={y(1 - c.crossingQ)} r={4} fill={colours[i % 2]} />
          </g>
        ))}
      </svg>
      <ul className="mini rule-airflow-legend">
        {curves.map((c, i) => (
          <li key={c.cage}>
            {c.label} ({i ? "dashed" : "solid"}): the fan meets the chassis at {c.crossingQ.toFixed(2)} of full airflow, which the fit
            maps to {c.allowedW.toFixed(0)} W
          </li>
        ))}
      </ul>
      <p className="mini">
        The plain line is the standard fan; the coloured lines are two front cages. A denser front
        resists more, so the fan pushes less air and the processor may use fewer
        watts. Fitted to Dell&apos;s two notes, not measured; the verdicts above
        come from Dell&apos;s tables, never from this drawing.
      </p>
    </section>
  );
}

import { useEffect, useState } from "react";
import { fetchLcSettle } from "../api";
import { useLevel } from "../level";
import { TRANSITION_LABELS, barWidth, frameReading, rowsInStep, runSummary, scaleMax } from "../lcSettle";
import type { FramesState, LcSettleModel, LcSettlePolicy, LcSettleTransition } from "../types";

// The smear strip again, with the pixel's settle time added (DCI-313). One
// bar pair per frame of the step on screen: lit time only (faint) and lit
// plus settle. Every figure is the backend's (app/lcsettle.py).

const ROW = 2.6;
const LEFT = 9;
const WIDTH = 72;

export function SettleStrip({ state, scenario }: { state: FramesState; scenario: string }) {
  const [model, setModel] = useState<LcSettleModel | null>(null);
  const [transition, setTransition] = useState<LcSettleTransition>("0-63");
  const [policy, setPolicy] = useState<LcSettlePolicy>("off");
  const level = useLevel();

  useEffect(() => {
    let stale = false;
    fetchLcSettle(scenario, transition)
      .then((m) => !stale && setModel(m))
      .catch(() => !stale && setModel(null)); // no strip; the trace still plays
    return () => {
      stale = true;
    };
  }, [level, scenario, transition]);

  const run = model?.policies.find((p) => p.policy === policy);
  if (!model || !run) return null;
  const rows = rowsInStep(run, state.frames.map((f) => f.index));
  const max = scaleMax(model);
  const slowest = rows.reduce<(typeof rows)[number] | null>(
    (a, b) => (a && a.pixelSettleMs >= b.pixelSettleMs ? a : b),
    null,
  );

  return (
    <section className="settle-strip">
      <h2>{model.title}</h2>
      <div className="od-inputs">
        <label>
          Grey step
          <select
            value={transition}
            onChange={(e) => setTransition(e.target.value as LcSettleTransition)}
          >
            {model.transitions.map((t) => (
              <option key={t} value={t}>
                {TRANSITION_LABELS[t] ?? t}
              </option>
            ))}
          </select>
        </label>
        <label>
          Overdrive
          <select value={policy} onChange={(e) => setPolicy(e.target.value as LcSettlePolicy)}>
            {model.policies.map((p) => (
              <option key={p.policy} value={p.policy}>
                {p.label}
              </option>
            ))}
          </select>
        </label>
      </div>
      {rows.length === 0 ? (
        <p className="mini">No frames in this step are followed by another scan.</p>
      ) : (
        <>
          {slowest && <p className="settle-reading">{frameReading(slowest)}</p>}
          <svg
            className="settle-bars"
            viewBox={`0 0 100 ${rows.length * ROW + 1}`}
            role="img"
            aria-label={`Smear per frame at ${model.speedPxPerS} px/s with the pixel's settle time added: ${rows
              .map(
                (f) =>
                  `frame ${f.index + 1}, ${f.blurPx} px lit only, ${f.blurWithSettlePx} px with settle, settles in ${f.pixelSettleMs} ms`,
              )
              .join("; ")}.`}
          >
            {rows.map((f, i) => (
              <g key={f.index} transform={`translate(0, ${i * ROW})`}>
                <text x={0} y={1.8} fontSize={1.7} fill="var(--dell-muted)">
                  {f.holdMs.toFixed(1)} ms
                </text>
                <rect
                  x={LEFT}
                  y={0.3}
                  width={barWidth(f.blurWithSettlePx, max, WIDTH)}
                  height={1.9}
                  fill="var(--dell-blue)"
                  opacity={0.25}
                />
                <rect
                  x={LEFT}
                  y={0.3}
                  width={barWidth(f.blurPx, max, WIDTH)}
                  height={1.9}
                  fill="var(--dell-blue)"
                />
                <text
                  x={LEFT + barWidth(f.blurWithSettlePx, max, WIDTH) + 0.8}
                  y={1.8}
                  fontSize={1.7}
                  fill="var(--dell-text)"
                >
                  {f.blurWithSettlePx.toFixed(0)} px
                  {f.overshootOfWhite >= 0.05 ? `, +${f.overshootOfWhite.toFixed(0)}% of white` : ""}
                </text>
              </g>
            ))}
          </svg>
          <p className="mini">
            Solid bar: smear while the frame is lit. Faint bar: lit time plus the time the
            pixel takes to settle, at {model.speedPxPerS} px/s. {runSummary(model)}.
          </p>
        </>
      )}
      <p className="mini">
        {model.note} {model.limits}
      </p>
    </section>
  );
}

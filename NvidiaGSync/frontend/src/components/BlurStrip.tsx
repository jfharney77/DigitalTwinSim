import { useEffect, useState } from "react";
import { fetchBlur } from "../api";
import { useLevel } from "../level";
import type { BlurModel, FramesState } from "../types";

// One bar per frame of the step on screen, as long as its smear in pixels,
// with the same frame held (no strobe) drawn faint behind it. The pixel
// figures are the backend's (app/blur.py); nothing is recomputed here.

export function BlurStrip({
  state,
  trace,
}: {
  state: FramesState;
  trace: FramesState[];
}) {
  const [model, setModel] = useState<BlurModel | null>(null);
  const level = useLevel();
  useEffect(() => {
    fetchBlur()
      .then(setModel)
      .catch(() => setModel(null)); // no strip; the trace still plays
  }, [level]);
  if (!model) return null;

  // One scale for the whole trace, so steps compare.
  const max = Math.max(1, ...trace.flatMap((s) => s.frames.map((f) => f.heldBlurPx)));
  const ROW = 2.6;
  const LEFT = 9;
  const WIDTH = 78;
  return (
    <section className="blur-strip">
      <h2>{model.title}</h2>
      {state.frames.length === 0 ? (
        <p className="mini">No frames in this step.</p>
      ) : (
        <>
          <p className="blur-mean">
            Mean this step at {model.speedPxPerS} px/s (illustrative):{" "}
            <strong>{Number(state.blurPx.toFixed(2))} px</strong> as shown,{" "}
            {Number(state.heldBlurPx.toFixed(2))} px if held.
          </p>
          <svg
            viewBox={`0 0 100 ${state.frames.length * ROW + 1}`}
            role="img"
            aria-label={`Smear per frame in pixels: ${state.frames
              .map((f) => `${f.blurPx} shown, ${f.heldBlurPx} held`)
              .join("; ")}.`}
          >
            {state.frames.map((f, i) => (
              <g key={f.index} transform={`translate(0, ${i * ROW})`}>
                <text x={0} y={1.8} fontSize={1.7} fill="var(--dell-muted)">
                  {Math.round(72000 / f.variableIntervalTicks)} fps
                </text>
                <rect
                  x={LEFT}
                  y={0.3}
                  width={(f.heldBlurPx / max) * WIDTH}
                  height={1.9}
                  fill="#0672cb"
                  opacity={0.22}
                />
                <rect
                  x={LEFT}
                  y={0.3}
                  width={(f.blurPx / max) * WIDTH}
                  height={1.9}
                  fill="#0672cb"
                />
                <text
                  x={LEFT + (f.heldBlurPx / max) * WIDTH + 0.8}
                  y={1.8}
                  fontSize={1.7}
                  fill="var(--dell-text)"
                >
                  {f.blurPx.toFixed(1)} px
                </text>
              </g>
            ))}
          </svg>
        </>
      )}
      <p className="mini">
        {model.formula}. {model.note} {model.limits}
      </p>
    </section>
  );
}

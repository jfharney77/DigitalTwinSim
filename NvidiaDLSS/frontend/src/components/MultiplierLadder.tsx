import { useEffect, useState } from "react";
import type { LadderTable, PixelState } from "../types";

// Every frame generation setting on one scene. Every number is the backend
// engine's; this component only picks the scene and marks the step's row.
export function MultiplierLadder({
  table,
  state,
}: {
  table: LadderTable;
  state: PixelState | null;
}) {
  // The scene of the step on screen, found by its native frame rate.
  const stepScene =
    table.scenes.find((s) => s.nativeFps === state?.cfNativeFps)?.scene ?? null;
  // The table follows the trace until the reader picks a scene.
  const [picked, setPicked] = useState<string | null>(null);
  useEffect(() => setPicked(null), [stepScene]);
  const shownId = picked ?? stepScene ?? "standard";
  const shown = table.scenes.find((s) => s.scene === shownId) ?? table.scenes[0];

  // The step's setting, when it is one of the ladder's: Performance mode with
  // Super Resolution on.
  const current =
    state && shown.scene === stepScene && state.upscaling && state.renderWidthPx === 1920
      ? state.generating
        ? state.frameMultiplier
        : 1
      : null;
  const currentRow = shown.rows.find((r) => r.multiplier === current);

  return (
    <section className="ladder">
      <h2>{table.title}</h2>
      <div className="ladder-scenes" role="group" aria-label="Scene render time">
        {table.scenes.map((s) => (
          <button
            key={s.scene}
            aria-pressed={s.scene === shown.scene}
            onClick={() => setPicked(s.scene)}
          >
            {s.renderMs} ms scene
          </button>
        ))}
      </div>
      <table className="contract-table">
        <thead>
          <tr>
            <th>Frame generation</th>
            <th>Input reads a second</th>
            <th>Frames shown a second</th>
            <th>Added wait</th>
            <th>Against the row above</th>
          </tr>
        </thead>
        <tbody>
          {shown.rows.map((r) => (
            <tr
              key={r.multiplier}
              className={r.multiplier === current ? "ladder-current" : undefined}
              aria-current={r.multiplier === current ? "step" : undefined}
            >
              <td>
                {r.multiplier === 1 ? "Off" : `${r.multiplier}X`}
                {r.multiplier === current && " (this step)"}
                {r.costEstimated && (
                  <span className="contract-terms">model time estimated</span>
                )}
              </td>
              <td>
                {r.renderedFps}
                {r.panelLimited && (
                  <span className="contract-terms">
                    panel limit; {r.cardFps} with no limit
                  </span>
                )}
              </td>
              <td>{r.framesShown}</td>
              <td>{r.addedWaitMs === 0 ? "none" : `${r.addedWaitMs.toFixed(2)} ms`}</td>
              <td>
                {r.multiplier === 1
                  ? ""
                  : `${r.framesAdded} more shown, ${r.readsLost} fewer ${
                      r.readsLost === 1 ? "read" : "reads"
                    }`}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {currentRow && state && currentRow.renderedFps !== state.renderedFrames && (
        <p className="mini">
          This step draws {state.renderedFrames} rendered frames; the card could
          render {currentRow.renderedFps} at this setting.
        </p>
      )}
      <p>{shown.note}</p>
      <p className="mini">{table.basis}</p>
    </section>
  );
}

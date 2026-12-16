import type { PowerOnState } from "../types";
import { gridLoss, gridLossSentence, headroomText, watts } from "../gridBars";

// The grid-loss test (DCI-241): what is left of the GPU zone when a whole
// grid goes, as two bars against one load line. It sits under the map, not
// inside it, so panning or zooming the map never hides it.

// Narrow on purpose: the same drawing has to read in the tour's side panel.
const W = 48;
const H = 20.5;
const X0 = 2;
const SPAN = 44;
const FULL_W = 9600; // three supplies at 3,200 W: the longest bar there is
const ROW_Y = [4, 12]; // top of each bar; its text sits above
const BAR_H = 3.5;
const SHORT = "#ff8a80";
const INK = "#c9d4e3";

const xAt = (w: number) => X0 + (w / FULL_W) * SPAN;

export function GridLossStrip({ state }: { state: PowerOnState }) {
  const loss = gridLoss(state);
  const loadX = xAt(loss.loadW);
  const derated = state.deratingPerPsuWatts > 0;
  return (
    <figure className={`grid-loss grid-loss-${loss.verdict}`}>
      <figcaption>If a whole grid is lost (nameplate budget)</figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={gridLossSentence(loss)}>
        <defs>
          <pattern id="grid-loss-gap" width="1.2" height="1.2" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <line x1="0" y1="0" x2="0" y2="1.2" stroke={loss.verdict === "short" ? SHORT : INK} strokeWidth="0.5" />
          </pattern>
        </defs>
        <rect width={W} height={H} rx={1.5} fill="#0d1420" />
        {loss.bars.map((b, i) => {
          const y = ROW_Y[i];
          const end = xAt(b.leftW);
          const left = b.lost === "A" ? "B" : "A";
          return (
            <g key={b.lost}>
              <text x={X0} y={y - 1} fill={INK} fontSize={1.9}>
                Lose grid {b.lost}: {watts(b.leftW)} left
              </text>
              {b.guarantee && (
                <text
                  x={W - 2}
                  y={y - 1}
                  textAnchor="end"
                  fill={b.headroomW < 0 ? SHORT : INK}
                  fontSize={1.9}
                >
                  {headroomText(b.headroomW)}
                </text>
              )}
              <rect
                x={X0}
                y={y}
                width={end - X0}
                height={BAR_H}
                fill="#31445c"
                stroke={INK}
                strokeWidth={0.25}
                strokeDasharray={left === "B" ? "0.9 0.6" : undefined}
              />
              {b.guarantee && (
                <rect
                  className="grid-loss-gap"
                  x={Math.min(end, loadX)}
                  y={y}
                  width={Math.abs(end - loadX)}
                  height={BAR_H}
                  fill="url(#grid-loss-gap)"
                />
              )}
              <line x1={loadX} x2={loadX} y1={y - 0.5} y2={y + BAR_H + 0.5} stroke="#ffffff" strokeWidth={0.4} />
            </g>
          );
        })}
        <text x={loadX} y={18.6} textAnchor={loadX > W / 2 ? "end" : "middle"} fill="#ffffff" fontSize={1.9}>
          GPU zone load {watts(loss.loadW)}
        </text>
      </svg>
      <p className="mini">
        The shorter bar is the guarantee. Carrying this load takes{" "}
        {state.gpuZonePsusNeeded} supplies. Grid A is outlined solid and grid B
        dashed; which bay sits on which grid is illustrative.
        {derated &&
          ` The hatched top of each supply bar is the ${watts(state.deratingPerPsuWatts)} lost at ${state.lineVolts} V.`}
        {!state.powered &&
          " The server is off at this step, so these are ratings, not power being delivered."}
      </p>
    </figure>
  );
}

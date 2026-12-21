// The two ledgers of the current step on one watt axis: the build being
// weighed at its listed watts, and what the machine is drawing now, both
// against the supply's rating. Every number is a trace field; the geometry
// is src/paper.ts.
import { FAMILY_COLOURS } from "@twinsim/twin-ui";
import type { BudgetState } from "../types";
import { restRoom, scale, verdict, wattBar } from "../paper";

const W = 640;
const PAD = 4;
const BAR_H = 16;
const n = (v: number) => v.toLocaleString("en-US");

export const PART_COLOURS = {
  cpu: FAMILY_COLOURS.compute.stroke,
  gpu: FAMILY_COLOURS.compute.base,
  rest: FAMILY_COLOURS.other.stroke,
} as const;

export function PaperSum({ state }: { state: BudgetState | null }) {
  if (!state) return null;
  const rating = state.psuRatingWatts;
  const parts = {
    cpu: state.paperCpuWatts,
    gpu: state.paperGpuWatts,
    rest: state.paperRestWatts,
  };
  const paper = wattBar(parts, rating, W, PAD);
  const running = wattBar(
    { cpu: state.cpuWatts, gpu: state.gpuWatts, rest: state.restWatts },
    rating,
    W,
    PAD,
  );
  const x = scale(W, PAD);
  const result = verdict(state.paperDcWatts, rating);
  const listed = state.paperListed ? "listed by Dell" : "not on Dell's list";
  const room = restRoom(parts, rating);
  const summary =
    `On paper, ${state.paperLabel}: ${n(state.paperDcWatts)} W against the ` +
    `${n(rating)} W supply, ${result}, ${listed}. Running now: ${n(state.dcWatts)} W.`;
  // The verdict sits right of the bar and the line, or inside the spare gap
  // when the line is too near the right edge for it.
  const afterX = Math.max(paper.peakX, paper.limitX) + 6;
  const verdictX = paper.spare ? paper.peakX + 6 : afterX;

  return (
    <div className="paper-sum" data-listed={state.paperListed}>
      <svg viewBox={`0 0 ${W} 104`} width="100%" role="img" aria-label={summary}>
        <defs>
          <pattern id="paper-over" width={4} height={4} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <rect width={4} height={4} className="fit-over-ground" />
            <rect width={1.8} height={4} className="fit-over-line" />
          </pattern>
        </defs>
        <text x={PAD} y={12} fontSize={12} className="fit-text">
          On paper: {state.paperLabel}
        </text>
        <text x={W - PAD} y={12} fontSize={12} textAnchor="end" fontWeight={600} className="fit-text paper-total">
          {n(state.paperDcWatts)} W
        </text>
        {paper.segments.map((s) => (
          <rect key={s.key} data-part={s.key} x={s.x} y={20} width={s.width} height={BAR_H} fill={PART_COLOURS[s.key]} />
        ))}
        {paper.spare && (
          <rect className="fit-spare" x={paper.spare.x} y={20.5} width={paper.spare.width} height={BAR_H - 1} />
        )}
        {paper.over && (
          <rect className="fit-over paper-over" x={paper.over.x} y={20} width={paper.over.width} height={BAR_H} fill="url(#paper-over)" />
        )}
        <text x={verdictX} y={32} fontSize={12} className={paper.over ? "fit-over-text paper-verdict" : "fit-text paper-verdict"}>
          {result}
        </text>

        <text x={PAD} y={56} fontSize={12} className="fit-text">
          Running now
        </text>
        <text x={W - PAD} y={56} fontSize={12} textAnchor="end" className="fit-text paper-running">
          {n(state.dcWatts)} W
        </text>
        {running.segments.map((s) => (
          <rect key={s.key} x={s.x} y={62} width={s.width} height={10} fill={PART_COLOURS[s.key]} />
        ))}
        {running.spare && (
          <rect className="fit-spare" x={running.spare.x} y={62.5} width={running.spare.width} height={9} />
        )}

        <line className="fit-limit paper-limit" x1={paper.limitX} x2={paper.limitX} y1={16} y2={78} />
        {[0, 500, 1000, 1500].map((t) => (
          <g key={t}>
            <line className="fit-tick" x1={x(t)} x2={x(t)} y1={80} y2={84} />
            <text x={x(t)} y={97} fontSize={11} textAnchor={t === 0 ? "start" : "middle"} className="fit-text">
              {t === rating ? `${n(t)} W supply` : `${n(t)} W`}
            </text>
          </g>
        ))}
      </svg>
      <p className="mini paper-note">
        {state.paperListed ? "Dell lists this build." : "Dell's graphics list has no such option."}{" "}
        The {state.paperRestWatts} W for memory, drives, board and fans is this
        twin's estimate. Without it the processor and cards are{" "}
        {n(parts.cpu + parts.gpu)} W, which leaves {n(room)} W of the supply
        for everything else.
      </p>
    </div>
  );
}

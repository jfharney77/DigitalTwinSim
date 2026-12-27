import { executionTitle, laneSummary, layoutStrip, type ExecutionRecord, type Lane } from "../executions";

// Every GPU execution on one clock (DCI-281): dynamic batching above,
// batching off below. Width is run time, height is batch size, and the line
// above a block is how long its oldest request waited.

export interface Executions {
  batches: ExecutionRecord[];
  singleBatches: ExecutionRecord[];
  maxBatchSize: number;
  elapsedUs: number;
}

type Style = { fill: string; stroke: string; text: string };

const LANE_H = 6;
const HEADROOM = 2;
const LANE_TOP: Record<Lane, number> = { dynamic: 3.5, single: 16 };
export const STRIP_H = 31;

const TEXT = "#a9b7ca";
const REASONS = [
  { reason: "delay", label: "delay ran out", dash: "0.35 0.3", stroke: true },
  { reason: "full", label: "batch full", dash: undefined, stroke: true },
  { reason: "instance-free", label: "instance came free", dash: undefined, stroke: false },
];

export function ExecutionsStrip({
  batches,
  singleBatches,
  maxBatchSize,
  elapsedUs,
  x,
  y,
  width,
  dynamicStyle,
  singleStyle,
}: Executions & { x: number; y: number; width: number; dynamicStyle: Style; singleStyle: Style }) {
  const layout = layoutStrip(batches, singleBatches, width, LANE_H, HEADROOM, maxBatchSize);
  const styles: Record<Lane, Style> = { dynamic: dynamicStyle, single: singleStyle };
  const floor = (lane: Lane) => LANE_TOP[lane] + HEADROOM + LANE_H;
  const cx = layout.cursorX(elapsedUs);
  const bottom = floor("single");
  return (
    <g
      className="executions-strip"
      transform={`translate(${x} ${y})`}
      role="group"
      aria-label={`GPU executions on one clock. Dynamic batching: ${laneSummary(batches)}. Batching off: ${laneSummary(singleBatches)}.`}
    >
      <rect x={-2} y={0} width={width + 4} height={STRIP_H - 0.5} rx={1.5} fill="#0d1420" stroke="#1f2935" strokeWidth={0.4} />
      <text x={0} y={2.6} fill={TEXT} fontSize={1.7}>Dynamic batching: {laneSummary(batches)}</text>
      <text x={0} y={15.2} fill={TEXT} fontSize={1.7}>Batching off: {laneSummary(singleBatches)}</text>
      {layout.blocks.map((b) => {
        const style = styles[b.lane];
        const done = b.record.dispatchUs <= elapsedUs;
        const top = floor(b.lane) - b.h;
        const why = b.lane === "dynamic" ? REASONS.find((r) => r.reason === b.reason) : undefined;
        // A block still to come has to show somehow, so it always keeps a
        // faint outline; the reason outline is drawn once it has run.
        const outlined = !done || (why?.stroke ?? true);
        return (
          <g key={`${b.lane}-${b.id}`} className="exec-block" data-lane={b.lane} data-id={b.id} data-done={done}>
            <title>{executionTitle(b.lane, b.record)}</title>
            {b.record.oldestWaitUs > 0 && (
              <line
                x1={b.tailX}
                x2={b.x}
                y1={top - b.tailRise}
                y2={top - b.tailRise}
                stroke={style.text}
                strokeWidth={0.14}
                opacity={done ? 0.9 : 0.3}
              />
            )}
            <rect
              x={b.x}
              y={top}
              width={b.w}
              height={b.h}
              fill={done ? style.stroke : "transparent"}
              stroke={outlined ? style.text : "none"}
              strokeWidth={done ? 0.16 : 0.08}
              strokeDasharray={done ? (b.lane === "single" ? "0.35 0.3" : why?.dash) : undefined}
            />
          </g>
        );
      })}
      <rect className="exec-cursor" x={cx - 0.1} y={3.2} width={0.2} height={bottom - 2.6} fill="#e6edf6" />
      <text x={0} y={bottom + 2.4} fill={TEXT} fontSize={1.5}>0 ms</text>
      <text x={width} y={bottom + 2.4} textAnchor="end" fill={TEXT} fontSize={1.5}>{(layout.endUs / 1000).toFixed(0)} ms</text>
      {REASONS.map((r, i) => (
        <g key={r.reason} transform={`translate(${39 + i * 19} ${bottom + 3.6})`}>
          <rect width={1.8} height={1.6} fill={dynamicStyle.stroke} stroke={r.stroke ? dynamicStyle.text : "none"} strokeWidth={0.16} strokeDasharray={r.dash} />
          <text x={2.5} y={1.4} fill={TEXT} fontSize={1.5}>{r.label}</text>
        </g>
      ))}
      <text x={0} y={bottom + 5} fill={TEXT} fontSize={1.5}>Line above a block: oldest wait</text>
    </g>
  );
}

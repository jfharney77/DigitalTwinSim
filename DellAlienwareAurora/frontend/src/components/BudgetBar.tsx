import { budgetBar, type BudgetTerms, type SegmentId } from "../charts";

// The supply's rating as one bar: what the processor's rail, the card and
// everything else take, and what is left. The scale runs to 700 W so
// NVIDIA's figure and a build over the rating both fit.

const BOX = { x: 12, y: 34, w: 616, h: 34 };

const NAME: Record<SegmentId, string> = {
  cpu: "processor",
  vrm: "its regulators' loss (estimate)",
  gpu: "graphics card",
  rest: "everything else (estimate)",
  headroom: "unspent",
  over: "over the rating",
};

export function BudgetBar({
  terms,
  ratedW,
  nvidiaW,
  title,
  compact = false,
  labels = true,
}: {
  terms: BudgetTerms;
  ratedW: number;
  nvidiaW: number;
  title: string;
  // The small form used in the builds table: no legend row.
  compact?: boolean;
  // False in a narrow column, where the labels would be too small to read;
  // the caller prints the numbers beside the bar.
  labels?: boolean;
}) {
  const bar = budgetBar(terms, ratedW, nvidiaW, BOX);
  const id = `bar-${title.replace(/[^a-z0-9]+/gi, "-").toLowerCase()}`;
  const spent = bar.segments.filter((s) => s.id !== "headroom" && s.id !== "over");
  const words = spent.map((s) => `${NAME[s.id]} ${s.watts} watts`).join(", ");
  const verdict =
    bar.headroomWatts >= 0
      ? `${bar.headroomWatts} watts of the ${ratedW} are unspent.`
      : `That is ${-bar.headroomWatts} watts more than the ${ratedW} watt supply delivers.`;
  // Legend entries under the bar, left to right, in the bar's own order.
  const legend = bar.segments.map((s) => ({ ...s, text: `${NAME[s.id]} ${s.watts} W` }));
  return (
    <svg
      viewBox={labels ? `0 0 640 ${compact ? 78 : 112}` : "0 22 640 58"}
      role="img"
      aria-labelledby={`${id}-t ${id}-d`}
      className="chart budget-bar"
      data-load={bar.dcLoadWatts}
    >
      <title id={`${id}-t`}>{title}</title>
      <desc id={`${id}-d`}>
        A bar on a scale from 0 to 700 watts. {words ? `${words}: ${bar.dcLoadWatts} watts in all. ` : "Nothing is drawn. "}
        {verdict} A solid mark stands at the supply's {ratedW} watts and a dashed mark at the{" "}
        {nvidiaW} watts NVIDIA asks for with this card.
      </desc>
      <rect className="bar-track" x={BOX.x} y={BOX.y} width={BOX.w} height={BOX.h} />
      {bar.segments.map((s) => (
        <rect key={s.id} className={`bar-seg bar-${s.id}`} data-seg={s.id} x={s.x} y={BOX.y} width={s.w} height={BOX.h} />
      ))}
      <line className="bar-rated" x1={bar.ratedX} x2={bar.ratedX} y1={BOX.y - 8} y2={BOX.y + BOX.h + 8} />
      {labels && (
      <text className="chart-label" x={bar.ratedX - 4} y={BOX.y - 12} textAnchor="end">
          {ratedW} W supply
        </text>
      )}
      <line className="bar-nvidia" x1={bar.nvidiaX} x2={bar.nvidiaX} y1={BOX.y - 8} y2={BOX.y + BOX.h + 8} />
      {labels && (
        <>
          <text className="chart-label" x={bar.nvidiaX + 4} y={BOX.y - 12} textAnchor={bar.nvidiaX > 560 ? "end" : "start"}>
            NVIDIA asks {nvidiaW} W
          </text>
          <text className="chart-label bar-total" x={BOX.x} y={BOX.y - 12}>
            {bar.dcLoadWatts} W drawn
            {bar.headroomWatts >= 0 ? `, ${bar.headroomWatts} W unspent` : `, ${-bar.headroomWatts} W over`}
          </text>
        </>
      )}
      {!compact &&
        legend.map((s, i) => (
          <g key={s.id} transform={`translate(${BOX.x + (i % 3) * 208} ${BOX.y + BOX.h + 22 + Math.floor(i / 3) * 16})`}>
            <rect className={`bar-seg bar-${s.id}`} x={0} y={-9} width={10} height={10} />
            <text className="chart-tick" x={15} y={0}>
              {s.text}
            </text>
          </g>
        ))}
    </svg>
  );
}

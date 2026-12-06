import type { PipelineInfo } from "../types";

// DCI-040: the pipeline's schedule as two rows (die 0, die 1) of blocks on the
// event schedule's own clock, one step: F = layer-1 forward, B = layer-1
// backward, S = layer 2 forward and backward, U = the SGD update. The block
// holding the cursor is outlined. Every number comes from summary.pipeline.

const LABEL: Record<string, string> = { F0: "F", B0: "B", S1: "S", U: "U" };

export function PipelineStrip({
  p,
  cursor,
}: {
  p: PipelineInfo;
  cursor: number;
}) {
  const W = 320;
  const rowH = 22;
  const H = 2 * rowH + 26;
  const step0 = p.timeline.filter((o) => o.step === 0);
  const span = Math.max(1, ...step0.map((o) => o.end));
  const GUT = 30; // room for the die labels
  const x = (t: number) => GUT + (t / span) * (W - GUT);
  const blocks = step0.filter((o) => o.die !== null && o.op !== "fwd" && o.op !== "bwd");
  const current = p.timeline.find(
    (o) => cursor >= o.firstState && cursor <= o.lastState,
  );
  const pct = Math.round(p.bubbleFraction * 100);
  return (
    <figure className="pipe-strip">
      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`Pipeline schedule, ${p.schedule === "gpipe" ? "GPipe" : "1F1B"}, ${p.microbatches} microbatches: ${p.makespanCycles} cycles against ${p.oneDieCycles} on one die, speedup ${p.speedup.toFixed(2)}, the dies idle ${pct}% of the time.`}
      >
        {[0, 1].map((d) => (
          <text key={d} x={2} y={d * rowH + 14} className="pp-label">
            die {d}
          </text>
        ))}
        {blocks.map((o, i) => {
          const on =
            current &&
            current.op === o.op &&
            current.microbatch === o.microbatch &&
            current.die === o.die;
          const w = Math.max(1, x(o.end) - x(o.start));
          return (
            <g key={i} data-op={o.op} data-mb={o.microbatch ?? ""}>
              <rect
                className={`pp-block ${o.op}${on ? " now" : ""}`}
                x={x(o.start)}
                y={(o.die ?? 0) * rowH + 2}
                width={w}
                height={rowH - 4}
              />
              {w > 14 && (
                <text
                  className={`pp-text ${o.op}`}
                  x={x(o.start) + w / 2}
                  y={(o.die ?? 0) * rowH + 15}
                  textAnchor="middle"
                >
                  {LABEL[o.op]}
                  {o.microbatch !== null ? o.microbatch + 1 : ""}
                </text>
              )}
            </g>
          );
        })}
        <text x={GUT} y={H - 4} className="pp-label">0</text>
        <text x={W} y={H - 4} className="pp-label" textAnchor="end">
          {span} cycles (one step)
        </text>
      </svg>
      <figcaption className="mini">
        F is layer 1 forward, S layer 2 forward and backward, B layer 1 backward,
        U the weight update. The animation plays the two dies' work one state at
        a time; this strip and the counters use the schedule, where the dies run
        at once.
      </figcaption>
    </figure>
  );
}

import { describe, pipe } from "../hopPipe";
import type { PathPlan } from "../types";

// The path as a pipe (DCI-359): five hops, each as thick as its ceiling, and
// the flow through all of them as thick as the thinnest. A PCIe hop that
// binds is drawn thinner than the wire. It is drawn here, in the panel, and
// not on the map above: the map plays the trace, which assumes Gen6 links,
// and this is the panel's what-if.

const X0 = 2;
const WIDTH = 96;
const MID = 8.4;
const MAX_T = 6;

export function HopPipe({ plan }: { plan: PathPlan }) {
  const p = pipe(plan.hops, WIDTH, MAX_T);
  if (p.segments.length === 0) return null;
  return (
    <figure className="hop-pipe">
      <svg
        viewBox="0 0 100 20.5"
        role="img"
        aria-label={describe(plan.hops, plan.lineRateUsedPercent)}
      >
        {p.segments.map((s) => {
          const cx = X0 + s.x + s.w / 2;
          return (
            <g key={s.id} className={s.limiting ? "hp-hop hp-limiting" : "hp-hop"}>
              <rect
                className="hp-ceiling"
                x={X0 + s.x + 0.15}
                y={MID - s.thickness / 2}
                width={s.w - 0.3}
                height={s.thickness}
                rx={0.4}
              />
              <rect
                className="hp-flow"
                x={X0 + s.x + 0.15}
                y={MID - s.flow / 2}
                width={s.w - 0.3}
                height={s.flow}
              />
              <text className="hp-role" x={cx} y={3.4} textAnchor="middle">
                {s.role}
              </text>
              <text className="hp-link" x={cx} y={14.6} textAnchor="middle">
                {s.link}
              </text>
              <text className="hp-rate" x={cx} y={16.9} textAnchor="middle">
                {s.id === "port" ? "the wire" : `${s.gbps} Gb/s`}
                {s.limiting ? ", slowest" : ""}
              </text>
            </g>
          );
        })}
        <text className="hp-server" x={X0 + 16} y={19.6} textAnchor="middle">
          Server A
        </text>
        <text className="hp-server" x={X0 + 80} y={19.6} textAnchor="middle">
          Server B
        </text>
      </svg>
      <figcaption className="mini">
        Outline: what each hop could carry. Fill: what gets through,{" "}
        {plan.pathGbps} Gb/s. Thickness is to scale ({p.fullGbps} Gb/s at
        full); length is not. Ceilings, not measurements.
      </figcaption>
    </figure>
  );
}

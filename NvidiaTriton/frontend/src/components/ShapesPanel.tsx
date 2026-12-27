import { useEffect, useState } from "react";
import { fetchShapes } from "../api";
import { useLevel } from "../level";
import type { ShapeRow, ShapesResponse } from "../types";
import "../shapes.css";

// Inputs of different shapes (TI-076). The backend runs the engine's
// scheduler over each mix; this panel draws the answer and computes nothing
// of its own beyond the layout.

const n = (x: number) => x.toLocaleString("en-US");
const ms = (us: number) =>
  `${(us / 1000).toLocaleString("en-US", { maximumFractionDigits: 1 })} ms`;

const CELL = 8; // one request
const GAP = 3; // between executions
const HEIGHT = 32; // the longest input

// One mix's executions in order: a bar per request, its height and colour the
// length the client sent, a gap wherever one execution ends.
function Lane({ row, shapes }: { row: ShapeRow; shapes: number[] }) {
  const longest = shapes[shapes.length - 1];
  // Every lane is drawn to the widest possible one (no batch at all), so the
  // lanes compare.
  const total = row.batches.reduce((a, b) => a + b.lengths.length, 0);
  const width = total * CELL + (total - 1) * GAP;
  let x = 0;
  return (
    <svg
      className="shape-lane tw-viz"
      viewBox={`0 0 ${width} ${HEIGHT}`}
      preserveAspectRatio="none"
      role="img"
      aria-label={`${row.name}: ${total} requests in ${row.executions} executions`}
      data-row={row.id}
    >
      {row.batches.map((b, i) => {
        const start = x;
        x += b.lengths.length * CELL + GAP;
        return (
          <g key={i} className="shape-batch">
            <title>{`execution ${i + 1}: ${b.lengths.join(", ")} tokens`}</title>
            {row.paddedLength && (
              <rect
                className="shape-padding"
                x={start}
                y={0}
                width={b.lengths.length * CELL}
                height={HEIGHT}
              />
            )}
            {b.lengths.map((len, k) => (
              <rect
                key={k}
                x={start + k * CELL}
                y={HEIGHT - (len / longest) * HEIGHT}
                width={CELL - 1}
                height={(len / longest) * HEIGHT}
                style={{ fill: `var(--viz-${shapes.indexOf(len) + 1})` }}
              />
            ))}
          </g>
        );
      })}
    </svg>
  );
}

export function ShapesPanel() {
  const level = useLevel();
  const [data, setData] = useState<ShapesResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let stale = false;
    fetchShapes()
      .then((d) => !stale && setData(d))
      .catch((e) => !stale && setError(String(e)));
    return () => {
      stale = true;
    };
  }, [level]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;

  return (
    <section className="shapes-panel">
      <h3>{data.title}</h3>
      <p>{data.intro}</p>
      <p>{data.rule}</p>
      <div className="shapes-legend tw-viz">
        {data.shapeLengths.map((len, i) => (
          <span key={len}>
            <i style={{ background: `var(--viz-${i + 1})` }} />
            {len} tokens
          </span>
        ))}
        <span>a gap separates executions</span>
      </div>
      {data.rows.map((row) => (
        <div key={row.id} className="shape-row">
          <div className="shape-name">
            <strong>{row.name}</strong> {row.description}
          </div>
          <Lane row={row} shapes={data.shapeLengths} />
        </div>
      ))}
      <div className="shapes-scroll">
        <table className="shapes-table">
          <thead>
            <tr>
              <th scope="col">mix</th>
              <th scope="col">executions</th>
              <th scope="col">mean batch</th>
              <th scope="col">GPU time</th>
              <th scope="col">p99 latency</th>
              <th scope="col">dropped</th>
            </tr>
          </thead>
          <tbody>
            {data.rows.map((row) => (
              <tr key={row.id} data-row={row.id}>
                <th scope="row">
                  {row.name}
                  {row.paddedLength
                    ? ` (×${row.paddingFactor.toFixed(2)} per request)`
                    : ""}
                </th>
                <td>{n(row.executions)}</td>
                <td>{row.meanBatch.toFixed(2)}</td>
                <td>{ms(row.gpuUs)}</td>
                <td>{ms(row.p99Us)}</td>
                <td>{n(row.requestsDropped)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <h4>Three remedies</h4>
      <dl>
        {data.remedies.map((r) => (
          <div key={r.name}>
            <dt>{r.name}</dt>
            <dd>{r.text}</dd>
          </div>
        ))}
      </dl>
      <p className="shapes-note">{data.costNote}</p>
    </section>
  );
}

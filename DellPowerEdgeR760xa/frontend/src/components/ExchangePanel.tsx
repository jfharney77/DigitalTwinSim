import type { ExchangeAlgorithm, ExchangeHop, ExchangeResponse } from "../types";

const W = 440;
// Card box size; twelve cards need smaller ones to leave room for the arrows.
const box = (cards: number) => (cards > 4 ? { w: 46, h: 32 } : { w: 64, h: 36 });

const secs = (s: number) => `${s < 0.1 ? s.toFixed(3) : s.toFixed(2)} s`;
const num = (n: number) => `${Math.round(n * 10) / 10}`;

interface Point {
  x: number;
  y: number;
}

// Two or four cards sit in a square: processor 2's cards on the left,
// processor 1's on the right. Twelve go round a circle in slot order.
function layout(cards: ExchangeResponse["cards"]): { at: Map<number, Point>; height: number } {
  const at = new Map<number, Point>();
  if (cards.length > 4) {
    cards.forEach((c, i) => {
      const a = (2 * Math.PI * i) / cards.length - Math.PI / 2;
      at.set(c.slot, { x: W / 2 + 192 * Math.cos(a), y: 160 + 140 * Math.sin(a) });
    });
    return { at, height: 320 };
  }
  for (const cpu of [2, 1]) {
    cards
      .filter((c) => c.cpu === cpu)
      .forEach((c, i) => {
        // Down the left column, then up the right one, so the ring in slot
        // order runs round the square without crossing itself.
        const row = cpu === 2 || cards.length === 2 ? i : 1 - i;
        at.set(c.slot, { x: cpu === 2 ? 135 : 305, y: 62 + row * 112 });
      });
  }
  // Two cards on different processors make one row.
  const oneRow = new Set([...at.values()].map((p) => p.y)).size === 1;
  return { at, height: oneRow ? 100 : 236 };
}

// Pull a hop's end back to the edge of its card box.
function edge(from: Point, to: Point, size: { w: number; h: number }): Point {
  const dx = to.x - from.x;
  const dy = to.y - from.y;
  const t = Math.min(
    dx === 0 ? Infinity : (size.w / 2 + 2) / Math.abs(dx),
    dy === 0 ? Infinity : (size.h / 2 + 2) / Math.abs(dy),
  );
  return { x: from.x + dx * t, y: from.y + dy * t };
}

function hopLines(h: ExchangeHop): string[] {
  return [
    `${h.link === "bridge" ? "bridge" : "PCIe"}, ${num(h.rateGbPerS)} GB/s`,
    `${num(h.gb)} GB, ${secs(h.seconds)}`,
    ...(h.slowest ? ["slowest"] : []),
  ];
}

function HopLabel({ hop, a, b }: { hop: ExchangeHop; a: Point; b: Point }) {
  const lines = hopLines(hop);
  const vertical = a.x === b.x;
  const left = vertical && a.x < W / 2;
  const x = vertical ? a.x + (left ? -12 : 12) : (a.x + b.x) / 2;
  const mid = (a.y + b.y) / 2;
  // Vertical hops are labelled outside the square, horizontal ones above the
  // top edge or below the bottom one.
  const y = vertical ? mid - (lines.length - 1) * 7 + 4 : a.y < 100 ? a.y - 8 - (lines.length - 1) * 13 : a.y + 18;
  return (
    <text
      className={hop.slowest ? "exchange-label slowest" : "exchange-label"}
      textAnchor={vertical ? (left ? "end" : "start") : "middle"}
    >
      {lines.map((line, i) => (
        <tspan key={line} x={x} y={y + i * 13}>
          {line}
        </tspan>
      ))}
    </text>
  );
}

function Diagram({ data, algorithm }: { data: ExchangeResponse; algorithm: ExchangeAlgorithm }) {
  const { at, height } = layout(data.cards);
  const many = data.cards.length > 4;
  const size = box(data.cards.length);
  const swaps = algorithm.id === "pair-first" || data.cards.length === 2;
  const arrow = `exchange-arrow-${algorithm.id}`;
  const first = algorithm.hops[0];
  const spoken = algorithm.hops
    .map((h) => `slot ${h.fromSlot} to slot ${h.toSlot}: ${hopLines(h).join(", ")}`)
    .join("; ");
  return (
    <figure className="exchange-figure" data-algorithm={algorithm.id}>
      <figcaption>
        {algorithm.label}: <strong>{secs(algorithm.seconds)}</strong>
      </figcaption>
      <svg viewBox={`0 0 ${W} ${height}`} role="img" aria-label={`${algorithm.label}. ${spoken}.`}>
        <defs>
          <marker id={arrow} viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" markerUnits="userSpaceOnUse" orient="auto-start-reverse">
            <path d="M0 0L10 5L0 10z" className="exchange-head" />
          </marker>
        </defs>
        {algorithm.hops.map((h) => {
          const a = at.get(h.fromSlot)!;
          const b = at.get(h.toSlot)!;
          const from = edge(a, b, size);
          const to = edge(b, a, size);
          return (
            <g key={`${h.fromSlot}-${h.toSlot}`}>
              <line
                className={`exchange-hop ${h.link}${h.slowest ? " slowest" : ""}`}
                x1={from.x}
                y1={from.y}
                x2={to.x}
                y2={to.y}
                markerEnd={`url(#${arrow})`}
                markerStart={swaps ? `url(#${arrow})` : undefined}
              />
              {!many && <HopLabel hop={h} a={a} b={b} />}
            </g>
          );
        })}
        {data.cards.map((c) => {
          const p = at.get(c.slot)!;
          return (
            <g key={c.slot}>
              <rect className="exchange-card" x={p.x - size.w / 2} y={p.y - size.h / 2} width={size.w} height={size.h} rx="4" />
              <text className="exchange-label" textAnchor="middle" x={p.x} y={p.y - 2}>
                slot {c.slot}
              </text>
              <text className="exchange-sub" textAnchor="middle" x={p.x} y={p.y + 12}>
                CPU {c.cpu}
              </text>
            </g>
          );
        })}
        {many && first && (
          <text className="exchange-label" textAnchor="middle">
            {[
              `${algorithm.hops.length} hops, all equally slow`,
              `${data.pcieLink}, ${num(first.rateGbPerS)} GB/s`,
              `${num(first.gb)} GB each, ${secs(first.seconds)}`,
            ].map((line, i) => (
              <tspan key={line} x={W / 2} y={145 + i * 17}>
                {line}
              </tspan>
            ))}
          </text>
        )}
      </svg>
    </figure>
  );
}

/** The "Cards exchange results" step, timed (TI-105). */
export function ExchangePanel({ data }: { data: ExchangeResponse }) {
  return (
    <section className="exchange">
      <h2>How long one {num(data.gb)} GB exchange takes</h2>
      <p className="exchange-explain">{data.explain}</p>
      <div className="exchange-figures">
        {data.algorithms.map((a) => (
          <Diagram key={a.id} data={data} algorithm={a} />
        ))}
      </div>
      {data.compare.length > 0 && (
        <table className="exchange-compare">
          <thead>
            <tr>
              <th>Order</th>
              <th>No bridge</th>
              <th>Bridged</th>
            </tr>
          </thead>
          <tbody>
            {data.algorithms.map((a) => (
              <tr key={a.id}>
                <td>{a.label}</td>
                {[false, true].map((bridge) => {
                  const t = data.compare.find((c) => c.algorithm === a.id && c.bridge === bridge);
                  return <td key={String(bridge)}>{t ? secs(t.seconds) : "—"}</td>;
                })}
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <p className="mini">{data.assumptions.join(" ")}</p>
    </section>
  );
}

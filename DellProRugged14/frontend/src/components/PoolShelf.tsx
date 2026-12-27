import type { PoolFrame, PoolPack } from "../types";

const STEP = 46;
const PER_ROW = 12;
const PACK_H = 44;
const ROW = PACK_H + 38;
const LEFT = 4;

function Pack({ pack, x, y }: { pack: PoolPack; x: number; y: number }) {
  const inner = PACK_H - 6;
  const fill = (inner * pack.percent) / 100;
  return (
    <g>
      <title>{`Pack ${pack.id}, ${pack.percent}%`}</title>
      <rect className="pool-pack" x={x} y={y} width={32} height={PACK_H} rx={3} />
      <rect className={pack.percent >= 100 ? "pool-fill full" : "pool-fill"} x={x + 3} y={y + 3 + inner - fill} width={26} height={fill} />
      <text x={x + 16} y={y + PACK_H + 15} textAnchor="middle">{pack.percent}%</text>
      <text x={x + 16} y={y + PACK_H + 26} textAnchor="middle">#{pack.id}</text>
    </g>
  );
}

/** The shelf, the queue, the bays and the laptops at one hour. */
export function PoolShelf({ frame, laptops, bays }: { frame: PoolFrame; laptops: number; bays: number }) {
  const at = (where: PoolPack["where"]) => frame.packs.filter((p) => p.where === where);
  const rows: { title: string; content: (y: number) => JSX.Element; height: number }[] = [];

  const group = (title: string, packs: PoolPack[], empty: string) => {
    const lines = Math.max(1, Math.ceil(packs.length / PER_ROW));
    rows.push({
      title,
      height: lines * ROW,
      content: (y) =>
        packs.length === 0 ? (
          <text x={LEFT} y={y + 20}>{empty}</text>
        ) : (
          <>
            {packs.map((p, i) => (
              <Pack key={p.id} pack={p} x={LEFT + (i % PER_ROW) * STEP} y={y + Math.floor(i / PER_ROW) * ROW} />
            ))}
          </>
        ),
    });
  };

  const shelf = at("shelf");
  group(`Shelf: ${shelf.length} full`, shelf, "No full pack on the shelf");

  const charging = at("bay");
  rows.push({
    title: `Charger bays: ${charging.length} of ${bays} busy`,
    height: ROW + 14,
    content: (y) => (
      <>
        {Array.from({ length: bays }, (_, i) => {
          const pack = charging.find((p) => p.holder === i + 1);
          const x = LEFT + i * STEP;
          return (
            <g key={i}>
              <rect className="pool-slot" x={x - 3} y={y - 3} width={38} height={PACK_H + 6} rx={4} />
              {pack && <Pack pack={pack} x={x} y={y} />}
              <text x={x + 16} y={y + ROW + 4} textAnchor="middle">bay {i + 1}</text>
            </g>
          );
        })}
      </>
    ),
  });

  const queue = at("queue");
  group(`Waiting for a bay: ${queue.length}`, queue, "Nothing waiting");

  const perLine = 5;
  const seated = at("laptop");
  rows.push({
    title: "In the laptops",
    height: Math.ceil(laptops / perLine) * ROW + Math.ceil(laptops / perLine) * 14,
    content: (y) => (
      <>
        {Array.from({ length: laptops }, (_, i) => {
          const x = LEFT + (i % perLine) * (2 * STEP + 18);
          const top = y + Math.floor(i / perLine) * (ROW + 14);
          const dark = frame.darkLaptops.includes(i + 1);
          return (
            <g key={i}>
              <rect className={dark ? "pool-slot dark" : "pool-slot"} x={x - 3} y={top - 3} width={2 * STEP - 4} height={PACK_H + 6} rx={4} />
              {seated.filter((p) => p.holder === i + 1).map((p, k) => (
                <Pack key={p.id} pack={p} x={x + k * STEP} y={top} />
              ))}
              <text x={x + STEP - 7} y={top + ROW + 4} textAnchor="middle">
                laptop {i + 1}{dark ? ": dark" : ""}
              </text>
            </g>
          );
        })}
      </>
    ),
  });

  let y = 0;
  const placed = rows.map((r) => {
    const top = y;
    y += r.height + 34;
    return { ...r, top };
  });
  const width = LEFT + PER_ROW * STEP;

  return (
    <svg
      className="pool-shelf"
      viewBox={`0 0 ${width} ${y}`}
      role="img"
      aria-label={`Hour ${frame.hour}: ${shelf.length} packs full on the shelf, ${charging.length} charging, ${queue.length} waiting, ${frame.darkLaptops.length} laptops dark`}
    >
      {placed.map((r) => (
        <g key={r.title.split(":")[0]}>
          <text className="pool-row-title" x={LEFT} y={r.top + 14}>{r.title}</text>
          {r.content(r.top + 24)}
        </g>
      ))}
    </svg>
  );
}

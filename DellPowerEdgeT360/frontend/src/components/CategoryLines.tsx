import type { BuildRow, CategoryLimit } from "../types";

// One number line per build and mode. The dot is Dell's declared mean; the
// whisker runs from it to mean + K v, the statistical upper limit. K v is
// only ever added, so nothing is drawn to the quiet side of a dot.

const MIN = 3.2;
const MAX = 8.2;
const WIDTH = 760;
const LEFT = 285;
const RIGHT = 16;
const HEAD = 46;
const ROW = 32;

const x = (bels: number) =>
  LEFT + ((bels - MIN) / (MAX - MIN)) * (WIDTH - LEFT - RIGHT);

function Panel({
  mode,
  builds,
  categories,
}: {
  mode: "operating" | "idle";
  builds: BuildRow[];
  categories: CategoryLimit[];
}) {
  const height = HEAD + builds.length * ROW + 6;
  const title = mode === "operating" ? "Operating" : "Idle";
  const figure = (r: BuildRow) => (mode === "operating" ? r.operatingBels : r.idleBels);
  const kv = (r: BuildRow) => (mode === "operating" ? r.operatingKvBels : r.idleKvBels);
  const ceiling = (c: CategoryLimit) =>
    mode === "operating" ? c.operatingMaxBels : c.idleMaxBels;
  const label = builds
    .map((r) => {
      const add = kv(r);
      const upper = add === null ? "no upper limit" : `upper limit ${(figure(r) + add).toFixed(1)}`;
      return `${r.name}: ${figure(r).toFixed(1)} bels, ${upper}; ${r.marginNote}`;
    })
    .join(". ");
  return (
    <svg
      className={`margin-chart margin-chart-${mode}`}
      viewBox={`0 0 ${WIDTH} ${height}`}
      role="img"
      aria-label={`${title} sound power against the category ceilings. ${label}.`}
    >
      <text className="margin-title" x={0} y={14}>
        {title}, bels
      </text>
      {categories.map((c) => (
        <g key={c.category}>
          <line
            className="margin-tick"
            x1={x(ceiling(c))}
            x2={x(ceiling(c))}
            y1={HEAD - 14}
            y2={height - 4}
          />
          {/* Neighbouring ceilings are close, so the labels take two heights. */}
          <text
            className="margin-dim"
            x={x(ceiling(c))}
            y={c.category % 2 ? HEAD - 32 : HEAD - 18}
            textAnchor="middle"
          >
            {`cat ${c.category}: ${ceiling(c).toFixed(1)}`}
          </text>
        </g>
      ))}
      {builds.map((r, i) => {
        const y = HEAD + i * ROW + 10;
        const add = kv(r);
        const assumed = r.kvBasis.includes("assumed");
        return (
          <g key={r.id}>
            <text className="margin-name" x={0} y={y + 4}>
              {r.name}
            </text>
            <line className="margin-axis" x1={LEFT} x2={WIDTH - RIGHT} y1={y} y2={y} />
            {add !== null && (
              <g className={assumed ? "margin-whisker assumed" : "margin-whisker"}>
                <line x1={x(figure(r))} x2={x(figure(r) + add)} y1={y} y2={y} />
                <line x1={x(figure(r) + add)} x2={x(figure(r) + add)} y1={y - 6} y2={y + 6} />
              </g>
            )}
            <circle className="margin-dot" cx={x(figure(r))} cy={y} r={5} />
            <text className="margin-dim" x={LEFT - 8} y={y + 4} textAnchor="end">
              {figure(r).toFixed(1)}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

export function CategoryLines({
  builds,
  categories,
}: {
  builds: BuildRow[];
  categories: CategoryLimit[];
}) {
  return (
    <div className="margin-lines">
      <Panel mode="operating" builds={builds} categories={categories} />
      <Panel mode="idle" builds={builds} categories={categories} />
      <ul className="margin-notes">
        {builds.map((r) => (
          <li key={r.id} className={r.near ? "near" : undefined}>
            <strong>{r.name}</strong>: {r.marginNote}.
            {r.kvBasis.includes("assumed") && ` Dashed whisker: ${r.kvBasis}.`}
          </li>
        ))}
      </ul>
    </div>
  );
}

import type { FixedShareResponse } from "../types";

// Speedup over native 4K, one group per fixed share and one bar per Super
// Resolution mode. Every number is the backend engine's.

const MODES = [
  { id: "quality", label: "Quality", fill: "#5b7fb5" },
  { id: "performance", label: "Performance", fill: "#0672cb" },
  { id: "ultra-performance", label: "Ultra Performance", fill: "#00468b" },
];

export function FixedShareBars({
  data,
  current,
}: {
  data: FixedShareResponse;
  // The fixed share the step on screen plays.
  current: number | null;
}) {
  const rows = data.columns.map((c) => ({
    share: c.fixedShare,
    nativeMs: c.nativeMs,
    bars: MODES.map((m) => ({
      ...m,
      value: c.rows.find((r) => r.id === m.id)!.speedupVsNative,
    })),
  }));
  const max = Math.max(...rows.flatMap((r) => r.bars.map((b) => b.value)));
  const ROW = 7;
  const GROUP = MODES.length * ROW + 9;
  return (
    <div className="an-panel fixed-share">
      <h2>{data.title}</h2>
      <p className="mini">{data.note}</p>
      <svg
        viewBox={`0 0 100 ${rows.length * GROUP}`}
        role="img"
        aria-label={rows
          .map(
            (r) =>
              `Fixed share ${Math.round(r.share * 100)}%: ` +
              r.bars.map((b) => `${b.label} ${b.value} times`).join(", "),
          )
          .join(". ")}
      >
        {rows.map((r, i) => (
          <g key={r.share} transform={`translate(0, ${i * GROUP})`}>
            <text
              x={0}
              y={5}
              fontSize={4.2}
              fontWeight={r.share === current ? 700 : 400}
              fill="var(--dell-text)"
            >
              {Math.round(r.share * 100)}% fixed (illustrative), native {r.nativeMs} ms
              {r.share === current ? " (this step)" : ""}
            </text>
            {r.bars.map((b, j) => (
              <g key={b.id}>
                <rect
                  x={0}
                  y={7 + j * ROW}
                  width={(b.value / max) * 50}
                  height={ROW - 1.5}
                  fill={b.fill}
                  opacity={current === null || r.share === current ? 1 : 0.55}
                />
                <text
                  x={(b.value / max) * 50 + 1.5}
                  y={7 + j * ROW + 4.3}
                  fontSize={4}
                  fill="var(--dell-text)"
                >
                  {b.value.toFixed(2)}x {b.label}
                </text>
              </g>
            ))}
          </g>
        ))}
      </svg>
      <p className="mini">{data.basis}</p>
    </div>
  );
}

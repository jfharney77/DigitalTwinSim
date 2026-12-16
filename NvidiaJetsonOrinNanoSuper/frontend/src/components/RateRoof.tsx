import type { RateRoof as Roof, RateRow } from "../types";

// Tokens per second against the GPU clock cap, one column per Super-table
// row. The flat bars are the memory ceiling (bandwidth over the weights) and
// the sloping line is the trace's interpolation on GPU clock. Filled dots are
// NVIDIA's two published figures; the open marks at 25 W are the two
// estimates. Every number arrives from the backend.

const W = 560;
const H = 290;
const LEFT = 44;
const RIGHT = 492;
const TOP = 14;
const BOTTOM = 232;
const Y_MAX = 70;
const HALF_BAR = 30;

const INK = "var(--dell-text)";
const DIM = "var(--dell-muted)";
const GRID = "var(--dell-border)";
const CEILING = "var(--dell-blue)";

const ROW_NAME: Record<string, string> = {
  "super-15w": "15 W",
  "super-25w": "25 W",
  "super-maxn": "MAXN SUPER",
};

export function RateRoof({ roof }: { roof: Roof }) {
  const clocks = roof.rows.map((r) => r.gpuMaxMhz);
  const lo = Math.min(...clocks);
  const hi = Math.max(...clocks);
  const x = (r: RateRow) =>
    LEFT + HALF_BAR + 8 + ((r.gpuMaxMhz - lo) / (hi - lo)) * (RIGHT - LEFT - 2 * HALF_BAR - 8);
  const y = (tok: number) => BOTTOM - (tok / Y_MAX) * (BOTTOM - TOP);
  const summary = roof.rows
    .map(
      (r) =>
        `${ROW_NAME[r.modeId] ?? r.name}: ceiling ${r.ceilingTokS}, GPU-clock line ${r.gpuLineTokS}` +
        (r.measuredTokS != null ? `, published ${r.measuredTokS}` : "") +
        (r.memoryRuledTokS != null ? `, memory-ruled estimate ${r.memoryRuledTokS}` : ""),
    )
    .join("; ");

  return (
    <section className="rate-roof">
      <h3>{roof.title}</h3>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Tokens per second. ${summary}.`}>
        {[0, 20, 40, 60].map((t) => (
          <g key={t}>
            <line x1={LEFT} x2={RIGHT + 8} y1={y(t)} y2={y(t)} stroke={GRID} strokeWidth={0.5} />
            <text x={LEFT - 6} y={y(t) + 3.5} textAnchor="end" fontSize={11} fill={DIM}>
              {t}
            </text>
          </g>
        ))}
        <polyline
          className="roof-line"
          points={roof.rows.map((r) => `${x(r)},${y(r.gpuLineTokS)}`).join(" ")}
          fill="none"
          stroke={INK}
          strokeWidth={1.5}
        />
        {roof.rows.map((r) => (
          <g key={r.modeId}>
            {[
              [r.ceilingTokS, "roof-ceiling", undefined],
              [r.ceilingSmallTokS, "roof-ceiling-small", "5 4"],
            ].map(([tok, cls, dash]) => (
              <g key={cls as string}>
                {/* A rect, not a line: a flat line has no height to see. */}
                {dash ? (
                  <line
                    className={cls as string}
                    data-mode={r.modeId}
                    data-tok={tok}
                    x1={x(r) - HALF_BAR}
                    x2={x(r) + HALF_BAR}
                    y1={y(tok as number)}
                    y2={y(tok as number)}
                    stroke={CEILING}
                    strokeWidth={2}
                    strokeDasharray={dash as string}
                  />
                ) : (
                  <rect
                    className={cls as string}
                    data-mode={r.modeId}
                    data-tok={tok}
                    x={x(r) - HALF_BAR}
                    y={y(tok as number) - 2}
                    width={2 * HALF_BAR}
                    height={4}
                    fill={CEILING}
                  />
                )}
                <text x={x(r)} y={y(tok as number) - 7} textAnchor="middle" fontSize={11} fill={INK}>
                  {Math.round(tok as number)}
                </text>
              </g>
            ))}
            {r.measuredTokS != null ? (
              <>
                <circle
                  className="roof-measured"
                  data-mode={r.modeId}
                  cx={x(r)}
                  cy={y(r.measuredTokS)}
                  r={4.5}
                  fill={INK}
                />
                <text x={x(r)} y={y(r.measuredTokS) + 18} textAnchor="middle" fontSize={11} fill={INK}>
                  {r.measuredTokS.toFixed(1)}
                </text>
              </>
            ) : (
              <>
                <rect
                  className="roof-estimate-line"
                  x={x(r) - 4}
                  y={y(r.gpuLineTokS) - 4}
                  width={8}
                  height={8}
                  fill="var(--dell-surface)"
                  stroke={INK}
                  strokeWidth={1.5}
                />
                <text x={x(r)} y={y(r.gpuLineTokS) + 18} textAnchor="middle" fontSize={11} fill={INK}>
                  {r.gpuLineTokS.toFixed(1)}
                </text>
                {r.memoryRuledTokS != null && (
                  <>
                    <path
                      className="roof-estimate-memory"
                      d={`M ${x(r) - 16} ${y(r.memoryRuledTokS) - 5} l 5 5 l -5 5 l -5 -5 Z`}
                      fill="var(--dell-surface)"
                      stroke={INK}
                      strokeWidth={1.5}
                    />
                    <text
                      x={x(r) - 25}
                      y={y(r.memoryRuledTokS) + 4}
                      textAnchor="end"
                      fontSize={11}
                      fill={INK}
                    >
                      {r.memoryRuledTokS.toFixed(1)}
                    </text>
                  </>
                )}
              </>
            )}
            <text x={x(r)} y={BOTTOM + 16} textAnchor="middle" fontSize={12} fill={INK}>
              {ROW_NAME[r.modeId] ?? r.name}
            </text>
            <text x={x(r)} y={BOTTOM + 30} textAnchor="middle" fontSize={10} fill={DIM}>
              GPU {r.gpuMaxMhz.toLocaleString("en-US")}
            </text>
            <text x={x(r)} y={BOTTOM + 43} textAnchor="middle" fontSize={10} fill={DIM}>
              memory {r.memoryMaxMhz.toLocaleString("en-US")}
            </text>
          </g>
        ))}
      </svg>
      <p className="mini">
        Tokens per second against the GPU clock cap, clocks in MHz. Thick bar:
        memory ceiling with {roof.weightsGb.toFixed(1)} GB of weights. Dashed
        bar: with {roof.smallerWeightsGb.toFixed(1)} GB. Line: the trace&rsquo;s
        interpolation on GPU clock. Dot: NVIDIA&rsquo;s published figure (the
        15 W one was measured on the original configuration). Open square and
        diamond: the two 25 W estimates, by GPU clock and by memory clock.
      </p>
      <p className="roof-caption">{roof.caption}</p>
    </section>
  );
}

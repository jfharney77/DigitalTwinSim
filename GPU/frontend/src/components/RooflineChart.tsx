import type { GpuProfile, Summary } from "../types";
import {
  PLOT,
  VIEW,
  computeRoof,
  fmt,
  frame,
  groupTilePoints,
  labelledGroups,
  log2Ticks,
  roofAt,
  roofPart,
  roofPoints,
  tensorActive,
  xPx,
  yPx,
  type RooflineInput,
} from "../roofline";

// How many earlier tokens trail behind the current one in LLM decode, and how
// close two tile labels may sit (SVG user units). Drawing sizes, not model
// numbers.
const TRAIL = 4;
const LABEL_GAP = 30;

/**
 * DCI-016: the roofline, drawn. Log-log axes, the sloped memory roof meeting
 * the flat compute roof at the ridge, the workload as a filled dot, and a
 * hollow dot for every other tile size the slider offers.
 *
 * Every number comes from the simulate response (see ../roofline.ts). A
 * response without `summary.tilePoints` still draws: roofs, ridge and the one
 * dot, without the hollow row.
 */
export function RooflineChart({
  summary,
  profile,
  tileSize,
  llm,
}: {
  summary: Summary;
  profile: GpuProfile;
  // The effective tile size of the run, for the filled dot's label.
  tileSize?: number | null;
  // spec_26: the token being decoded (App's live read-out).
  llm?: {
    token: number;
    intensity: number;
    intensities: number[];
    regime: "memory" | "compute";
    prefill: boolean;
  } | null;
}) {
  const bw = profile.bandwidth;
  if (!bw || !(summary.ridgePoint > 0) || !(summary.arithmeticIntensity > 0)) {
    return null;
  }
  const decode = llm && !llm.prefill ? llm : null;
  const multipliers = Object.values(profile.tensor?.multipliers ?? {});
  const input: RooflineInput = {
    intensity: summary.arithmeticIntensity,
    ridge: summary.ridgePoint,
    bytesPerCycle: bw.bytesPerCycle,
    scalarMacsPerCycle: bw.macsPerCycle,
    maxMultiplier: Math.max(1, ...multipliers),
    tilePoints: summary.tilePoints ?? null,
    tokenIntensities: decode ? decode.intensities : null,
    link: summary.host
      ? { bytesPerCycle: summary.host.bytesPerCycle, intensity: summary.host.intensity }
      : null,
  };
  const f = frame(input);
  const roof = computeRoof(input);
  const tensor = tensorActive(input);
  const ridgeX = xPx(f, summary.ridgePoint);
  const roofY = yPx(f, roof);

  // The filled dot: the token being decoded in LLM decode, else the whole run.
  const dotI = decode ? decode.intensity : summary.arithmeticIntensity;
  const dotRegime = decode ? decode.regime : summary.regime;
  const dotP = roofAt(input, dotI);
  const dotX = xPx(f, dotI);
  const dotY = yPx(f, dotP);
  const part = roofPart(dotI, summary.ridgePoint);
  const dotLabel = decode
    ? `token ${decode.token}`
    : tileSize
      ? `T=${tileSize}`
      : "this run";

  const groups = groupTilePoints(summary.tilePoints ?? []);
  const groupXs = groups.map((g) => xPx(f, g.intensity));
  const showLabel = labelledGroups(groupXs, [dotX], LABEL_GAP);

  // Earlier tokens, oldest first, fading toward the past.
  const trail = decode
    ? decode.intensities
        .slice(Math.max(0, decode.token - 1 - TRAIL), decode.token - 1)
        .map((v, i, all) => ({
          token: decode.token - all.length + i,
          intensity: v,
          opacity: 0.15 + (0.45 * (i + 1)) / all.length,
        }))
    : [];

  const xTicks = log2Ticks(f.xMin, f.xMax, 5);
  const yTicks = log2Ticks(f.yMin, f.yMax, 4);
  // TI-001: the second sloped roof and the whole offload's dot on it.
  const host = summary.host ?? null;
  const hostP = host ? Math.min(roof, host.bytesPerCycle * host.intensity) : 0;
  const hostX = host ? xPx(f, host.intensity) : 0;
  const hostY = host ? yPx(f, hostP) : 0;
  const regimeWord = dotRegime === "memory" ? "memory-bound" : "compute-bound";
  const where =
    part === "slope" ? "on the sloped memory roof" : "on the flat compute roof";
  const subject = decode
    ? `Token ${decode.token} of the decode`
    : tileSize
      ? `This workload at tile size ${tileSize}`
      : "This workload";
  const label =
    `Roofline chart, illustrative units, both axes logarithmic. ` +
    `The memory roof rises to the ridge at ${summary.ridgePoint.toFixed(2)} MACs per byte, ` +
    `where the compute roof goes flat at ${fmt(roof)} MACs per cycle. ` +
    (tensor
      ? `Tensor mode raised the compute roof from ${fmt(bw.macsPerCycle)} MACs per cycle. `
      : "") +
    `${subject} sits at ${dotI.toFixed(2)} MACs per byte ${where}, ` +
    `where the roof allows ${fmt(dotP)} MACs per cycle: ${regimeWord}.` +
    (decode
      ? ` The whole run sits at ${summary.arithmeticIntensity.toFixed(2)} MACs per byte.`
      : "") +
    (groups.length > 1
      ? ` Other tile sizes: ${groups
          .map((g) => `${g.label} at ${g.intensity.toFixed(2)}`)
          .join(", ")}.`
      : "") +
    (host
      ? ` A second sloped roof is the host link. With the operands on the host ` +
        `the offload sits at ${host.intensity.toFixed(2)} MACs per link byte, ` +
        `${host.regime === "link" ? "bound by the link" : "bound by the die"}; ` +
        `the link roof meets the compute roof at ${host.ridgePoint.toFixed(1)}.`
      : "");

  // Labels sit under the roof, to the right of a dot on the slope and centred
  // under a dot on the flat part; the ridge label sits above the bend.
  const under = (x: number, intensity: number) =>
    roofPart(intensity, summary.ridgePoint) === "slope"
      ? { x: Math.min(x + 7, PLOT.right - 2), dy: 11, anchor: "start" as const }
      : { x: Math.min(x, PLOT.right - 12), dy: 15, anchor: "middle" as const };
  const dotText = under(dotX, dotI);

  return (
    <figure className="roofline-figure">
      <svg
        className="roofline-chart"
        viewBox={`0 0 ${VIEW.w} ${VIEW.h}`}
        role="img"
        aria-label={label}
        data-regime={dotRegime}
        data-x-min={f.xMin}
        data-x-max={f.xMax}
        data-y-min={f.yMin}
        data-y-max={f.yMax}
      >
        <g aria-hidden="true">
          {/* axes */}
          <line className="rf-axis" x1={PLOT.left} y1={PLOT.bottom} x2={PLOT.right} y2={PLOT.bottom} />
          <line className="rf-axis" x1={PLOT.left} y1={PLOT.top} x2={PLOT.left} y2={PLOT.bottom} />
          {xTicks.map((v) => (
            <g key={`x${v}`}>
              <line className="rf-tick" x1={xPx(f, v)} y1={PLOT.bottom} x2={xPx(f, v)} y2={PLOT.bottom + 3} />
              <text className="rf-num" x={xPx(f, v)} y={PLOT.bottom + 13} textAnchor="middle">
                {fmt(v)}
              </text>
            </g>
          ))}
          {yTicks.map((v) => (
            <g key={`y${v}`}>
              <line className="rf-tick" x1={PLOT.left - 3} y1={yPx(f, v)} x2={PLOT.left} y2={yPx(f, v)} />
              <text className="rf-num" x={PLOT.left - 5} y={yPx(f, v) + 3} textAnchor="end">
                {fmt(v)}
              </text>
            </g>
          ))}
          <text className="rf-axis-title" x={(PLOT.left + PLOT.right) / 2} y={VIEW.h - 5} textAnchor="middle">
            intensity, MACs per byte (log)
          </text>
          <text
            className="rf-axis-title"
            transform={`translate(10 ${(PLOT.top + PLOT.bottom) / 2}) rotate(-90)`}
            textAnchor="middle"
          >
            MACs per cycle (log)
          </text>

          {/* spec_23: the scalar roof, left behind under the raised tensor roof */}
          {tensor && (
            <polyline
              className="rf-scalar-roof"
              points={roofPoints(f, bw.bytesPerCycle, bw.macsPerCycle)}
              data-ridge={bw.macsPerCycle / bw.bytesPerCycle}
            />
          )}
          <polyline
            className="rf-roof"
            points={roofPoints(f, bw.bytesPerCycle, roof)}
            data-ridge={summary.ridgePoint}
            data-ridge-x={ridgeX.toFixed(2)}
          />
          {tensor && (
            <text
              className="rf-note"
              x={PLOT.right - 2}
              y={yPx(f, bw.macsPerCycle) + 11}
              textAnchor="end"
            >
              scalar roof
            </text>
          )}

          {host && (
            <>
              <polyline
                className="rf-link-roof"
                points={roofPoints(f, host.bytesPerCycle, roof)}
                data-ridge={host.ridgePoint}
              />
              <g className="rf-host-dot" data-i={host.intensity} data-regime={host.regime}>
                <circle cx={hostX} cy={hostY} r={5} />
              </g>
              <text
                className="rf-dot-label"
                x={Math.min(hostX + 7, PLOT.right - 2)}
                y={hostY + 11}
                textAnchor="start"
              >
                with host
              </text>
            </>
          )}

          {/* the ridge: a tick through the bend, labelled above it */}
          <line className="rf-ridge" x1={ridgeX} y1={roofY - 5} x2={ridgeX} y2={roofY + 5} />
          <text
            className="rf-ridge-label"
            x={Math.min(Math.max(ridgeX, PLOT.left + 26), PLOT.right - 26)}
            y={roofY - 8}
            textAnchor="middle"
          >
            ridge {summary.ridgePoint.toFixed(2)}
          </text>

          {/* every tile size the slider offers */}
          {groups.map((g, i) => {
            const x = groupXs[i];
            const y = yPx(f, roofAt(input, g.intensity));
            const t = under(x, g.intensity);
            return (
              <g key={g.label} className="rf-tile" data-tiles={g.tiles.join(",")} data-i={g.intensity} data-x={x.toFixed(2)}>
                <circle className="rf-tile-dot" cx={x} cy={y} r={3.5}>
                  <title>
                    {g.label}: {g.intensity.toFixed(2)} MACs per byte, roof {fmt(g.attainable)} MACs per cycle
                  </title>
                </circle>
                {showLabel[i] && (
                  <text className="rf-tile-label" x={t.x} y={y + t.dy} textAnchor={t.anchor}>
                    {g.label}
                  </text>
                )}
              </g>
            );
          })}

          {/* spec_26: where the whole run sits while the tokens move */}
          {decode && (
            <g className="rf-run" data-i={summary.arithmeticIntensity}>
              <rect
                className="rf-run-mark"
                x={xPx(f, summary.arithmeticIntensity) - 3.5}
                y={yPx(f, roofAt(input, summary.arithmeticIntensity)) - 3.5}
                width={7}
                height={7}
              >
                <title>
                  whole run: {summary.arithmeticIntensity.toFixed(2)} MACs per byte
                </title>
              </rect>
            </g>
          )}
          {trail.map((t) => (
            <circle
              key={t.token}
              className={`rf-trail ${roofPart(t.intensity, summary.ridgePoint) === "slope" ? "memory" : "compute"}`}
              cx={xPx(f, t.intensity)}
              cy={yPx(f, roofAt(input, t.intensity))}
              r={3.5}
              opacity={t.opacity}
              data-token={t.token}
            />
          ))}

          {/* the workload itself */}
          <g
            className={`rf-dot ${dotRegime}`}
            style={{ transform: `translate(${dotX.toFixed(2)}px, ${dotY.toFixed(2)}px)` }}
            data-regime={dotRegime}
            data-on={part}
            data-i={dotI}
            data-p={dotP}
            data-x={dotX.toFixed(2)}
            data-y={dotY.toFixed(2)}
          >
            <circle r={5} />
          </g>
          <text
            className="rf-dot-label"
            x={dotText.x}
            y={dotY + dotText.dy}
            textAnchor={dotText.anchor}
          >
            {dotLabel}
          </text>
        </g>
      </svg>
      <figcaption className="mini roofline-caption">
        {decode ? `Token ${decode.token}` : tileSize ? `T=${tileSize}` : "This run"}:{" "}
        {dotI.toFixed(2)} MACs per byte, {where}. The roof allows{" "}
        {fmt(dotP)} of {fmt(roof)} MACs per cycle there.
        {decode ? " The square marks the whole run." : ""}
        {tensor ? " Dashed grey line: the scalar roof." : ""}
        {host
          ? ` Dotted line: the host link. The whole offload has ${host.intensity.toFixed(2)} MACs per link byte.`
          : ""}
      </figcaption>
    </figure>
  );
}

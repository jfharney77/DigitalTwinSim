import type { PipelineState, PlatformMap, PlatformRegion, RegionKind } from "../types";
import {
  ageTags,
  ageText,
  batches,
  delivered,
  deliveredCaption,
  describeBacklog,
  gapGeometry,
  pileCaption,
  pileLayout,
} from "../backlogGlyphs";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven architecture-diagram renderer: draws whatever regions the
// backend sends, so the platform layout is data (anatomy.py), not code — same
// principle as the hardware twins' ChassisView. The flow runs left (telemetry
// in) to right (insights out). The `active` set lights regions up during
// pipeline playback.

const MARGIN = 2.5; // diagram outline padding, in the map's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["source", "gateway", "ingest", "analytics", "security", "insight", "assistant", "action"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently doing work in the pipeline.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// A failing region: the stroke and cross use the skin's error token; the fill
// and label are its dark-panel tints, since the token itself is too dark to
// read as text on the diagram.
const FAILED_FILL = "#3a1216";
const FAILED_TEXT = "#ff9aa5";
// The same tint one step lighter, for an age tag on a lit block: the lit fill
// is paler than the failed one, and #ff9aa5 on it is 4.25:1.
const FAILED_TEXT_ON_LIT = "#ffb3bb";

export function PlatformView({
  anatomy,
  active,
  failed,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  state,
  prevState,
  pointsPerInterval,
  level = 3,
}: {
  anatomy: PlatformMap;
  active?: Set<string>;
  // Regions blocked or starved at this step (failure scenarios): drawn in the
  // error colour with a dashed outline, whether or not they are also active.
  // The break itself is marked on the gateway-to-cloud link, below.
  failed?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the map's own coordinates (the margin is
  // added here), and a per-region look for the layer peel. Without them the
  // diagram draws exactly as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // DCI-350: the step on screen, the one before it and the size of one batch.
  // With them the map draws what is waiting behind a break, how old the
  // cloud's newest data is, and a backlog crossing. Without them, or on a step
  // with nothing waiting and nothing stale, it draws exactly as before.
  state?: PipelineState | null;
  prevState?: PipelineState | null;
  pointsPerInterval?: number;
  level?: number;
}) {
  // The reader's camera (pan, zoom) until a tour brings its own; then the
  // keyboard and screen-reader structure of the map (twin-ui: a11y/, panzoom/).
  const panZoom = usePanZoom({
    id: anatomy.name,
    width: anatomy.width,
    height: anatomy.height,
    tourCamera,
  });
  const camera = tourCamera ?? panZoom.camera;
  const a11yMap = useAccessibleMap({
    name: anatomy.name,
    regions: anatomy.regions,
    active,
    selected,
    onSelect,
    panZoom,
  });
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  // Region coords are diagram-relative; shift them inside the outline.
  const rx = (r: PlatformRegion) => r.x + MARGIN;
  const ry = (r: PlatformRegion) => r.y + MARGIN;
  // A camera box maps to the same framing scaled down, so the whole-map box
  // reproduces the default viewBox exactly and a tween never jumps.
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  // The break marker, derived from region kinds so the layout stays data:
  // drawn on the link between the gateway and cloud ingest while any block is
  // blocked or starved.
  const gw = anatomy.regions.find((r) => r.kind === "gateway");
  const ing = anatomy.regions.find((r) => r.kind === "ingest");
  const breakAt =
    failed && failed.size > 0 && gw && ing
      ? {
          x1: rx(gw) + gw.w,
          x2: rx(ing),
          cx: (rx(gw) + gw.w + rx(ing)) / 2,
          y: ry(gw) + gw.h / 2,
          top: Math.min(ry(gw), ry(ing)),
        }
      : null;

  // DCI-350. All of it is read from the trace (src/backlogGlyphs.ts).
  const ppi = pointsPerInterval ?? 0;
  const waiting = batches(state, ppi);
  const arrived = delivered(prevState, state, ppi);
  const tags = ageTags(state, anatomy.regions);
  const gap =
    gw && ing && (waiting > 0 || arrived.batches > 0)
      ? (() => {
          const g = gapGeometry(gw, ing, MARGIN);
          return {
            cx: g.cx,
            below: g.below,
            colW: g.colW,
            customer: pileLayout(waiting, g.customer),
            cloud: pileLayout(arrived.batches, g.cloud),
          };
        })()
      : null;
  const marksLabel = describeBacklog(prevState, state, ppi);

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name} architecture diagram`}
      onClick={() => onSelect?.(null)}
    >
      <rect
        x={0.5}
        y={0.5}
        width={W - 1}
        height={H - 1}
        rx={1.5}
        fill="#0d1420"
        stroke="#1f2935"
        strokeWidth={0.6}
      />
      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const isFailed = failed?.has(r.id) ?? false;
        const look = regionLook?.(r.id);
        // Fit the label to the region: shrink to fit horizontally, fall back
        // to a rotated label for tall-narrow blocks, else tooltip only.
        // 0.62 ≈ glyph advance per unit font.
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.05;
        const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.05;
        const fontSize = hSize;
        const stroke = isFailed
          ? "var(--dell-error)"
          : isSel
          ? "var(--accent)"
          : isActive
            ? "var(--accent)"
            : style.stroke;
        return (
          <g
            key={r.id}
            {...a11yMap.region(r.id)}
            className={
              "an-region" +
              (isActive ? " region-active" : "") +
              (isFailed ? " region-failed" : "")
            }
            style={
              look
                ? {
                    opacity: look.opacity,
                    transform: `translate(${look.dx}px, ${look.dy}px)`,
                  }
                : undefined
            }
            onClick={(e) => {
              e.stopPropagation();
              onSelect?.(isSel ? null : r.id);
            }}
            onMouseMove={(e) => onHover?.(r.id, e.clientX, e.clientY)}
            onMouseLeave={() => onHover?.(null, 0, 0)}
          >
            <rect
              x={rx(r)}
              y={ry(r)}
              width={r.w}
              height={r.h}
              rx={0.8}
              fill={
                isFailed
                  ? FAILED_FILL
                  : isActive
                    ? KIND_ACTIVE_FILL[r.kind]
                    : style.fill
              }
              stroke={stroke}
              strokeWidth={isFailed ? 0.6 : isSel || isActive ? 0.5 : 0.25}
              strokeDasharray={isFailed ? "1.4 0.8" : undefined}
            />
            {showVLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h / 2}
                textAnchor="middle"
                fill={
                  isFailed
                    ? FAILED_TEXT
                    : isSel || isActive
                      ? "var(--accent)"
                      : style.text
                }
                fontSize={vSize}
                letterSpacing={0.2}
                transform={`rotate(-90 ${rx(r) + r.w / 2} ${ry(r) + r.h / 2})`}
              >
                {r.label}
              </text>
            )}
            {showLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + (r.h < 6 ? r.h / 2 + fontSize * 0.35 : 2.6)}
                textAnchor="middle"
                fill={
                  isFailed
                    ? FAILED_TEXT
                    : isSel || isActive
                      ? "var(--accent)"
                      : style.text
                }
                fontSize={fontSize}
                letterSpacing={0.12}
              >
                {r.label}
              </text>
            )}
          </g>
        );
      })}
      {breakAt && (
        // Where the upload actually stops: the customer's own proxy, which is
        // not a block on this map. It sits on the gateway-to-cloud link, so the
        // picture does not blame the two blocks the prose clears. The cross
        // keeps the state from resting on colour alone.
        <g className="link-break" pointerEvents="none">
          <line
            x1={breakAt.x1}
            y1={breakAt.y}
            x2={breakAt.x2}
            y2={breakAt.y}
            stroke="var(--dell-error)"
            strokeWidth={0.45}
            strokeDasharray="0.8 0.6"
          />
          <path
            d={`M ${breakAt.cx - 1.1} ${breakAt.y - 1.1} l 2.2 2.2 m 0 -2.2 l -2.2 2.2`}
            stroke="var(--dell-error)"
            strokeWidth={0.55}
            fill="none"
          />
          <text
            x={breakAt.cx}
            y={breakAt.top - 1.2}
            textAnchor="middle"
            fill={FAILED_TEXT}
            fontSize={1.4}
            letterSpacing={0.1}
          >
            upload refused at the company proxy
          </text>
        </g>
      )}
      {(gap || tags.length > 0) && (
        // DCI-350: what the break costs, on the map. A column of notches on
        // the customer's side, one per five-minute batch still waiting; an age
        // on each cloud block that has gone without data; and, on the step
        // that empties the backlog, the same notches on the cloud's side.
        <g className="backlog-marks" role="img" aria-label={marksLabel} pointerEvents="none">
          {gap && gap.customer.total > 0 && (
            <g className="backlog-pile">
              {gap.customer.notches.map((n, i) => (
                <rect
                  key={i}
                  x={n.x}
                  y={n.y}
                  width={n.w}
                  height={n.h}
                  rx={0.15}
                  fill={KIND_ACTIVE_FILL.gateway}
                  stroke={breakAt ? "var(--dell-error)" : KIND_STYLE.gateway.stroke}
                  strokeWidth={0.18}
                />
              ))}
              {gap.customer.folded && (
                <text
                  className="backlog-count"
                  x={gap.customer.notches[0].x + gap.colW / 2}
                  y={gap.customer.top - 0.45}
                  textAnchor="middle"
                  fill={breakAt ? FAILED_TEXT : KIND_STYLE.gateway.text}
                  fontSize={1.15}
                >
                  {gap.customer.total}
                </text>
              )}
              {pileCaption(state?.backlogPoints ?? 0, level).map((line, i) => (
                <text
                  key={i}
                  className="backlog-caption"
                  x={gap.cx}
                  y={gap.below + 2 + i * 1.7}
                  textAnchor="middle"
                  fill={breakAt ? FAILED_TEXT : KIND_STYLE.gateway.text}
                  fontSize={i === 0 ? 1.4 : 1.2}
                  letterSpacing={0.1}
                >
                  {line}
                </text>
              ))}
            </g>
          )}
          {gap && gap.cloud.total > 0 && (
            <g className="backlog-delivered">
              {gap.cloud.notches.map((n, i) => (
                <rect
                  key={i}
                  className="backlog-arrived"
                  style={{ animationDelay: `${i * 110}ms` }}
                  x={n.x}
                  y={n.y}
                  width={n.w}
                  height={n.h}
                  rx={0.15}
                  fill={KIND_ACTIVE_FILL.ingest}
                  stroke={KIND_STYLE.ingest.stroke}
                  strokeWidth={0.18}
                />
              ))}
              {gap.cloud.folded && (
                <text
                  className="backlog-count"
                  x={gap.cloud.notches[0].x + gap.colW / 2}
                  y={gap.cloud.top - 0.45}
                  textAnchor="middle"
                  fill={KIND_STYLE.ingest.text}
                  fontSize={1.15}
                >
                  {gap.cloud.total}
                </text>
              )}
              {deliveredCaption(arrived.batches, arrived.points, level).map((line, i) => (
                <text
                  key={i}
                  className="backlog-caption"
                  x={gap.cx}
                  y={gap.below + 2 + i * 1.7}
                  textAnchor="middle"
                  fill={KIND_STYLE.ingest.text}
                  fontSize={i === 0 ? 1.4 : 1.2}
                  letterSpacing={0.1}
                >
                  {line}
                </text>
              ))}
            </g>
          )}
          {tags.map((tag) => {
            const r = anatomy.regions.find((x) => x.id === tag.id);
            if (!r) return null;
            // Beside the block's own label, in the label's direction (the same
            // fit rule as the label above).
            const len = r.label.length || 1;
            const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
            const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
            const horizontal = !!r.label && r.h > 3.4 && hSize >= 1.05;
            const vertical = !horizontal && !!r.label && r.w >= 3 && vSize >= 1.05;
            const cx = rx(r) + r.w / 2;
            const cy = ry(r) + r.h / 2;
            const lit = (active?.has(r.id) ?? false) && !(failed?.has(r.id) ?? false);
            const fill = !tag.withheld
              ? KIND_STYLE[r.kind].text
              : lit
                ? FAILED_TEXT_ON_LIT
                : FAILED_TEXT;
            return (
              <g key={tag.id} className={"age-tag" + (tag.withheld ? " age-tag-withheld" : "")}>
                {ageText(tag.minutes, level).map((line, i) =>
                  vertical ? (
                    <text
                      key={i}
                      x={cx + 1.9 + i * 1.5}
                      y={cy}
                      textAnchor="middle"
                      fill={fill}
                      fontSize={1.2}
                      transform={`rotate(-90 ${cx + 1.9 + i * 1.5} ${cy})`}
                    >
                      {line}
                    </text>
                  ) : (
                    <text
                      key={i}
                      x={cx}
                      y={ry(r) + (horizontal && r.h >= 6 ? 4.6 : 2) + i * 1.5}
                      textAnchor="middle"
                      fill={fill}
                      fontSize={1.2}
                    >
                      {line}
                    </text>
                  ),
                )}
              </g>
            );
          })}
        </g>
      )}
      {/* Orientation: telemetry flows in from the left, insights out to the right. */}
      <text
        x={MARGIN}
        y={H + 2.6}
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        TELEMETRY IN — monitored Dell systems
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        INSIGHTS &amp; ACTIONS OUT
      </text>
    </svg>
    </MapFrame>
  );
}

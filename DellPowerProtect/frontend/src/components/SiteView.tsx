import type { RegionKind, SiteAnatomy, SiteRegion } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";
import {
  HOPS,
  flowSummary,
  hopSegments,
  hopTitle,
  hopsLit,
  locked,
  stack,
  vaultHasCopy,
} from "../siteMarks";
import type { FlowPhase } from "../siteMarks";

// Data-driven site-map renderer: draws whatever regions the backend sends,
// so a bigger or different deployment is data (anatomy.py), not code —
// same principle as the other twins' ChassisView/RackView. The `active`
// set lights regions up during lifecycle playback.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["workload", "backup", "appliance", "gap", "analytics", "recovery", "mgmt"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// The shared error token (packages/twin-ui tokens.css). The label uses a
// lighter tint of it, because the token itself is too dark to read on the
// diagram's dark fill.
const ERROR = "var(--dell-error, #ce1126)";
const ERROR_TEXT = "#ff8a96";
const FAILED_FILL = "#3a1218";

// The data-path marks (DCI-391). Unlit hops are the orientation labels' grey,
// faint; a lit hop is the accent with the shared moving dash (motion.css).
const HOP_DIM = "#8494aa";
const HEAD = 1.2; // arrowhead length, map units
const STACK_SHARE = 0.66; // tallest bar, as a share of the appliance's height
const BAR_W = 5;

function arrowHead(x1: number, y1: number, x2: number, y2: number): string {
  const len = Math.hypot(x2 - x1, y2 - y1) || 1;
  const ux = (x2 - x1) / len;
  const uy = (y2 - y1) / len;
  const bx = x2 - ux * HEAD;
  const by = y2 - uy * HEAD;
  const px = -uy * HEAD * 0.5;
  const py = ux * HEAD * 0.5;
  return `${x2},${y2} ${bx + px},${by + py} ${bx - px},${by - py}`;
}

export function SiteView({
  anatomy,
  active,
  failed,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  phase,
  logicalTb,
  storedTb,
  maxLogicalTb,
  vaultLogicalTb,
  vaultStoredTb,
  gapNote,
}: {
  anatomy: SiteAnatomy;
  active?: Set<string>;
  // Regions in an alert condition (failure scenarios): drawn in the error
  // colour with a dashed outline, so they never read as ordinary activity.
  failed?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here), and a per-region layer look — ghost opacity plus an offset.
  // Without them the map draws exactly as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // The lifecycle step being played (DCI-391). With `phase` the map also
  // draws the data path's hops, the written-over-kept stack on each Data
  // Domain and the Retention Lock badge; without it nothing extra is drawn.
  phase?: FlowPhase;
  logicalTb?: number;
  storedTb?: number;
  // The tallest written figure the trace reaches: the stacks' shared scale.
  maxLogicalTb?: number;
  // What the vault holds, when that differs from production's figures.
  // A null written figure draws the kept bar alone.
  vaultLogicalTb?: number | null;
  vaultStoredTb?: number;
  // A short line under the gap's name ("open 6.3 h").
  gapNote?: string;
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
  // With a trace step, the map's description opens with what is moving on
  // it; the shared hook builds the rest (regions, what is lit, the keys).
  const labelOf = (id: string) => anatomy.regions.find((r) => r.id === id)?.label ?? id;
  const activeIds = active ? [...active] : [];
  const lit = phase ? hopsLit(phase, activeIds) : null;
  const a11yMap = useAccessibleMap({
    name: phase
      ? `${flowSummary(phase, activeIds, labelOf)} ${anatomy.name}`
      : anatomy.name,
    regions: anatomy.regions,
    active,
    selected,
    onSelect,
    panZoom,
  });
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: SiteRegion) => r.x + MARGIN;
  const ry = (r: SiteRegion) => r.y + MARGIN;

  // A camera box maps to the same framing scaled down, so the whole-map box
  // reproduces the default viewBox exactly and a tween never jumps.
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  // The orientation labels tell a newcomer which half is which, so a zoomed
  // camera must not clip them. Zoomed in, they ride the bottom corners of the
  // frame, scaled with it, and each shows only while its half is in view.
  const zoom = camera ? camera.h / anatomy.height : 1;
  const zoomed = !!camera && zoom < 0.999;
  const gap = anatomy.regions.find((r) => r.kind === "gap");
  const gapLeft = gap ? gap.x + MARGIN : W / 2;
  const gapRight = gap ? gap.x + gap.w + MARGIN : W / 2;
  const viewLeft = camera ? camera.x : 0;
  const viewRight = camera ? camera.x + camera.w + 2 * MARGIN : W;
  const viewBottom = camera
    ? camera.y + camera.h + (2 * MARGIN + 4) * zoom
    : H + 4;
  const labelY = zoomed ? viewBottom - 1.4 * zoom : H + 2.6;
  const labelSize = 1.7 * zoom;
  const showProduction = !zoomed || viewLeft < gapLeft - 4;
  const showVault = !zoomed || viewRight > gapRight + 4;
  // Only one half in view: the short name fits whatever the frame width.
  const vaultLabel =
    zoomed && showProduction && camera!.w < anatomy.width * 0.75
      ? "VAULT"
      : "CYBER RECOVERY VAULT — BEYOND THE GAP";

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name} site map`}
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
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.05;
        const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.05;
        const fontSize = hSize;
        const stroke = isFailed
          ? ERROR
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
              (isActive ? "an-region region-active" : "an-region") +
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
              strokeWidth={isFailed ? 0.7 : isSel || isActive ? 0.5 : 0.25}
              strokeDasharray={isFailed ? "1.6 0.9" : undefined}
            />
            {isFailed && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h - 1.4}
                textAnchor="middle"
                fill={ERROR_TEXT}
                fontSize={1.5}
                letterSpacing={0.2}
              >
                SPACE ALERT
              </text>
            )}
            {showVLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h / 2}
                textAnchor="middle"
                fill={
                  isFailed ? ERROR_TEXT : isSel || isActive ? "var(--accent)" : style.text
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
                  isFailed ? ERROR_TEXT : isSel || isActive ? "var(--accent)" : style.text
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
      {phase && lit && (
        <g className="site-marks" pointerEvents="none">
          {HOPS.map((hop) => {
            const on = lit.has(hop.id);
            const segs = hopSegments(hop, anatomy.regions, on);
            if (!segs) return null;
            const last = segs[segs.length - 1];
            return (
              <g
                key={hop.id}
                className={on ? "site-hop site-hop-lit flow-mid" : "site-hop"}
                data-hop={hop.id}
                opacity={on ? 1 : 0.5}
              >
                {on && <title>{hopTitle(hop, labelOf)}</title>}
                {segs.map((g, i) => (
                  <line
                    key={i}
                    x1={g.x1 + MARGIN}
                    y1={g.y1 + MARGIN}
                    x2={g.x2 + MARGIN - (i === segs.length - 1 ? Math.sign(g.x2 - g.x1) * HEAD * 0.8 : 0)}
                    y2={g.y2 + MARGIN}
                    stroke={on ? "var(--accent)" : HOP_DIM}
                    strokeWidth={on ? 0.55 : 0.25}
                    strokeDasharray={on ? "1.5 0.75" : undefined}
                    // The hop draws its own arrowhead in both motion modes,
                    // so the shared reduced-motion marker is not added twice.
                    style={{ markerEnd: "none" }}
                  />
                ))}
                <polygon
                  points={arrowHead(
                    last.x1 + MARGIN,
                    last.y1 + MARGIN,
                    last.x2 + MARGIN,
                    last.y2 + MARGIN,
                  )}
                  fill={on ? "var(--accent)" : HOP_DIM}
                />
              </g>
            );
          })}
          {anatomy.regions
            .filter((r) => r.kind === "appliance")
            .map((r) => {
              // Production is the appliance left of the gap; the other is the vault.
              const isVault = gap ? r.x > gap.x : false;
              if (isVault && !vaultHasCopy(phase)) return null;
              const written = isVault
                ? vaultLogicalTb === undefined
                  ? logicalTb ?? 0
                  : vaultLogicalTb
                : logicalTb ?? 0;
              const kept = isVault ? vaultStoredTb ?? storedTb ?? 0 : storedTb ?? 0;
              const bars = stack(written, kept, maxLogicalTb);
              const text = KIND_STYLE[r.kind].text;
              const cx = rx(r) + r.w / 2;
              const bottom = ry(r) + r.h - 6.2;
              const full = r.h * STACK_SHARE;
              const showLock = isVault && locked(phase);
              const fmt = (v: number) => `${Math.round(v * 100) / 100} TB`;
              return (
                <g key={r.id} className="site-stack" data-stack={r.id}>
                  {showLock && (
                    <g className="site-lock" fill="none" stroke={text} strokeWidth={0.3}>
                      <path
                        d={`M ${rx(r) + r.w - 3.2} ${ry(r) + 5} v -0.7 a 0.7 0.7 0 0 1 1.4 0 v 0.7`}
                      />
                      <rect
                        x={rx(r) + r.w - 3.5}
                        y={ry(r) + 5}
                        width={2}
                        height={1.5}
                        rx={0.25}
                        fill={text}
                        stroke="none"
                      />
                      <text
                        x={rx(r) + r.w - 4.1}
                        y={ry(r) + 6.3}
                        textAnchor="end"
                        fill={text}
                        stroke="none"
                        fontSize={1.4}
                      >
                        locked
                      </text>
                    </g>
                  )}
                  {bars && (
                    <>
                      {bars.ratio && (
                        <>
                          <rect
                            x={cx - 0.5 - BAR_W}
                            y={bottom - full * bars.logical}
                            width={BAR_W}
                            height={full * bars.logical}
                            fill="none"
                            stroke={text}
                            strokeWidth={0.3}
                          />
                          <text
                            x={cx - 0.5 - BAR_W / 2}
                            y={bottom - full * bars.logical - 0.8}
                            textAnchor="middle"
                            fill={text}
                            fontSize={1.4}
                          >
                            {fmt(written ?? 0)}
                          </text>
                          <text
                            x={cx - 0.5 - BAR_W / 2}
                            y={bottom + 1.7}
                            textAnchor="middle"
                            fill={text}
                            fontSize={1.3}
                          >
                            written
                          </text>
                        </>
                      )}
                      <rect
                        x={bars.ratio ? cx + 0.5 : cx - BAR_W / 2}
                        y={bottom - full * bars.stored}
                        width={BAR_W}
                        height={full * bars.stored}
                        fill={text}
                      />
                      <text
                        x={bars.ratio ? cx + 0.5 + BAR_W / 2 : cx}
                        y={bottom - full * bars.stored - 0.8}
                        textAnchor="middle"
                        fill={text}
                        fontSize={1.4}
                      >
                        {fmt(kept)}
                      </text>
                      <text
                        x={bars.ratio ? cx + 0.5 + BAR_W / 2 : cx}
                        y={bottom + 1.7}
                        textAnchor="middle"
                        fill={text}
                        fontSize={1.3}
                      >
                        kept
                      </text>
                      {bars.ratio && (
                        <text
                          x={cx}
                          y={bottom + 4.2}
                          textAnchor="middle"
                          fill={text}
                          fontSize={1.4}
                        >
                          {bars.ratio} in this story
                        </text>
                      )}
                    </>
                  )}
                </g>
              );
            })}
          {gap && gapNote && (
            <text
              className="site-gap-note"
              x={rx(gap) + gap.w / 2}
              y={ry(gap) + gap.h - 1.5}
              textAnchor="middle"
              fill={active?.has(gap.id) ? "var(--accent)" : KIND_STYLE[gap.kind].text}
              fontSize={1.35}
            >
              {gapNote}
            </text>
          )}
        </g>
      )}
      {/* Orientation: production on the left, the vault beyond the gap. */}
      {zoomed && (showProduction || showVault) && (
        <rect
          x={viewLeft}
          y={labelY - 2.2 * zoom}
          width={viewRight - viewLeft}
          height={3.6 * zoom}
          fill="#0d1420"
          opacity={0.85}
        />
      )}
      {showProduction && (
        <text
          x={zoomed ? viewLeft + MARGIN * zoom : MARGIN}
          y={labelY}
          fill="#8494aa"
          fontSize={labelSize}
          letterSpacing={0.3 * zoom}
        >
          PRODUCTION
        </text>
      )}
      {showVault && (
        <text
          x={zoomed ? viewRight - MARGIN * zoom : W - MARGIN}
          y={labelY}
          textAnchor="end"
          fill="#8494aa"
          fontSize={labelSize}
          letterSpacing={0.3 * zoom}
        >
          {vaultLabel}
        </text>
      )}
    </svg>
    </MapFrame>
  );
}

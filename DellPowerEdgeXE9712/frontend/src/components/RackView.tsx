import type { PowerOnState, RackAnatomy, RackRegion, RegionKind } from "../types";
import { branchRungs, domainSeal, drawnTrays, gpuPips, restSpan } from "../rackGlyphs";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven rack floorplan renderer: draws whatever regions the backend
// sends, so a bigger or different rack is data (anatomy.py), not code —
// same principle as the GPU app's AnatomyView and the chassis twins'
// ChassisView. The `active` set lights regions up during power-on playback.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["gpu", "compute", "network", "nvswitch", "cooling", "power", "management"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// The gate layers (DCI-146). Hollow marks take the rack's own background.
const GATE_HOLLOW = "#0d1420";
const GATE_FAULT_FILL = "#3a1016";
const GATE_MUTED = "#8494aa";
const RUNG_W = 3; // drawn-tray rung, anatomy units
const RUNG_H = 1.6;
const REST_RUNG_H = 0.36;
const PIP_W = 3;
const PIP_H = 2.4;

export function RackView({
  anatomy,
  active,
  failed,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  state,
}: {
  anatomy: RackAnatomy;
  active?: Set<string>;
  // Faulted regions, drawn in the error colour instead of lit.
  failed?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel. Without them the
  // rack draws exactly as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // The trace step to draw the gate from: a rung per coolant branch, four GPU
  // pips per drawn tray and the domain seal. Without it none of that is drawn.
  state?: PowerOnState | null;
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
  const rx = (r: RackRegion) => r.x + MARGIN;
  const ry = (r: RackRegion) => r.y + MARGIN;
  // A camera box maps to the same framing scaled down, so the whole-map box
  // reproduces the default viewBox exactly and a tween never jumps.
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name} rack floorplan`}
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
        const isFailed = failed?.has(r.id) ?? false;
        const isActive = !isFailed && (active?.has(r.id) ?? false);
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
              isFailed
                ? "an-region region-failed"
                : isActive
                  ? "an-region region-active"
                  : "an-region"
            }
            onClick={(e) => {
              e.stopPropagation();
              onSelect?.(isSel ? null : r.id);
            }}
            onMouseMove={(e) => onHover?.(r.id, e.clientX, e.clientY)}
            onMouseLeave={() => onHover?.(null, 0, 0)}
            style={
              look
                ? {
                    opacity: look.opacity,
                    transform: `translate(${look.dx}px, ${look.dy}px)`,
                  }
                : undefined
            }
          >
            <rect
              x={rx(r)}
              y={ry(r)}
              width={r.w}
              height={r.h}
              rx={0.8}
              fill={
                isFailed
                  ? "#3a1016"
                  : isActive
                    ? KIND_ACTIVE_FILL[r.kind]
                    : style.fill
              }
              stroke={stroke}
              strokeWidth={isSel || isActive || isFailed ? 0.5 : 0.25}
              strokeDasharray={isFailed ? "1.2 0.6" : undefined}
            />
            {isFailed && (
              <title>{`${r.label} — faulted at this step`}</title>
            )}
            {showVLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h / 2}
                textAnchor="middle"
                fill={
                  isFailed
                    ? "color-mix(in srgb, var(--dell-error) 55%, white)"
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
                    ? "color-mix(in srgb, var(--dell-error) 55%, white)"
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
      {state && (
        <GateLayers anatomy={anatomy} state={state} regionLook={regionLook} />
      )}
      {/* Orientation: front-of-rack elevation; the liquid loop frames the right edge. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        FRONT — compute &amp; NVLink switch trays
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        RIGHT EDGE — coolant manifolds
      </text>
    </svg>
    </MapFrame>
  );
}

// The gate, drawn over the regions from one trace step. Layout comes from
// rackGlyphs.ts; nothing here is clickable, so clicks reach the regions.
function GateLayers({
  anatomy,
  state,
  regionLook,
}: {
  anatomy: RackAnatomy;
  state: PowerOnState;
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
}) {
  const rungs = branchRungs(state, anatomy);
  const pips = gpuPips(state, anatomy);
  const seal = domainSeal(state, anatomy);
  const trays = drawnTrays(anatomy);
  const span = restSpan(anatomy);
  const cool = KIND_STYLE.cooling;
  const gpu = KIND_STYLE.gpu;
  const sw = KIND_STYLE.nvswitch;
  const M = MARGIN;
  // A layer takes the look of the region it sits on, so the tour's peel
  // carries it away with that region.
  const lookStyle = (id: string) => {
    const look = regionLook?.(id);
    return look
      ? { opacity: look.opacity, transform: `translate(${look.dx}px, ${look.dy}px)` }
      : undefined;
  };
  const rest = rungs.filter((r) => r.drawnTray === null);
  const restVerified = rest.filter((r) => r.state === "verified").length;
  const rungFill = (st: string) =>
    st === "verified" ? cool.text : st === "faulted" ? GATE_FAULT_FILL : GATE_HOLLOW;
  const rungStroke = (st: string) =>
    st === "verified" ? cool.text : st === "faulted" ? "var(--dell-error)" : cool.stroke;
  const litCount = pips.filter((p) => p.lit).length;
  const mid = (seal.x0 + seal.x1) / 2;
  const sealY = seal.y - 0.6;
  const sealColour = seal.closed ? sw.text : GATE_MUTED;
  const OPEN_GAP = 9; // half-width of the break in an open seal
  return (
    <g className="rack-gate" pointerEvents="none">
      <g className="rack-rungs" style={lookStyle("manifold")}>
        {rungs
          .filter((r) => r.drawnTray !== null)
          .map((r) => (
            <g
              key={r.branch}
              className={`rack-rung rack-rung-${r.state}`}
              data-tray={r.drawnTray}
            >
              <title>{`Tray ${r.drawnTray!.slice(1)} coolant branch: ${
                r.state === "verified"
                  ? "verified"
                  : r.state === "faulted"
                    ? "faulted"
                    : "not yet verified"
              }`}</title>
              <rect
                x={r.x - RUNG_W / 2 + M}
                y={r.y - RUNG_H / 2 + M}
                width={RUNG_W}
                height={RUNG_H}
                rx={0.3}
                fill={rungFill(r.state)}
                stroke={rungStroke(r.state)}
                strokeWidth={0.25}
              />
              {r.state === "faulted" && (
                <path
                  d={`M ${r.x - 0.9 + M} ${r.y - 0.5 + M} l 1.8 1 m 0 -1 l -1.8 1`}
                  stroke="var(--dell-error)"
                  strokeWidth={0.3}
                  fill="none"
                />
              )}
            </g>
          ))}
        <g className="rack-rungs-rest">
          {rest.map((r) => (
            <rect
              key={r.branch}
              className={`rack-rung rack-rung-${r.state}`}
              x={r.x - RUNG_W / 2 + M}
              y={r.y - REST_RUNG_H / 2 + M}
              width={RUNG_W}
              height={REST_RUNG_H}
              fill={rungFill(r.state)}
              stroke={rungStroke(r.state)}
              strokeWidth={0.1}
            />
          ))}
        </g>
        {/* On a narrow screen the undrawn rungs are one bar (styles.css). */}
        <rect
          className="rack-rungs-bar"
          x={span.x - RUNG_W / 2 + M}
          y={span.y0 + 0.6 + M}
          width={RUNG_W}
          height={span.y1 - span.y0 - 1.2}
          rx={0.3}
          fill={restVerified === rest.length ? cool.text : GATE_HOLLOW}
          stroke={restVerified === rest.length ? cool.text : cool.stroke}
          strokeWidth={0.25}
        />
        <text
          className="rack-rungs-label"
          x={span.x + 2 + M}
          y={span.y1 + 1.9 + M}
          textAnchor="end"
          fill={GATE_MUTED}
          fontSize={1.4}
          letterSpacing={0.1}
        >
          <title>
            One rung per tray coolant branch. The order is this drawing's, not
            Dell's or NVIDIA's numbering.
          </title>
          {`${rest.length} trays not drawn · ${restVerified} of ${rest.length} branches verified`}
        </text>
      </g>
      {trays.map((tray) => {
        const mine = pips.filter((p) => p.tray === tray);
        const lit = mine.some((p) => p.lit);
        const rung = rungs.find((r) => r.drawnTray === tray)!;
        // The tray's right edge: where its row ends before the manifold.
        const edge = Math.max(
          ...anatomy.regions
            .filter((q) => q.id.endsWith(`-${tray}`))
            .map((q) => q.x + q.w),
        );
        return (
          <g key={tray} className="rack-tray-gate" style={lookStyle(`gpu-${tray}`)}>
            {mine.map((p) => (
              <rect
                key={p.slot}
                className={p.lit ? "rack-pip rack-pip-lit" : "rack-pip"}
                x={p.x - PIP_W / 2 + M}
                y={p.y - PIP_H / 2 + M}
                width={PIP_W}
                height={PIP_H}
                rx={0.4}
                fill={p.lit ? gpu.text : GATE_HOLLOW}
                stroke={p.lit ? gpu.text : gpu.stroke}
                strokeWidth={0.25}
              />
            ))}
            {/* Powered because the branch is verified: the stub is that "because". */}
            {lit && (
              <rect
                className="rack-stub"
                x={edge + M}
                y={rung.y - 0.2 + M}
                width={rung.x - RUNG_W / 2 - edge}
                height={0.4}
                fill={cool.text}
              />
            )}
          </g>
        );
      })}
      <g
        className={seal.closed ? "rack-seal rack-seal-closed" : "rack-seal rack-seal-open"}
        style={lookStyle("nvswitch-a")}
      >
        <title>{`${litCount} of ${pips.length} drawn GPUs powered; the NVLink domain is ${
          seal.closed ? "fused" : "not fused"
        }`}</title>
        {seal.closed ? (
          <path
            d={`M ${seal.x0 + M} ${seal.y + M} V ${sealY + M} H ${seal.x1 + M} V ${seal.y + M}`}
            stroke={sealColour}
            strokeWidth={0.4}
            fill="none"
          />
        ) : (
          <path
            d={
              `M ${seal.x0 + M} ${seal.y + M} V ${sealY + M} H ${mid - OPEN_GAP + M} ` +
              `M ${mid + OPEN_GAP + M} ${sealY + M} H ${seal.x1 + M} V ${seal.y + M}`
            }
            stroke={sealColour}
            strokeWidth={0.4}
            strokeDasharray="1.2 0.8"
            fill="none"
          />
        )}
        <text
          className="rack-seal-label"
          x={mid + M}
          y={sealY - 0.5 + M}
          textAnchor="middle"
          fill={sealColour}
          fontSize={1.4}
          letterSpacing={0.12}
        >
          {seal.label}
        </text>
      </g>
    </g>
  );
}

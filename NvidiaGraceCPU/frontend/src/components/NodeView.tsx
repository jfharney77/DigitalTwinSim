import type { NodeAnatomy, NodeRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven node map renderer: draws whatever regions the backend sends,
// so a different node is data (anatomy.py), not code — same principle as the
// GPU app's AnatomyView and the other twins' chassis views. The `active` set
// lights regions up during playback. The module outline is derived from the
// regions flagged `onModule`: it is their bounding box, and it holds the
// processors, the link between them and all of the memory, which is the
// lesson. Each memory bank draws short connections to the processor beside
// it. The rack strip at the bottom draws one tick per mounting position.
// Regions of kind "ghost" are the other design's parts: always dashed, drawn
// under everything else, and never lit, whatever the trace says.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["storage", "cooling", "cpu", "memory", "c2c", "riser", "network", "management", "power", "feed", "rack", "ghost"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const MODULE_PAD = 1.4;
// Connections drawn between each memory bank and its processor.
const LINES_PER_BANK = 5;
// Mounting positions drawn in the rack strip (a 42-unit rack of 1U nodes).
const RACK_POSITIONS = 42;

export interface RackFill {
  racked: number;
  online: number;
  watts: number;
  budget: number;
}

export function NodeView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  rack,
  overlay,
  moduleCaption,
}: {
  anatomy: NodeAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel. Without them the
  // map draws exactly as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // The rack's state at the current trace step; without it the strip is
  // drawn empty.
  rack?: RackFill;
  // Drawn over the regions, in the map's own coordinates (the compare
  // view's outlines).
  overlay?: React.ReactNode;
  // The line on the outline around the module. The compare view passes the
  // counterfactual's; without it the map prints its own, as before.
  moduleCaption?: string;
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
  const rx = (r: NodeRegion) => r.x + MARGIN;
  const ry = (r: NodeRegion) => r.y + MARGIN;
  // The module outline: one box around everything flagged onModule.
  const onModule = anatomy.regions.filter((r) => r.onModule);
  const cpus = anatomy.regions.filter((r) => r.kind === "cpu");
  // Only memory on the module is wired straight to the processor beside it.
  const banks = anatomy.regions.filter((r) => r.kind === "memory" && r.onModule);
  const box =
    onModule.length > 0
      ? {
          x0: Math.min(...onModule.map((r) => r.x)),
          y0: Math.min(...onModule.map((r) => r.y)),
          x1: Math.max(...onModule.map((r) => r.x + r.w)),
          y1: Math.max(...onModule.map((r) => r.y + r.h)),
        }
      : null;
  const moduleLit = onModule.some((r) => active?.has(r.id) ?? false);
  const moduleLook = cpus[0] ? regionLook?.(cpus[0].id) : undefined;
  // Memory connections: from each bank to the processor in its own row.
  const links = banks.flatMap((bank) => {
    const cy = bank.y + bank.h / 2;
    const cpu = [...cpus].sort(
      (a, b) => Math.abs(a.y + a.h / 2 - cy) - Math.abs(b.y + b.h / 2 - cy),
    )[0];
    if (!cpu) return [];
    const left = bank.x < cpu.x;
    const x1 = left ? bank.x + bank.w : bank.x;
    const x2 = left ? cpu.x : cpu.x + cpu.w;
    const lit = (active?.has(bank.id) ?? false) && (active?.has(cpu.id) ?? false);
    return Array.from({ length: LINES_PER_BANK }, (_, k) => {
      const y = bank.y + (bank.h * (k + 1)) / (LINES_PER_BANK + 1);
      return { key: `${bank.id}-${k}`, x1, x2, y, lit };
    });
  });
  // A camera box maps to the same framing scaled down, so the whole-map box
  // reproduces the default viewBox exactly and a tween never jumps.
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + 2 * MARGIN * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H}`;
  const nodeBottom = Math.max(
    ...anatomy.regions
      .filter((r) => r.kind !== "feed" && r.kind !== "rack")
      .map((r) => r.y + r.h),
  );

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name} map`}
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
      {/* The module, outlined under its parts: processors, link and memory
          all sit inside it. */}
      <g
        className="module-outline"
        pointerEvents="none"
        style={moduleLook ? { opacity: moduleLook.opacity } : undefined}
      >
        {box && (
          <>
            <rect
              x={box.x0 + MARGIN - MODULE_PAD}
              y={box.y0 + MARGIN - MODULE_PAD - 1.6}
              width={box.x1 - box.x0 + 2 * MODULE_PAD}
              height={box.y1 - box.y0 + 2 * MODULE_PAD + 1.6}
              rx={1}
              fill="#101a2a"
              stroke={moduleLit ? "var(--accent)" : "#3a4a6b"}
              strokeOpacity={moduleLit ? 0.7 : 0.8}
              strokeWidth={0.22}
              strokeDasharray={moduleLit ? undefined : "1 0.7"}
            />
            <text
              x={box.x0 + MARGIN - MODULE_PAD + 0.8}
              y={box.y0 + MARGIN - MODULE_PAD - 0.2}
              fill={moduleLit ? "var(--accent)" : "#6b7f9c"}
              fontSize={1.25}
              letterSpacing={0.15}
            >
              {moduleCaption ?? "ONE MODULE · no DIMM slots"}
            </text>
          </>
        )}
        {links.map((c) => (
          <line
            key={c.key}
            x1={c.x1 + MARGIN}
            y1={c.y + MARGIN}
            x2={c.x2 + MARGIN}
            y2={c.y + MARGIN}
            stroke={c.lit ? "var(--accent)" : "#4a4066"}
            strokeOpacity={c.lit ? 0.9 : 0.7}
            strokeWidth={c.lit ? 0.35 : 0.2}
          />
        ))}
      </g>
      {[
        ...anatomy.regions.filter((r) => r.kind === "ghost"),
        ...anatomy.regions.filter((r) => r.kind !== "ghost"),
      ].map((r) => {
        const style = KIND_STYLE[r.kind];
        const ghost = r.kind === "ghost";
        const isSel = r.id === selected;
        const isActive = !ghost && (active?.has(r.id) ?? false);
        const look = regionLook?.(r.id);
        // Fit the label to the region: shrink to fit horizontally, fall back
        // to a rotated label for tall-narrow blocks, else tooltip only.
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.05;
        const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.05;
        const fontSize = hSize;
        const stroke = isSel
          ? "var(--accent)"
          : isActive
            ? "var(--accent)"
            : style.stroke;
        return (
          <g
            key={r.id}
            {...a11yMap.region(r.id)}
            className={isActive ? "an-region region-active" : "an-region"}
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
              fill={isActive ? KIND_ACTIVE_FILL[r.kind] : style.fill}
              stroke={stroke}
              strokeWidth={isSel || isActive ? 0.5 : 0.25}
              strokeDasharray={ghost ? "1.2 0.9" : undefined}
            />
            {showVLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h / 2}
                textAnchor="middle"
                fill={isSel || isActive ? "var(--accent)" : style.text}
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
                fill={isSel || isActive ? "var(--accent)" : style.text}
                fontSize={fontSize}
                letterSpacing={0.12}
              >
                {r.label}
              </text>
            )}
            {/* The feed: a bar of the budget in use. */}
            {r.kind === "feed" && (
              <g pointerEvents="none">
                <rect
                  x={rx(r) + 1.5}
                  y={ry(r) + r.h - 4.6}
                  width={r.w - 3}
                  height={2.2}
                  rx={0.4}
                  fill="#0d1420"
                  stroke={style.stroke}
                  strokeWidth={0.15}
                />
                {rack && rack.budget > 0 && rack.watts > 0 && (
                  <rect
                    className="feed-used"
                    x={rx(r) + 1.5}
                    y={ry(r) + r.h - 4.6}
                    width={(r.w - 3) * Math.min(rack.watts / rack.budget, 1)}
                    height={2.2}
                    rx={0.4}
                    fill="var(--accent)"
                    fillOpacity={0.75}
                  />
                )}
                <text
                  x={rx(r) + r.w / 2}
                  y={ry(r) + r.h - 0.9}
                  textAnchor="middle"
                  fill={style.text}
                  fontSize={1.2}
                >
                  {rack
                    ? `${rack.watts.toLocaleString("en-US")} W in use`
                    : "0 W in use"}
                </text>
              </g>
            )}
            {/* The rack: one tick per mounting position; racked nodes are
                filled and nodes at load are bright. */}
            {r.kind === "rack" && (
              <g pointerEvents="none">
                {Array.from({ length: RACK_POSITIONS }, (_, i) => {
                  const pitch = (r.w - 2) / RACK_POSITIONS;
                  const racked = rack ? i < rack.racked : false;
                  // The node in focus is position 0; it is the one that
                  // drops out during the fault.
                  const online = rack
                    ? racked &&
                      (rack.online >= rack.racked ? true : i > 0)
                    : false;
                  return (
                    <rect
                      key={i}
                      className={
                        online ? "rack-pos online" : racked ? "rack-pos racked" : "rack-pos"
                      }
                      x={rx(r) + 1 + i * pitch}
                      y={ry(r) + 4}
                      width={pitch * 0.72}
                      height={r.h - 5.2}
                      rx={0.2}
                      fill={online ? "var(--accent)" : racked ? "#34466b" : "none"}
                      fillOpacity={online ? 0.8 : 1}
                      stroke={racked ? "none" : "#2a364f"}
                      strokeWidth={0.12}
                    />
                  );
                })}
              </g>
            )}
          </g>
        );
      })}
      {/* Orientation, in the gap between the node and the rack strip. */}
      <text
        x={MARGIN}
        y={MARGIN + nodeBottom + 2.6}
        fill="#5a6b82"
        fontSize={1.5}
        letterSpacing={0.3}
      >
        ONE NODE FROM ABOVE — front at the left
      </text>
      <text
        x={W - MARGIN}
        y={MARGIN + nodeBottom + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.5}
        letterSpacing={0.3}
      >
        BELOW — the rack these nodes share one power feed in
      </text>
      {overlay}
    </svg>
    </MapFrame>
  );
}

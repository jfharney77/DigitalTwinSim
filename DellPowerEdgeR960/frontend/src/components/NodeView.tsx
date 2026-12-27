import type { NodeAnatomy, NodeRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";
import { onlineSockets, pairLinks, ringArcs } from "../accessGlyphs";
import { TrafficOverlay } from "./TrafficOverlay";
import { CapOverlay } from "./CapOverlay";
import type { SocketBar } from "../capBars";

// Data-driven map renderer: draws whatever regions the backend sends, so a
// different server is data (anatomy.py), not code. The `active` set lights
// regions up during playback. Three faint outlines are derived from the
// regions: the two processor boards (by each region's socket number) and the
// column of PCIe slots. Memory banks draw their DIMM slots from the bank's
// own `slots` and `channels`, two to a channel.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["storage", "cooling", "cpu", "memory", "interconnect", "pcie", "management", "power"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const OUTLINE_PAD = 1.2;
const SLOT_TOP = 4.4; // room for the bank's label above its slots

function boundsOf(rs: NodeRegion[]) {
  if (rs.length === 0) return null;
  return {
    x0: Math.min(...rs.map((r) => r.x)),
    y0: Math.min(...rs.map((r) => r.y)),
    x1: Math.max(...rs.map((r) => r.x + r.w)),
    y1: Math.max(...rs.map((r) => r.y + r.h)),
  };
}

export function NodeView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  traffic,
  cap,
}: {
  anatomy: NodeAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel. Without them the
  // floorplan draws exactly as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // The trace page, while queries run (DCI-216): draw where the accesses go
  // over the floorplan. All three are trace fields.
  traffic?: { localPer10k: number; linkUtilPermille: number; activeRegions: string[] } | null;
  // The power-cap page (DCI-253): a clock bar and a watts bar on each
  // processor, and one sentence added to the map's description. Estimates.
  cap?: { bars: SocketBar[]; summary: string } | null;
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
  // Sockets grouped by the row they are drawn in: one row per board.
  const socketed = anatomy.regions.filter((r) => r.socket > 0);
  const rows = [...new Set(socketed.map((r) => r.y))].sort((p, q) => p - q);
  const boards = rows.map((y) => {
    const mine = socketed.filter((r) => r.y === y);
    const cpus = [...new Set(mine.map((r) => r.socket))].sort((p, q) => p - q);
    // The board's name is the second half of its processors' labels.
    const name = (mine.find((r) => r.kind === "cpu")?.label.split(" · ")[1] ?? "").toUpperCase();
    return {
      key: `board-${y}`,
      box: boundsOf(mine),
      label: `${name} · CPU ${cpus.join(" AND ")}`,
    };
  });
  const slots = anatomy.regions.filter((r) => r.id.startsWith("pcie-"));
  const outlines = [
    ...boards,
    {
      key: "pcie",
      box: boundsOf(slots),
      label: slots.length > 0 ? `${slots.length} × ${slots[0].label}` : "",
    },
  ];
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
      aria-label={cap ? `${anatomy.name} map. ${cap.summary}` : `${anatomy.name} map`}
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
      {/* The rack column and the server chassis, outlined under their
          parts and labelled above. */}
      <g className="group-outline" pointerEvents="none">
        {outlines.map(
          (o) =>
            o.box && (
              <g key={o.key}>
                <rect
                  x={o.box.x0 + MARGIN - OUTLINE_PAD}
                  y={o.box.y0 + MARGIN - OUTLINE_PAD}
                  width={o.box.x1 - o.box.x0 + 2 * OUTLINE_PAD}
                  height={o.box.y1 - o.box.y0 + 2 * OUTLINE_PAD}
                  rx={1}
                  fill="#101a2a"
                  stroke="#3a4a6b"
                  strokeOpacity={0.8}
                  strokeWidth={0.22}
                  strokeDasharray="1 0.7"
                />
                <text
                  x={o.box.x0 + MARGIN - OUTLINE_PAD}
                  // The lower board's name moves below it while the links are
                  // drawn, so they do not run through it.
                  y={
                    traffic && o.key.startsWith("board-") && o.box.y0 > anatomy.height / 2
                      ? o.box.y1 + MARGIN + OUTLINE_PAD + 2
                      : o.box.y0 + MARGIN - OUTLINE_PAD - 1
                  }
                  fill="#8494aa"
                  fontSize={1.6}
                  letterSpacing={0.3}
                >
                  {o.label}
                </text>
              </g>
            ),
        )}
      </g>
      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const look = regionLook?.(r.id);
        // Fit the label to the region: shrink to fit horizontally, fall back
        // to a rotated label for tall-narrow blocks, else tooltip only.
        // Under the traffic overlay the processors and the links block give
        // up their own labels: the overlay writes on those rectangles.
        const covered =
          (!!traffic && (r.kind === "cpu" || r.kind === "interconnect")) || (!!cap && r.kind === "cpu");
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const showLabel = !covered && !!r.label && r.h > 3.4 && hSize >= 1.05;
        const showVLabel = !covered && !showLabel && !!r.label && r.w >= 3 && vSize >= 1.05;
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
            />
            {r.slots > 0 && r.channels > 0 && (
              // The bank's DIMM slots, from data: `channels` groups of
              // `slots / channels` sticks each.
              <g pointerEvents="none">
                {Array.from({ length: r.slots }, (_, i) => {
                  const per = r.slots / r.channels;
                  const group = (r.h - SLOT_TOP - 1) / r.channels;
                  const stick = (group * 0.62) / per;
                  const y =
                    ry(r) + SLOT_TOP + Math.floor(i / per) * group + (i % per) * stick * 1.25;
                  return (
                    <rect
                      key={i}
                      x={rx(r) + 1}
                      y={y}
                      width={r.w - 2}
                      height={stick * 0.8}
                      rx={0.2}
                      fill={isActive ? "var(--accent)" : style.stroke}
                      fillOpacity={isActive ? 0.55 : 0.5}
                    />
                  );
                })}
              </g>
            )}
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
          </g>
        );
      })}
      {traffic && (
        <TrafficOverlay
          regions={anatomy.regions}
          margin={MARGIN}
          ring={ringArcs(traffic.localPer10k)}
          online={onlineSockets(traffic.activeRegions)}
          links={pairLinks(onlineSockets(traffic.activeRegions), traffic.linkUtilPermille)}
        />
      )}
      {cap && <CapOverlay regions={anatomy.regions} margin={MARGIN} bars={cap.bars} />}
      {/* Orientation. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        FRONT · air enters here
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        REAR · the two boards are stacked in the chassis, drawn apart
      </text>
    </svg>
    </MapFrame>
  );
}

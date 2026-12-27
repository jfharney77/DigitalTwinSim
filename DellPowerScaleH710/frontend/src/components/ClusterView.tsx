import type { ClusterAnatomy, ClusterRegion, Limiter, NodeKind, Pool, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven cluster renderer: draws whatever regions the backend sends, so
// a different cluster is data (anatomy.py), not code. The `active` set lights
// regions up during playback.
//
// Three kinds of region carry a drawing of their pool's own numbers, all read
// from `anatomy.pools` (the engine's pools), never from constants here:
//   cpu      one block per core in a node, on a scale shared by all pools
//   media    one mark per drive, a row per node
//   metrics  the pool's three read ceilings as bars, the binding one lit
// And when a trace is playing, the file is a chip hung from the namespace
// over the pool that holds it; it slides when the policy moves it.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = [
  "namespace", "pool", "cpu", "media", "cache", "metrics", "interconnect", "policy",
];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently doing work in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const CEILINGS: readonly { key: Limiter; name: string }[] = [
  { key: "disk", name: "disk" },
  { key: "cpu", name: "cpu" },
  { key: "network", name: "net" },
];

function ceilingOf(p: Pool, key: Limiter): number {
  return key === "disk" ? p.diskCeilingMbps : key === "cpu" ? p.cpuCeilingMbps : p.networkCeilingMbps;
}

const fmt = (v: number) => v.toLocaleString("en-US");

export function ClusterView({
  anatomy,
  active,
  selected,
  filePool,
  fileName,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
}: {
  anatomy: ClusterAnatomy;
  active?: Set<string>;
  selected?: string | null;
  // The pool holding the file at the current trace step; draws the file chip.
  filePool?: NodeKind | null;
  fileName?: string;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates, and a per-region
  // look (ghosting + peel offset). Without them the map draws as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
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
  const rx = (r: ClusterRegion) => r.x + MARGIN;
  const ry = (r: ClusterRegion) => r.y + MARGIN;
  // The full frame is W x (H + 6.5): the map, its outline margin, and two
  // caption lines below. A camera box's size scales into that frame (so
  // every zoom keeps the frame's aspect), but its centre is placed where the
  // map actually draws it (map coords + MARGIN), then the box is clamped to
  // the frame.
  const FULL_H = H + 6.5;
  const sx = W / anatomy.width;
  const sy = FULL_H / anatomy.height;
  const clamp = (v: number, lo: number, hi: number) =>
    Math.min(Math.max(v, lo), Math.max(lo, hi));
  let viewBox = `0 0 ${W} ${FULL_H}`;
  if (camera) {
    const vw = Math.min(camera.w * sx, W);
    const vh = Math.min(camera.h * sy, FULL_H);
    const vx = clamp(camera.x + camera.w / 2 + MARGIN - vw / 2, 0, W - vw);
    const vy = clamp(camera.y + camera.h / 2 + MARGIN - vh / 2, 0, FULL_H - vh);
    viewBox = `${vx} ${vy} ${vw} ${vh}`;
  }

  const pools = anatomy.pools ?? [];
  const poolOf = (r: ClusterRegion): Pool | undefined =>
    pools.find((p) => r.id.endsWith(`-${p.id}`));
  // Shared scales, derived from the pools themselves.
  const maxCores = Math.max(1, ...pools.map((p) => p.coresPerNode));
  // Bars share one linear scale set by the hard-disk pools, so the H710 and
  // A310 bars compare by eye; a ceiling beyond it is drawn full and marked.
  const hdd = pools.filter((p) => p.id !== "flash");
  const barDomain =
    1.25 * Math.max(1, ...hdd.map((p) => Math.max(p.diskCeilingMbps, p.cpuCeilingMbps)));

  const namespace = anatomy.regions.find((r) => r.kind === "namespace");
  const fileHome = filePool
    ? anatomy.regions.find((r) => r.id === `pool-${filePool}`)
    : undefined;
  const namespaceActive = !!namespace && (active?.has(namespace.id) ?? false);

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name} cluster map`}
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
        const isNamespace = r.kind === "namespace";
        const look = regionLook?.(r.id);
        const pool = poolOf(r);
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.05;
        const fontSize = hSize;
        const lit = isSel || isActive;
        const stroke = lit ? "var(--accent)" : style.stroke;
        const ink = lit ? "var(--accent)" : style.text;
        const x0 = rx(r);
        const y0 = ry(r);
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
              x={x0}
              y={y0}
              width={r.w}
              height={r.h}
              rx={isNamespace ? 1.4 : 0.8}
              fill={isActive ? KIND_ACTIVE_FILL[r.kind] : style.fill}
              stroke={stroke}
              strokeWidth={lit ? 0.5 : isNamespace ? 0.4 : 0.25}
            />
            {showLabel && (
              <text
                x={x0 + r.w / 2}
                y={y0 + (r.h < 6 ? r.h / 2 + fontSize * 0.35 : 2.6)}
                textAnchor="middle"
                fill={ink}
                fontSize={fontSize}
                letterSpacing={0.12}
              >
                {r.label}
              </text>
            )}

            {/* One block per core in a node, on the scale of the largest node. */}
            {r.kind === "cpu" && pool && (
              <g pointerEvents="none" aria-hidden="true">
                {Array.from({ length: pool.coresPerNode }, (_, i) => {
                  const cell = (r.w - 2) / maxCores;
                  return (
                    <rect
                      key={i}
                      x={x0 + 1 + i * cell}
                      y={y0 + 3.6}
                      width={cell * 0.72}
                      height={1.5}
                      rx={0.15}
                      fill={ink}
                      opacity={lit ? 0.95 : 0.6}
                    />
                  );
                })}
              </g>
            )}

            {/* One mark per drive: a row for each node. */}
            {r.kind === "media" && pool && (
              <g pointerEvents="none" aria-hidden="true">
                {Array.from({ length: pool.nodes }, (_, row) =>
                  Array.from({ length: pool.drivesPerNode }, (_, col) => {
                    const cellW = (r.w - 2) / pool.drivesPerNode;
                    const cellH = (r.h - 4.4) / pool.nodes;
                    return (
                      <rect
                        key={`${row}-${col}`}
                        x={x0 + 1 + col * cellW}
                        y={y0 + 3.8 + row * cellH}
                        width={cellW * 0.7}
                        height={cellH * 0.68}
                        rx={0.12}
                        fill={ink}
                        opacity={lit ? 0.9 : 0.5}
                      />
                    );
                  }),
                )}
              </g>
            )}

            {/* The pool's three read ceilings; the binding one is lit. The
                "»" sits on the end of its own bar, so it takes the bar's
                opposite: dark on the amber, light on the slate (DCI-035). */}
            {r.kind === "metrics" && pool && (
              <g pointerEvents="none" aria-hidden="true">
                {CEILINGS.map(({ key, name }, i) => {
                  const value = ceilingOf(pool, key);
                  const binds = pool.readLimiter === key;
                  const track = r.w - 15;
                  const over = value > barDomain;
                  const length = track * Math.min(1, value / barDomain);
                  const y = y0 + 3.5 + i * 1.6;
                  return (
                    <g key={key}>
                      <text x={x0 + 1} y={y + 1} fontSize={1.25} fill={binds ? "#ffffff" : "#d3dbe6"}>
                        {name}
                      </text>
                      <rect
                        x={x0 + 5}
                        y={y}
                        width={length}
                        height={1.1}
                        rx={0.15}
                        fill={binds ? "var(--accent)" : "#3d4b60"}
                      />
                      {over && (
                        <text x={x0 + 5 + track - 0.2} y={y + 1} fontSize={1.2} fill={binds ? "#0d1420" : "#e6edf5"} textAnchor="end">
                          »
                        </text>
                      )}
                      <text
                        x={x0 + r.w - 1}
                        y={y + 1}
                        fontSize={1.25}
                        textAnchor="end"
                        fill={binds ? "#ffffff" : "#d3dbe6"}
                        fontWeight={binds ? 700 : 400}
                      >
                        {fmt(value)}
                      </text>
                    </g>
                  );
                })}
              </g>
            )}
          </g>
        );
      })}

      {/* The file: hung from the namespace over the pool that holds it. The
          group's transform is animated in CSS, so a policy move is a slide. */}
      {fileHome && namespace && (
        <g
          className="file-chip"
          pointerEvents="none"
          aria-hidden="true"
          style={{ transform: `translate(${rx(fileHome) + fileHome.w / 2}px, 0px)` }}
        >
          <line
            x1={0}
            y1={ry(namespace) + namespace.h}
            x2={0}
            y2={ry(fileHome)}
            stroke="#ffffff"
            strokeWidth={0.25}
          />
          <rect
            x={-7.5}
            y={ry(namespace) + namespace.h + 0.15}
            width={15}
            height={1.7}
            rx={0.4}
            fill="#ffffff"
          />
          <text
            x={0}
            y={ry(namespace) + namespace.h + 1.4}
            textAnchor="middle"
            fontSize={1.2}
            fontWeight={700}
            fill="#0d1420"
          >
            {fileName ?? "file"}
          </text>
        </g>
      )}

      {/* Orientation, two lines. */}
      <text
        x={MARGIN}
        y={H + 2.6}
        fill={namespaceActive ? "#5fc4d4" : "#8494aa"}
        fontSize={1.7}
        letterSpacing={0.3}
      >
        ONE NAMESPACE: a path names a place in /ifs, not a pool
      </text>
      <text x={MARGIN} y={H + 5.2} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        READ CEILINGS: MB/s, illustrative; the lit bar is the lowest
      </text>
    </svg>
    </MapFrame>
  );
}

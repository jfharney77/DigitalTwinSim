import type { IngestState, ServerAnatomy, ServerRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven block-map renderer: draws whatever regions the backend sends.
// The dashed lines from the drive row to the processors are deliberately not
// wiring: how the drives attach is an open question (backend/app/lanes.py).

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["storage", "cooling", "cpu", "dimm", "network", "riser", "boot", "management", "power"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

export function ServerView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  failed,
  flows,
}: {
  anatomy: ServerAnatomy;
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
  // Regions the trace says have failed: drawn with a dashed outline.
  failed?: Set<string>;
  // The write path only: GB/s each way, drawn on the network blocks.
  flows?: IngestState;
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
  const rx = (r: ServerRegion) => r.x + MARGIN;
  const ry = (r: ServerRegion) => r.y + MARGIN;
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
      aria-label={`${anatomy.name} block map`}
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
              strokeWidth={isSel || isActive || isFailed ? 0.5 : 0.25}
              strokeDasharray={isFailed ? "0.8 0.6" : undefined}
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
          </g>
        );
      })}
      {openPath(anatomy)}
      {flows && wireArrows(anatomy, flows)}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        FRONT — the 24 drive bays, at the bottom
      </text>
      <text x={W - MARGIN} y={H + 2.6} textAnchor="end" fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        REAR — power and network, at the top
      </text>
    </svg>
    </MapFrame>
  );
}

// From the drive row to each processor, dashed and labelled as unsettled.
function openPath(anatomy: ServerAnatomy) {
  const bays = anatomy.regions.filter((r) => r.kind === "storage");
  const cpus = anatomy.regions.filter((r) => r.kind === "cpu");
  const fans = anatomy.regions.find((r) => r.kind === "cooling");
  if (bays.length === 0 || cpus.length === 0 || !fans) return null;
  const rowTop = bays[0].y + MARGIN;
  const labelY = (cpus[0].y + cpus[0].h + fans.y) / 2 + MARGIN;
  return (
    <g pointerEvents="none">
      {cpus.map((cpu, i) => {
        // At the outer edges, clear of the label between them.
        const x = i === 0 ? cpu.x + MARGIN + 2 : cpu.x + cpu.w + MARGIN - 2;
        return (
          <path
            key={cpu.id}
            d={`M ${x} ${rowTop} L ${x} ${cpu.y + cpu.h + MARGIN}`}
            fill="none"
            stroke="#c9d4e3"
            strokeWidth={0.6}
            strokeDasharray="1.2 1"
          />
        );
      })}
      <text x={anatomy.width / 2 + MARGIN} y={labelY + 0.7} textAnchor="middle" fill="#c9d4e3" fontSize={1.8}>
        ? drive-to-processor lanes: not drawn, the count does not close
      </text>
    </g>
  );
}

// Two arrows on each network block, one a direction: the outline is what the
// direction can carry, the fill what it is carrying. The client network's
// total is split evenly over its two cards; the replica network, when there is
// one, is drawn on the other slots.
function wireArrows(anatomy: ServerAnatomy, s: IngestState) {
  const blocks: { id: string; inGbps: number; outGbps: number; can: number }[] = [
    ...["nic-1", "nic-2"].map((id) => ({
      id,
      inGbps: s.wireInGbps / 2,
      outGbps: s.wireOutGbps / 2,
      can: s.wireCeilingGbps / 2,
    })),
  ];
  if (s.replicaNetInGbps > 0 || s.replicaNetOutGbps > 0) {
    blocks.push({
      id: "pcie-slots",
      inGbps: s.replicaNetInGbps,
      outGbps: s.replicaNetOutGbps,
      can: s.wireCeilingGbps,
    });
  }
  const top = 6.4;
  const height = 6;
  const head = 1.4;
  return (
    <g pointerEvents="none">
      {blocks.map((b) => {
        const r = anatomy.regions.find((region) => region.id === b.id);
        if (!r) return null;
        const arrows: [string, number, boolean][] = [
          ["in", b.inGbps, true],
          ["out", b.outGbps, false],
        ];
        return arrows.map(([name, gbps, down], i) => {
          const x = r.x + MARGIN + r.w * (i === 0 ? 0.14 : 0.6);
          const y = MARGIN + top;
          const length = height - head;
          const filled = length * Math.min(1, gbps / b.can);
          const tip = down ? y + height : y;
          const base = down ? y + length : y + head;
          return (
            <g key={`${b.id}-${name}`}>
              <rect x={x} y={down ? y : y + head} width={1.4} height={length} fill="none" stroke="#c9d4e3" strokeWidth={0.2} />
              <rect x={x} y={down ? y : y + height - filled} width={1.4} height={filled} fill="#c9d4e3" />
              <path d={`M ${x - 0.6} ${base} L ${x + 2} ${base} L ${x + 0.7} ${tip} Z`} fill={gbps > 0 ? "#c9d4e3" : "none"} stroke="#c9d4e3" strokeWidth={0.2} />
              <text x={x + 2.4} y={y + 2.6} fill="#c9d4e3" fontSize={1.6}>{name}</text>
              <text x={x + 2.4} y={y + 4.8} fill="#c9d4e3" fontSize={1.6}>{Math.round(gbps * 10) / 10}</text>
            </g>
          );
        });
      })}
    </g>
  );
}

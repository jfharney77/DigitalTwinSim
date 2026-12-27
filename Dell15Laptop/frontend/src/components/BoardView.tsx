import { useMemo } from "react";
import type { LaptopAnatomy, BoardRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven schematic renderer: draws whatever regions the backend sends.
// The `active` set lights regions up during playback. Two things are this
// twin's own: a memory slot with no module in it is drawn as a dotted outline
// (dashed means failed on every twin's map, and nothing here has failed), and
// each slot has a channel line to the graphics, bright when a module is on it
// and dotted grey when the slot is empty.

// What the trace step says is installed. Without it the map shows the laptop
// as listed: one module, one slot empty.
export interface MemoryLook {
  modules: number;
  moduleGb: number;
  gbpsPerChannel: number;
  // The pass is running: the channel lines move.
  flowing: boolean;
}

const AS_LISTED: MemoryLook = { modules: 1, moduleGb: 16, gbpsPerChannel: 0, flowing: false };
const SLOT_IDS = ["dimm-a", "dimm-b"];

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["soc", "gpu", "memory", "storage", "wireless", "io", "power", "battery", "display", "cooling"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

export function BoardView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  memory = AS_LISTED,
}: {
  anatomy: LaptopAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  memory?: MemoryLook;
}) {
  // A slot's label says what is in it, on the drawing and to a screen reader.
  const filled = (id: string) => SLOT_IDS.indexOf(id) < memory.modules;
  const regions = useMemo(
    () =>
      anatomy.regions.map((r) =>
        SLOT_IDS.includes(r.id)
          ? {
              ...r,
              label: filled(r.id)
                ? `${r.label}: ${memory.moduleGb} GB`
                : `${r.label}: empty`,
            }
          : r,
      ),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [anatomy.regions, memory.modules, memory.moduleGb],
  );
  const gpu = anatomy.regions.find((r) => r.id === "gpu");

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
    regions,
    active,
    selected,
    onSelect,
    panZoom,
  });
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: BoardRegion) => r.x + MARGIN;
  const ry = (r: BoardRegion) => r.y + MARGIN;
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
      aria-label={`${anatomy.name} schematic map`}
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
      {gpu &&
        regions
          .filter((r) => SLOT_IDS.includes(r.id))
          .map((r) => {
            const on = filled(r.id);
            const y = ry(r) + r.h / 2;
            const x1 = rx(r);
            const x2 = rx(gpu) + gpu.w;
            const look = regionLook?.(r.id);
            return (
              <g
                key={`channel-${r.id}`}
                className={on && memory.flowing ? "flow-mid" : undefined}
                style={look ? { opacity: look.opacity } : undefined}
              >
                <title>
                  {on
                    ? `Memory channel ${SLOT_IDS.indexOf(r.id) + 1}, populated, feeding the graphics`
                    : `Memory channel ${SLOT_IDS.indexOf(r.id) + 1}, with no module on it`}
                </title>
                <line
                  x1={x1}
                  y1={y}
                  x2={x2}
                  y2={y}
                  stroke={on ? "var(--accent)" : "#8494aa"}
                  strokeWidth={on ? 0.7 : 0.3}
                  strokeDasharray={on ? "1.5 0.75" : "0.3 0.7"}
                  strokeLinecap={on ? undefined : "round"}
                />
                <text
                  x={(x1 + x2) / 2}
                  y={y - 1}
                  textAnchor="middle"
                  fill={on ? "var(--accent)" : "#8494aa"}
                  fontSize={1.5}
                >
                  {on
                    ? memory.gbpsPerChannel > 0
                      ? `${memory.gbpsPerChannel} GB/s`
                      : "64 bit"
                    : "no module"}
                </text>
              </g>
            );
          })}
      {regions.map((r) => {
        const empty = SLOT_IDS.includes(r.id) && !filled(r.id);
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const look = regionLook?.(r.id);
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.4 && hSize >= 0.9;
        const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 0.9;
        const fontSize = hSize;
        const stroke = isSel || isActive ? "var(--accent)" : style.stroke;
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
              fill={empty ? "none" : isActive ? KIND_ACTIVE_FILL[r.kind] : style.fill}
              stroke={stroke}
              strokeWidth={isSel || isActive ? 0.5 : 0.25}
              strokeDasharray={empty ? "0.3 0.7" : undefined}
              strokeLinecap={empty ? "round" : undefined}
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
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        A schematic, not the board's layout. Two SODIMM slots per Dell's manual.
      </text>
    </svg>
    </MapFrame>
  );
}

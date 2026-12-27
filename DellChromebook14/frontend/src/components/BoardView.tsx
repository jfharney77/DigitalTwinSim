import type { LaptopAnatomy, BoardRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven schematic renderer: draws whatever regions the backend sends.
// The `active` set lights regions up during day playback. `cart` adds the 30
// slots inside the two bank regions and a status line under the laptop.

// What the map needs of a trace step to draw the cart.
export interface CartMarks {
  plugged: boolean;
  unitsCharging: number;
  unitsFull: number;
  units: number;
  peakW: number;
  limitW: number;
  overLimit: boolean;
}

export type SlotState = "out" | "wait" | "charge" | "full";

// Slots fill in order: the full ones, then the bank charging, then the rest.
export function slotStates(cart: CartMarks): SlotState[] {
  return Array.from({ length: cart.units }, (_, i) => {
    if (!cart.plugged) return "out";
    if (i < cart.unitsFull) return "full";
    if (i < cart.unitsFull + cart.unitsCharging) return "charge";
    return "wait";
  });
}

export function cartStatus(cart: CartMarks): string {
  if (!cart.plugged) return "Cart empty: the laptops are in class.";
  const waiting = cart.units - cart.unitsFull - cart.unitsCharging;
  const w = (n: number) => Math.round(n).toLocaleString("en-US");
  return (
    `Cart: ${cart.unitsCharging} charging, ${cart.unitsFull} full, ${waiting} waiting. ` +
    `${w(cart.peakW)} W of ${w(cart.limitW)} W` +
    (cart.overLimit ? ", over the 80% figure." : ".")
  );
}

const BANKS = ["bank-a", "bank-b"];
const SLOT_COLS = 5;

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["soc", "memory", "storage", "wireless", "io", "power", "battery", "display", "outlet", "chassis"];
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
  cart,
}: {
  cart?: CartMarks;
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
      {anatomy.regions.map((r) => {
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
              fill={isActive ? KIND_ACTIVE_FILL[r.kind] : style.fill}
              stroke={stroke}
              strokeWidth={isSel || isActive ? 0.5 : 0.25}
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
      {cart &&
        BANKS.map((bankId, b) => {
          const r = anatomy.regions.find((x) => x.id === bankId);
          if (!r) return null;
          const perBank = Math.ceil(cart.units / BANKS.length);
          const states = slotStates(cart).slice(b * perBank, (b + 1) * perBank);
          const rows = Math.ceil(perBank / SLOT_COLS);
          const gap = 0.5;
          const sw = (r.w - 1.6 - gap * (SLOT_COLS - 1)) / SLOT_COLS;
          const sh = (r.h - 5 - gap * (rows - 1)) / rows;
          const look = regionLook?.(bankId);
          const counts = (s: SlotState) => states.filter((x) => x === s).length;
          return (
            <g
              key={bankId}
              role="img"
              aria-label={`${r.label} slots: ${counts("charge")} charging, ${counts(
                "full",
              )} full, ${counts("wait")} waiting, ${counts("out")} empty`}
              style={
                look
                  ? { opacity: look.opacity, transform: `translate(${look.dx}px, ${look.dy}px)` }
                  : undefined
              }
            >
              {states.map((s, i) => (
                <rect
                  key={i}
                  className={`slot slot-${s}`}
                  x={rx(r) + 0.8 + (i % SLOT_COLS) * (sw + gap)}
                  y={ry(r) + 4.2 + Math.floor(i / SLOT_COLS) * (sh + gap)}
                  width={sw}
                  height={sh}
                  rx={0.3}
                />
              ))}
            </g>
          );
        })}
      {cart && (
        <text
          className={cart.overLimit ? "cart-status cart-status-over" : "cart-status"}
          x={MARGIN + 2}
          y={MARGIN + anatomy.height - 0.7}
          fontSize={1.7}
          letterSpacing={0.1}
        >
          {cartStatus(cart)}
        </text>
      )}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        A schematic: the room on the left, one laptop on the right. Not a board layout.
      </text>
    </svg>
    </MapFrame>
  );
}

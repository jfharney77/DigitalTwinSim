import type { ApplianceAnatomy, ApplianceRegion, CapacityState, RegionKind, SlotFill } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";
import { describeSlots, isIdle, slotBoxes, slotText } from "../slots";

// Data-driven appliance renderer: draws whatever regions the backend sends.
// The slot blocks are filled with one drive shape per slot. Given a trace
// step, each slot shows what is behind it: a drive, a blank cover, or a
// drive that adds nothing yet. Without a step (the anatomy and catalog
// pages) the full 96 TB build is drawn.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = [
  "control", "license", "cloud", "boot", "cache", "hostdrive", "drive", "array",
];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const SLOT_KIND: Record<Exclude<SlotFill, "filler">, RegionKind> = {
  boot: "boot",
  cache: "cache",
  internal: "hostdrive",
  customer: "drive",
};

const FULL_BUILD: SlotFill[] = [
  "boot", "boot", "cache", "cache", "internal", "internal",
  ...(Array(18).fill("customer") as SlotFill[]),
];

const SLOT_BLOCKS: readonly RegionKind[] = ["boot", "cache", "hostdrive", "drive"];

// Each of the top row's blocks carries one line of the step's numbers.
function statusLine(r: ApplianceRegion, state: CapacityState): string | null {
  if (r.kind === "control") return state.softwareUp ? "running" : "off";
  if (r.kind === "license") return state.licensedTb > 0 ? `${state.licensedTb} TB` : "none yet";
  if (r.kind === "cloud") return state.cloudTierTb > 0 ? `up to ${state.cloudTierTb} TB` : "not in use";
  return null;
}

export function ChassisView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  state,
  camera: tourCamera,
  regionLook,
}: {
  anatomy: ApplianceAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // The trace step being shown. Without one the full build is drawn.
  state?: CapacityState | null;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel. Without them the
  // map draws exactly as before.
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
  const rx = (r: ApplianceRegion) => r.x + MARGIN;
  const ry = (r: ApplianceRegion) => r.y + MARGIN;

  const slotRegions = anatomy.regions.filter((r) => SLOT_BLOCKS.includes(r.kind));
  const enclosures = anatomy.regions.filter((r) => r.kind === "array");
  const row = {
    x: Math.min(...slotRegions.map((r) => r.x)),
    y: slotRegions[0]?.y ?? 0,
    w: Math.max(...slotRegions.map((r) => r.x + r.w)) - Math.min(...slotRegions.map((r) => r.x)),
    h: slotRegions[0]?.h ?? 0,
  };
  const slots = state ? state.slots : FULL_BUILD;
  const fitted = state ? state.enclosures : enclosures.length;

  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const lookStyle = (id: string, extra = 1) => {
    const look = regionLook?.(id);
    if (look) {
      return {
        opacity: look.opacity * extra,
        // The slot blocks share edges, so a shifted one would cover its
        // neighbour: they fade in place.
        transform: slotRegions.some((r) => r.id === id)
          ? undefined
          : `translate(${look.dx}px, ${look.dy}px)`,
      };
    }
    return extra < 1 ? { opacity: extra } : undefined;
  };

  const renderRegion = (r: ApplianceRegion) => {
    const style = KIND_STYLE[r.kind];
    const isSel = r.id === selected;
    const isActive = active?.has(r.id) ?? false;
    const isSlots = SLOT_BLOCKS.includes(r.kind);
    const encIndex = enclosures.indexOf(r);
    const absent = encIndex >= fitted;
    const len = r.label.length || 1;
    const fontSize = Math.min(1.9, (r.w - 0.9) / (len * 0.56));
    const status = state ? statusLine(r, state) : null;
    const labelY = isSlots || encIndex >= 0 ? ry(r) + 2.6 : ry(r) + (status ? 4 : r.h / 2 + 0.6);
    return (
      <g
        key={r.id}
        {...a11yMap.region(r.id)}
        className={isActive ? "an-region region-active" : "an-region"}
        data-kind={r.kind}
        onClick={(e) => {
          e.stopPropagation();
          onSelect?.(isSel ? null : r.id);
        }}
        onMouseMove={(e) => onHover?.(r.id, e.clientX, e.clientY)}
        onMouseLeave={() => onHover?.(null, 0, 0)}
        style={lookStyle(r.id)}
      >
        <rect
          x={rx(r) + 0.15}
          y={ry(r)}
          width={r.w - 0.3}
          height={r.h}
          rx={0.8}
          fill={isActive ? KIND_ACTIVE_FILL[r.kind] : style.fill}
          fillOpacity={absent ? 0.25 : 1}
          stroke={isSel || isActive ? "var(--accent)" : style.stroke}
          strokeWidth={isSel || isActive ? 0.5 : 0.25}
          strokeDasharray={absent ? "1 0.8" : undefined}
        />
        <text
          x={rx(r) + r.w / 2}
          y={labelY}
          textAnchor="middle"
          fill={isSel || isActive ? "var(--accent)" : style.text}
          fontSize={fontSize}
        >
          {r.label}
        </text>
        {status && (
          <text
            className={`region-status region-status-${r.kind}`}
            x={rx(r) + r.w / 2}
            y={ry(r) + 7.2}
            textAnchor="middle"
            fill={style.text}
            fontSize={2.1}
            fontWeight={600}
          >
            {status}
          </text>
        )}
      </g>
    );
  };

  const boxes = slotBoxes(row.x + MARGIN, row.y + MARGIN, row.w, row.h);
  const regionOfSlot = (i: number) => {
    const at = row.x + (row.w / 24) * (i + 0.5);
    return slotRegions.find((r) => at > r.x && at < r.x + r.w)?.id ?? "";
  };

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

      {/* The server's outline around the slot blocks, and the cable run to
          the enclosures that are fitted. */}
      <rect
        x={row.x + MARGIN - 1}
        y={row.y + MARGIN - 2.6}
        width={row.w + 2}
        height={row.h + 3.6}
        rx={1}
        fill="none"
        stroke="#3a4658"
        strokeWidth={0.3}
      />
      <text x={row.x + MARGIN} y={row.y + MARGIN - 0.8} fill="#9fb0c8" fontSize={1.5}>
        Server, 2U, 24 drive slots
      </text>
      {enclosures.slice(0, fitted).map((e) => (
        <line
          key={`cable-${e.id}`}
          className="enclosure-cable"
          x1={rx(e) + e.w / 2}
          y1={row.y + MARGIN + row.h + 1}
          x2={rx(e) + e.w / 2}
          y2={ry(e)}
          stroke={KIND_STYLE.array.stroke}
          strokeWidth={0.4}
        />
      ))}

      {anatomy.regions.map(renderRegion)}

      {/* One shape per slot. */}
      <g
        className="slots"
        pointerEvents="none"
        role={state ? "img" : undefined}
        aria-hidden={state ? undefined : true}
        aria-label={state ? describeSlots(state) : undefined}
      >
        {boxes.map((b) => {
          const fill = slots[b.index];
          const blank = fill === "filler";
          const idle = state ? isIdle(state, b.index) : false;
          const kind = blank ? null : SLOT_KIND[fill];
          const look = idle ? "idle" : fill;
          const cx = b.x + b.w / 2;
          const cy = b.y + b.h / 2;
          const colour = kind ? KIND_STYLE[kind].text : "#8494aa";
          return (
            <g key={b.index} className={`slot slot-${look}`} style={lookStyle(regionOfSlot(b.index))}>
              <rect
                x={b.x} y={b.y} width={b.w} height={b.h} rx={0.3}
                fill="#0d1420"
                fillOpacity={blank ? 0.55 : 0.8}
                stroke={colour}
                strokeWidth={idle ? 0.35 : 0.2}
                strokeDasharray={blank || idle ? "0.6 0.5" : undefined}
              />
              {!blank && !idle && (
                <rect x={b.x} y={b.y} width={b.w} height={0.9} rx={0.3} fill={colour} />
              )}
              <text
                x={cx} y={cy}
                transform={`rotate(-90 ${cx} ${cy})`}
                textAnchor="middle"
                dominantBaseline="central"
                fill={blank ? "#8494aa" : "#e6edf7"}
                fontSize={1.5}
              >
                {idle ? "12 TB idle" : slotText(fill, b.index)}
              </text>
              <text
                x={cx} y={b.y + b.h + 1.6}
                textAnchor="middle" fill="#e6edf7" fontSize={1.2}
              >
                {b.index}
              </text>
            </g>
          );
        })}
      </g>

      {/* Twelve drives in each enclosure that is fitted. */}
      {enclosures.map((e, i) => {
        const here = i < fitted;
        const pitch = (e.w - 2) / 12;
        return (
          <g key={`${e.id}-drives`} className="enclosure-drives" pointerEvents="none" style={lookStyle(e.id)}>
            {here && Array.from({ length: 12 }, (_, d) => (
              <rect
                key={d}
                className="enclosure-drive"
                x={rx(e) + 1 + d * pitch + 0.25} y={ry(e) + 3.6}
                width={pitch - 0.5} height={2.9} rx={0.25}
                fill={KIND_STYLE.array.text} fillOpacity={0.35}
                stroke={KIND_STYLE.array.text} strokeWidth={0.15}
              />
            ))}
            <text
              x={rx(e) + e.w / 2} y={ry(e) + (here ? 8.8 : 6.2)}
              textAnchor="middle" fill={here ? KIND_STYLE.array.text : "#9fb0c8"} fontSize={1.5}
            >
              {here ? "12 x 8 TB" : "not fitted"}
            </text>
          </g>
        );
      })}

      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.6}>
        Slots in number order, not as they sit on the front panel
      </text>
      <text x={W - MARGIN} y={H + 2.6} textAnchor="end" fill="#8494aa" fontSize={1.6}>
        Dashed: blank cover, idle drive or not fitted
      </text>
    </svg>
    </MapFrame>
  );
}

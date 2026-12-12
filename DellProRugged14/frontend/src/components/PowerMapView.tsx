import type { LaptopAnatomy, BoardRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";
import { busStroke, type LoadStep } from "../powerGlyphs";
import {
  AloneDial,
  DeliveryStrip,
  LoadSplitBar,
  STRIP_HEIGHT,
  Thermometer,
  type BayTemp,
  type LedgerStrip,
} from "./PowerGlyphs";

// Data-driven power-map renderer: draws whatever regions the backend sends,
// so the layout is data (anatomy.py), not code. The connectors are derived
// from region kinds: every bay and every load gets a line to the one bus, and
// nothing else is joined, which is the drawing's whole argument. The `active`
// set lights regions during shift playback; `bays` (optional) says what sits
// in each bay so an open bay is drawn open.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

export interface BayLook {
  pack: string | null;
  wh: number;
}

const LOAD_KINDS: RegionKind[] = ["cpu", "memory", "storage", "display", "radio"];

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["battery", "latch", "bus", "selector", "charger", "cpu", "memory", "storage", "display", "radio"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

function bayKey(id: string): "left" | "right" | null {
  if (id === "bay-left") return "left";
  if (id === "bay-right") return "right";
  return null;
}

export function PowerMapView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  bays,
  packWhFull = 53.5,
  split,
  aloneHours,
  ledger,
  temps,
  bootThresholdC,
  airbay,
  labels,
}: {
  anatomy: LaptopAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // What sits in each bay at this step. Omitted on the static pages, where
  // both bays are drawn filled.
  bays?: { left: BayLook; right: BayLook };
  packWhFull?: number;
  // The watts layers (DCI-206). With none passed the SVG is as it was.
  split?: LoadStep;
  aloneHours?: number;
  ledger?: LedgerStrip;
  // The cold shift's thermometers (DCI-218).
  temps?: { left: BayTemp | null; right: BayTemp | null };
  bootThresholdC?: number;
  // Another build (DCI-217): a blank cover in the right bay, other labels.
  airbay?: boolean;
  labels?: Record<string, string>;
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
    : `0 0 ${W} ${H + 4 + (ledger ? STRIP_HEIGHT : 0)}`;

  const bus = anatomy.regions.find((r) => r.kind === "bus") ?? null;
  const busLit = bus ? (active?.has(bus.id) ?? false) : false;
  // The lit links and the bus are as thick as the watts they carry.
  const litStroke = split ? busStroke(split.systemWatts) : null;

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name} power map: two battery bays feeding one bus, with every load on the far side of it`}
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
      {/* Connectors: each load down to the bus, each bay up to the bus. */}
      {bus &&
        anatomy.regions.map((r) => {
          const isLoad = LOAD_KINDS.includes(r.kind);
          const isBay = r.kind === "battery";
          if (!isLoad && !isBay) return null;
          const key = bayKey(r.id);
          const open = isBay && key !== null && bays ? bays[key].pack === null : false;
          const live = (active?.has(r.id) ?? false) && (isBay || busLit);
          const cx = rx(r) + r.w / 2;
          const y1 = isLoad ? ry(r) + r.h : ry(r);
          const y2 = isLoad ? bus.y + MARGIN : bus.y + bus.h + MARGIN;
          const look = regionLook?.(r.id);
          return (
            <line
              key={`link-${r.id}`}
              className="bus-link"
              x1={cx}
              y1={y1}
              x2={cx}
              y2={y2}
              stroke={live ? "var(--accent)" : "#34465e"}
              strokeWidth={live ? (litStroke ?? 0.7) : 0.3}
              strokeDasharray={open ? "0.8 0.8" : undefined}
              opacity={(open ? 0.35 : 1) * (look?.opacity ?? 1)}
            />
          );
        })}
      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const look = regionLook?.(r.id);
        const key = bayKey(r.id);
        const bay = key && bays ? bays[key] : null;
        const open = bay !== null && bay.pack === null;
        const cover = airbay === true && r.id === "bay-right";
        const label = bay
          ? open
            ? cover
              ? "Blank cover"
              : "Bay open"
            : `Pack ${bay.pack} · ${bay.wh.toFixed(1)} Wh`
          : (labels?.[r.id] ?? r.label);
        const len = label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!label && r.h > 3.4 && hSize >= 0.9;
        const showVLabel = !showLabel && !!label && r.w >= 3 && vSize >= 0.9;
        const fontSize = hSize;
        const stroke = isSel || isActive ? "var(--accent)" : style.stroke;
        const frac = bay && !open ? Math.max(0, Math.min(1, bay.wh / packWhFull)) : 0;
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
              fill={open ? "#0d1420" : isActive ? KIND_ACTIVE_FILL[r.kind] : style.fill}
              stroke={open ? "#5a6b82" : stroke}
              strokeWidth={litStroke !== null && r.kind === "bus" && isActive ? litStroke : isSel || isActive ? 0.5 : 0.25}
              strokeDasharray={open ? "1.2 0.8" : undefined}
            />
            {bay && !open && (
              <g className="bay-charge">
                <rect
                  x={rx(r) + 2}
                  y={ry(r) + r.h - 6}
                  width={r.w - 4}
                  height={3}
                  rx={0.5}
                  fill="#0d1420"
                  stroke={style.stroke}
                  strokeWidth={0.2}
                />
                <rect
                  x={rx(r) + 2}
                  y={ry(r) + r.h - 6}
                  width={(r.w - 4) * frac}
                  height={3}
                  rx={0.5}
                  fill={isActive ? "var(--accent)" : style.text}
                />
                <text
                  x={rx(r) + r.w / 2}
                  y={ry(r) + r.h - 8}
                  textAnchor="middle"
                  fill={style.text}
                  fontSize={1.5}
                >
                  {isActive ? "feeding the bus" : "seated, waiting"}
                </text>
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
                {label}
              </text>
            )}
            {showLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + (r.h < 6.5 ? r.h / 2 + fontSize * 0.35 : 2.6)}
                textAnchor="middle"
                fill={open ? "#8a9ab5" : isSel || isActive ? "var(--accent)" : style.text}
                fontSize={fontSize}
                letterSpacing={0.12}
              >
                {label}
              </text>
            )}
          </g>
        );
      })}
      {split && bus && <LoadSplitBar x={bus.x + MARGIN} y={bus.y + MARGIN - 2.9} load={split} />}
      {(aloneHours !== undefined || temps !== undefined) && anatomy.regions.map((r) => {
        const key = bayKey(r.id);
        if (!key || !bays || bays[key].pack === null) return null;
        const other = bays[key === "left" ? "right" : "left"];
        const temp = temps?.[key];
        return (
          <g key={`glyphs-${r.id}`}>
            {aloneHours !== undefined && active?.has(r.id) && (
              <AloneDial x={rx(r) + 5} y={ry(r) + 8} hours={aloneHours} otherOpen={other.pack === null} />
            )}
            {temp && bootThresholdC !== undefined && (
              <Thermometer right={rx(r) + r.w} y={ry(r) + 4} temp={temp} bootC={bootThresholdC} />
            )}
          </g>
        );
      })}
      {ledger && <DeliveryStrip x={MARGIN} y={H + 4} width={anatomy.width} strip={ledger} />}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        ABOVE THE BUS — everything that uses power
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        BELOW THE BUS — two bays, either can be opened
      </text>
    </svg>
    </MapFrame>
  );
}

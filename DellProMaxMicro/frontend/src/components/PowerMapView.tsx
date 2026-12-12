import type { BoardRegion, RegionKind, TwinAnatomy } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";
import { ALL_KINDS, MAP_CAPTION, MAP_LABEL } from "../mapText";

// Data-driven map renderer: draws whatever regions the backend sends, so the
// layout is data (anatomy.py), not code. `active` lights regions during
// playback; `badges` (optional) puts a live reading on a region, read from
// the trace at the cursor.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

const KIND_STYLE = kindStyles(ALL_KINDS);
const KIND_ACTIVE_FILL = kindActiveFills(ALL_KINDS);

export function PowerMapView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  badges,
}: {
  anatomy: TwinAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  onHover?: (id: string | null, cx: number, cy: number) => void;
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  badges?: Record<string, string>;
}) {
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

  // Regions that declare a zone: outline the chassis zone, so the boundary
  // the twin is about is drawn from data.
  const inZone = anatomy.regions.filter((r) => r.zone === "chassis");
  const chassis = inZone.length
    ? (() => {
        const x = Math.min(...inZone.map((r) => rx(r)));
        const y = Math.min(...inZone.map((r) => ry(r)));
        const x2 = Math.max(...inZone.map((r) => rx(r) + r.w));
        const y2 = Math.max(...inZone.map((r) => ry(r) + r.h));
        return { x, y, w: x2 - x, h: y2 - y };
      })()
    : null;

  return (
    <MapFrame map={a11yMap}>
      <svg
        {...a11yMap.svgProps}
        viewBox={viewBox}
        aria-label={MAP_LABEL}
        onClick={() => onSelect?.(null)}
      >
        <rect x={0.5} y={0.5} width={W - 1} height={H - 1} rx={1.5} fill="#0d1420" stroke="#1f2935" strokeWidth={0.6} />
        {chassis && (
          <rect
            className="zone-outline"
            x={chassis.x - 1}
            y={chassis.y - 1}
            width={chassis.w + 2}
            height={chassis.h + 2}
            rx={1}
            fill="none"
            stroke="#5a6b82"
            strokeWidth={0.3}
            strokeDasharray="1.2 0.8"
          />
        )}
        {anatomy.regions.map((r) => {
          const style = KIND_STYLE[r.kind as RegionKind];
          const isSel = r.id === selected;
          const isActive = active?.has(r.id) ?? false;
          const look = regionLook?.(r.id);
          const label = r.label;
          const badge = badges?.[r.id];
          const len = label.length || 1;
          const hSize = Math.min(1.9, r.h * 0.4, (r.w - 1.6) / (len * 0.62));
          const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
          const showLabel = r.h > 3.4 && hSize >= 0.9;
          const showVLabel = !showLabel && r.w >= 3 && vSize >= 0.9;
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
              style={look ? { opacity: look.opacity, transform: `translate(${look.dx}px, ${look.dy}px)` } : undefined}
            >
              <rect
                x={rx(r)}
                y={ry(r)}
                width={r.w}
                height={r.h}
                rx={0.8}
                fill={isActive ? KIND_ACTIVE_FILL[r.kind as RegionKind] : style.fill}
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
                  transform={`rotate(-90 ${rx(r) + r.w / 2} ${ry(r) + r.h / 2})`}
                >
                  {label}
                </text>
              )}
              {showLabel && (
                <text
                  x={rx(r) + r.w / 2}
                  y={ry(r) + (r.h < 6.5 ? r.h / 2 + hSize * 0.35 - (badge ? 0.9 : 0) : 2.6)}
                  textAnchor="middle"
                  fill={isSel || isActive ? "var(--accent)" : style.text}
                  fontSize={hSize}
                >
                  {label}
                </text>
              )}
              {badge && (
                <text
                  className="region-badge"
                  x={rx(r) + r.w / 2}
                  y={ry(r) + (r.h < 6.5 ? r.h / 2 + 1.6 : r.h / 2 + 1.6)}
                  textAnchor="middle"
                  fill={style.text}
                  fontSize={Math.min(1.6, r.h * 0.3)}
                >
                  {badge}
                </text>
              )}
            </g>
          );
        })}
        <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
          {MAP_CAPTION}
        </text>
      </svg>
    </MapFrame>
  );
}

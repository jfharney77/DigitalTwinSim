import type { ServerAnatomy, ServerRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven block-map renderer: draws whatever regions the backend sends,
// so the server is data (anatomy.py), not code. The `active` set lights
// regions during playback; `absent` draws parts this build does not fit
// faint and dotted; `air` writes the air temperature the trace has reached
// at each stage of the path, front (left) to rear (right), under the map.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["storage", "cooling", "cpu", "dimm", "riser", "boot", "power"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// One temperature on the air path: where it is (an x in the anatomy's own
// units, at a stage boundary) and the value, null until the air gets there.
export interface AirMark {
  x: number;
  label: string;
  c: number | null;
}

export interface FanMarks {
  fansOut: number;
  over: { id: string; by: number }[];
}

const STRIP = 8; // the band under the map for the air path and orientation

export function ServerView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  absent,
  air,
  fanMarks,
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
  // Regions this build does not fit: drawn dotted and faint.
  absent?: Set<string>;
  // The air path's temperatures at this step; omitted draws no path.
  air?: AirMark[];
  // With a failed fan: how many to grey, and the parts over their limit at
  // this step (hatched and written). Omitted draws the map as before.
  fanMarks?: FanMarks;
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
        camera.h + (2 * MARGIN + STRIP) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + STRIP}`;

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
        const isAbsent = absent?.has(r.id) ?? false;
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
                    opacity: look.opacity * (isAbsent ? 0.4 : 1),
                    transform: `translate(${look.dx}px, ${look.dy}px)`,
                  }
                : isAbsent
                  ? { opacity: 0.4 }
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
              strokeDasharray={isAbsent ? "0.6 0.6" : undefined}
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
      {air && airPath(anatomy, air, H)}
      {fanMarks && failedFans(anatomy, fanMarks)}
      <text x={MARGIN} y={H + 6.6} fill="#8a9bb2" fontSize={1.6} letterSpacing={0.3}>
        LEFT: the front, where room air comes in
      </text>
      <text x={W - MARGIN} y={H + 6.6} textAnchor="end" fill="#8a9bb2" fontSize={1.6} letterSpacing={0.3}>
        RIGHT: the rear, where it leaves
      </text>
    </svg>
    </MapFrame>
  );
}

// Six fans inside the fan block, the stopped ones grey and crossed; each part
// over its limit is hatched and says by how much.
function failedFans(anatomy: ServerAnatomy, marks: FanMarks) {
  const fans = anatomy.regions.find((r) => r.id === "fans");
  return (
    <g className="fan-failure-marks" pointerEvents="none">
      <defs>
        <pattern id="over-hatch" width={1.6} height={1.6} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <line x1={0} y1={0} x2={0} y2={1.6} stroke="#ffb454" strokeWidth={0.35} />
        </pattern>
      </defs>
      {fans &&
        [0, 1, 2, 3, 4, 5].map((i) => {
          const cx = fans.x + MARGIN + fans.w / 2;
          const cy = fans.y + MARGIN + 6 + i * ((fans.h - 9) / 5);
          const dead = i >= 6 - marks.fansOut;
          return (
            <g key={i} className={dead ? "fan-dead" : "fan-live"}>
              <circle cx={cx} cy={cy} r={2} fill={dead ? "#5b6472" : "#0d1420"} stroke={dead ? "#a7b0bd" : "#7fb2e5"} strokeWidth={0.3} />
              {dead ? (
                <path d={`M ${cx - 1.4} ${cy - 1.4} L ${cx + 1.4} ${cy + 1.4} M ${cx + 1.4} ${cy - 1.4} L ${cx - 1.4} ${cy + 1.4}`} stroke="#ffffff" strokeWidth={0.4} />
              ) : (
                <path d={`M ${cx - 1.3} ${cy} L ${cx + 1.3} ${cy} M ${cx} ${cy - 1.3} L ${cx} ${cy + 1.3}`} stroke="#7fb2e5" strokeWidth={0.3} />
              )}
            </g>
          );
        })}
      {marks.over.map((o) => {
        const r = anatomy.regions.find((x) => x.id === o.id);
        if (!r) return null;
        const x = r.x + MARGIN;
        const y = r.y + MARGIN;
        const boxH = 4.6;
        return (
          <g key={o.id} className="part-over">
            <rect x={x} y={y} width={r.w} height={r.h} rx={0.8} fill="url(#over-hatch)" stroke="#ffb454" strokeWidth={0.6} />
            <rect x={x + 0.6} y={y + r.h - boxH - 0.6} width={r.w - 1.2} height={boxH} rx={0.5} fill="#0d1420" />
            <text x={x + r.w / 2} y={y + r.h - 3.2} textAnchor="middle" fill="#ffd9a0" fontSize={1.5}>
              over limit
            </text>
            <text x={x + r.w / 2} y={y + r.h - 1.4} textAnchor="middle" fill="#ffd9a0" fontSize={1.5}>
              by {o.by} K
            </text>
          </g>
        );
      })}
    </g>
  );
}

// The air path: one dashed arrow front to rear through the gap between the
// processors, and under the map the temperature at each stage boundary the
// air has reached. A stage not yet reached shows a dash.
function airPath(anatomy: ServerAnatomy, marks: AirMark[], H: number) {
  const y = anatomy.height / 2 + MARGIN;
  const x0 = MARGIN;
  const x1 = anatomy.width + MARGIN;
  return (
    <g className="air-path" pointerEvents="none">
      <path d={`M ${x0} ${y} L ${x1} ${y}`} fill="none" stroke="#7fb2e5" strokeWidth={0.35} strokeDasharray="1.2 1.2" />
      <path d={`M ${x1 - 1.4} ${y - 1} L ${x1} ${y} L ${x1 - 1.4} ${y + 1}`} fill="none" stroke="#7fb2e5" strokeWidth={0.35} />
      {marks.map((m) => (
        <g key={m.label}>
          <path d={`M ${m.x + MARGIN} ${H - MARGIN + 0.4} L ${m.x + MARGIN} ${H + 0.6}`} stroke="#7fb2e5" strokeWidth={0.25} />
          <text className="air-temp" x={m.x + MARGIN} y={H + 2.9} textAnchor="middle" fill="#cfe3f7" fontSize={1.6}>
            {m.c === null ? "—" : `${m.c.toFixed(1)} °C`}
          </text>
          <text x={m.x + MARGIN} y={H + 4.6} textAnchor="middle" fill="#8a9bb2" fontSize={1.2}>
            {m.label}
          </text>
        </g>
      ))}
    </g>
  );
}

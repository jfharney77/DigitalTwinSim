import type { StackAnatomy, StackRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven map renderer: draws whatever regions the backend sends, so
// the layout is data (anatomy.py), not code. Zone outlines are derived from
// each region's `zone` field — the desk, the control plane and the datacentre
// are drawn around whatever regions claim them. The `active` set lights
// regions up during session playback, and the two arrows on the link are
// derived from it: they are drawn only while the link and the gateway are
// both lit, which is exactly when pixels and keystrokes are crossing.

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const TILE_PAD = 1.3;

const ZONE_LABEL: Record<string, string> = {
  endpoint: "ON THE DESK",
  control: "CONTROL PLANE",
  datacentre: "WHERE THE DESKTOP RUNS",
  service: "OUTSIDE BOTH",
};

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["display", "input", "os", "soc", "flash", "trust", "link", "wms", "identity", "broker", "gateway", "desktop", "host", "userdata", "cloud"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

function tileBoxes(regions: StackRegion[]) {
  const boxes = new Map<string, { x0: number; y0: number; x1: number; y1: number }>();
  for (const r of regions) {
    if (r.zone === "network") continue;
    const b = boxes.get(r.zone);
    boxes.set(
      r.zone,
      b
        ? {
            x0: Math.min(b.x0, r.x),
            y0: Math.min(b.y0, r.y),
            x1: Math.max(b.x1, r.x + r.w),
            y1: Math.max(b.y1, r.y + r.h),
          }
        : { x0: r.x, y0: r.y, x1: r.x + r.w, y1: r.y + r.h },
    );
  }
  return [...boxes.entries()];
}

// The call's second path, from the processor to the meeting service. A route
// through the datacentre crosses the link to the gateway (drawn as two
// lines, out and back) and leaves again from the hosts; an offloaded one
// runs under the datacentre and never enters it.
function MediaPath({ regions, path }: { regions: StackRegion[]; path: string[] }) {
  const byId = new Map(regions.map((r) => [r.id, r]));
  const [soc, gw, hosts, service] = ["soc", "gateway", "hosts", "meeting-service"].map((id) => byId.get(id));
  if (!soc || !gw || !hosts || !service) return null;
  const X = (x: number) => x + MARGIN;
  const Y = (y: number) => y + MARGIN;
  const startX = X(soc.x + soc.w - 2);
  const bendY = Y(soc.y + soc.h + 1);
  const gapX = X(33);
  const line = { stroke: "var(--accent)", strokeWidth: 0.45, fill: "none" } as const;
  const viaDatacentre = path.includes(hosts.id);
  const endY = viaDatacentre ? Y(gw.y + 3) : Y(service.y + service.h / 2 + 1.5);
  const d = `M ${startX} ${Y(soc.y + soc.h)} V ${bendY} H ${gapX} V ${endY} H ${X(viaDatacentre ? gw.x : service.x)}`;
  const hx = X(hosts.x + hosts.w / 2);
  return (
    <g className="media-path" pointerEvents="none">
      <path d={d} {...line} />
      {viaDatacentre ? (
        <>
          <path d={d} {...line} strokeDasharray="0.8 0.8" transform="translate(0.9 -0.9)" />
          <path d={`M ${hx - 0.6} ${Y(hosts.y + hosts.h)} V ${Y(service.y)}`} {...line} />
          <path d={`M ${hx + 0.6} ${Y(hosts.y + hosts.h)} V ${Y(service.y)}`} {...line} strokeDasharray="0.8 0.8" />
          <text x={hx + 1.8} y={Y(service.y - 0.9)} fill="var(--accent)" fontSize={1.3}>
            on to the meeting service
          </text>
          <text x={X(32)} y={Y(gw.y + 0.8)} fill="var(--accent)" fontSize={1.2}>
            camera out, picture back
          </text>
        </>
      ) : (
        <text x={gapX + 1} y={Y(service.y + service.h + 1.8)} fill="var(--accent)" fontSize={1.3}>
          call media, direct
        </text>
      )}
    </g>
  );
}

export function StackView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  mediaPath,
}: {
  anatomy: StackAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // A call step's media route (region ids): draws the second path.
  mediaPath?: string[];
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
  const rx = (r: StackRegion) => r.x + MARGIN;
  const ry = (r: StackRegion) => r.y + MARGIN;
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
      aria-label={`${anatomy.name}: the desk, the network link and the datacentre`}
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
      {tileBoxes(anatomy.regions).map(([tile, b]) => (
        <g key={tile} className="tile-outline">
          <rect
            x={b.x0 + MARGIN - TILE_PAD}
            y={b.y0 + MARGIN - TILE_PAD}
            width={b.x1 - b.x0 + 2 * TILE_PAD}
            height={b.y1 - b.y0 + 2 * TILE_PAD}
            rx={1.2}
            fill="#111a28"
            stroke="#34465e"
            strokeWidth={0.3}
            strokeDasharray="1 0.6"
          />
          <text
            x={b.x0 + MARGIN - TILE_PAD + 0.6}
            y={b.y0 + MARGIN - TILE_PAD - 0.4}
            fill="#8494aa"
            fontSize={1.2}
            letterSpacing={0.2}
          >
            {ZONE_LABEL[tile] ?? tile.toUpperCase()}
          </text>
        </g>
      ))}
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
      {(() => {
        const link = anatomy.regions.find((r) => r.kind === "link");
        const gw = anatomy.regions.find((r) => r.kind === "gateway");
        if (!link || !gw || !active?.has(link.id) || !active?.has(gw.id)) return null;
        const x0 = link.x + MARGIN - 4.6;
        const x1 = link.x + link.w + MARGIN + 4.6;
        const yUp = link.y + MARGIN + link.h * 0.8;
        const yDown = link.y + MARGIN + link.h * 0.9;
        return (
          <g className="link-flow" pointerEvents="none">
            <line x1={x0} y1={yUp} x2={x1 - 1} y2={yUp} stroke="var(--accent)" strokeWidth={0.25} strokeDasharray="0.8 0.8" />
            <path d={`M ${x1} ${yUp} l -1.4 -0.8 v 1.6 z`} fill="var(--accent)" />
            <text x={(x0 + x1) / 2} y={yUp - 0.9} textAnchor="middle" fill="var(--accent)" fontSize={1.3} letterSpacing={0.15}>
              keystrokes
            </text>
            <line x1={x0 + 1} y1={yDown} x2={x1} y2={yDown} stroke="var(--accent)" strokeWidth={0.7} />
            <path d={`M ${x0} ${yDown} l 1.8 -1.1 v 2.2 z`} fill="var(--accent)" />
            <text x={(x0 + x1) / 2} y={yDown + 2.3} textAnchor="middle" fill="var(--accent)" fontSize={1.3} letterSpacing={0.15}>
              pixels
            </text>
          </g>
        );
      })()}
      {mediaPath && <MediaPath regions={anatomy.regions} path={mediaPath} />}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        LEFT — the desk: keystrokes leave here
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        RIGHT — the datacentre: the work is kept here
      </text>
    </svg>
    </MapFrame>
  );
}

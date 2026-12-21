import type React from "react";
import type { PlatformAnatomy, PlatformRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";
import { stitchLabel, stitchSummary } from "../seamStitches";
import type { Stitch } from "../seamStitches";

// Data-driven platform renderer: draws whatever regions the backend sends, so
// a different map is data (anatomy.py), not code. The links are derived from
// region kinds: spokes from the control plane down to each engine block, the
// write paths into DD Boost, and Boost up through the storage units to the
// store.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["ghost", "control", "access", "insight", "lifecycle", "orchestration", "storageunit", "storage", "lock", "boost", "asset", "thirdparty", "platform"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const ENGINE_TOP_KINDS: RegionKind[] = ["orchestration", "storage", "lock"];

// DCI-371. A closed stitch takes the control plane's lit colour, an open one
// the colour the write path lights in: the two the map already uses.
const STITCH_CLOSED = "#8f7fff";
const STITCH_OPEN = "#c9a94f";

export function PlatformView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  overlay,
  captions,
  stitches,
}: {
  anatomy: PlatformAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel. Without them the
  // map draws exactly as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // Drawn over the regions, in the map's own coordinates (the compare view's
  // outlines), and the two captions under the map when it is the other design.
  overlay?: React.ReactNode;
  captions?: string[];
  // DCI-371: the seams crossed so far (seamStitches.ts). Lines go under the
  // regions, knots and hand-off marks over them. Without the prop nothing is
  // drawn and the map is as it was.
  stitches?: Stitch[];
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
  const rx = (r: PlatformRegion) => r.x + MARGIN;
  const ry = (r: PlatformRegion) => r.y + MARGIN;
  const mid = (r: PlatformRegion) => rx(r) + r.w / 2;

  const isOn = (r: PlatformRegion) => active?.has(r.id) ?? false;
  const of = (...kinds: RegionKind[]) =>
    anatomy.regions.filter((r) => kinds.includes(r.kind));
  // The console that spans both engines. In the compare view's other design
  // there are two consoles, and the wide one is still the one drawn over the
  // orchestration column.
  const control = [...of("control")].sort((a, b) => b.w - a.w)[0];
  const engineTops = of(...ENGINE_TOP_KINDS);
  const units = of("storageunit");
  const stores = of("storage");
  const boost = of("boost")[0];
  const assets = of("asset");
  const tools = of("thirdparty");
  const assetsLit = assets.some(isOn) && !!boost && isOn(boost);

  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const renderRegion = (r: PlatformRegion) => {
    const style = KIND_STYLE[r.kind];
    const isSel = r.id === selected;
    const isActive = active?.has(r.id) ?? false;
    const isGhost = r.kind === "ghost";
    const look = regionLook?.(r.id);
    const len = r.label.length || 1;
    const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
    const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
    const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.05;
    const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.05;
    const fontSize = hSize;
    const stroke = isSel || isActive ? "var(--accent)" : style.stroke;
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
          // The console that is never built is always drawn dashed.
          strokeDasharray={isGhost ? "1.2 0.9" : undefined}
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
            y={ry(r) + (r.h < 8 ? r.h / 2 + fontSize * 0.35 : 2.6)}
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
  };

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name} platform map${stitches?.length ? "." + stitchSummary(stitches) : ""}`}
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

      {/* Spokes: the control plane reaches every block of both engines.
          A spoke is lit only when both of its ends are. */}
      {control &&
        engineTops.map((r) => {
          const lit = isOn(control) && isOn(r);
          return (
            <line
              key={`spoke-${r.id}`}
              x1={mid(r)}
              y1={ry(control) + control.h}
              x2={mid(r)}
              y2={ry(r)}
              stroke={lit ? "#8f7fff" : "#2b3950"}
              strokeWidth={lit ? 0.45 : 0.2}
            />
          );
        })}
      {/* Storage units sit on the store and are reached through DD Boost. */}
      {units.map((u) => {
        const lit = isOn(u);
        const store = stores[0];
        return (
          <g key={`unit-${u.id}`} stroke={lit ? "#6ab585" : "#2b3950"} strokeWidth={lit ? 0.45 : 0.2}>
            {store && (
              <line x1={mid(u)} y1={ry(u)} x2={mid(u)} y2={ry(store) + store.h} />
            )}
            {boost && (
              <line x1={mid(u)} y1={ry(u) + u.h} x2={mid(u)} y2={ry(boost)} />
            )}
          </g>
        );
      })}
      {/* Write paths: Dell's own agents, from the assets across to DD Boost... */}
      {boost && assets.length > 0 && (
        <polyline
          points={`${Math.max(...assets.map((a) => rx(a) + a.w))},${
            ry(assets[0]) + assets[0].h / 2
          } ${rx(boost) - 4},${ry(assets[0]) + assets[0].h / 2} ${rx(boost) - 4},${
            ry(boost) + boost.h / 2
          } ${rx(boost)},${ry(boost) + boost.h / 2}`}
          fill="none"
          stroke={assetsLit ? "#c9a94f" : "#2b3950"}
          strokeWidth={assetsLit ? 0.5 : 0.2}
          strokeDasharray="1 0.8"
        />
      )}
      {/* ...and a third-party tool, straight up into it. */}
      {boost &&
        tools.map((t) => {
          const lit = isOn(t) && isOn(boost);
          return (
            <line
              key={`tool-${t.id}`}
              x1={mid(t)}
              y1={ry(t)}
              x2={mid(t)}
              y2={ry(boost) + boost.h}
              stroke={lit ? "#c48ac4" : "#2b3950"}
              strokeWidth={lit ? 0.5 : 0.2}
              strokeDasharray="1 0.8"
            />
          );
        })}

      {/* Seam lines: under the regions, so they show only in the gaps. */}
      {stitches?.map((s) =>
        s.closed ? (
          <line
            key={`seam-line-${s.id}`}
            className="seam-line"
            x1={s.a.x + MARGIN}
            y1={s.a.y + MARGIN}
            x2={s.b.x + MARGIN}
            y2={s.b.y + MARGIN}
            stroke={STITCH_CLOSED}
            strokeWidth={0.35}
          />
        ) : (
          <g key={`seam-line-${s.id}`} className="seam-line" stroke={STITCH_OPEN} strokeWidth={0.35}>
            {s.halves.map(([from, to], i) => (
              <line
                key={i}
                x1={from.x + MARGIN}
                y1={from.y + MARGIN}
                x2={to.x + MARGIN}
                y2={to.y + MARGIN}
              />
            ))}
          </g>
        ),
      )}

      {anatomy.regions.map(renderRegion)}

      {/* The knot that closes a seam, or the person who carries a value across it. */}
      {stitches?.map((s) => {
        const x = s.mid.x + MARGIN;
        const y = s.mid.y + MARGIN;
        return (
          <g
            key={`seam-mark-${s.id}`}
            className={s.closed ? "seam-mark seam-closed" : "seam-mark seam-open"}
            data-seam={s.id}
            role="img"
            aria-label={stitchLabel(s)}
          >
            <title>{stitchLabel(s)}</title>
            {s.closed ? (
              <circle cx={x} cy={y} r={0.7} fill={STITCH_CLOSED} />
            ) : (
              <>
                <circle cx={x} cy={y} r={1.05} fill="#0d1420" stroke={STITCH_OPEN} strokeWidth={0.2} />
                <circle cx={x} cy={y - 0.38} r={0.3} fill={STITCH_OPEN} />
                <path
                  d={`M ${x - 0.6} ${y + 0.62} a 0.6 0.55 0 0 1 1.2 0 z`}
                  fill={STITCH_OPEN}
                />
              </>
            )}
          </g>
        );
      })}

      {overlay}

      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        {captions?.[0] ?? "DECIDES ↑ — one control plane over both engines"}
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        {captions?.[1] ?? "WRITES ↓ — through DD Boost"}
      </text>
    </svg>
    </MapFrame>
  );
}

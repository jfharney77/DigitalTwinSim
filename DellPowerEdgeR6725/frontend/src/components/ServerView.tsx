import type { ServerAnatomy, ServerRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";
import {
  FAN_LETTERS,
  ceilingText,
  classText,
  cpuBarText,
  gapText,
  verdictDescription,
} from "../verdictGlyphs";
import type { VerdictGlyphs } from "../verdictGlyphs";

// Data-driven block-map renderer: draws whatever regions the backend sends,
// so the server is data (anatomy.py), not code — same principle as the other
// twins' map views. The `active` set lights regions during playback;
// `absent` draws parts this order does not fit (the coolant tubes of an air
// build) dotted and faint; `liquid` draws the coolant path from each cold
// plate to the rear, and `airShare` (0 to 1, the trace's heat to air over the
// draw) sets how strongly the front-to-rear air arrows are drawn. Both paths
// are derived from region kinds, so a redrawn map keeps them.
//
// `verdict` (DCI-296) draws Dell's answer on the map: an inlet ruler under the
// front edge, a watt bar on each processor against the store's heat-sink
// line, the fan wall tinted by the fan tier the cell names, and the coolant
// path dashed where the cell says Require DLC and no module is fitted yet.
// Without the prop the SVG is what it was before (ServerView.test.tsx).

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const STRIP = 4; // the strip under the map that holds the two orientation lines
const RULER = 9.5; // more strip for the inlet ruler, only when a verdict is drawn
// The verdict's marks sit on the dark map in both page themes, so they take
// the diagram-side tokens (tokens.css), not the page's.
const WARN = "var(--core-hot)";
const NOTE = "var(--txt)";
const NOTE_DIM = "var(--txt-dim)";
// The fan tier as three steps of the cooling kind's own hue, in a band along
// the fan wall's front edge (a tint under the labels fails their contrast).
const TIER_OPACITY = [0.3, 0.6, 1] as const;

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["cpu", "coldplate", "coolant", "dimm", "cooling", "storage", "boot", "network", "management", "riser", "power"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

function centre(r: ServerRegion) {
  return { x: r.x + r.w / 2 + MARGIN, y: r.y + r.h / 2 + MARGIN };
}

export function ServerView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  absent,
  liquid,
  airShare,
  verdict,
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
  // Regions this order does not fit: drawn dotted and faint.
  absent?: Set<string>;
  // DLC modules are fitted: draw the coolant path to the rear.
  liquid?: boolean;
  // Heat to air over system watts at this step (0 to 1); 0 draws no arrows.
  airShare?: number;
  // Dell's verdict for the order, as marks on the map (verdictGlyphs.ts).
  verdict?: VerdictGlyphs;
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
  const strip = verdict ? STRIP + RULER : STRIP;
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + strip) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + strip}`;
  // The verdict's marks are part of what the diagram says, so they join its
  // long description.
  const framed = verdict
    ? { ...a11yMap, description: `${a11yMap.description} ${verdictDescription(verdict)}` }
    : a11yMap;

  return (
    <MapFrame map={framed}>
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
            {verdict && r.kind === "cooling" && verdict.fanTier !== null && (
              <g className={`fan-tier fan-tier-${verdict.fanTier}`} pointerEvents="none">
                <rect
                  x={rx(r) + 0.6}
                  y={ry(r) + r.h - 1.9}
                  width={r.w - 1.2}
                  height={1.3}
                  fill={style.stroke}
                  fillOpacity={TIER_OPACITY[verdict.fanTier]}
                />
                <text
                  x={rx(r) + r.w - 1.2}
                  y={ry(r) + 2.6}
                  textAnchor="end"
                  fill={isSel || isActive ? "var(--accent)" : style.text}
                  fontSize={1.4}
                >
                  {FAN_LETTERS[verdict.fanTier]} · {verdict.fanName} fan
                </text>
              </g>
            )}
            {verdict && r.kind === "cpu" && cpuBar(r, verdict.cpuBar, isSel || isActive ? "var(--accent)" : style.text)}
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
      {(airShare ?? 0) > 0 && airArrows(anatomy, airShare ?? 0)}
      {liquid && coolantPath(anatomy)}
      {!liquid && verdict?.coolant === "needed" && coolantPath(anatomy, true)}
      {verdict && inletRuler(verdict, W, H)}
      {/* Orientation: air comes in at the front (bottom), leaves at the rear (top). */}
      <text x={MARGIN} y={H + 2.6} fill="#8a9bb2" fontSize={1.7} letterSpacing={0.3}>
        BOTTOM: the front, where air comes in
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8a9bb2"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        TOP: the rear, where air and coolant leave
      </text>
    </svg>
    </MapFrame>
  );
}

// Air enters through the drive bays at the front (the bottom of the map) and
// leaves at the rear (the top). Three arrows, drawn more strongly the larger
// the share of the heat the air carries at this step.
function airArrows(anatomy: ServerAnatomy, share: number) {
  const front = anatomy.regions.find((r) => r.kind === "storage");
  const rear = anatomy.regions.find((r) => r.kind === "power");
  if (!front || !rear) return null;
  const y0 = front.y + front.h + MARGIN - 0.6;
  const y1 = rear.y + MARGIN + 0.6;
  const xs = [0.12, 0.5, 0.88].map((f) => MARGIN + anatomy.width * f);
  const opacity = 0.25 + 0.6 * Math.min(1, Math.max(0, share));
  return (
    <g className="air-path" pointerEvents="none" opacity={opacity}>
      {xs.map((x) => (
        <g key={x}>
          <path
            d={`M ${x} ${y0} L ${x} ${y1}`}
            fill="none"
            stroke="#7fb2e5"
            strokeWidth={0.35}
            strokeDasharray="1.2 1.2"
          />
          <path
            d={`M ${x - 1} ${y1 + 1.4} L ${x} ${y1} L ${x + 1} ${y1 + 1.4}`}
            fill="none"
            stroke="#7fb2e5"
            strokeWidth={0.35}
          />
        </g>
      ))}
    </g>
  );
}

// The coolant path of a DLC build: from each cold plate up into the tube
// route and out of the rear. Derived from region kinds.
// `needed` draws the same route dashed in the warning colour, with its label
// in the gap under the tube route: the cell says Require DLC and no module is
// fitted yet.
function coolantPath(anatomy: ServerAnatomy, needed = false) {
  const tubes = anatomy.regions.find((r) => r.kind === "coolant");
  const plates = anatomy.regions.filter((r) => r.kind === "coldplate");
  if (!tubes || plates.length === 0) return null;
  const ty = tubes.y + tubes.h / 2 + MARGIN;
  const exitX = tubes.x + MARGIN + 1.5;
  if (needed) {
    const dimms = anatomy.regions.find((r) => r.kind === "dimm");
    return (
      <g className="coolant-path coolant-needed" pointerEvents="none">
        {plates.map((p) => {
          const c = centre(p);
          return (
            <path
              key={p.id}
              d={`M ${c.x} ${c.y} L ${c.x} ${ty} L ${exitX} ${ty} L ${exitX} ${MARGIN}`}
              fill="none"
              stroke={WARN}
              strokeWidth={0.6}
              strokeDasharray="1.4 1"
            />
          );
        })}
        <text
          x={(dimms ? dimms.x : tubes.x + tubes.w / 4) + MARGIN}
          y={tubes.y + tubes.h + MARGIN + 1.5}
          fill={WARN}
          fontSize={1.3}
        >
          Dell&apos;s table requires liquid here
        </text>
      </g>
    );
  }
  return (
    <g className="coolant-path" pointerEvents="none">
      {plates.map((p) => {
        const c = centre(p);
        return (
          <path
            key={p.id}
            d={`M ${c.x} ${c.y} L ${c.x} ${ty} L ${exitX} ${ty} L ${exitX} ${MARGIN}`}
            fill="none"
            stroke="var(--accent)"
            strokeWidth={0.6}
          />
        );
      })}
    </g>
  );
}

// A processor's TDP on a 0 to 500 W bar in the region's lower third, with a
// tick at the store's heat-sink line and the watts past it in the warning
// colour.
function cpuBar(r: ServerRegion, bar: VerdictGlyphs["cpuBar"], ink: string) {
  const x0 = r.x + MARGIN + 1.5;
  const w = r.w - 3;
  const y = r.y + MARGIN + r.h - 5;
  const at = (watts: number) => x0 + (w * Math.min(watts, bar.scaleW)) / bar.scaleW;
  const under = Math.min(bar.watts, bar.lineW);
  return (
    <g className="cpu-bar" pointerEvents="none">
      <text x={x0} y={y - 0.7} fill={ink} fontSize={1.3}>
        {bar.watts} W of {bar.scaleW}
      </text>
      <rect x={x0} y={y} width={w} height={1.3} fill="var(--die)" stroke={ink} strokeWidth={0.15} />
      <rect className="cpu-bar-fill" x={x0} y={y} width={at(under) - x0} height={1.3} fill={ink} />
      {bar.overW > 0 && (
        <rect
          className="cpu-bar-over"
          x={at(bar.lineW)}
          y={y}
          width={at(bar.watts) - at(bar.lineW)}
          height={1.3}
          fill={WARN}
        />
      )}
      <path
        className="cpu-bar-line"
        d={`M ${at(bar.lineW)} ${y - 0.5} L ${at(bar.lineW)} ${y + 1.8}`}
        stroke={ink}
        strokeWidth={0.25}
      />
      <text x={x0} y={y + 3.4} fill={ink} fontSize={1.25}>
        {cpuBarText(bar)}
      </text>
    </g>
  );
}

// The inlet ruler under the front edge: 5 to 45 °C, the room class as a band,
// the cell's ceiling as a tick, and the degrees a ** cell takes hatched.
function inletRuler(g: VerdictGlyphs, W: number, H: number) {
  const r = g.ruler;
  const x0 = MARGIN + 4;
  const x1 = W - MARGIN - 4;
  const at = (c: number) => x0 + ((x1 - x0) * (c - r.minC)) / (r.maxC - r.minC);
  const top = H + STRIP;
  const band = top + 2.1;
  const axis = band + 1.6;
  const ticks: number[] = [];
  for (let c = r.minC; c <= r.maxC; c += 5) ticks.push(c);
  return (
    <g className="inlet-ruler" pointerEvents="none">
      <defs>
        <pattern id="r6725-inlet-gap" width={0.8} height={0.8} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <rect width={0.8} height={0.8} fill="var(--die)" />
          <rect width={0.4} height={0.8} fill={WARN} />
        </pattern>
      </defs>
      <text x={at(r.classLo)} y={band - 0.7} fill={NOTE} fontSize={1.4}>
        {classText(r)}
      </text>
      <rect
        className="inlet-class"
        x={at(r.classLo)}
        y={band}
        width={at(r.classHi) - at(r.classLo)}
        height={1.6}
        fill={NOTE_DIM}
      />
      {r.gapC > 0 && r.ceilingC !== null && (
        <>
          <rect
            className="inlet-gap"
            x={at(r.ceilingC)}
            y={band}
            width={at(r.classHi) - at(r.ceilingC)}
            height={1.6}
            fill="url(#r6725-inlet-gap)"
          />
          <text x={x1} y={band - 0.7} textAnchor="end" fill={WARN} fontSize={1.4}>
            {gapText(r)}
          </text>
        </>
      )}
      <path d={`M ${x0} ${axis} L ${x1} ${axis}`} stroke={NOTE_DIM} strokeWidth={0.2} />
      {ticks.map((c) => (
        <g key={c}>
          <path d={`M ${at(c)} ${axis} L ${at(c)} ${axis + 0.6}`} stroke={NOTE_DIM} strokeWidth={0.2} />
          <text x={at(c)} y={axis + 2.2} textAnchor="middle" fill={NOTE_DIM} fontSize={1.3}>
            {c}
          </text>
        </g>
      ))}
      {r.ceilingC !== null && (
        <rect
          className="inlet-ceiling"
          x={at(r.ceilingC) - 0.2}
          y={band - 0.5}
          width={0.4}
          height={axis + 0.6 - (band - 0.5)}
          fill={r.gapC > 0 ? WARN : NOTE}
        />
      )}
      <text x={MARGIN} y={axis + 4.6} fill={NOTE_DIM} fontSize={1.4}>
        Inlet air, °C
      </text>
      <text
        className="inlet-ceiling-text"
        x={W - MARGIN}
        y={axis + 4.6}
        textAnchor="end"
        fill={r.gapC > 0 || r.ceilingC === null ? WARN : NOTE}
        fontSize={1.4}
      >
        {ceilingText(g)}
      </text>
    </g>
  );
}

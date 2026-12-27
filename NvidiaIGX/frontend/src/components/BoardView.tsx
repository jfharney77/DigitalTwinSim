import type { BoardAnatomy, BoardRegion, LedgerLine, MachineMotion, RegionKind } from "../types";
import {
  brightMs,
  describeLedgers,
  ledgerTotal,
  pathOf,
  placeLines,
  ranMs,
  rulerMm,
  stopPairs as stopPathPairs,
  tagPoint,
  tagStates,
} from "../ledgerWires";
import type { StepLike } from "../ledgerWires";
import { speedPath } from "./SpeedCurve";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven block-map renderer: draws whatever regions and links the
// backend sends, so a different board is data (anatomy.py), not code. The
// `active` set lights regions during playback and `hung` marks the ones that
// have stopped answering. Three things are derived from region kinds and the
// link list, never hard-coded: the outline of the system-on-chip (the box
// around the cpu, gpu and fsi kinds), the boundary of its compute domain
// (midway between the frame path and the safety chain), and every arrow.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["sensor", "ingest", "network", "cpu", "gpu", "memory", "dgpu", "display", "fsi", "smcu", "safetyio", "actuator", "bmc", "power"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const SOC_KINDS: RegionKind[] = ["cpu", "gpu", "fsi"];
const FRAME_KINDS: RegionKind[] = [
  "sensor", "ingest", "network", "cpu", "gpu", "memory", "dgpu", "display",
];
const SAFETY_KINDS: RegionKind[] = ["fsi", "smcu", "safetyio"];
const SOC_PAD = 1.1;
const HUNG = "#e0605a";
// The same red, lifted for text on a region's fill (DCI-035).
const HUNG_TEXT = "#ff8f80";

type Point = { x: number; y: number };

// Where a line from region a to region b leaves a and meets b: edge to edge
// along whichever axis separates them, at the middle of their overlap when
// they have one.
function anchors(a: BoardRegion, b: BoardRegion): [Point, Point] {
  const mid = (lo1: number, hi1: number, lo2: number, hi2: number) => {
    const lo = Math.max(lo1, lo2);
    const hi = Math.min(hi1, hi2);
    return lo < hi ? [(lo + hi) / 2, (lo + hi) / 2] : [(lo1 + hi1) / 2, (lo2 + hi2) / 2];
  };
  if (a.x + a.w <= b.x || b.x + b.w <= a.x) {
    const [ya, yb] = mid(a.y, a.y + a.h, b.y, b.y + b.h);
    return a.x + a.w <= b.x
      ? [{ x: a.x + a.w, y: ya }, { x: b.x, y: yb }]
      : [{ x: a.x, y: ya }, { x: b.x + b.w, y: yb }];
  }
  const [xa, xb] = mid(a.x, a.x + a.w, b.x, b.x + b.w);
  return a.y + a.h <= b.y
    ? [{ x: xa, y: a.y + a.h }, { x: xb, y: b.y }]
    : [{ x: xa, y: a.y }, { x: xb, y: b.y + b.h }];
}

export function BoardView({
  anatomy,
  active,
  hung,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  motion,
  frameLedger,
  stopLedger,
  trace,
  cursor = 0,
  placeTrace,
  travelMmPerMs,
}: {
  anatomy: BoardAnatomy;
  active?: Set<string>;
  // Regions that have stopped answering: drawn dashed in the error colour.
  hung?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel. Without them the
  // map draws exactly as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // Set once torque has been removed: the machine region draws its speed
  // falling from that instant.
  motion?: MachineMotion | null;
  // The two ledgers on the wires (DCI-346): with both ledgers and the trace
  // each wire carries its stage's milliseconds, the totals count up above the
  // OUT label and, once the stop clock runs, a ruler grows under the machine.
  // Without them the map draws exactly as before.
  frameLedger?: LedgerLine[];
  stopLedger?: LedgerLine[];
  trace?: StepLike[];
  cursor?: number;
  // The default trace, for placing frame stages a failure scenario's trace
  // does not replay.
  placeTrace?: StepLike[];
  // Approach speed from GET /api/heartbeat (kMmPerS / 1000); no ruler without it.
  travelMmPerMs?: number | null;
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
  const byId = new Map(anatomy.regions.map((r) => [r.id, r]));
  const isActive = (id: string) => active?.has(id) ?? false;
  const isHung = (id: string) => hung?.has(id) ?? false;

  // The system-on-chip: one box around every region that is on the die.
  const soc = anatomy.regions.filter((r) => SOC_KINDS.includes(r.kind));
  const socBox =
    soc.length > 0
      ? {
          x0: Math.min(...soc.map((r) => r.x)) - SOC_PAD,
          y0: Math.min(...soc.map((r) => r.y)) - SOC_PAD,
          x1: Math.max(...soc.map((r) => r.x + r.w)) + SOC_PAD,
          y1: Math.max(...soc.map((r) => r.y + r.h)) + SOC_PAD,
        }
      : null;
  // The compute-domain boundary: midway between the lowest part a frame
  // passes through and the highest safety part.
  const frameParts = anatomy.regions.filter((r) => FRAME_KINDS.includes(r.kind));
  const safetyParts = anatomy.regions.filter((r) => SAFETY_KINDS.includes(r.kind));
  const boundaryY =
    frameParts.length > 0 && safetyParts.length > 0
      ? (Math.max(...frameParts.map((r) => r.y + r.h)) +
          Math.min(...safetyParts.map((r) => r.y))) /
        2
      : null;

  // The stop's path: consecutive regions of each safety action, then from
  // the output to the machine. Deduplicated across actions.
  const machine = anatomy.regions.find((r) => r.kind === "actuator");
  const stopPairs = new Map<string, [string, string]>();
  for (const action of anatomy.safetyActions ?? []) {
    const path = machine ? [...action.path, machine.id] : action.path;
    for (let i = 0; i + 1 < path.length; i++) {
      stopPairs.set(`${path[i]}>${path[i + 1]}`, [path[i], path[i + 1]]);
    }
  }
  const pairKey = (a: string, b: string) => [a, b].sort().join("|");
  const stopKeys = new Set([...stopPairs.values()].map(([a, b]) => pairKey(a, b)));

  type Line = {
    key: string;
    from: Point;
    to: Point;
    stroke: string;
    width: number;
    dash?: string;
    arrow: boolean;
    opacity: number;
    ids: [string, string];
  };
  const lines: Line[] = [];
  const add = (
    a: string,
    b: string,
    style: Omit<Line, "key" | "from" | "to" | "ids">,
    tag: string,
  ) => {
    const ra = byId.get(a);
    const rb = byId.get(b);
    if (!ra || !rb) return;
    const [from, to] = anchors(ra, rb);
    lines.push({ key: `${tag}:${a}>${b}`, from, to, ids: [a, b], ...style });
  };
  for (const l of anatomy.links ?? []) {
    if (l.kind === "frame") {
      const lit = isActive(l.source) && isActive(l.target);
      add(
        l.source,
        l.target,
        {
          stroke: lit ? "var(--accent)" : "#4a6a58",
          width: lit ? 0.5 : 0.3,
          arrow: true,
          opacity: lit ? 1 : 0.8,
        },
        "frame",
      );
    } else if (
      l.kind === "monitors" &&
      !stopKeys.has(pairKey(l.source, l.target)) &&
      // Power feeds everything; its lines would only clutter the map.
      byId.get(l.target)?.kind !== "power"
    ) {
      add(
        l.source,
        l.target,
        { stroke: "#4fa0c9", width: 0.22, dash: "1 0.8", arrow: false, opacity: 0.75 },
        "monitors",
      );
    } else if (l.kind === "manages") {
      add(
        l.source,
        l.target,
        { stroke: "#6a7482", width: 0.16, dash: "0.3 0.9", arrow: false, opacity: 0.6 },
        "manages",
      );
    }
  }
  for (const [a, b] of stopPairs.values()) {
    const lit = isActive(a) && isActive(b);
    add(
      a,
      b,
      {
        stroke: lit ? "var(--accent)" : "#2e5666",
        width: lit ? 0.55 : 0.3,
        arrow: true,
        opacity: 1,
      },
      "stop",
    );
  }

  // A camera box maps to the same framing scaled down, so the whole-map box
  // reproduces the default viewBox exactly and a tween never jumps.
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const arrowHead = (line: Line) => {
    const dx = line.to.x - line.from.x;
    const dy = line.to.y - line.from.y;
    const len = Math.hypot(dx, dy) || 1;
    const ux = dx / len;
    const uy = dy / len;
    const size = 1.3;
    const tipX = line.to.x + MARGIN;
    const tipY = line.to.y + MARGIN;
    const bx = tipX - ux * size;
    const by = tipY - uy * size;
    return `${tipX},${tipY} ${bx - uy * size * 0.5},${by + ux * size * 0.5} ${
      bx + uy * size * 0.5
    },${by - ux * size * 0.5}`;
  };

  const lineOpacity = (line: Line) => {
    if (!regionLook) return line.opacity;
    const a = regionLook(line.ids[0]).opacity;
    const b = regionLook(line.ids[1]).opacity;
    return line.opacity * Math.min(a, b);
  };

  // The ledgers on the wires. Every number drawn here is a ledger line's ms,
  // a running total from the trace, or one of those times travelMmPerMs.
  const ledgerOverlay = () => {
    if (!frameLedger || !stopLedger || !trace || trace.length === 0) return null;
    const state = trace[Math.min(cursor, trace.length - 1)];
    const traces = placeTrace ? [trace, placeTrace] : [trace];
    const framePath = pathOf((anatomy.links ?? []).filter((l) => l.kind === "frame"));
    const stopPath = pathOf(stopPathPairs(anatomy.safetyActions ?? [], machine?.id ?? null));
    const frameMs = ranMs(trace, cursor, "glassToGlassMs");
    const stopMs = ranMs(trace, cursor, "stopLatencyMs");
    const TAG_H = 2;
    const TAG_FONT = 1.25;
    const tags = [
      { ledger: frameLedger, path: framePath, ms: frameMs },
      { ledger: stopLedger, path: stopPath, ms: stopMs },
    ].flatMap(({ ledger, path, ms }) => {
      const done = tagStates(ledger, ms);
      return placeLines(ledger, path, traces).flatMap((p, i) => {
        if (!p.place) return [];
        const text = `${p.line.ms} ms`;
        const w = text.length * TAG_FONT * 0.6 + 0.9;
        let x: number;
        let y: number;
        let ids: string[];
        if (p.place.kind === "region") {
          const r = byId.get(p.place.id);
          if (!r) return [];
          x = r.x + r.w / 2;
          y = r.y + 0.6 + TAG_H / 2 + p.slot * (TAG_H + 0.3);
          ids = [r.id];
        } else {
          const ra = byId.get(p.place.source);
          const rb = byId.get(p.place.target);
          if (!ra || !rb) return [];
          const [from, to] = anchors(ra, rb);
          const others = anatomy.regions.filter((r) => r.id !== ra.id && r.id !== rb.id);
          const mid = tagPoint(from, to, others);
          const len = Math.hypot(to.x - from.x, to.y - from.y) || 1;
          // Off the wire, perpendicular to it, so a tag never sits on an
          // arrowhead: the first above, a second stage on the same wire below.
          const side = p.slot % 2 === 0 ? -1 : 1;
          const dist = 1.2 + TAG_H / 2 + Math.floor(p.slot / 2) * (TAG_H + 0.3);
          x = mid.x + (-(to.y - from.y) / len) * side * dist;
          y = mid.y + ((to.x - from.x) / len) * side * dist;
          ids = [ra.id, rb.id];
        }
        const opacity = regionLook ? Math.min(...ids.map((id) => regionLook(id).opacity)) : 1;
        return [{ key: `${p.line.id}@${ids.join(">")}`, line: p.line, x: x + MARGIN, y: y + MARGIN, w, text, done: done[i], opacity }];
      });
    });
    const frameTotal = ledgerTotal(frameLedger);
    const stopTotal = ledgerTotal(stopLedger);
    const ruler = travelMmPerMs != null ? rulerMm(state, stopLedger, travelMmPerMs) : null;
    // The ruler: under the machine, twice its width for the whole stop ledger.
    const full = machine ? machine.w * 2 : 0;
    const rulerX = machine ? rx(machine) + machine.w - full : 0;
    const rulerY = machine ? ry(machine) + machine.h + 1.6 : 0;
    const scale = ruler && ruler.totalMm > 0 ? full / ruler.totalMm : 0;
    return (
      <g
        className="ledger-overlay"
        role="img"
        aria-label={describeLedgers(frameLedger, frameMs, stopLedger, stopMs, ruler)}
        pointerEvents="none"
      >
        <defs>
          <pattern id="igx-wait-hatch" width={0.7} height={0.7} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <line x1={0} y1={0} x2={0} y2={0.7} stroke={HUNG} strokeWidth={0.5} />
          </pattern>
        </defs>
        {tags.map((t) => (
          <g
            key={t.key}
            className="ledger-tag"
            data-ledger-tag={t.line.id}
            data-state={t.done ? "bright" : "dim"}
            style={t.opacity < 1 ? { opacity: t.opacity } : undefined}
          >
            <title>{`${t.line.label}: ${t.line.ms} ms, ${t.done ? "done" : "not yet"}`}</title>
            <rect
              x={t.x - t.w / 2}
              y={t.y - TAG_H / 2}
              width={t.w}
              height={TAG_H}
              rx={0.5}
              fill="#0d1420"
              stroke={t.done ? "var(--accent)" : "#3a4a6b"}
              strokeWidth={t.done ? 0.3 : 0.18}
            />
            <text
              x={t.x}
              y={t.y + TAG_FONT * 0.36}
              textAnchor="middle"
              fill={t.done ? "var(--accent)" : "#8494aa"}
              fontSize={TAG_FONT}
            >
              {t.text}
            </text>
          </g>
        ))}
        {machine && ruler && ruler.started && scale > 0 && (
          <g className="travel-ruler" data-mm={ruler.mm} data-wait-mm={ruler.waitMm}>
            <rect x={rulerX} y={rulerY} width={full} height={1.4} fill="#0d1420" stroke="#8494aa" strokeWidth={0.16} />
            <rect x={rulerX} y={rulerY} width={ruler.waitMm * scale} height={1.4} fill="url(#igx-wait-hatch)" />
            <rect
              x={rulerX + ruler.waitMm * scale}
              y={rulerY}
              width={(ruler.mm - ruler.waitMm) * scale}
              height={1.4}
              fill={HUNG}
            />
            <text x={rulerX + full} y={rulerY + 3.4} textAnchor="end" fill="#c5d0de" fontSize={1.35}>
              {ruler.complete
                ? `a hand can come ${ruler.mm} mm closer before torque is off`
                : `a hand can come ${ruler.mm} of ${ruler.totalMm} mm closer so far`}
            </text>
            <text x={rulerX + full} y={rulerY + 5.4} textAnchor="end" fill="#8494aa" fontSize={1.25}>
              {`hatched: ${ruler.waitMm} mm while the timeout runs · illustrative approach speed, ${travelMmPerMs} mm per ms`}
            </text>
          </g>
        )}
        <text
          className="ledger-totals"
          x={W - MARGIN}
          y={H - 1.2}
          textAnchor="end"
          fill="#8494aa"
          fontSize={1.45}
        >
          {`${brightMs(frameLedger, frameMs)} of ${frameTotal} ms to the display glass · `}
          {ruler?.started || stopMs > 0
            ? `${brightMs(stopLedger, stopMs)} of ${stopTotal} ms to torque off`
            : `stop path not started, ${stopTotal} ms when it runs`}
        </text>
      </g>
    );
  };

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
      {/* The system-on-chip, outlined under its parts, with the boundary of
          its compute domain drawn across it. */}
      <g className="soc-outline" pointerEvents="none">
        {socBox && (
          <>
            <rect
              x={socBox.x0 + MARGIN}
              y={socBox.y0 + MARGIN}
              width={socBox.x1 - socBox.x0}
              height={socBox.y1 - socBox.y0}
              rx={1}
              fill="#101a2a"
              stroke="#3a4a6b"
              strokeOpacity={0.8}
              strokeWidth={0.22}
              strokeDasharray="1 0.7"
            />
            <text
              x={socBox.x0 + MARGIN + 0.6}
              y={socBox.y1 + MARGIN + 2}
              fill="#8494aa"
              fontSize={1.5}
              letterSpacing={0.2}
            >
              THOR SYSTEM-ON-CHIP
            </text>
          </>
        )}
        {boundaryY !== null && (
          <>
            <line
              x1={MARGIN}
              x2={W - MARGIN}
              y1={boundaryY + MARGIN}
              y2={boundaryY + MARGIN}
              stroke="#5a6b82"
              strokeWidth={0.18}
              strokeDasharray="0.6 0.9"
            />
            <text
              x={MARGIN + 0.5}
              y={boundaryY + MARGIN - 0.8}
              fill="#8494aa"
              fontSize={1.45}
              letterSpacing={0.2}
            >
              AI STACK ABOVE · SAFETY CHAIN BELOW
            </text>
          </>
        )}
      </g>
      <g className="board-links" pointerEvents="none">
        {lines.map((line) => (
          <g key={line.key} style={{ opacity: lineOpacity(line) }}>
            <line
              x1={line.from.x + MARGIN}
              y1={line.from.y + MARGIN}
              x2={line.to.x + MARGIN}
              y2={line.to.y + MARGIN}
              stroke={line.stroke}
              strokeWidth={line.width}
              strokeDasharray={line.dash}
            />
            {line.arrow && <polygon points={arrowHead(line)} fill={line.stroke} />}
          </g>
        ))}
      </g>
      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const lit = isActive(r.id);
        const dead = isHung(r.id);
        const look = regionLook?.(r.id);
        // Fit the label to the region: shrink to fit horizontally, fall back
        // to a rotated label for tall-narrow blocks, else tooltip only.
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.2) / (len * 0.72));
        const vSize = Math.min(1.6, r.w * 0.42, (r.h - 5) / (len * 0.75));
        const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.0;
        const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.0;
        const stroke = dead
          ? HUNG
          : isSel || lit
            ? "var(--accent)"
            : style.stroke;
        const textFill = dead ? HUNG_TEXT : isSel || lit ? "var(--accent)" : style.text;
        const cls = [
          "an-region",
          lit ? "region-active" : "",
          dead ? "region-hung" : "",
        ]
          .filter(Boolean)
          .join(" ");
        return (
          <g
            key={r.id}
            {...a11yMap.region(r.id)}
            className={cls}
            data-region={r.id}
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
              fill={lit ? KIND_ACTIVE_FILL[r.kind] : style.fill}
              stroke={stroke}
              strokeWidth={isSel || lit || dead ? 0.5 : 0.25}
              strokeDasharray={dead ? "1.1 0.8" : undefined}
            />
            {showVLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h / 2}
                textAnchor="middle"
                fill={textFill}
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
                y={ry(r) + r.h / 2 + hSize * 0.35}
                textAnchor="middle"
                fill={textFill}
                fontSize={hSize}
                letterSpacing={0.12}
              >
                {r.label}
              </text>
            )}
            {motion && r.kind === "actuator" && (() => {
              const c = speedPath(motion, rx(r) + 1, ry(r) + r.h - 4.6, r.w - 2, 3.4);
              return (
                <g className="machine-speed" pointerEvents="none">
                  <text x={rx(r) + r.w / 2} y={ry(r) + 2.2} textAnchor="middle" fill={textFill} fontSize={1.25}>
                    torque off {motion.torqueRemovedMs} ms
                  </text>
                  <text x={rx(r) + r.w / 2} y={ry(r) + 4} textAnchor="middle" fill={textFill} fontSize={1.25}>
                    at rest {motion.standstillMs} ms
                  </text>
                  <line
                    x1={c.px(motion.torqueRemovedMs)}
                    x2={c.px(motion.torqueRemovedMs)}
                    y1={ry(r) + r.h - 5}
                    y2={ry(r) + r.h - 1.2}
                    stroke={textFill}
                    strokeWidth={0.14}
                    strokeDasharray="0.5 0.4"
                  />
                  <polyline points={c.points} fill="none" stroke={textFill} strokeWidth={0.3} />
                </g>
              );
            })()}
            {dead && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h - 0.9}
                textAnchor="middle"
                fill={HUNG_TEXT}
                fontSize={1.3}
                letterSpacing={0.25}
              >
                HUNG
              </text>
            )}
          </g>
        );
      })}
      {ledgerOverlay()}
      {/* Orientation: both paths run left to right and end outside the board. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        IN — camera, and the watchers below it
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        OUT — the display above, the machine below
      </text>
    </svg>
    </MapFrame>
  );
}

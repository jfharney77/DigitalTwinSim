import type { SwitchAnatomy, SwitchRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";
import {
  bracket,
  hatchLines,
  lossBars,
  marksFor,
  regionSentence,
  slotLayout,
  tickLayout,
  tieLine,
} from "../portTicks";
import type { Box, MarkState } from "../portTicks";

// Data-driven renderer: draws whatever regions the backend sends, so the map
// is data (anatomy.py), not code. The links are derived from region kinds:
// short copper stubs from the ASIC to each optical sub-assembly, data fibre
// from the sub-assemblies to the connectors and on to the far end, laser
// fibre from the laser sources back to the sub-assemblies, and — dashed, and
// only when the trace lights them — the board trace and cages a pluggable
// switch would have.
//
// With a trace step (`state`) the map also draws the blast radius as marks
// (DCI-126, layout in ../portTicks.ts): 144 port ticks in the connector box,
// 18 laser-module slots, the failed sub-assembly hatched, the pluggable
// build's ports bracketed in the cage box, and two loss bars on the step that
// compares the electrical runs. Every mark is decoration (aria-hidden); the
// region's accessible name carries the count instead.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["cooling", "power", "asic", "engine", "fiber", "ghost", "faceplate", "laser", "farend", "package"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// The marks' colours, all read against the map's #0d1420 and the region
// fills. Set as inline styles so the stylesheet's region hover rule (which
// strokes every rect in a region) does not reach them.
const TICK_LIT = "#87e8a2";
const TICK_OFF = "#0a0f18";
const TICK_EDGE = "#727a84";
const DANGER = "#ff7b72";
const CROSSED_FILL = "#4a1a1d";
const LASER = "#e0bf5a";
const COPPER = "#a99bff";
const NOTE = "#a4a9af";
const MARK_TITLE =
  "Which ports sit behind which laser module or sub-assembly is this twin's reading: " +
  "contiguous blocks of 8 and 6. NVIDIA publishes no slot-to-connector table.";

export function LightpathView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  overlay,
  captions,
  state,
}: {
  anatomy: SwitchAnatomy;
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
  // Drawn over the regions, inside the map's margin (the compare view's outlines).
  overlay?: React.ReactNode;
  // The two orientation captions under the map. The compare view passes the
  // counterfactual's; without them the map prints its own, as before.
  captions?: string[];
  // The trace step whose blast radius is drawn as marks. Without it the map
  // draws no marks at all, exactly as before.
  state?: MarkState | null;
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
  const rx = (r: SwitchRegion) => r.x + MARGIN;
  const ry = (r: SwitchRegion) => r.y + MARGIN;
  const mid = (r: SwitchRegion) => rx(r) + r.w / 2;

  const byKind = (k: RegionKind) => anatomy.regions.filter((r) => r.kind === k);
  const asic = byKind("asic")[0];
  const engines = byKind("engine");
  const fibers = byKind("fiber");
  const faceplate = byKind("faceplate")[0];
  const laser = byKind("laser")[0];
  const farEnd = byKind("farend")[0];
  // The data fibre is the one level with the connectors; the laser fibre is
  // the one level with the laser sources.
  const overlapsY = (a: SwitchRegion, b?: SwitchRegion) =>
    !!b && a.y < b.y + b.h && b.y < a.y + a.h;
  const dataFiber = fibers.find((f) => overlapsY(f, faceplate));
  const laserFiber = fibers.find((f) => overlapsY(f, laser));
  const lit = (r?: SwitchRegion) => !!r && (active?.has(r.id) ?? false);
  const midY = (r: SwitchRegion) => ry(r) + r.h / 2;

  // The blast-radius marks, in the map's own (margin-shifted) coordinates.
  const box = (r: SwitchRegion): Box => ({ x: rx(r), y: ry(r), w: r.w, h: r.h });
  const marks = state ? marksFor(state) : null;
  const ghosts = byKind("ghost");
  const overlapsX = (a: SwitchRegion, b?: SwitchRegion) =>
    !!b && a.x < b.x + b.w && b.x < a.x + a.w;
  // The cages are the ghost in the faceplate's column; the trace is the other.
  const ghostCages = ghosts.find((g) => overlapsX(g, faceplate));
  const ghostTrace = ghosts.find((g) => g !== ghostCages);
  const sentenceFor = (r: SwitchRegion): string => {
    if (!state) return "";
    if (r === faceplate) return regionSentence("faceplate", state);
    if (r === laser) return regionSentence("laser", state);
    if (r === ghostCages) return regionSentence("cages", state);
    if (r.id === state.failedOsa) return regionSentence("engine", state);
    return "";
  };

  const renderTicks = (r: SwitchRegion) => {
    if (!marks) return null;
    return (
      <g className="port-marks port-ticks" aria-hidden="true">
        <title>{MARK_TITLE}</title>
        {tickLayout(box(r)).map((t) => {
          const st = marks.states[t.port];
          const off = st === "dark" || st === "crossed";
          return (
            <g key={t.port}>
              <rect
                className={`port-tick port-tick-${st}`}
                x={t.x}
                y={t.y}
                width={t.w}
                height={t.h}
                style={{
                  fill: st === "lit" ? TICK_LIT : st === "crossed" ? CROSSED_FILL : off ? TICK_OFF : "none",
                  stroke: st === "crossed" ? DANGER : st === "lit" ? "none" : TICK_EDGE,
                  strokeWidth: 0.07,
                }}
              />
              {st === "crossed" && (
                <path
                  d={`M${t.x - 0.08},${t.y - 0.08} L${t.x + t.w + 0.08},${t.y + t.h + 0.08} M${
                    t.x + t.w + 0.08
                  },${t.y - 0.08} L${t.x - 0.08},${t.y + t.h + 0.08}`}
                  style={{ stroke: DANGER, strokeWidth: 0.14, fill: "none" }}
                />
              )}
            </g>
          );
        })}
      </g>
    );
  };

  const renderSlots = (r: SwitchRegion) => {
    if (!marks) return null;
    const failed = marks.failedSlot;
    return (
      <g className="port-marks els-slots" aria-hidden="true">
        <title>{MARK_TITLE}</title>
        {slotLayout(box(r)).map((sl) => {
          const isFailed = sl.index === failed;
          return (
            <rect
              key={sl.index}
              className={isFailed ? "els-slot els-slot-failed" : "els-slot"}
              x={sl.x}
              y={sl.y}
              width={sl.w}
              height={sl.h}
              rx={0.25}
              style={{
                fill: isFailed ? TICK_OFF : marks.slotsLit ? LASER : "none",
                stroke: isFailed || !marks.slotsLit ? TICK_EDGE : "none",
                strokeWidth: 0.08,
                strokeDasharray: isFailed ? "0.3 0.25" : undefined,
              }}
            />
          );
        })}
        {failed !== null &&
          marks.ring > 0 &&
          slotLayout(box(r))
            .filter((sl) => sl.index === failed)
            .map((sl) => (
              // The allowance ring: a full outline at 0 empty minutes, drained
              // to nothing at the manual's 30.
              <rect
                key="ring"
                className="els-slot-ring"
                x={sl.x - 0.22}
                y={sl.y - 0.22}
                width={sl.w + 0.44}
                height={sl.h + 0.44}
                rx={0.45}
                pathLength={1}
                style={{
                  fill: "none",
                  stroke: LASER,
                  strokeWidth: 0.2,
                  strokeDasharray: `${marks.ring} 1`,
                }}
              />
            ))}
        {failed !== null && faceplate && (
          <polyline
            className="els-tie"
            points={tieLine(box(r), box(faceplate), failed)
              .map(([x, y]) => `${x},${y}`)
              .join(" ")}
            style={{
              fill: "none",
              stroke: LASER,
              strokeWidth: 0.2,
              strokeDasharray: "0.5 0.4",
              pointerEvents: "none",
            }}
          />
        )}
      </g>
    );
  };

  const renderHatch = (r: SwitchRegion) => {
    if (!marks || marks.failedOsa !== r.id) return null;
    return (
      <g className="port-marks osa-hatch" aria-hidden="true">
        {hatchLines(box(r), 0.9).map(([x1, y1, x2, y2], i) => (
          <line
            key={i}
            x1={x1}
            y1={y1}
            x2={x2}
            y2={y2}
            style={{ stroke: DANGER, strokeWidth: 0.16, opacity: 0.75 }}
          />
        ))}
        <rect
          className="osa-failed"
          x={rx(r)}
          y={ry(r)}
          width={r.w}
          height={r.h}
          rx={0.8}
          style={{ fill: "none", stroke: DANGER, strokeWidth: 0.4 }}
        />
      </g>
    );
  };

  const renderBracket = (r: SwitchRegion) => {
    const b = marks ? bracket(marks.cfPortsDown, box(r)) : null;
    if (!b) return null;
    return (
      <g className="port-marks blast-bracket" aria-hidden="true">
        {b.ticks.map((t, i) => (
          <rect
            key={i}
            className="cf-tick"
            x={t.x}
            y={t.y}
            width={t.w}
            height={t.h}
            style={{ fill: TICK_OFF, stroke: NOTE, strokeWidth: 0.07 }}
          />
        ))}
        <path
          d={`M${b.x1},${b.y - b.drop} V${b.y} H${b.x2} V${b.y - b.drop}`}
          style={{ fill: "none", stroke: NOTE, strokeWidth: 0.12 }}
        />
        <text
          className="blast-bracket-label"
          x={b.x2 + 0.7}
          y={b.y}
          fill={NOTE}
          fontSize={1.25}
          letterSpacing={0.05}
        >
          {marks!.cfPortsDown} ports
        </text>
      </g>
    );
  };

  const renderLoss = (r: SwitchRegion) => {
    const bars = marks?.loss ? lossBars(marks.loss.db, marks.loss.cfDb, box(r)) : null;
    if (!bars || !marks?.loss) return null;
    return (
      <g className="port-marks loss-bars" aria-hidden="true" style={{ pointerEvents: "none" }}>
        <rect
          className="loss-bar loss-bar-real"
          x={bars.real.x}
          y={bars.real.y}
          width={bars.real.w}
          height={bars.real.h}
          style={{ fill: COPPER, stroke: "none" }}
        />
        <text
          className="loss-label"
          x={bars.real.x + bars.real.w + 0.7}
          y={bars.real.y + bars.real.h}
          fill={COPPER}
          fontSize={1.4}
        >
          {marks.loss.db} dB · package trace
        </text>
        <rect
          className="loss-bar loss-bar-cf"
          x={bars.cf.x}
          y={bars.cf.y}
          width={bars.cf.w}
          height={bars.cf.h}
          style={{ fill: "none", stroke: NOTE, strokeWidth: 0.14, strokeDasharray: "0.7 0.45" }}
        />
        <text
          className="loss-label"
          x={bars.cf.x + bars.cf.w}
          y={ry(r) + r.h + 1.7}
          textAnchor="end"
          fill={NOTE}
          fontSize={1.4}
        >
          {marks.loss.cfDb} dB · board trace, same scale
        </text>
      </g>
    );
  };

  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const renderRegion = (r: SwitchRegion) => {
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
    const a11y = a11yMap.region(r.id);
    const sentence = sentenceFor(r);
    return (
      <g
        key={r.id}
        {...a11y}
        aria-label={sentence ? `${a11y["aria-label"]}. ${sentence}` : a11y["aria-label"]}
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
          // What is never built is always drawn dashed.
          strokeDasharray={isGhost ? "1.2 0.9" : undefined}
        />
        {renderHatch(r)}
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
        {r === faceplate && renderTicks(r)}
        {r === laser && renderSlots(r)}
        {r === ghostCages && renderBracket(r)}
        {r === ghostTrace && renderLoss(r)}
      </g>
    );
  };

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name} light-path map`}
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

      {/* Copper: the ASIC to each optical sub-assembly. Millimetres. */}
      {asic && (
        <g stroke={lit(asic) ? "#8f7fff" : "#4a4066"} strokeWidth={0.5}>
          {engines.map((e) => {
            const above = e.y < asic.y;
            return (
              <line
                key={`cu-${e.id}`}
                x1={mid(e)}
                y1={above ? ry(e) + e.h : ry(e)}
                x2={mid(e)}
                y2={above ? ry(asic) : ry(asic) + asic.h}
              />
            );
          })}
        </g>
      )}
      {/* Data fibre: sub-assemblies to the fibre run, the run to the
          connectors, the connectors to the far end. */}
      {dataFiber && (
        <g
          stroke={lit(dataFiber) ? "#6ab585" : "#2b3950"}
          strokeWidth={0.22}
          fill="none"
        >
          {engines.map((e) => (
            <polyline
              key={`df-${e.id}`}
              points={`${rx(e) + e.w},${midY(e)} ${rx(dataFiber) - 2.5},${midY(e)} ${
                rx(dataFiber) - 2.5
              },${midY(dataFiber)} ${rx(dataFiber)},${midY(dataFiber)}`}
            />
          ))}
          {faceplate && (
            <line
              x1={rx(dataFiber) + dataFiber.w}
              y1={midY(dataFiber)}
              x2={rx(faceplate)}
              y2={midY(dataFiber)}
            />
          )}
          {faceplate && farEnd && (
            <line
              x1={rx(faceplate) + faceplate.w}
              y1={midY(faceplate)}
              x2={rx(farEnd)}
              y2={midY(faceplate)}
            />
          )}
        </g>
      )}
      {/* Laser fibre: the laser sources back to the sub-assemblies. */}
      {laserFiber && laser && (
        <g
          stroke={lit(laserFiber) ? "#c9a94f" : "#3a3320"}
          strokeWidth={0.22}
          strokeDasharray="0.5 0.5"
          fill="none"
        >
          <line
            x1={rx(laser)}
            y1={midY(laserFiber)}
            x2={rx(laserFiber) + laserFiber.w}
            y2={midY(laserFiber)}
          />
          {engines.map((e) => (
            <polyline
              key={`lf-${e.id}`}
              points={`${rx(laserFiber)},${midY(laserFiber)} ${rx(laserFiber) - 4},${midY(
                laserFiber,
              )} ${rx(laserFiber) - 4},${midY(e) + 1.2} ${rx(e) + e.w},${midY(e) + 1.2}`}
            />
          ))}
        </g>
      )}

      {anatomy.regions.map(renderRegion)}

      {overlay}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        {captions?.[0] ?? "ASIC PACKAGE ← bits become light here"}
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        {captions?.[1] ?? "FACEPLATE → fibre out, laser light in"}
      </text>
    </svg>
    </MapFrame>
  );
}

import { useEffect, useRef, useState } from "react";
import type { MapState, NodeAnatomy, NodeRegion, RegionKind } from "../types";
import {
  RULER, SECOND, TRAY, drawnCores, isFault, blockCells, coreCells, departed, oldLook, pipCells, ruler, share,
  trayCells, wayBackLabel, type Glyph,
} from "../nodeGlyphs";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven map renderer: draws whatever regions the backend sends, so a
// different row or server is data (anatomy.py), not code. The `active` set
// lights regions up during playback. Two faint outlines are derived from the
// region kinds: the rack column around the old servers, and the chassis
// around the opened-up R9825.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["legacy", "network", "footprint", "storage", "cooling", "cpu", "memory", "pcie", "management", "power"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// The kinds that draw the opened-up server; everything else is the old row,
// the network between, or the to-scale footprint.
const SERVER_KINDS: RegionKind[] = [
  "storage", "cooling", "cpu", "memory", "pcie", "management", "power",
];
const OUTLINE_PAD = 1.2;

// What moves: one colour for a workload wherever it is, one for the idle row.
const WORKLOAD = "#5cc8ff";
const EMBER = "#ff9a4d";
const HOP_MS = 450; // how long a pip is shown crossing the network

function Pips({ cells }: { cells: Glyph[] }) {
  return (
    <>
      {cells.map((c, i) => (
        <rect key={i} x={c.x + MARGIN} y={c.y + MARGIN} width={c.size} height={c.size} rx={0.2} fill={WORKLOAD} />
      ))}
    </>
  );
}

/** Pips still crossing the network after the trace moved forward one step. */
function useHop(state?: MapState): number {
  const before = useRef<MapState | undefined>(undefined);
  const [hop, setHop] = useState<{ step: number; n: number } | null>(null);
  useEffect(() => {
    const prev = before.current;
    before.current = state;
    const n = prev && state && state.step === prev.step + 1 ? departed(prev, state) : 0;
    setHop(n && state ? { step: state.step, n } : null);
    if (!n) return;
    const t = window.setTimeout(() => setHop(null), HOP_MS);
    return () => window.clearTimeout(t);
  }, [state?.step]); // eslint-disable-line react-hooks/exhaustive-deps
  return hop && hop.step === state?.step ? hop.n : 0;
}

function boundsOf(rs: NodeRegion[]) {
  if (rs.length === 0) return null;
  return {
    x0: Math.min(...rs.map((r) => r.x)),
    y0: Math.min(...rs.map((r) => r.y)),
    x1: Math.max(...rs.map((r) => r.x + r.w)),
    y1: Math.max(...rs.map((r) => r.y + r.h)),
  };
}

export function NodeView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  state,
}: {
  anatomy: NodeAnatomy;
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
  // The trace step being played. With it the map also draws the workloads,
  // the committed cores, the way back and the rack units (DCI-191); without
  // it, as on the anatomy page, it draws the map alone.
  state?: MapState;
}) {
  const hop = useHop(state);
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
  const rx = (r: NodeRegion) => r.x + MARGIN;
  const ry = (r: NodeRegion) => r.y + MARGIN;
  const rackBox = boundsOf(anatomy.regions.filter((r) => r.kind === "legacy"));
  const serverBox = boundsOf(
    anatomy.regions.filter((r) => SERVER_KINDS.includes(r.kind)),
  );
  const legacy = anatomy.regions.filter((r) => r.kind === "legacy");
  const cpus = anatomy.regions.filter((r) => r.kind === "cpu");
  const network = anatomy.regions.find((r) => r.kind === "network");
  const wayBack = state ? wayBackLabel(state) : null;
  // A fault trace (scenarios.py): the drawn server may be down, and with two
  // of them the second is a box stacked on the footprint.
  const fault = state && isFault(state) ? state : null;
  const drawnDown = !!fault && !fault.serverUp[0];
  const second = fault && fault.serverUp.length > 1
    ? { up: fault.serverUp[1], running: fault.serverWorkloads[1] }
    : null;
  const cores = state ? drawnCores(state) : { online: 0, committed: 0 };
  const running = state ? state.workloadsOnNew - hop : 0;
  const down = fault?.workloadsDown ?? 0;
  const outlines = [
    {
      key: "rack",
      box: rackBox,
      label: wayBack ?? (fault ? "OLD ROW · PULLED" : `OLD ROW · ${legacy.length} × 2U`),
      warm: !!wayBack,
    },
    {
      key: "server",
      box: serverBox,
      label: drawnDown ? "R9825 · DOWN" : "R9825 · OPENED, FRONT AT LEFT",
      warm: drawnDown,
    },
  ];
  // A camera box maps to the same framing scaled down, so the whole-map box
  // reproduces the default viewBox exactly and a tween never jumps.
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
      {/* The rack column and the server chassis, outlined under their
          parts and labelled above. */}
      <g className="group-outline" pointerEvents="none">
        {outlines.map(
          (o) =>
            o.box && (
              <g key={o.key}>
                <rect
                  x={o.box.x0 + MARGIN - OUTLINE_PAD}
                  y={o.box.y0 + MARGIN - OUTLINE_PAD}
                  width={o.box.x1 - o.box.x0 + 2 * OUTLINE_PAD}
                  height={o.box.y1 - o.box.y0 + 2 * OUTLINE_PAD}
                  rx={1}
                  fill="#101a2a"
                  stroke="#3a4a6b"
                  strokeOpacity={0.8}
                  strokeWidth={0.22}
                  strokeDasharray="1 0.7"
                />
                <text
                  x={o.box.x0 + MARGIN - OUTLINE_PAD}
                  y={o.box.y0 + MARGIN - OUTLINE_PAD - 1}
                  fill={o.warm ? EMBER : "#8494aa"}
                  fontSize={o.warm ? 1.5 : 1.6}
                  letterSpacing={o.warm ? 0.05 : 0.3}
                >
                  {o.label}
                </text>
              </g>
            ),
        )}
      </g>
      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const look = regionLook?.(r.id);
        // Fit the label to the region: shrink to fit horizontally, fall back
        // to a rotated label for tall-narrow blocks, else tooltip only.
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.05;
        const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.05;
        // What the trace says about this region, when there is a trace.
        const oldIndex = state && r.kind === "legacy" ? legacy.indexOf(r) : -1;
        const old = state && oldIndex >= 0 ? oldLook(state, oldIndex) : null;
        const cpuIndex = state && r.kind === "cpu" ? cpus.indexOf(r) : -1;
        const online = cpuIndex >= 0 ? share(cores.online, cpuIndex, cpus.length) : 0;
        const committed = cpuIndex >= 0 ? share(cores.committed, cpuIndex, cpus.length) : 0;
        const failed = drawnDown && (SERVER_KINDS.includes(r.kind) || r.kind === "footprint");
        const base = a11yMap.region(r.id);
        const summary =
          failed
            ? "down"
            : old && state
            ? {
                loaded: `${state.oldPerServer[oldIndex]} workloads, powered`,
                wayback: "empty and still powered, the way back",
                retired: "powered off and empty",
                pulled: "pulled from the rack",
              }[old]
            : online
              ? `${committed} of ${online} cores committed`
              : null;
        const fontSize = old ? Math.min(hSize, 1.4) : hSize;
        const dark = failed || old === "retired" || old === "pulled";
        const stroke = isSel
          ? "var(--accent)"
          : isActive
            ? "var(--accent)"
            : style.stroke;
        return (
          <g
            key={r.id}
            {...base}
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
            {/* The pips and cells are decoration; this says what they show.
                A description, so the region keeps the name the map lists. */}
            {summary && <desc>{summary}</desc>}
            <rect
              x={rx(r)}
              y={ry(r)}
              width={r.w}
              height={r.h}
              rx={0.8}
              fill={dark ? "#1b1e24" : isActive ? KIND_ACTIVE_FILL[r.kind] : style.fill}
              stroke={isSel ? stroke : old === "wayback" || (failed && r.kind === "footprint") ? EMBER : dark ? "#3a3f4a" : stroke}
              strokeWidth={isSel || isActive ? 0.5 : 0.25}
              strokeDasharray={old === "wayback" ? "0.9 0.6" : undefined}
              opacity={old === "pulled" ? 0.2 : undefined}
            />
            {old === "loaded" && state && (
              <g aria-hidden="true">
                <Pips cells={pipCells(r, state.oldPerServer[oldIndex])} />
              </g>
            )}
            {old === "wayback" && (
              <circle
                aria-hidden="true"
                cx={rx(r) + r.w - 1.4}
                cy={ry(r) + r.h / 2}
                r={0.65}
                fill={EMBER}
              />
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
                {r.label}
              </text>
            )}
            {showLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + (old === "loaded" ? 1.6 : r.h < 6 ? r.h / 2 + fontSize * 0.35 : 2.6)}
                textAnchor="middle"
                fill={dark ? "#8494aa" : isSel || isActive ? "var(--accent)" : style.text}
                fontSize={fontSize}
                letterSpacing={0.12}
              >
                {r.label}
              </text>
            )}
            {online > 0 && (
              <g aria-hidden="true">
                {/* A dark backing, so the cells read on a lit or unlit die. */}
                <rect
                  x={rx(r) + 0.4}
                  y={ry(r) + 3.3}
                  width={r.w - 0.8}
                  height={r.h - 3.6}
                  rx={0.4}
                  fill="#0d1420"
                />
                {coreCells(r, committed, online).map((c, i) => (
                  <rect
                    key={i}
                    x={c.x + MARGIN}
                    y={c.y + MARGIN}
                    width={c.size}
                    height={c.size}
                    fill={c.committed ? WORKLOAD : "none"}
                    stroke={c.committed ? "none" : "#56647c"}
                    strokeWidth={0.06}
                  />
                ))}
              </g>
            )}
          </g>
        );
      })}
      {state && (
        <g aria-hidden="true" pointerEvents="none">
          {/* Committed cores under each processor. */}
          {cores.online > 0 &&
            cpus.map((r, i) => (
              <text
                key={r.id}
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h + 1.8}
                textAnchor="middle"
                fill="#c3cee0"
                fontSize={1.4}
              >
                {share(cores.committed, i, cpus.length)} / {share(cores.online, i, cpus.length)}
              </text>
            ))}
          {/* Pips that have landed, those still crossing, and those down. */}
          <Pips cells={trayCells(running)} />
          {down > 0 &&
            trayCells(running + down).slice(running).map((c, i) => (
              <rect key={i} x={c.x + MARGIN} y={c.y + MARGIN} width={c.size} height={c.size} rx={0.2}
                fill="none" stroke={EMBER} strokeWidth={0.18} />
            ))}
          {running + down > 0 && (
            <text x={TRAY.x + MARGIN} y={TRAY.y + MARGIN - 0.9} fill="#c3cee0" fontSize={1.4}>
              {fault
                ? `${running} running · ${down} down`
                : `on the R9825 · ${running} workloads`}
            </text>
          )}
          {second && (
            <g>
              <rect x={SECOND.x + MARGIN} y={SECOND.y + MARGIN} width={SECOND.w} height={SECOND.h} rx={0.8}
                fill={second.up ? "#22304a" : "#1b1e24"} stroke={second.up ? "#8494aa" : EMBER}
                strokeWidth={0.3} />
              <text x={SECOND.x + SECOND.w / 2 + MARGIN} y={SECOND.y + MARGIN + SECOND.h / 2 + 0.5}
                textAnchor="middle" fill={second.up ? "#c3cee0" : EMBER} fontSize={1.5}>
                second R9825 · {second.up ? `${second.running} running` : "down"}
              </text>
            </g>
          )}
          {hop > 0 && network && (
            <Pips cells={blockCells(network.x + 0.3, network.y + network.h - 20, 5, hop, 0.95, 0.75)} />
          )}
          {/* Rack units occupied by both sides together, to the row's scale. */}
          <rect
            x={RULER.x + MARGIN}
            y={ruler(state.rackUnitsOccupied).y + MARGIN}
            width={RULER.width}
            height={ruler(state.rackUnitsOccupied).height}
            rx={0.3}
            fill="#8494aa"
          />
          <text
            x={RULER.x + RULER.width / 2 + MARGIN}
            y={RULER.floor + MARGIN + 2}
            textAnchor="middle"
            fill="#c3cee0"
            fontSize={1.4}
          >
            {state.rackUnitsOccupied}U
          </text>
        </g>
      )}
      {/* Orientation: the two sides, and the scale note. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        BEFORE — thirteen servers, 26U
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        {second
          ? "AFTER — two servers, 6U (small boxes are to the old row’s scale)"
          : "AFTER — one server, 3U (small box is to the old row’s scale)"}
      </text>
    </svg>
    </MapFrame>
  );
}

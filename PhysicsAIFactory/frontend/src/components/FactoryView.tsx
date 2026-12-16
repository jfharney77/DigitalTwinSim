import { useLevel } from "../level";
import type { FactoryMap, FactoryRegion, SimState } from "../types";
import { MapFrame, useAccessibleMap } from "@twinsim/twin-ui";
import {
  LABEL_COLOR,
  LIMITING,
  PLATE,
  STAT_COLOR,
  STOPS,
  couplings,
  gaugeRects,
  rackCells,
  rackSentence,
  rackSplit,
  statusColor,
  textWidth,
} from "./factoryCouplings";
import type { Bar, Coupling } from "./factoryCouplings";

// The factory block diagram: six coupled blocks painted by activity
// (0–100 from the engine's regionStatus), the compute block carrying a
// rack grid sized by the scenario, and connectors that show the
// couplings — compute↔fabric↔data on the work row, power/cooling feeding
// up from the facility row. The mesh is the lesson; keep it visible: each
// connector is a gauge whose track is what is needed or allowed and whose
// fill is what is delivered or used (factoryCouplings.ts holds the
// arithmetic, read from the trace).

const MARGIN = 2.5;

// Gauge bars. Thickness is fixed: the ratio is the message.
const BAR_LEN = 10;
const BAR_T = 1.5;
const GAUGE_FONT = 1.5;
const LABEL_FONT = 1.9;
const STAT_FONT = 1.8;

// At the plain reading levels the Greek letter is spelled out: a bare η
// on a tile teaches nothing to the reader who most needs the number.
function blockStat(id: string, s: SimState, level: number): string {
  switch (id) {
    case "ops":
      return s.phase;
    case "compute":
      return `${s.gpusOnline.toLocaleString()} GPUs · ${s.gpuUtilPct.toFixed(0)}%${
        s.sparesFree == null ? "" : ` · ${s.sparesFree} spare${s.sparesFree === 1 ? "" : "s"} free`
      }`;
    case "fabric":
      return level <= 2
        ? `efficiency ${s.fabricEffPct.toFixed(0)}%`
        : `η ${s.fabricEffPct.toFixed(0)}%`;
    case "data":
      return `${s.storageSupplyGbps.toFixed(0)} GB/s`;
    case "power":
      return `${s.facilityMw.toFixed(2)} / ${s.mwBudget.toFixed(2)} MW`;
    case "cooling":
      return `PUE ${s.pue.toFixed(2)}`;
    case "resilience":
      return `${s.failuresCum} failures`;
    default:
      return "";
  }
}

export function FactoryView({
  anatomy,
  state,
  racks,
  gpusPerRack = 72,
  selected,
  onSelect,
}: {
  anatomy: FactoryMap;
  state: SimState | null;
  racks: number;
  gpusPerRack?: number;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
}) {
  // The keyboard and screen-reader structure of the map (twin-ui: a11y/).
  const a11yMap = useAccessibleMap({ name: anatomy.name, regions: anatomy.regions, selected, onSelect });
  const level = useLevel();
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: FactoryRegion) => r.x + MARGIN;
  const ry = (r: FactoryRegion) => r.y + MARGIN;
  const by = Object.fromEntries(anatomy.regions.map((r) => [r.id, r]));
  const compute = by["compute"];
  const fabric = by["fabric"];
  const data = by["data"];

  // Rack grid inside the compute block, sized by the scenario. It leaves
  // room on the right for the fabric gauge and at the bottom for the stat.
  const split = rackSplit(state, racks, gpusPerRack);
  const cells = rackCells(split);
  const cols = compute ? Math.max(1, Math.ceil(Math.sqrt(racks * (compute.w / compute.h)))) : 1;
  const rows = Math.max(1, Math.ceil(racks / cols));
  const cw = compute ? (compute.w - 6) / cols : 4;
  const ch = compute ? (compute.h - 10.5) / rows : 4;
  const rackW = Math.max(cw * 0.8, 0.8);
  const rackH = Math.max(ch * 0.8, 0.8);
  const util = state ? state.gpuUtilPct / 100 : 0;

  // Where each gauge is drawn. The work-row gauges bridge the gap between two
  // blocks at the row's mid-height; the facility gauges lie in the strip
  // between the facility row and the work row above it.
  const gauges: { c: Coupling; bar: Bar; stub: [number, number, number, number]; labelX: number; labelY: number; plate: boolean }[] = [];
  if (state && compute && fabric && data) {
    const [cData, cFabric, cPower, cCooling] = couplings(state, level);
    const midY = ry(compute) + compute.h / 2;
    const bridge = (c: Coupling, leftEdge: number, rightEdge: number, from: "left" | "right") => {
      const gx = (leftEdge + rightEdge) / 2;
      const bar: Bar = { x: gx - BAR_LEN / 2, y: midY - BAR_T / 2, length: BAR_LEN, thickness: BAR_T, from };
      gauges.push({ c, bar, stub: [leftEdge, midY, rightEdge, midY], labelX: bar.x, labelY: midY + BAR_T / 2 + 2.6, plate: true });
    };
    bridge(cFabric, rx(compute) + compute.w, rx(fabric), "left");
    bridge(cData, rx(fabric) + fabric.w, rx(data), "right");
    const under = (c: Coupling, r: FactoryRegion | undefined) => {
      if (!r) return;
      const top = ry(compute) + compute.h;
      const midGap = (top + ry(r)) / 2;
      const bar: Bar = { x: rx(r) + 1, y: midGap - BAR_T / 2, length: BAR_LEN, thickness: BAR_T, from: "left" };
      const sx = bar.x + BAR_LEN / 2;
      gauges.push({ c, bar, stub: [sx, ry(r), sx, top], labelX: bar.x + BAR_LEN + 1.2, labelY: midGap + GAUGE_FONT * 0.35, plate: false });
    };
    under(cPower, by["power"]);
    under(cCooling, by["cooling"]);
  }

  return (
    <>
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={`0 0 ${W} ${H + 13}`}
      aria-label={`${anatomy.name} block diagram`}
      onClick={() => onSelect?.(null)}
    >
      <rect
        x={0.5} y={0.5} width={W - 1} height={H - 1} rx={1.5}
        fill="#0d1420" stroke="#1f2935" strokeWidth={0.6}
      />
      {anatomy.regions.map((r) => {
        const status = state?.regionStatus[r.id] ?? 0;
        const isSel = r.id === selected;
        const limiting = state?.limitingRegions?.includes(r.id) ?? false;
        const fill = limiting ? LIMITING : statusColor(status);
        return (
          <g
            key={r.id}
            {...a11yMap.region(r.id)}
            className="an-region"
            onClick={(e) => {
              e.stopPropagation();
              onSelect?.(isSel ? null : r.id);
            }}
          >
            <rect
              x={rx(r)} y={ry(r)} width={r.w} height={r.h} rx={0.8}
              fill={fill}
              stroke={isSel ? "var(--accent)" : "#0d1420"}
              strokeWidth={isSel ? 0.6 : 0.3}
            />
            <rect
              className="factory-plate"
              x={rx(r) + 0.7} y={ry(r) + 1.2}
              width={Math.min(r.w - 1.4, textWidth(r.label, LABEL_FONT, 0.1) + 1.4)}
              height={2.6} rx={0.4} fill={PLATE}
            />
            <text
              x={rx(r) + 1.4}
              y={ry(r) + 3.0}
              fill={LABEL_COLOR}
              fontSize={LABEL_FONT}
              fontWeight={600}
              letterSpacing={0.1}
            >
              {r.label}
            </text>
            {state && (() => {
              const stat = `${limiting ? "LIMITING · " : ""}${blockStat(r.id, state, level)}`;
              const w = Math.min(r.w - 1.4, textWidth(stat, STAT_FONT) + 1.4);
              return (
                <>
                  <rect
                    className="factory-plate"
                    x={rx(r) + r.w - 0.7 - w} y={ry(r) + r.h - 3.5}
                    width={w} height={2.6} rx={0.4} fill={PLATE}
                  />
                  <text
                    x={rx(r) + r.w - 1.4}
                    y={ry(r) + r.h - 1.6}
                    textAnchor="end"
                    fill={STAT_COLOR}
                    fontSize={STAT_FONT}
                    fontWeight={700}
                  >
                    {stat}
                  </text>
                </>
              );
            })()}
          </g>
        );
      })}

      {/* Rack grid inside compute: installed racks light up as the install
          phase progresses and take the utilization tint; racks whose GPUs
          are offline are outlined with a diagonal, at the end of the run. */}
      {compute && (
        <g className="factory-racks" role="img" aria-label={rackSentence(split)}>
          {cells.map((kind, i) => {
            const x = rx(compute) + 1.5 + (i % cols) * cw + cw * 0.1;
            const y = ry(compute) + 6 + Math.floor(i / cols) * ch + ch * 0.1;
            return (
              <g key={i} className={`rack rack-${kind}`}>
                <rect
                  x={x} y={y} width={rackW} height={rackH} rx={0.3}
                  fill={kind === "lit" ? statusColor(30 + 70 * util) : undefined}
                />
                {kind === "down" && (
                  <line x1={x} y1={y + rackH} x2={x + rackW} y2={y} />
                )}
              </g>
            );
          })}
        </g>
      )}

      {/* Coupling gauges, drawn over the block edges they join. */}
      <defs>
        <pattern id="cg-hatch" width={0.8} height={0.8} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <rect className="cg-hatch-bg" width={0.8} height={0.8} />
          <line className="cg-hatch-line" x1={0} y1={0} x2={0} y2={0.8} />
        </pattern>
      </defs>
      {gauges.map(({ c, bar, stub, labelX, labelY, plate }) => {
        const g = gaugeRects(c, bar);
        const w = textWidth(c.label, GAUGE_FONT);
        return (
          <g
            key={c.id}
            className={`cg-gauge cg-${c.id}${c.active ? "" : " cg-inactive"}${level === 1 ? " cg-l1" : ""}`}
            role="img"
            aria-label={c.aria}
            data-f={c.f.toFixed(4)}
          >
            <line className="cg-stub" x1={stub[0]} y1={stub[1]} x2={stub[2]} y2={stub[3]} />
            <rect
              className="cg-plate"
              x={g.track.x - 0.5} y={g.track.y - 0.5}
              width={g.track.width + 1} height={g.track.height + 1} rx={0.5}
            />
            <rect className="cg-track" {...g.track} rx={0.3} />
            {c.starved && <rect className="cg-short" {...g.rest} fill="url(#cg-hatch)" />}
            <rect className="cg-fill" {...g.fill} rx={0.3} />
            <rect
              className={`cg-cap${c.atWall ? " cg-alarm" : ""}`}
              x={g.capX - 0.2} y={g.track.y - 0.5} width={0.4} height={g.track.height + 1}
            />
            {plate && (
              <rect
                className="cg-label-plate factory-plate"
                x={labelX - 0.6} y={labelY - GAUGE_FONT - 0.3}
                width={w + 1.2} height={GAUGE_FONT + 1.1} rx={0.4} fill={PLATE}
              />
            )}
            <text className="cg-label" x={labelX} y={labelY} fontSize={GAUGE_FONT} fontWeight={600}>
              {c.label}
            </text>
          </g>
        );
      })}

      {/* Legend: what the paint means. */}
      <defs>
        <linearGradient id="factory-ramp" x1="0" x2="1" y1="0" y2="0">
          {STOPS.map(([f, c]) => (
            <stop key={f} offset={f} stopColor={c} />
          ))}
        </linearGradient>
      </defs>
      <g className="factory-legend">
        <text x={MARGIN} y={H + 3.6} fill="#8fa1b8" fontSize={1.7}>idle</text>
        <rect x={MARGIN + 4} y={H + 2.2} width={22} height={1.8} rx={0.4} fill="url(#factory-ramp)" />
        <text x={MARGIN + 27} y={H + 3.6} fill="#8fa1b8" fontSize={1.7}>busy</text>
        <rect x={MARGIN + 36} y={H + 2.2} width={3} height={1.8} rx={0.4} fill={LIMITING} />
        <text x={MARGIN + 40} y={H + 3.6} fill="#8fa1b8" fontSize={1.7}>
          red: this block is holding the factory back right now
        </text>
      </g>
      <text x={MARGIN} y={H + 7.4} fill="#8fa1b8" fontSize={1.7}>
        bars between blocks: bright is delivered or used, hatched is short · outlined racks are down
      </text>
      <text x={MARGIN} y={H + 11} fill="#8fa1b8" fontSize={1.7}>
        blocks painted by how busy they are · compute shows {racks} rack{racks === 1 ? "" : "s"} · click a block for its story
      </text>
    </svg>
    </MapFrame>
    {/* The text form of the drawing: the same records the gauges are drawn
        from, for a reader who cannot see the bars or is on a small screen. */}
    {state && (
      <p className="mini factory-readout">
        {rackSentence(split)}{" "}
        {gauges.map(({ c }) => `${c.id}: ${c.label}`).join("; ")}
        {gauges.length > 0 ? "." : ""}
      </p>
    )}
    </>
  );
}

import type { MapRegion, DataMap, SimState } from "../types";
import { MapFrame, useAccessibleMap } from "@twinsim/twin-ui";
import { pipeLayout } from "../pipeLayout";
import type { PipeScale } from "../pipeLayout";
import { forecastReadout } from "../forecastRange";

// Label ink: black or white, whichever contrasts more with the fill under it.
// One of the two always reaches 4.58:1 on any opaque colour, so a label stays
// readable at every point of the activity ramp (DCI-035).
function inkFor(fill: string): string {
  if (!/^#[0-9a-f]{6}$/i.test(fill)) return "#ffffff";
  const lin = (i: number) => {
    const c = parseInt(fill.slice(i, i + 2), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  const l = 0.2126 * lin(1) + 0.7152 * lin(3) + 0.0722 * lin(5);
  return (l + 0.05) / 0.05 >= 1.05 / (l + 0.05) ? "#000000" : "#ffffff";
}

// The product architecture diagram, painted by LOAD (0–100%+) rather
// than temperature: blue idle → green working → yellow busy → red
// saturated; loads past 100% (over-demand) clip into deep red.

const MARGIN = 2.5;
// Room above the pipeline row for the crown and its caption (DCI-081).
const TOP = 2;
// Rows below the pipeline row sit this much lower than the anatomy puts them,
// so the two caption lines under the pipe have room.
const DROP = 2;

// The pipe's own colours. Labels on them take inkFor() ink.
const PIPE_WALL = "#243245";
const PIPE_EDGE = "#4a5d76";
const FLOW = "#7fbf5a";
const PILE = "#f0b84a";
const CROWN = "#f2c14e";
const NOTE = "#cfd8e3";
// The forecast block's own readout (DCI-085): a dark plate so its ink does
// not depend on the block's load colour.
const PLATE = "#0d1420";
const RANGE = "#f0b84a";
const HEADLINE = "#ffffff";

const STOPS: [number, string][] = [
  [0.0, "#2c4fd8"],
  [0.35, "#2596be"],
  [0.6, "#7fbf5a"],
  [0.8, "#e8c33d"],
  [0.92, "#e07b28"],
  [1.0, "#c8281e"],
];

function lerpColor(a: string, b: string, f: number): string {
  const pa = [1, 3, 5].map((i) => parseInt(a.slice(i, i + 2), 16));
  const pb = [1, 3, 5].map((i) => parseInt(b.slice(i, i + 2), 16));
  const c = pa.map((v, i) => Math.round(v + (pb[i] - v) * f));
  return `#${c.map((v) => v.toString(16).padStart(2, "0")).join("")}`;
}

export function loadColor(pct: number): string {
  const f = Math.max(0, Math.min(1, pct / 100));
  for (let i = 1; i < STOPS.length; i++) {
    if (f <= STOPS[i][0]) {
      const [f0, c0] = STOPS[i - 1];
      const [f1, c1] = STOPS[i];
      return lerpColor(c0, c1, (f - f0) / (f1 - f0));
    }
  }
  return STOPS[STOPS.length - 1][1];
}

export function DataView({
  anatomy,
  state,
  selected,
  onSelect,
  pipe,
}: {
  anatomy: DataMap;
  state: SimState | null;
  // The pipeline row's scale (from the whole trace) and this frame's arrival
  // rate. Absent on the console product, which draws no pipe.
  pipe?: { scale: PipeScale; arrivalTbh: number } | null;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
}) {
  // The keyboard and screen-reader structure of the map (twin-ui: a11y/).
  const a11yMap = useAccessibleMap({ name: anatomy.name, regions: anatomy.regions, selected, onSelect });
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN + DROP;
  const rx = (r: MapRegion) => r.x + MARGIN;
  const pipeFloor = (() => {
    const src = anatomy.regions.find((r) => r.id === "sources");
    return src ? src.y + src.h : Infinity;
  })();
  const ry = (r: MapRegion) => r.y + MARGIN + (r.y >= pipeFloor ? DROP : 0);
  // DCI-081: the pipeline row as a pipe. Everything drawn for it comes from
  // the pure helper, so the geometry is tested without a DOM.
  const geom = pipeLayout(anatomy, pipe ? state : null, pipe?.scale ?? { maxRate: 0, pileRef: 0 }, pipe?.arrivalTbh);
  const regionById = (id: string) => anatomy.regions.find((r) => r.id === id);
  const crownAt = geom.crown ? regionById(geom.crown.regionId) : undefined;
  const slowAt = geom.slowest ? regionById(geom.slowest.regionId) : undefined;
  // DCI-085: the console's forecast block carries the range the engine
  // reports. Absent on the pipeline product, whose map has no such block.
  const forecastAt = state ? regionById("forecast") : undefined;
  const forecast = forecastAt && state ? forecastReadout(state) : null;
  const rowFirst = regionById("sources");
  const rowLast = regionById("gpus");

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={`0 ${-TOP} ${W} ${H + 10 + TOP}`}
      aria-label={`${anatomy.name} load map`}
      onClick={() => onSelect?.(null)}
    >
      <rect
        x={0.5} y={0.5 - TOP} width={W - 1} height={H - 1 + TOP} rx={1.5}
        fill="#0d1420" stroke="#1f2935" strokeWidth={0.6}
      />
      {anatomy.regions.map((r) => {
        const load = state?.regionLoad[r.id] ?? 0;
        const isSel = r.id === selected;
        const over = load > 100;
        const fill = loadColor(load);
        const ink = inkFor(fill);
        // Size the label from the text actually drawn: a saturated block
        // appends " — SATURATED", and sizing from the bare label let that
        // suffix run past the block edge. When the long form cannot fit,
        // the bare label stays and the saturation note moves to the
        // block's bottom line.
        const fit = (t: string) =>
          Math.min(1.9, r.h * 0.42, (r.w - 1.4) / ((t.length || 1) * 0.62));
        const longLabel = `${r.label} — SATURATED`;
        const inlineSat = over && fit(longLabel) >= 0.95;
        const labelText = inlineSat ? longLabel : r.label;
        const hSize = fit(labelText);
        const showLabel = !!r.label && r.h > 3.0 && hSize >= 0.95;
        // A pile for the next stage leans into this block's right edge; the
        // bottom-line note keeps clear of it.
        const lean = geom.piles.find((p) => p.x > r.x && p.x < r.x + r.w && p.x + p.w > r.x + r.w);
        const spill = lean ? r.x + r.w - lean.x : 0;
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
              stroke={isSel ? "var(--accent)" : over ? "#ffffff" : "#0d1420"}
              strokeWidth={isSel ? 0.6 : over ? 0.5 : 0.3}
              strokeDasharray={over ? "1.2 0.8" : undefined}
            />
            {showLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + (r.h < 6 ? r.h / 2 + hSize * 0.35 : 2.4)}
                textAnchor="middle"
                fill={ink}
                fontSize={Math.max(hSize, 0.95)}
                fontWeight={600}
                letterSpacing={0.1}
              >
                {labelText}
              </text>
            )}
            {over && !inlineSat && r.h >= 7 && (
              <text
                x={rx(r) + (r.w - spill) / 2}
                y={ry(r) + r.h - 1.6}
                textAnchor="middle"
                fill={ink}
                fontSize={Math.min(1.5, (r.w - spill - 1.4) / (9 * 0.62))}
                fontWeight={700}
              >
                SATURATED
              </text>
            )}
            {r.w >= 20 && r.h >= 7 && state && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h - 1.6}
                textAnchor="middle"
                fill={ink}
                fontSize={1.7}
                fontWeight={700}
              >
                {load.toFixed(0)}%
              </text>
            )}
          </g>
        );
      })}
      {geom.crown && (
        <g className="pipe" pointerEvents="none">
          {geom.connectors.map((c) => (
            <g key={c.from} className="pipe-connector" data-from={c.from} data-rate={c.rateTbh}>
              <rect
                x={c.x + MARGIN - 0.15} y={c.y + MARGIN} width={c.w + 0.3} height={c.thick}
                fill={PIPE_WALL} stroke={PIPE_EDGE} strokeWidth={0.15}
              />
              {c.flowThick > 0 && (
                <rect
                  className="pipe-flow"
                  x={c.x + MARGIN - 0.15}
                  y={c.y + MARGIN + (c.thick - c.flowThick) / 2 + 0.2}
                  width={c.w + 0.3}
                  height={Math.max(0.3, c.flowThick - 0.4)}
                  fill={FLOW}
                />
              )}
            </g>
          ))}
          {geom.piles.map((p) => {
            // A stack of blocks from the floor up; the bottom of the stack
            // is an opaque plate that carries the number.
            const PLATE = 2.0;
            const BRICK = 1.3;
            const x = p.x + MARGIN;
            const floor = p.y + p.h + MARGIN;
            const inside = p.h >= PLATE + 0.6;
            const bricksFrom = inside ? floor - PLATE : floor;
            const bricksH = inside ? p.h - PLATE : p.h;
            const n = Math.max(1, Math.ceil(bricksH / BRICK));
            const plateY = inside ? floor - PLATE : floor - p.h - PLATE - 0.2;
            return (
              <g key={p.stage} className="pipe-pile" data-stage={p.stage} data-tb={p.tb}>
                {Array.from({ length: n }, (_, i) => {
                  const top = Math.max(bricksFrom - bricksH, bricksFrom - (i + 1) * BRICK);
                  const bottom = bricksFrom - i * BRICK;
                  return (
                    <rect
                      key={i}
                      x={x + 0.15} y={top + 0.1} width={p.w - 0.3}
                      height={Math.max(0.2, bottom - top - 0.2)}
                      rx={0.3}
                      fill={PILE} fillOpacity={0.82} stroke="#0d1420" strokeWidth={0.12}
                    />
                  );
                })}
                <rect
                  x={x + 0.15} y={plateY + 0.1} width={p.w - 0.3} height={PLATE - 0.2} rx={0.3}
                  fill={PILE} stroke="#0d1420" strokeWidth={0.12}
                />
                <text
                  x={x + p.w / 2} y={plateY + PLATE / 2 + 0.45}
                  textAnchor="middle" fill={inkFor(PILE)}
                  fontSize={Math.min(1.3, (p.w - 0.6) / (p.label.length * 0.62))}
                  fontWeight={700}
                >
                  {p.label}
                </text>
              </g>
            );
          })}
          {slowAt && geom.slowest && (
            <g className="pipe-slowest" data-region={geom.slowest.regionId}>
              <rect
                x={rx(slowAt) - 0.55} y={ry(slowAt) - 0.55}
                width={slowAt.w + 1.1} height={slowAt.h + 1.1} rx={1.1}
                fill="none" stroke={NOTE} strokeWidth={0.35}
                strokeDasharray="0.01 0.9" strokeLinecap="round"
              />
              <text
                x={rx(slowAt) + slowAt.w / 2} y={ry(slowAt) + slowAt.h + 2.2}
                textAnchor="middle" fill={NOTE} fontSize={1.3} letterSpacing={0.05}
              >
                {geom.slowest.caption}
              </text>
            </g>
          )}
          {crownAt && (
            <g className="pipe-crown" data-region={geom.crown.regionId}>
              <path
                transform={`translate(${rx(crownAt) + crownAt.w / 2} ${ry(crownAt) - 2.25})`}
                d="M-1.4 0 L-1.4 -1.5 L-0.7 -0.65 L0 -1.7 L0.7 -0.65 L1.4 -1.5 L1.4 0 Z"
                fill={CROWN} stroke="#0d1420" strokeWidth={0.1} strokeLinejoin="round"
              />
              <text
                x={Math.max(rx(crownAt) + crownAt.w / 2, 9)} y={ry(crownAt) - 0.65}
                textAnchor="middle" fill={NOTE} fontSize={1.3} letterSpacing={0.05}
              >
                {geom.crown.caption}
              </text>
            </g>
          )}
          {rowFirst && rowLast && (
            <text
              className="pipe-caption"
              x={(rx(rowFirst) + rx(rowLast) + rowLast.w) / 2}
              y={ry(rowFirst) + rowFirst.h + 4.7}
              textAnchor="middle" fill={NOTE} fontSize={1.6} fontWeight={600} letterSpacing={0.05}
            >
              {geom.caption}
            </text>
          )}
        </g>
      )}
      {forecastAt && forecast && (() => {
        const px = rx(forecastAt) + 1;
        const py = ry(forecastAt) + 3.4;
        const pw = forecastAt.w - 2;
        const bx = px + 1;
        const bw = pw - 2;
        const by = py + 2.35;
        return (
          <g className="map-forecast" data-status={forecast.status} pointerEvents="none">
            <rect x={px} y={py} width={pw} height={5.3} rx={0.5} fill={PLATE} />
            <text
              className="map-forecast-range"
              x={px + pw / 2} y={py + 1.65}
              textAnchor="middle" fill={NOTE} fontSize={1.3} fontWeight={600}
            >
              {forecast.compact}
            </text>
            <rect x={bx} y={by} width={bw} height={0.7} rx={0.35} fill={PIPE_EDGE} />
            {forecast.hasRange && (
              <rect
                className="map-forecast-band"
                x={bx + forecast.lowFrac * bw} y={by}
                width={Math.max(0.4, (forecast.highFrac - forecast.lowFrac) * bw)} height={0.7}
                fill={RANGE}
              />
            )}
            {forecast.finite && (
              <rect
                className="map-forecast-head"
                x={bx + forecast.headFrac * bw - 0.2} y={by - 0.4}
                width={0.4} height={1.5} fill={HEADLINE}
              />
            )}
            <text
              x={px + pw / 2} y={py + 4.75}
              textAnchor="middle" fill={NOTE} fontSize={1.15} letterSpacing={0.05}
            >
              {forecast.compactStatus}
            </text>
          </g>
        );
      })()}
      <g>
        {Array.from({ length: 30 }, (_, i) => (
          <rect
            key={i}
            x={MARGIN + i * 2}
            y={H + 1.2}
            width={2}
            height={2.2}
            fill={loadColor(((i + 0.5) / 30) * 100)}
          />
        ))}
        <text x={MARGIN} y={H + 6.6} fill="#8494aa" fontSize={1.7}>
          idle
        </text>
        <text x={MARGIN + 62} y={H + 6.6} fill="#8494aa" fontSize={1.7}>
          saturated
        </text>
        <text x={W - MARGIN} y={H + 6.6} textAnchor="end" fill="#8494aa" fontSize={1.7}>
          colored by load / fill · click a block
        </text>
      </g>
    </svg>
    </MapFrame>
  );
}

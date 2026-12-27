import type { MapRegion, FleetMap, SimState } from "../types";
import { MapFrame, useAccessibleMap } from "@twinsim/twin-ui";
import { ORDER_CAPTION, exposureText, nodeTiles, perTileLabel, tileGrid } from "../nodeTiles";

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

// Status blocks carry lit/health (100 = on or healthy), not load: the
// engine reports the control plane, pipeline, catalog and WAN as on/off
// (the manual control plane as dim), sites as the share deployed, and
// nodes as the share healthy. Painting those on the load ramp showed a
// healthy estate as "saturated" red, so they get their own scale: dark
// when off, green when lit; nodes go amber → red as they fail.
const STATUS_KINDS = new Set(["controlplane", "pipeline", "catalog", "wan", "site", "node"]);
const DIM = "#2b3a4f";
const LIT = "#7fbf5a";

function statusColor(kind: string, pct: number): string {
  const f = Math.max(0, Math.min(1, pct / 100));
  if (kind === "node") {
    if (f >= 0.999) return LIT;
    return f >= 0.75 ? lerpColor("#c8281e", "#e8c33d", (f - 0.75) / 0.25) : "#c8281e";
  }
  return lerpColor(DIM, LIT, f);
}

// DCI-066: the Nodes band is one tile per node (bucketed above 48), drawn from
// nodeTiles.ts. The band itself turns into a dark frame so the tiles carry the
// health colour. Fixed colours rather than var(--accent): that token is amber
// on the diagram and blue in the page chrome, and the drift dot is amber.
const BAND = "#16202e";
const FAILED = "#c8281e";
const WAVE = "#4aa8ff";
const DRIFT = "#e8c33d";
const EXPOSED = "#ff6b5e";
const BG = "#0d1420";
const MUTED = "#8494aa";

function NodeBand({ r, x, y, state, selected }: {
  r: MapRegion; x: number; y: number; state: SimState | null; selected: boolean;
}) {
  const ink = inkFor(BAND);
  const model = state ? nodeTiles(state) : null;
  const box = { x: x + 1, y: y + 3.2, w: r.w - 2, h: r.h - 4 };
  const grid = model ? tileGrid(model.tiles.length, box) : [];
  const healthyPct = state ? (100 * state.nodesHealthy) / Math.max(state.nodesTotal, 1) : 0;
  return (
    <>
      <rect
        x={x} y={y} width={r.w} height={r.h} rx={0.8}
        fill={BAND}
        stroke={selected ? "var(--accent)" : "#2b3a4f"}
        strokeWidth={selected ? 0.6 : 0.3}
      />
      <text x={x + 1.2} y={y + 2.3} fill={ink} fontSize={1.9} fontWeight={600} letterSpacing={0.1}>
        {r.label}
      </text>
      {state && (
        <text x={x + r.w - 1.2} y={y + 2.3} textAnchor="end" fill={ink} fontSize={1.7} fontWeight={700}>
          {`${state.nodesHealthy} of ${state.nodesTotal} up · ${healthyPct.toFixed(0)}% healthy`}
        </text>
      )}
      <g
        className="node-tiles"
        data-tiles={model?.tiles.length ?? 0}
        data-failed={model?.failed ?? 0}
        data-striped={model?.striped ?? 0}
        data-dotted={model?.dotted ?? 0}
        data-per-tile={model?.perTile ?? 1}
      >
        {model?.tiles.map((t, i) => {
          const g = grid[i];
          const fill = t.healthy ? LIT : FAILED;
          const dot = Math.min(0.55, g.h * 0.2, g.w * 0.2);
          const more = t.driftOverflow > 0 ? `+${t.driftOverflow}` : "";
          const moreSize = Math.min(1.4, g.h * 0.45, (g.w - 2 * dot - 1.0) / (more.length * 0.62 || 1));
          const moreFits = !!more && moreSize >= 1.0;
          return (
            <g key={i} className={`node-tile${t.healthy ? "" : " failed"}`}>
              <rect x={g.x} y={g.y} width={g.w} height={g.h} rx={0.3} fill={fill} />
              {!t.healthy && !moreFits && (
                <line
                  x1={g.x + 0.3} y1={g.y + g.h - 0.3} x2={g.x + g.w - 0.3} y2={g.y + 0.3}
                  stroke={BG} strokeWidth={0.3} strokeLinecap="round"
                />
              )}
              {t.onNewRelease && (
                <rect className="node-wave" x={g.x} y={g.y} width={g.w} height={g.h * 0.25} rx={0.3} fill={WAVE} />
              )}
              {t.updating && (
                <rect
                  className="node-updating"
                  x={g.x - 0.1} y={g.y - 0.1} width={g.w + 0.2} height={g.h + 0.2} rx={0.4}
                  fill="none" stroke={WAVE} strokeWidth={0.4} strokeDasharray="0.8 0.5"
                />
              )}
              {t.drifted && (
                <circle
                  className="node-drift"
                  cx={g.x + g.w - dot - 0.3} cy={g.y + g.h - dot - 0.3} r={dot}
                  fill={DRIFT} stroke={BG} strokeWidth={0.2}
                />
              )}
              {moreFits && (
                <text
                  className="node-drift-more"
                  x={g.x + g.w - 2 * dot - 0.7} y={g.y + g.h - 0.45}
                  textAnchor="end" fill={inkFor(fill)} fontSize={moreSize} fontWeight={700}
                >
                  {more}
                </text>
              )}
            </g>
          );
        })}
      </g>
    </>
  );
}

// What sits around the Nodes band, outside its tiles and outside its click
// target: the exposure bracket in the gap above, the ordering caption below.
function NodeBandNotes({ r, x, y, state }: { r: MapRegion; x: number; y: number; state: SimState | null }) {
  const model = state ? nodeTiles(state) : null;
  const last = model && model.tiles.length > 0 ? model.tiles[model.tiles.length - 1] : null;
  // The "+k" that did not fit inside the last tile is written under the band.
  const grid = model ? tileGrid(model.tiles.length, { x: 0, y: 0, w: r.w - 2, h: r.h - 4 }) : [];
  const lastW = grid.length > 0 ? grid[0].w : 0;
  const lastH = grid.length > 0 ? grid[0].h : 0;
  const dot = Math.min(0.55, lastH * 0.2, lastW * 0.2);
  const more = last && last.driftOverflow > 0 ? `+${last.driftOverflow}` : "";
  const moreOutside = !!more && Math.min(1.4, lastH * 0.45, (lastW - 2 * dot - 1.0) / (more.length * 0.62)) < 1.0;
  const label = model?.exposure
    ? exposureText(model.exposure.days, model.exposure.exposedSites, model.exposure.sites)
    : "";
  const yTop = y - 1.75;
  const half = label.length * 0.43 + 1;
  const mid = x + r.w / 2;
  return (
    <g pointerEvents="none">
      {model?.exposure && (
        <g className="node-exposure">
          <path
            d={`M ${x + 0.2} ${y - 0.5} V ${yTop} H ${mid - half} M ${mid + half} ${yTop} H ${x + r.w - 0.2} V ${y - 0.5}`}
            fill="none" stroke={EXPOSED} strokeWidth={0.35} strokeLinecap="round" strokeLinejoin="round"
          />
          <text x={mid} y={yTop + 0.55} textAnchor="middle" fill={EXPOSED} fontSize={1.6} fontWeight={700}>
            {label}
          </text>
        </g>
      )}
      <text className="node-caption" x={x + 0.2} y={y + r.h + 2} fill={MUTED} fontSize={1.7}>
        {ORDER_CAPTION}
      </text>
      {moreOutside && (
        <text className="node-drift-more" x={x + r.w - 0.2} y={y + r.h + 2} textAnchor="end" fill={DRIFT} fontSize={1.7} fontWeight={700}>
          {`${more} more drifted`}
        </text>
      )}
    </g>
  );
}

// The legend line for the Nodes band: one swatch per mark, then the bucket size.
function NodeLegend({ x, y, perTile }: { x: number; y: number; perTile: number }) {
  const w = 2.6;
  const h = 2;
  const items: { key: string; label: string }[] = [
    { key: "healthy", label: "healthy" },
    { key: "failed", label: "failed" },
    { key: "wave", label: "on the new release" },
    { key: "updating", label: "being updated" },
    { key: "drift", label: "drifted" },
  ];
  let at = x;
  const placed = items.map((it) => {
    const here = at;
    at += w + 0.8 + it.label.length * 0.8 + 2.4;
    return { ...it, x: here };
  });
  return (
    <g className="node-legend">
      {placed.map((it) => (
        <g key={it.key}>
          <rect
            x={it.x} y={y} width={w} height={h} rx={0.3}
            fill={it.key === "failed" ? FAILED : LIT}
          />
          {it.key === "failed" && (
            <line x1={it.x + 0.3} y1={y + h - 0.3} x2={it.x + w - 0.3} y2={y + 0.3} stroke={BG} strokeWidth={0.3} strokeLinecap="round" />
          )}
          {it.key === "wave" && <rect x={it.x} y={y} width={w} height={h * 0.25} rx={0.3} fill={WAVE} />}
          {it.key === "updating" && (
            <rect x={it.x - 0.1} y={y - 0.1} width={w + 0.2} height={h + 0.2} rx={0.4} fill="none" stroke={WAVE} strokeWidth={0.4} strokeDasharray="0.8 0.5" />
          )}
          {it.key === "drift" && (
            <circle cx={it.x + w - 0.7} cy={y + h - 0.7} r={0.4} fill={DRIFT} stroke={BG} strokeWidth={0.2} />
          )}
          <text x={it.x + w + 0.8} y={y + 1.55} fill={MUTED} fontSize={1.7}>{it.label}</text>
        </g>
      ))}
      <text className="node-per-tile" x={at} y={y + 1.55} fill={MUTED} fontSize={1.7}>{perTileLabel(perTile)}</text>
    </g>
  );
}

function nodeBandSummary(state: SimState | null): string {
  if (!state) return "";
  const m = nodeTiles(state);
  const parts = [
    `${state.nodesHealthy} of ${state.nodesTotal} nodes healthy`,
    `${state.versionCurrentPct.toFixed(0)}% on the new release`,
    `${state.driftCount} drifted`,
  ];
  if (state.updating) parts.push("an update is in progress");
  if (m.exposure) {
    parts.push(exposureText(m.exposure.days, m.exposure.exposedSites, m.exposure.sites));
  }
  return parts.join(", ");
}

export function FleetView({
  anatomy,
  state,
  selected,
  onSelect,
}: {
  anatomy: FleetMap;
  state: SimState | null;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
}) {
  // The keyboard and screen-reader structure of the map (twin-ui: a11y/).
  const a11yMap = useAccessibleMap({ name: anatomy.name, regions: anatomy.regions, selected, onSelect });
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: MapRegion) => r.x + MARGIN;
  const ry = (r: MapRegion) => r.y + MARGIN;

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={`0 0 ${W} ${H + 14}`}
      aria-label={`${anatomy.name} load map`}
      onClick={() => onSelect?.(null)}
    >
      <rect
        x={0.5} y={0.5} width={W - 1} height={H - 1} rx={1.5}
        fill="#0d1420" stroke="#1f2935" strokeWidth={0.6}
      />
      {anatomy.regions.map((r) => {
        const load = state?.regionLoad[r.id] ?? 0;
        const isSel = r.id === selected;
        const over = !STATUS_KINDS.has(r.kind) && load > 100;
        const status = STATUS_KINDS.has(r.kind);
        const fill = status ? statusColor(r.kind, load) : loadColor(load);
        const ink = inkFor(fill);
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.42, (r.w - 1.4) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.0 && hSize >= 0.95;
        if (r.id === "nodes") {
          const props = a11yMap.region(r.id);
          const summary = nodeBandSummary(state);
          return (
            <g
              key={r.id}
              {...props}
              aria-label={summary ? `${props["aria-label"]}. ${summary}` : props["aria-label"]}
              className="an-region"
              onClick={(e) => {
                e.stopPropagation();
                onSelect?.(isSel ? null : r.id);
              }}
            >
              <NodeBand r={r} x={rx(r)} y={ry(r)} state={state} selected={isSel} />
            </g>
          );
        }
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
                {over ? `${r.label} — SATURATED` : r.label}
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
                {status ? `${load.toFixed(0)}% ${r.kind === "node" ? "healthy" : r.kind === "site" ? "deployed" : "lit"}` : `${load.toFixed(0)}%`}
              </text>
            )}
          </g>
        );
      })}
      {anatomy.regions.filter((r) => r.id === "nodes").map((r) => (
        <NodeBandNotes key={r.id} r={r} x={rx(r)} y={ry(r)} state={state} />
      ))}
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
        <text x={W - MARGIN} y={H + 9.4} textAnchor="end" fill="#8494aa" fontSize={1.7}>
          load blocks on the ramp · status blocks: green lit / healthy, dark off · click a block
        </text>
        <NodeLegend x={MARGIN} y={H + 10.6} perTile={state ? nodeTiles(state).perTile : 1} />
      </g>
    </svg>
    </MapFrame>
  );
}

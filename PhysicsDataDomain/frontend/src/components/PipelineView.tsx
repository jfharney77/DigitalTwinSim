import { useMemo } from "react";
import { MapFrame, useAccessibleMap } from "@twinsim/twin-ui";
import { fmtFactor, streamBands } from "../streamBands";
import type { Band } from "../streamBands";
import type { PipelineMap, SimState } from "../types";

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

// The dedupe data path, drawn from backend region data and painted by the
// engine's regionLoad (0..1). Left → right is the direction of data, and the
// arrows are today's ledger (DCI-051): one band whose width is today's bytes,
// narrowing at DD Boost (duplicates matched) and again at the chunker (local
// compression), with the old versions peeling off inside the store and the
// cleaner's reclaimed bytes leaving it. On a quiet estate the stream nearly
// vanishes past Boost, which is the product's whole pitch; on an encrypted
// day it never narrows.

const BAND_GREY = "#3c4b5d";
const BAND_AMBER = "#c98f2c";
const LABEL = "#8fa1b6";
const WARN = "#e6b450";

function loadColor(load: number): string {
  // 0 = dark idle panel, 1 = hot amber.
  if (load <= 0) return "#141c2a";
  const stops: [number, string][] = [
    [0.15, "#1a2c44"],
    [0.35, "#1f4d6e"],
    [0.6, "#2596be"],
    [0.85, "#c98f2c"],
    [1.01, "#c8501e"],
  ];
  for (const [max, c] of stops) if (load <= max) return c;
  return "#c8501e";
}

// Monospace glyphs advance ~0.6 em. Wrap a label onto word lines that fit
// the box, shrinking the font only if one word alone is wider than the box.
function fitLabel(label: string, boxW: number): { lines: string[]; size: number } {
  const room = boxW - 1.2;
  const words = label.split(/\s+/);
  const longest = Math.max(...words.map((w) => w.length));
  const size = Math.min(2.1, room / (longest * 0.6));
  const perLine = Math.max(1, Math.floor(room / (size * 0.6)));
  const lines: string[] = [];
  for (const w of words) {
    const last = lines[lines.length - 1];
    if (last !== undefined && last.length + 1 + w.length <= perLine) {
      lines[lines.length - 1] = `${last} ${w}`;
    } else {
      lines.push(w);
    }
  }
  return { lines, size };
}

export function PipelineView({
  anatomy,
  state,
  maxLogicalTb,
  selected,
  onSelect,
}: {
  anatomy: PipelineMap;
  state: SimState | null;
  /** The run's largest backup: the one scale every band is drawn at. */
  maxLogicalTb: number;
  selected: string | null;
  onSelect: (id: string | null) => void;
}) {
  const bands = streamBands(state, maxLogicalTb);
  const dedupeText = fmtFactor(bands.dedupe);
  const compressionText = fmtFactor(bands.compression);
  // A screen reader hears the two reduction factors on the two regions that
  // do the reducing.
  const a11yRegions = useMemo(
    () =>
      anatomy.regions.map((r) =>
        r.id === "boost" && state
          ? { ...r, label: `${r.label}, dedupe ${dedupeText} today` }
          : r.id === "chunker" && state
            ? { ...r, label: `${r.label}, compression ${compressionText} today` }
            : r,
      ),
    [anatomy.regions, state, dedupeText, compressionText],
  );
  // The keyboard and screen-reader structure of the map (twin-ui: a11y/).
  const a11yMap = useAccessibleMap({ name: anatomy.name, regions: a11yRegions, selected, onSelect });
  const W = anatomy.width;
  const H = anatomy.height;
  const load = (id: string) => state?.regionLoad[id] ?? 0;

  const byId = new Map(anatomy.regions.map((r) => [r.id, r]));
  const streams = byId.get("streams")!;
  const boost = byId.get("boost")!;
  const chunker = byId.get("chunker")!;
  const index = byId.get("index")!;
  const store = byId.get("store")!;
  const cleaner = byId.get("cleaner")!;
  const midY = (r: { y: number; h: number }) => r.y + r.h / 2;

  // One band: a line whose stroke is the bytes, an arrowhead of fixed size,
  // and a diamond where the band is drawn wider than its bytes.
  const flow = (
    key: string, b: Band, x1: number, y1: number, x2: number, y2: number,
    color: string, title: string,
  ) => {
    if (b.width <= 0) return null;
    return (
      <g key={key} className="flow-band" data-band={key}>
        <title>{`${title}: ${b.tb.toFixed(2)} TB${b.notToScale ? " (not to scale: drawn at the minimum width)" : ""}`}</title>
        <line x1={x1} y1={y1} x2={x2} y2={y2} stroke={color}
          strokeWidth={b.width} strokeOpacity={0.85}
          markerEnd={`url(#arr-${color === BAND_AMBER ? "amber" : "grey"})`}
          className="flow-band-line" />
        {b.notToScale && (
          <path
            d={`M${(x1 + x2) / 2},${(y1 + y2) / 2 - 0.9} l0.9,0.9 l-0.9,0.9 l-0.9,-0.9 z`}
            fill={LABEL} stroke="#0b1119" strokeWidth={0.15}
          >
            <title>not to scale</title>
          </path>
        )}
      </g>
    );
  };

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={`0 0 ${W} ${H}`}
      className="pipeline-svg tw-map"
      style={{ width: "100%", background: "#0b1119", borderRadius: 6 }}
      onClick={() => onSelect(null)}
    >
      <defs>
        <marker id="arr" viewBox="0 0 6 6" refX={5} refY={3} markerWidth={5}
          markerHeight={5} orient="auto">
          <path d="M0,0 L6,3 L0,6 z" fill={BAND_GREY} />
        </marker>
        {/* Fixed-size heads for the bands, whatever their width. */}
        <marker id="arr-grey" viewBox="0 0 6 6" refX={3} refY={3} markerWidth={1.6}
          markerHeight={1.6} markerUnits="userSpaceOnUse" orient="auto">
          <path d="M0,0 L6,3 L0,6 z" fill={BAND_GREY} />
        </marker>
        <marker id="arr-amber" viewBox="0 0 6 6" refX={3} refY={3} markerWidth={1.6}
          markerHeight={1.6} markerUnits="userSpaceOnUse" orient="auto">
          <path d="M0,0 L6,3 L0,6 z" fill={BAND_AMBER} />
        </marker>
      </defs>

      {/* Direction labels, CloudIQ style. */}
      <text x={1} y={H - 1.2} fontSize={2.2} fill="#8494aa"
        fontFamily="ui-monospace, monospace">
        STREAMS IN
      </text>
      <text x={W - 1} y={H - 1.2} fontSize={2.2} fill="#8494aa" textAnchor="end"
        fontFamily="ui-monospace, monospace">
        CONTAINERS &amp; CLEANING
      </text>

      {/* Today's bytes, stage by stage. */}
      {flow("logical", bands.logical, streams.x + streams.w, midY(streams),
        boost.x - 0.4, midY(boost), BAND_GREY, "Today's backup, logical")}
      {flow("unique", bands.unique, boost.x + boost.w, midY(boost),
        chunker.x - 0.4, midY(chunker), BAND_GREY, "Matched nothing stored (after dedupe)")}
      {/* The chunker asks the index (fingerprints, not bytes). */}
      <line x1={chunker.x + chunker.w} y1={midY(chunker)}
        x2={index.x} y2={midY(index)}
        stroke={BAND_GREY} strokeWidth={0.5} strokeDasharray="1.2 0.8"
        markerEnd="url(#arr)" />
      {flow("novel", bands.novel, chunker.x + chunker.w, midY(chunker),
        store.x - 0.4, midY(store), BAND_AMBER, "Written to containers (after compression)")}
      {flow("reclaimed", bands.reclaimed, store.x + store.w, midY(store),
        cleaner.x - 0.4, midY(cleaner), BAND_GREY, "Reclaimed by cleaning today")}

      {anatomy.regions.map((r) => {
        const l = load(r.id);
        const isSel = selected === r.id;
        const fill = loadColor(l);
        const ink = inkFor(fill);
        return (
          <g key={r.id}
            {...a11yMap.region(r.id)}
            onClick={(e) => {
              e.stopPropagation();
              onSelect(isSel ? null : r.id);
            }}
            style={{ cursor: "pointer" }}>
            <rect x={r.x} y={r.y} width={r.w} height={r.h} rx={0.8}
              fill={fill}
              stroke={isSel ? "#e8ecf1" : "#31405269"}
              strokeWidth={isSel ? 0.5 : 0.3}
              className="an-region" />
            {(() => {
              const { lines, size } = fitLabel(r.label, r.w);
              return (
                <text x={r.x + r.w / 2} y={r.y + 3.2} fontSize={size}
                  textAnchor="middle" fill={ink}
                  fontFamily="ui-monospace, monospace">
                  {lines.map((ln, i) => (
                    <tspan key={i} x={r.x + r.w / 2} dy={i === 0 ? 0 : size * 1.2}>
                      {ln}
                    </tspan>
                  ))}
                </text>
              );
            })()}
            <text x={r.x + r.w / 2} y={r.y + r.h - 1.6} fontSize={1.9}
              textAnchor="middle" fill={ink}
              fontFamily="ui-monospace, monospace">
              {Math.round(l * 100)}%
            </text>
          </g>
        );
      })}

      {/* Old versions moved from the image into history today. */}
      {bands.stranded.width > 0 && (
        <g className="flow-band" data-band="stranded">
          <title>{`Old versions moved into history today: ${bands.stranded.tb.toFixed(2)} TB${bands.stranded.notToScale ? " (not to scale)" : ""}`}</title>
          <rect x={store.x + store.w - 1 - bands.stranded.width} y={store.y + 7}
            width={bands.stranded.width} height={10} fill={BAND_GREY}
            className="flow-band-rect" />
          <text x={store.x + store.w - 1} y={store.y + 19} fontSize={1.5}
            textAnchor="end" fill={LABEL} fontFamily="ui-monospace, monospace"
            // A dark halo: the label overhangs the store block and the amber
            // band, whatever they are painted (DCI-035).
            stroke="#0b1119" strokeWidth={0.55} strokeLinejoin="round" paintOrder="stroke">
            old versions
          </text>
        </g>
      )}

      {/* The two reduction factors, under the two stages that reduce. */}
      {state && state.todaysLogicalTb > 0 && (
        <g className="stream-factors" fontFamily="ui-monospace, monospace" fontSize={1.7}
          textAnchor="middle">
          <text x={boost.x + boost.w / 2} y={boost.y + boost.h + 2.4}
            fill={bands.dedupeWarn ? WARN : LABEL} data-warn={bands.dedupeWarn ? "yes" : "no"}>
            <tspan x={boost.x + boost.w / 2}>dedupe</tspan>
            <tspan x={boost.x + boost.w / 2} dy={2.1}>{dedupeText}</tspan>
          </text>
          <text x={chunker.x + chunker.w / 2} y={chunker.y + chunker.h + 2.4}
            fill={bands.compressionWarn ? WARN : LABEL}
            data-warn={bands.compressionWarn ? "yes" : "no"}>
            <tspan x={chunker.x + chunker.w / 2}>compression</tspan>
            <tspan x={chunker.x + chunker.w / 2} dy={2.1}>{compressionText}</tspan>
          </text>
        </g>
      )}
    </svg>
    </MapFrame>
  );
}

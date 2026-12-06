import { useId, useMemo } from "react";
import type { LoopMap, LoopRegion, SimState } from "../types";
import { MapFrame, useAccessibleMap } from "@twinsim/twin-ui";
import { hxCrossNote, hxStreams } from "../hx";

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

// The cooling loop drawn as a circuit: facility plant → heat exchanger
// → manifolds → tray banks, regions colored by temperature on a fixed
// 10–90 °C scale (color-blind-safe blue→yellow→red ramp). Dashed flow
// lines animate with pump speed. Clicking a pump toggles a failure;
// clicking anything else pins its detail card.

const MARGIN = 2.5;
const T_MIN = 10;
const T_MAX = 90; // silicon runs to its 87 °C trip

const STOPS: [number, string][] = [
  [0.0, "#2c4fd8"],
  [0.25, "#2596be"],
  [0.5, "#7fbf5a"],
  [0.7, "#e8c33d"],
  [0.85, "#e07b28"],
  [1.0, "#c8281e"],
];

function lerpColor(a: string, b: string, f: number): string {
  const pa = [1, 3, 5].map((i) => parseInt(a.slice(i, i + 2), 16));
  const pb = [1, 3, 5].map((i) => parseInt(b.slice(i, i + 2), 16));
  const c = pa.map((v, i) => Math.round(v + (pb[i] - v) * f));
  return `#${c.map((v) => v.toString(16).padStart(2, "0")).join("")}`;
}

export function tempColor(t: number): string {
  const f = Math.max(0, Math.min(1, (t - T_MIN) / (T_MAX - T_MIN)));
  for (let i = 1; i < STOPS.length; i++) {
    if (f <= STOPS[i][0]) {
      const [f0, c0] = STOPS[i - 1];
      const [f1, c1] = STOPS[i];
      return lerpColor(c0, c1, (f - f0) / (f1 - f0));
    }
  }
  return STOPS[STOPS.length - 1][1];
}

export function LoopView({
  anatomy,
  state,
  deadPumps,
  installedPumps,
  selected,
  onSelect,
  onTogglePump,
}: {
  anatomy: LoopMap;
  state: SimState | null;
  deadPumps: Set<number>;
  installedPumps: number;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  onTogglePump?: (index: number) => void;
}) {
  // The exchanger's two streams, and a note if they ever cross.
  const streams = state ? hxStreams(state) : null;
  const crossNote = streams ? hxCrossNote(streams) : null;
  // Gradient ids unique to this map instance, so two maps on one page do
  // not share (and overwrite) each other's gradients.
  const gid = useId().replace(/:/g, "");
  // The keyboard and screen-reader structure of the map (twin-ui: a11y/).
  // A temperature cross is added to the exchanger's description.
  const regions = useMemo(
    () =>
      crossNote
        ? anatomy.regions.map((r) =>
            r.kind === "hx" ? { ...r, description: `${r.description} ${crossNote}` } : r,
          )
        : anatomy.regions,
    [anatomy.regions, crossNote],
  );
  const a11yMap = useAccessibleMap({ name: anatomy.name, regions, selected, onSelect });
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: LoopRegion) => r.x + MARGIN;
  const ry = (r: LoopRegion) => r.y + MARGIN;
  const speed = state?.pumpSpeedPct ?? 0;
  const flowClass = speed > 66 ? "flow-fast" : speed > 33 ? "flow-mid" : "flow-slow";
  const supplyColor = tempColor(state?.secSupplyC ?? T_MIN);
  const returnColor = tempColor(state?.secReturnC ?? T_MIN);
  const facColor = tempColor(state?.facSupplyC ?? T_MIN);

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={`0 0 ${W} ${H + 12}`}
      aria-label={`${anatomy.name} loop map`}
      onClick={() => onSelect?.(null)}
    >
      <rect
        x={0.5} y={0.5} width={W - 1} height={H - 1} rx={1.5}
        fill="#0d1420" stroke="#1f2935" strokeWidth={0.6}
      />
      {/* Flow lines: facility loop (left), secondary loop (right). */}
      {state && state.secFlowLpm > 0 && (
        <g className={flowClass} strokeWidth={0.5} strokeDasharray="2.5 2" opacity={0.85} fill="none">
          {/* Facility: plant → hx (supply, top) and back (return, bottom). */}
          <path d={`M ${8 + MARGIN} 23 H ${33 + MARGIN}`} stroke={facColor} />
          <path d={`M ${33 + MARGIN} 36 H ${8 + MARGIN}`} stroke={tempColor(state.facReturnC)} />
          {/* Secondary: hx → supply manifold → (trays) → return manifold → pumps → hx. */}
          <path d={`M ${40 + MARGIN} 21 H ${70 + MARGIN}`} stroke={supplyColor} />
          <path d={`M ${97 + MARGIN} 56 H ${62 + MARGIN} V 50 H ${40 + MARGIN}`} stroke={returnColor} />
        </g>
      )}
      {anatomy.regions.map((r) => {
        const temp = state?.regionTemps[r.id] ?? T_MIN;
        const isSel = r.id === selected;
        const isPump = r.kind === "pump";
        const pumpIdx = isPump ? Number(r.id.split("-")[1]) : -1;
        const dead = isPump && (deadPumps.has(pumpIdx) || pumpIdx >= installedPumps);
        const absentPump = isPump && pumpIdx >= installedPumps;
        const isTray = r.kind === "tray";
        const trayIdx = isTray ? Number(r.id.split("-")[1]) : -1;
        const trayStatus = isTray && state ? state.bankStatus[trayIdx] : null;
        const trayAbsent = trayStatus === "absent";
        const trayTripped = trayStatus === "tripped";
        const muted = dead || trayAbsent;
        const fill = muted ? "#20242a" : tempColor(temp);
        const ink = inkFor(fill);
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.42, (r.w - 1.4) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.4) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.2 && hSize >= 1.0;
        const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.0;
        return (
          <g
            key={r.id}
            {...a11yMap.region(r.id)}
            className="an-region"
            onClick={(e) => {
              e.stopPropagation();
              if (isPump && !absentPump && onTogglePump) onTogglePump(pumpIdx);
              else onSelect?.(isSel ? null : r.id);
            }}
          >
            <rect
              x={rx(r)} y={ry(r)} width={r.w} height={r.h} rx={0.8}
              fill={r.kind === "hx" && streams ? "#1a2433" : fill}
              stroke={
                isSel ? "var(--accent)"
                : dead && !absentPump ? "#c8281e"
                : trayTripped ? "#c8281e"
                : r.kind === "hx" && streams?.hotCross ? "#c8281e"
                : "#0d1420"
              }
              strokeWidth={isSel ? 0.6 : trayTripped || (r.kind === "hx" && streams?.hotCross) ? 0.5 : 0.3}
              strokeDasharray={trayAbsent || absentPump ? "1 1" : undefined}
              opacity={muted ? 0.9 : 1}
            />
            {(showLabel || (dead && !absentPump)) && !showVLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + (r.h < 6 ? r.h / 2 + hSize * 0.35 : 2.4)}
                textAnchor="middle"
                fill={dead && !absentPump ? "#e07b6a" : muted ? "#8494aa" : r.kind === "hx" && streams ? "#dbe4ef" : ink}
                fontSize={Math.max(hSize, 1.0)}
                fontWeight={600}
                letterSpacing={0.1}
              >
                {dead && !absentPump ? "✕ dead" : trayTripped ? `✕ ${r.label}` : r.label}
              </text>
            )}
            {showVLabel && !dead && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h / 2}
                textAnchor="middle"
                fill={muted ? "#8494aa" : ink}
                fontSize={vSize}
                fontWeight={600}
                transform={`rotate(-90 ${rx(r) + r.w / 2} ${ry(r) + r.h / 2})`}
              >
                {r.label}
              </text>
            )}
            {/* Temperature readout on the larger blocks. The controller is
                not a wet part, so it carries no reading; the exchanger
                draws its two streams instead of one number. */}
            {r.w >= 10 && r.h >= 7 && state && !muted && r.kind !== "controller" && r.kind !== "hx" && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h - 1.6}
                textAnchor="middle"
                fill={ink}
                fontSize={1.7}
                fontWeight={700}
              >
                {temp.toFixed(0)}°
              </text>
            )}
            {r.kind === "hx" && streams && (
              <HxChannels
                x={rx(r)} y={ry(r)} w={r.w} h={r.h}
                streams={streams} gid={gid}
              />
            )}
          </g>
        );
      })}
      {/* Fixed color legend, 10–90 °C. */}
      <g>
        {Array.from({ length: 30 }, (_, i) => (
          <rect
            key={i}
            x={MARGIN + i * 2}
            y={H + 1.2}
            width={2}
            height={2.2}
            fill={tempColor(T_MIN + ((i + 0.5) / 30) * (T_MAX - T_MIN))}
          />
        ))}
        <text x={MARGIN} y={H + 6.6} fill="#8494aa" fontSize={1.7}>
          10 °C
        </text>
        <text x={MARGIN + 60} y={H + 6.6} textAnchor="end" fill="#8494aa" fontSize={1.7}>
          90 °C
        </text>
        {/* Own line: on one row it ran into the "90 °C" end label. */}
        <text x={W - MARGIN} y={H + 10.2} textAnchor="end" fill="#8494aa" fontSize={1.7}>
          FACILITY (left) ↔ RACK (right) · click a pump to fail it
        </text>
      </g>
    </svg>
    </MapFrame>
  );
}

/**
 * The exchanger as two counterflowing streams (DCI-036): facility water on
 * the left falling from the top (its supply pipe) to the bottom, rack
 * coolant on the right rising from the bottom (back from the pumps) to the
 * top (out to the supply manifold). Each channel is a gradient on the map's
 * 10–90 °C ramp between its two ends; the bracketed gaps are the approach
 * at the top (the cold end) and the hot-end gap at the bottom. Decoration
 * only: the region group around it keeps the click, focus and
 * screen-reader behaviour.
 */
function HxChannels({
  x, y, w, h, streams, gid,
}: {
  x: number; y: number; w: number; h: number;
  streams: ReturnType<typeof hxStreams>;
  gid: string;
}) {
  const top = y + 5.4;
  const bot = y + h - 3.8;
  const chW = 4.6;
  const facX = x + 1.0;
  const rackX = x + w - 1.0 - chW;
  const gapL = facX + chW;
  const gapR = rackX;
  const midX = x + w / 2;
  const facId = `hxfac-${gid}`;
  const rackId = `hxrack-${gid}`;
  const read = (t: number) => `${t.toFixed(1)}°`;
  const tx = { fontSize: 1.05, fontWeight: 700, textAnchor: "middle" as const,
               fill: "#f4f7fb", stroke: "#0d1420", strokeWidth: 0.22,
               paintOrder: "stroke" as const };
  const gapText = { fontSize: 1.1, fontWeight: 600, textAnchor: "middle" as const,
                    fill: "#dbe4ef" };
  const arrow = (cx: number, cy: number, down: boolean) => {
    const d = down ? 1 : -1;
    return `M ${cx - 0.9} ${cy - 0.6 * d} L ${cx} ${cy + 0.6 * d} L ${cx + 0.9} ${cy - 0.6 * d}`;
  };
  const midY = (top + bot) / 2;
  return (
    <g pointerEvents="none" aria-hidden="true" className="hx-streams">
      <defs>
        <linearGradient id={facId} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor={tempColor(streams.facIn)} />
          <stop offset="1" stopColor={tempColor(streams.facOut)} />
        </linearGradient>
        <linearGradient id={rackId} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor={tempColor(streams.rackOut)} />
          <stop offset="1" stopColor={tempColor(streams.rackIn)} />
        </linearGradient>
      </defs>
      <rect x={facX} y={top} width={chW} height={bot - top} rx={0.6} fill={`url(#${facId})`} />
      <rect x={rackX} y={top} width={chW} height={bot - top} rx={0.6} fill={`url(#${rackId})`} />
      {/* Plate lines: the wall between the streams. */}
      {[0.25, 0.5, 0.75].map((f) => (
        <line key={f} x1={gapL + (gapR - gapL) * f} y1={top + 0.4} x2={gapL + (gapR - gapL) * f}
              y2={bot - 0.4} stroke="#7c8ba1" strokeWidth={0.12} />
      ))}
      {/* Directions: facility down, rack coolant up. */}
      <path d={arrow(facX + chW / 2, midY, true)} stroke="#f4f7fb" strokeWidth={0.35} fill="none" />
      <path d={arrow(rackX + chW / 2, midY, false)} stroke="#f4f7fb" strokeWidth={0.35} fill="none" />
      {/* Terminal readouts at the four channel ends. */}
      <text x={facX + chW / 2} y={top + 1.4} {...tx}>{read(streams.facIn)}</text>
      <text x={facX + chW / 2} y={bot - 0.6} {...tx}>{read(streams.facOut)}</text>
      <text x={rackX + chW / 2} y={top + 1.4} {...tx}>{read(streams.rackOut)}</text>
      <text x={rackX + chW / 2} y={bot - 0.6} {...tx}>{read(streams.rackIn)}</text>
      {/* End-gap brackets: the approach at the cold end (top), the hot-end
          gap at the bottom. */}
      <path d={`M ${gapL} ${top - 0.5} V ${top - 1.0} H ${gapR} V ${top - 0.5}`}
            stroke="#dbe4ef" strokeWidth={0.15} fill="none" />
      <text x={midX} y={top - 1.4} {...gapText}>
        approach {streams.coldGap.toFixed(1)} K
      </text>
      <path d={`M ${gapL} ${bot + 0.5} V ${bot + 1.0} H ${gapR} V ${bot + 0.5}`}
            stroke="#dbe4ef" strokeWidth={0.15} fill="none" />
      <text x={midX} y={bot + 2.5} {...gapText}>
        hot end {streams.hotGap.toFixed(1)} K
      </text>
    </g>
  );
}

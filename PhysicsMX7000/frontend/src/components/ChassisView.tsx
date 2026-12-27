import { useMemo } from "react";
import type { ChassisMap, ChassisRegion, SimState } from "../types";
import { MapFrame, useAccessibleMap } from "@twinsim/twin-ui";
import { ribbonLayout, sparkline } from "../ribbons";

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

// The MX7000 front elevation as a thermal map: eight sled bays across the
// top, management/fabric at the right, the shared nine-fan wall and the
// six-PSU pool drawn chassis-wide below — because they belong to no bay.
// Regions colored by temperature on a fixed 20–110 °C scale. Clicking a
// fan kills it; anything else pins its card.
//
// DCI-076 draws the sharing on the same map. A ribbon runs from each powered
// sled down to the fan wall, as wide at the wall as that sled's share of the
// fan watts (ribbons.ts); a tick on each bay marks the fan speed that sled
// alone would need and a tick on each live fan marks the speed the wall runs
// at; each live PSU carries a load bar and the efficiency it is running at,
// and the efficiency curve sits under the pool with a dot at the tick's load.
// The bill is the simulator's own allocation, not a measurement and not a
// Dell billing method; the pool shares its load evenly in this engine, so
// every live bar is the same length by construction.

const MARGIN = 2.5;
const T_MIN = 20;
const T_MAX = 110;
// The bays are drawn this much shorter than their anatomy regions, which
// leaves a band between the bay row and the fan wall for the ribbons. The
// regions themselves (keyboard order, descriptions) are unchanged.
const RIBBON_ZONE = 8;
// Ribbon tones: every payer in the neutral tone at 35 %, the two largest in
// the accent tone. Fixed colours, because the map's own ground is fixed dark.
const RIBBON_NEUTRAL = "#8494aa";
const RIBBON_ACCENT = "#3b8eea";
const GROUND = "#0d1420";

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

export function ChassisView({
  anatomy,
  state,
  deadFans,
  emptyBays,
  storageBays,
  openBays,
  selected,
  onSelect,
  onToggleFan,
  redundancy,
  psuCount,
  billMode,
  psuCurve,
}: {
  redundancy: string;
  psuCount: number;
  /** Which split of the fan watts the ribbons draw; Instruments owns the toggle. */
  billMode: "need" | "power";
  /** [load fraction, efficiency] points from /api/constants; empty until it arrives. */
  psuCurve: [number, number][];
  anatomy: ChassisMap;
  state: SimState | null;
  deadFans: Set<number>;
  emptyBays: Set<number>;
  storageBays: Set<number>;
  /** Empty bays with no blank: drawn as holes. */
  openBays: Set<number>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  onToggleFan?: (index: number) => void;
}) {
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: ChassisRegion) => r.x + MARGIN;
  const ry = (r: ChassisRegion) => r.y + MARGIN;
  // Drawn height: a bay gives its bottom band to the ribbons.
  const rh = (r: ChassisRegion) => (r.kind === "bay" ? r.h - RIBBON_ZONE : r.h);
  const powered = !!state?.poweredOn;
  const bill = state ? (billMode === "need" ? state.sledFanBillW : state.sledFanBillByPowerW) : [];
  const bays = anatomy.regions.filter((r) => r.kind === "bay");
  const fans = anatomy.regions.filter((r) => r.kind === "cooling");
  const psus = anatomy.regions.filter((r) => r.kind === "power");
  const bayBottom = bays.length ? ry(bays[0]) + rh(bays[0]) : 0;
  const wallTop = fans.length ? ry(fans[0]) : 0;
  const ribbons =
    state && powered
      ? ribbonLayout(
          bill,
          state.fanPowerW,
          bays.map((r, i) => (emptyBays.has(i) ? null : { x: rx(r), w: r.w })),
          fans.map((r, i) => ({ x: rx(r), w: r.w, alive: !deadFans.has(i) })),
        )
      : [];
  const billName = billMode === "need" ? "fair bill" : "bill by power";
  // What each region says about this tick: appended to its accessible name
  // (read on focus) and shown as its title on hover. No new tooltip.
  const live = (r: ChassisRegion): string => {
    if (!state) return "";
    const i = Number(r.id.split("-")[1]);
    if (r.kind === "bay") {
      const slot = i - 1;
      if (openBays.has(slot)) {
        return `open bay with no blank, ${(state.bypassPct ?? 0).toFixed(1)} % of the fans' air leaves through open bays (an estimate), no fan bill`;
      }
      if (emptyBays.has(slot)) return "empty bay with a blank fitted, no fan bill";
      const need = state.sledFanNeedPct[slot] ?? 0;
      const w = bill[slot] ?? 0;
      return `needs ${need.toFixed(0)} % fan speed, pays ${w.toFixed(w < 10 ? 2 : 0)} W of ${state.fanPowerW.toFixed(0)} W fan power (${billName}: the simulator's own allocation, not a measurement and not a Dell billing method)`;
    }
    if (r.kind === "cooling") {
      return deadFans.has(i) ? "dead" : `running at ${state.fanRpmPct.toFixed(0)} %, the largest need`;
    }
    if (r.kind === "power") {
      if (!populatedPsus.has(i)) return "empty slot";
      return psuLive(r)
        ? `load ${state.psuLoadPct.toFixed(0)} %, efficiency ${(state.psuEfficiency * 100).toFixed(1)} %`
        : "not supplying";
    }
    return "";
  };
  // PSU slots populate 1, 4, 2, 5, 3, 6 (Dell's rule, mirrored from the
  // engine's PSU_POPULATION_ORDER). Feed letters follow the active policy:
  // grid splits slots 1-3 / 4-6 across A / B, every other policy hangs the
  // whole pool off feed A in this model.
  const populatedPsus = new Set([0, 3, 1, 4, 2, 5].slice(0, psuCount));
  const psuLabel = (i: number) =>
    !populatedPsus.has(i)
      ? `PSU ${i + 1} · empty`
      : `PSU ${i + 1}·${redundancy === "grid" && i >= 3 ? "B" : "A"}`;
  // A PSU is live when the engine has it supplying: its region then reads
  // exhaust temperature, and inlet temperature otherwise.
  const psuLive = (r: ChassisRegion) =>
    !!state && powered && populatedPsus.has(Number(r.id.split("-")[1])) &&
    state.regionTemps[r.id] > state.inletC + 0.2;
  // The keyboard and screen-reader structure of the map (twin-ui: a11y/).
  // Each region's name carries this tick's reading.
  const liveKey = anatomy.regions.map(live).join("\u0001");
  const a11yRegions = useMemo(
    () =>
      anatomy.regions.map((r) => {
        const note = live(r);
        return note ? { ...r, label: `${r.label}: ${note}` } : r;
      }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [anatomy.regions, liveKey],
  );
  const a11yMap = useAccessibleMap({ name: anatomy.name, regions: a11yRegions, selected, onSelect });
  const rpm = state?.fanRpmPct ?? 0;
  // The efficiency curve under the pool, right-aligned with the PSU row.
  const sparkBox = { x: W - MARGIN - 40, y: H + 1.4, w: 40, h: 4.6 };
  const anyLive = psus.some(psuLive);
  const spark = sparkline(psuCurve, state && anyLive ? state.psuLoadPct : null, sparkBox);
  const flowClass = rpm > 66 ? "flow-fast" : rpm > 33 ? "flow-mid" : "flow-slow";

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={`0 0 ${W} ${H + 10}`}
      aria-label={`${anatomy.name} thermal map`}
      onClick={() => onSelect?.(null)}
    >
      <rect
        x={0.5} y={0.5} width={W - 1} height={H - 1} rx={1.5}
        fill="#0d1420" stroke="#1f2935" strokeWidth={0.6}
      />
      {/* Airflow arrows: front (bays, top) to rear exhaust (bottom). */}
      {state?.poweredOn && (
        <g
          className={flowClass}
          stroke={tempColor(state.inletC)}
          strokeWidth={0.5}
          strokeDasharray="2.5 2"
          opacity={0.8}
        >
          {/* In the gaps between bays, so they cross no ribbon. */}
          {[1, 4, 7].map((i) => {
            const x = bays[i] ? rx(bays[i]) - 0.5 : 0;
            return <line key={i} x1={x} y1={3} x2={x} y2={bayBottom} />;
          })}
        </g>
      )}
      {/* Fan-bill ribbons, under the regions so every click still reaches a
          fan or a bay. */}
      <g className="fan-ribbons" pointerEvents="none" aria-hidden="true" data-bill-mode={billMode}>
        {ribbons.map((rb) =>
          rb.pieces.map((p, k) =>
            rb.hairline ? (
              <line
                key={`${rb.slot}-${k}`}
                className="fan-ribbon"
                data-slot={rb.slot + 1}
                x1={(p.bx0 + p.bx1) / 2} y1={bayBottom}
                x2={(p.x0 + p.x1) / 2} y2={wallTop}
                stroke={rb.top ? RIBBON_ACCENT : RIBBON_NEUTRAL}
                strokeWidth={0.3}
                opacity={0.8}
              />
            ) : (
              <polygon
                key={`${rb.slot}-${k}`}
                className="fan-ribbon"
                data-slot={rb.slot + 1}
                data-share={rb.share.toFixed(4)}
                points={`${p.bx0},${bayBottom} ${p.bx1},${bayBottom} ${p.x1},${wallTop} ${p.x0},${wallTop}`}
                fill={rb.top ? RIBBON_ACCENT : RIBBON_NEUTRAL}
                fillOpacity={rb.top ? 0.6 : 0.35}
                stroke={GROUND}
                strokeWidth={0.15}
              />
            ),
          ),
        )}
        {ribbons.filter((rb) => rb.labelled).map((rb) => {
          // On the widest piece, at the fan-wall end.
          const p = rb.pieces.reduce((a, b) => (b.x1 - b.x0 > a.x1 - a.x0 ? b : a));
          if (p.x1 - p.x0 < 4) return null;
          return (
            <text
              key={rb.slot}
              className="fan-ribbon-label"
              x={(p.x0 + p.x1) / 2}
              y={wallTop - 0.45}
              textAnchor="middle"
              fill="#ffffff"
              fontSize={1.5}
              fontWeight={700}
            >
              {rb.watts.toFixed(0)} W
            </text>
          );
        })}
      </g>
      {anatomy.regions.map((r) => {
        const temp = state?.regionTemps[r.id] ?? T_MIN;
        const isSel = r.id === selected;
        const isFan = r.kind === "cooling";
        const fanIdx = isFan ? Number(r.id.split("-")[1]) : -1;
        const dead = isFan && deadFans.has(fanIdx);
        const isBay = r.kind === "bay";
        const bayIdx = isBay ? Number(r.id.split("-")[1]) - 1 : -1;
        const empty = isBay && emptyBays.has(bayIdx);
        const open = empty && openBays.has(bayIdx);
        const isPsu = r.kind === "power";
        const psuIdx = isPsu ? Number(r.id.split("-")[1]) : -1;
        const psuEmpty = isPsu && !populatedPsus.has(psuIdx);
        const psuDark =
          isPsu && state ? state.regionTemps[r.id] <= state.inletC + 0.2 : false;
        const psuOn = isPsu && psuLive(r);
        const need = isBay && !empty && state ? state.sledFanNeedPct[bayIdx] ?? 0 : 0;
        const note = live(r);
        const h = rh(r);
        // An open bay is a hole (black); a blank is a plain grey filler.
        const fill = open ? "#000000"
          : empty ? "#3a424f"
          : dead || psuEmpty ? "#20242a" : tempColor(temp);
        const ink = inkFor(fill);
        const hot = state?.hottestSlot === bayIdx + 1 && isBay && !empty;
        return (
          <g
            key={r.id}
            {...a11yMap.region(r.id)}
            className="an-region"
            onClick={(e) => {
              e.stopPropagation();
              if (isFan && onToggleFan) onToggleFan(fanIdx);
              else onSelect?.(isSel ? null : r.id);
            }}
          >
            {note && <title>{`${r.label}: ${note}`}</title>}
            <rect
              x={rx(r)} y={ry(r)} width={r.w} height={h} rx={0.8}
              fill={fill}
              stroke={
                isSel ? "var(--accent)"
                : dead ? "#c8281e"
                : hot ? "#e8c33d"
                : open ? "#e07b28"
                : empty || psuEmpty ? "#5a6b82"
                : "#0d1420"
              }
              strokeWidth={isSel || hot || open ? 0.6 : 0.3}
              strokeDasharray={psuEmpty ? "1.5 1" : undefined}
              className={open ? "open-bay" : empty ? "blank-bay" : undefined}
              data-bypass={open && state ? (state.bypassPct ?? 0).toFixed(1) : undefined}
              opacity={dead || (isPsu && psuDark) ? 0.85 : 1}
            />
            {/* Bay labels rotated vertical (tall thin slots). */}
            {isBay && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + h / 2}
                textAnchor="middle"
                fill={empty ? "#dbe3ee" : ink}
                fontSize={2.2}
                fontWeight={600}
                transform={`rotate(-90 ${rx(r) + r.w / 2} ${ry(r) + h / 2})`}
              >
                {empty
                  ? `Bay ${bayIdx + 1} · ${open ? "open" : "blank"}`
                  : storageBays.has(bayIdx)
                    ? `Sled ${bayIdx + 1} · storage`
                    : r.label}
              </text>
            )}
            {open && state && powered && (
              <>
                {/* Air running straight through the hole, cooling nothing. */}
                <g
                  className={flowClass}
                  stroke={tempColor(state.inletC)}
                  strokeWidth={0.45}
                  strokeDasharray="2.5 2"
                  aria-hidden="true"
                >
                  {[1.6, r.w - 1.6].map((dx) => (
                    <line key={dx} x1={rx(r) + dx} y1={ry(r) + 1} x2={rx(r) + dx} y2={ry(r) + h} />
                  ))}
                </g>
                {/* Every open bay's share together, as the trace reports it. */}
                <text
                  className="bypass-label"
                  x={rx(r) + r.w / 2}
                  textAnchor="middle"
                  fill="#ffffff"
                  fontWeight={700}
                >
                  <tspan x={rx(r) + r.w / 2} y={ry(r) + 2.6} fontSize={1.5}>bypass</tspan>
                  <tspan x={rx(r) + r.w / 2} y={ry(r) + 4.8} fontSize={1.9}>
                    {`${(state.bypassPct ?? 0).toFixed(0)} %`}
                  </tspan>
                </text>
              </>
            )}
            {isBay && !empty && state && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + h - 1.6}
                textAnchor="middle"
                fill={ink}
                fontSize={1.7}
                fontWeight={700}
              >
                {temp.toFixed(0)}°
              </text>
            )}
            {/* Need tick: the fan speed this sled alone would ask for, as a
                height up the bay. Two short marks, clear of the label. */}
            {isBay && !empty && state && powered && (
              <g className="need-tick" data-need={need.toFixed(0)} fill={ink}>
                {[0.5, r.w - 3].map((dx) => (
                  <rect
                    key={dx}
                    x={rx(r) + dx} width={2.5} height={0.45}
                    y={ry(r) + (h - 0.45) * (1 - need / 100)}
                  />
                ))}
              </g>
            )}
            {/* The wall's own tick: the speed it runs at, the largest need. */}
            {isFan && !dead && state && powered && (
              <g className="rpm-tick" data-rpm={rpm.toFixed(0)} fill={ink}>
                {[0.4, r.w - 1.9].map((dx) => (
                  <rect
                    key={dx}
                    x={rx(r) + dx} width={1.5} height={0.45}
                    y={ry(r) + (r.h - 0.45) * (1 - rpm / 100)}
                  />
                ))}
              </g>
            )}
            {psuOn && state && (
              <>
                <text
                  className="psu-label"
                  x={rx(r) + r.w / 2}
                  textAnchor="middle"
                  fill={ink}
                  fontWeight={600}
                >
                  <tspan x={rx(r) + r.w / 2} y={ry(r) + 2.9} fontSize={1.8}>
                    {psuLabel(psuIdx)}
                  </tspan>
                  {/* The separator is in the text a reader or a search gets,
                      and takes no room on either drawn line. */}
                  <tspan x={rx(r) + r.w / 2} y={ry(r) + 2.9} fontSize={1.8} visibility="hidden">
                    {" · "}
                  </tspan>
                  <tspan x={rx(r) + r.w / 2} y={ry(r) + 5.2} fontSize={1.55}>
                    {`${state.psuLoadPct.toFixed(0)} % · η ${(state.psuEfficiency * 100).toFixed(1)}`}
                  </tspan>
                </text>
                {/* Load bar: the pool's load, the same on every live PSU. */}
                <rect
                  x={rx(r) + 0.8} y={ry(r) + r.h - 1.7} width={r.w - 1.6} height={1}
                  fill={GROUND} fillOpacity={0.55}
                />
                <rect
                  className="psu-load-bar"
                  data-load={state.psuLoadPct.toFixed(1)}
                  x={rx(r) + 0.8} y={ry(r) + r.h - 1.7}
                  width={(r.w - 1.6) * Math.max(0, Math.min(1, state.psuLoadPct / 100))}
                  height={1}
                  fill="#ffffff"
                />
              </>
            )}
            {!isBay && !psuOn && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h / 2 + 0.7}
                textAnchor="middle"
                fill={dead ? "#e07b6a" : psuEmpty ? "#8494aa" : ink}
                fontSize={Math.min(1.8, (r.w - 1) / (r.label.length * 0.62))}
                fontWeight={600}
              >
                {dead ? "✕ dead" : isPsu ? psuLabel(psuIdx) : r.label}
              </text>
            )}
          </g>
        );
      })}
      {/* Fixed color legend, 20–110 °C. */}
      <g>
        {Array.from({ length: 30 }, (_, i) => (
          <rect
            key={i}
            x={MARGIN + i * 1.2}
            y={H + 1.2}
            width={1.2}
            height={2.2}
            fill={tempColor(T_MIN + ((i + 0.5) / 30) * (T_MAX - T_MIN))}
          />
        ))}
        <text x={MARGIN} y={H + 6.6} fill="#8494aa" fontSize={1.7}>
          20 °C
        </text>
        <text x={MARGIN + 36} y={H + 6.6} textAnchor="end" fill="#8494aa" fontSize={1.7}>
          110 °C
        </text>
        {/* PSU efficiency against load, with the pool's place on it. */}
        {spark.points && (
          <g className="psu-sparkline" aria-hidden="true">
            <text x={sparkBox.x - 1.5} y={H + 3.4} textAnchor="end" fill="#8494aa" fontSize={1.5}>
              PSU efficiency by load
            </text>
            <text x={sparkBox.x - 1.5} y={H + 5.8} textAnchor="end" fill="#8494aa" fontSize={1.5}>
              {spark.dot && state
                ? `now ${state.psuLoadPct.toFixed(0)} % · η ${(state.psuEfficiency * 100).toFixed(1)} %`
                : "0 to 100 % load"}
            </text>
            <line
              x1={sparkBox.x} x2={sparkBox.x + sparkBox.w}
              y1={sparkBox.y + sparkBox.h + 0.4} y2={sparkBox.y + sparkBox.h + 0.4}
              stroke="#5a6b82" strokeWidth={0.2}
            />
            <polyline points={spark.points} fill="none" stroke="#8494aa" strokeWidth={0.4} />
            {spark.dot && state && (
              <circle
                className="psu-spark-dot"
                data-load={state.psuLoadPct.toFixed(1)}
                cx={spark.dot.x} cy={spark.dot.y} r={0.8}
                fill="#ffffff" stroke={GROUND} strokeWidth={0.2}
              />
            )}
          </g>
        )}
        <text className="map-legend" x={W - MARGIN} y={H + 9.2} textAnchor="end" fill="#8494aa" fontSize={1.5}>
          ribbon = share of fan watts (
          <tspan fill={billMode === "need" ? "#ffffff" : "#8494aa"}>fair bill</tspan>
          {" | "}
          <tspan fill={billMode === "power" ? "#ffffff" : "#8494aa"}>by power</tspan>
          ) · tick = fan speed needed · bar = PSU load · click a fan to kill it
        </text>
      </g>
    </svg>
    </MapFrame>
  );
}

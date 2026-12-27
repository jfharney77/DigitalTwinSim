import { useMemo } from "react";
import type { SimState, SystemMap, SystemRegion } from "../types";
import { MapFrame, useAccessibleMap } from "@twinsim/twin-ui";
import {
  NOTCH_W,
  T_MAX,
  T_MIN,
  chainCaption,
  limitLines,
  seatChain,
  seatGlyphs,
} from "../seatGlyphs";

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

// The system map painted by temperature. Fixed 15–105 °C scale, same
// color-blind-safe ramp as the rest of the physics suite; the coolant
// throttle line (65 °C) is marked on the legend for the rack view.

const MARGIN = 2.5;
const BG = "#0d1420";
const NOTE = "#8fa3bd";
// Seat numbers (DCI-096): 1.3 units in a 10-unit card, monospace.
const SEAT_FONT = 1.3;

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

export function SystemView({
  anatomy,
  state,
  selected,
  onSelect,
  showSeatNumbers = true,
}: {
  anatomy: SystemMap;
  state: SimState | null;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  /** Off, the seats keep their bars, ticks and notches and lose the numbers. */
  showSeatNumbers?: boolean;
}) {
  // Each GPU seat's air and headroom (DCI-096). Empty on the XE9680 and the
  // rack, whose maps have no region per GPU position.
  const seats = useMemo(() => seatGlyphs(state, anatomy.regions), [state, anatomy.regions]);
  const seatById = useMemo(() => new Map(seats.map((g) => [g.regionId, g])), [seats]);
  // The same sentence the drawing makes, in each region's accessible name.
  const namedRegions = useMemo(
    () =>
      seats.length === 0
        ? anatomy.regions
        : anatomy.regions.map((r) => {
            const g = seatById.get(r.id);
            return g ? { ...r, label: `${r.label}, ${g.aria}` } : r;
          }),
    [anatomy.regions, seats, seatById],
  );
  // The keyboard and screen-reader structure of the map (twin-ui: a11y/).
  const a11yMap = useAccessibleMap({ name: anatomy.name, regions: namedRegions, selected, onSelect });
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: SystemRegion) => r.x + MARGIN;
  const ry = (r: SystemRegion) => r.y + MARGIN;
  const isRack = anatomy.id === "xe9712";
  const hasSeats = anatomy.id === "xe7745";
  const limits = limitLines(seats);
  const chain = seatChain(seats);
  const caption = chainCaption(seats);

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
        fill={BG} stroke="#1f2935" strokeWidth={0.6}
      />
      {state && isRack && state.flowLpm > 0 && (
        <g strokeWidth={0.8} opacity={0.85} fill="none">
          {/* supply riser: cool, upward; return riser: warm, downward */}
          <line
            className="flowline"
            x1={86.5} y1={H - 4} x2={86.5} y2={6}
            stroke={tempColor(state.coolantSupplyC)}
            style={{ animationDuration: `${Math.max(0.5, 30 / Math.max(state.flowLpm / 10, 1))}s` }}
          />
          <line
            className="flowline"
            x1={96.5} y1={6} x2={96.5} y2={H - 4}
            stroke={tempColor(state.coolantReturnC)}
            style={{ animationDuration: `${Math.max(0.5, 30 / Math.max(state.flowLpm / 10, 1))}s` }}
          />
        </g>
      )}
      {state && !isRack && state.fanRpmPct > 0 && (
        <g stroke="#2596be" strokeWidth={0.5} opacity={0.7}>
          {[12, 27, 42].map((y) => (
            <line
              key={y}
              className="flowline"
              x1={4} y1={y} x2={W - 4} y2={y}
              style={{ animationDuration: `${Math.max(0.6, 6 - state.fanRpmPct / 20)}s` }}
            />
          ))}
        </g>
      )}
      {anatomy.regions.map((r) => {
        const temp = state?.regionTemps[r.id] ?? T_MIN;
        const isSel = r.id === selected;
        const fill = tempColor(temp);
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
          </g>
        );
      })}
      {isRack && (
        <g pointerEvents="none">
          {/* V5 bezel facsimile: tray faceplates with handles and state
              LEDs, PSU faces on the shelf, NVSwitch port row, CDU
              grille — recognizably the machine, honestly an
              illustration (labeled in the legend). */}
          {anatomy.regions.map((r) => {
            const temp = state?.regionTemps[r.id] ?? T_MIN;
            const led = temp < 55 ? "#7fbf5a" : temp < 70 ? "#e8c33d" : "#c8281e";
            const x0 = rx(r);
            const y0 = ry(r);
            if (r.kind === "tray") {
              const n = 4;
              return (
                <g key={r.id}>
                  {Array.from({ length: n }, (_, i) => {
                    const tx = x0 + 1 + (i * (r.w - 2)) / n;
                    const tw = (r.w - 2) / n - 1;
                    return (
                      <g key={i}>
                        <rect x={tx} y={y0 + 1} width={tw} height={r.h - 2}
                          rx={0.6} fill="none" stroke="#0d1420" strokeWidth={0.35} />
                        <rect x={tx + 1} y={y0 + r.h / 2 - 0.5} width={2.2}
                          height={1} rx={0.3} fill="#0d1420" opacity={0.55} />
                        <circle cx={tx + tw - 1.4} cy={y0 + 2.2} r={0.7} fill={led} />
                      </g>
                    );
                  })}
                </g>
              );
            }
            if (r.kind === "power") {
              const n = 6;
              return (
                <g key={r.id}>
                  {Array.from({ length: n }, (_, i) => {
                    const px = x0 + 1 + (i * (r.w - 2)) / n;
                    const pw = (r.w - 2) / n - 0.8;
                    return (
                      <g key={i}>
                        <rect x={px} y={y0 + 1.2} width={pw} height={r.h - 2.4}
                          rx={0.4} fill="none" stroke="#0d1420" strokeWidth={0.3} />
                        <circle cx={px + pw / 2} cy={y0 + r.h - 2} r={0.55}
                          fill={state?.poweredOn === false ? "#5a6b82" : "#7fbf5a"} />
                      </g>
                    );
                  })}
                </g>
              );
            }
            if (r.kind === "nvswitch") {
              return (
                <g key={r.id} opacity={0.6}>
                  {Array.from({ length: 18 }, (_, i) => (
                    <rect key={i} x={x0 + 2 + i * 4} y={y0 + r.h - 2.6}
                      width={2.6} height={1.4} rx={0.2} fill="#0d1420" />
                  ))}
                </g>
              );
            }
            if (r.kind === "cdu") {
              return (
                <g key={r.id} stroke="#0d1420" strokeWidth={0.3} opacity={0.5}>
                  {Array.from({ length: 3 }, (_, i) => (
                    <line key={i} x1={x0 + 2} y1={y0 + 2 + i * 2}
                      x2={x0 + r.w - 2} y2={y0 + 2 + i * 2} />
                  ))}
                </g>
              );
            }
            return null;
          })}
        </g>
      )}
      {seats.length > 0 && (
        <g className="seat-glyphs" pointerEvents="none">
          {seats.map((g) => {
            const fill = tempColor(state?.regionTemps[g.regionId] ?? T_MIN);
            const ink = inkFor(fill);
            const x0 = g.box.x + MARGIN;
            const bar = g.preheatBar;
            return (
              <g key={g.regionId} className="seat-glyph" data-seat={g.seat}>
                {/* The air this seat is handed: a column whose height is the preheat. */}
                <rect
                  className="seat-preheat"
                  x={bar.x + MARGIN} y={bar.y + MARGIN} width={bar.w} height={bar.h}
                  fill={ink} opacity={0.55}
                />
                <line
                  x1={bar.x + MARGIN - 0.3} y1={g.box.y + g.box.h + MARGIN - 0.25}
                  x2={bar.x + bar.w + MARGIN + 0.3} y2={g.box.y + g.box.h + MARGIN - 0.25}
                  stroke={ink} strokeWidth={0.3}
                />
                {g.rise && (
                  <line
                    className="seat-rise"
                    x1={g.rise.x + MARGIN} y1={g.rise.y1 + MARGIN}
                    x2={g.rise.x + MARGIN} y2={g.rise.y2 + MARGIN}
                    stroke={ink} strokeWidth={0.3}
                  />
                )}
                <line
                  className="seat-tick"
                  x1={x0 + 0.5} y1={g.tickY + MARGIN}
                  x2={x0 + g.box.w - 0.5} y2={g.tickY + MARGIN}
                  stroke={ink} strokeWidth={0.45}
                />
                {g.notch && (
                  <g className="seat-notch">
                    <rect
                      x={g.notch.x + MARGIN} y={g.notch.y + MARGIN - 0.2}
                      width={g.notch.w + 0.2} height={g.notch.h + 0.2}
                      fill={BG}
                    />
                    <path
                      d={`M ${g.notch.x + MARGIN} ${g.notch.y + MARGIN} v ${g.notch.h} h ${g.notch.w}`}
                      fill="none" stroke={ink} strokeWidth={0.3}
                    />
                  </g>
                )}
              </g>
            );
          })}
          {/* The throttle line, cased so it reads on the cards and between them. */}
          {limits.map((l) => (
            <g key={l.y} className="seat-limit">
              <line
                x1={l.x1 + MARGIN} y1={l.y + MARGIN} x2={l.x2 + MARGIN} y2={l.y + MARGIN}
                stroke="#ffffff" strokeWidth={0.55}
              />
              <line
                x1={l.x1 + MARGIN} y1={l.y + MARGIN} x2={l.x2 + MARGIN} y2={l.y + MARGIN}
                stroke={BG} strokeWidth={0.3} strokeDasharray="1.2 0.8"
              />
            </g>
          ))}
          {/* Which card warms which: the engine's order, position 1 to 8. */}
          <g className="seat-chain" fill="none" stroke={NOTE} strokeWidth={0.35} strokeLinecap="round" strokeLinejoin="round">
            {chain.map((c) => {
              if (c.kind === "step") {
                const [x, y] = c.points[0];
                return (
                  <path
                    key={c.from}
                    d={`M ${x + MARGIN - 0.45} ${y + MARGIN - 0.9} l 0.9 0.9 l -0.9 0.9`}
                  />
                );
              }
              const [end] = c.points.slice(-1);
              return (
                <g key={c.from}>
                  <path d={`M ${c.points.map(([x, y]) => `${x + MARGIN} ${y + MARGIN}`).join(" L ")}`} />
                  <path d={`M ${end[0] + MARGIN - 0.7} ${end[1] + MARGIN - 0.9} l 0.7 0.8 l 0.7 -0.8`} />
                </g>
              );
            })}
          </g>
        </g>
      )}
      {/* Labels last, above the bezel facsimile, so faceplates and LEDs
          never strike through the text. */}
      <g pointerEvents="none">
      {anatomy.regions.map((r) => {
        const temp = state?.regionTemps[r.id] ?? T_MIN;
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.42, (r.w - 1.4) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.4) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.2 && hSize >= 1.0;
        const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.0;
        // A halo in the region's own color knocks out bezel lines behind the text.
        const halo = { stroke: tempColor(temp), strokeWidth: 0.6, paintOrder: "stroke" as const };
        const ink = inkFor(tempColor(temp));
        return (
          <g key={r.id}>
            {showLabel && !showVLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + (r.h < 6 ? r.h / 2 + hSize * 0.35 : 2.4)}
                textAnchor="middle"
                fill={ink}
                {...halo}
                fontSize={Math.max(hSize, 1.0)}
                fontWeight={600}
                letterSpacing={0.1}
              >
                {r.label}
              </text>
            )}
            {showVLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h / 2}
                textAnchor="middle"
                fill={ink}
                {...halo}
                fontSize={vSize}
                fontWeight={600}
                transform={`rotate(-90 ${rx(r) + r.w / 2} ${ry(r) + r.h / 2})`}
              >
                {r.label}
              </text>
            )}
            {r.w >= 12 && r.h >= 7 && state && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h - 1.6}
                textAnchor="middle"
                fill={ink}
                {...halo}
                fontSize={1.7}
                fontWeight={700}
              >
                {temp.toFixed(0)}°
              </text>
            )}
          </g>
        );
      })}
      </g>
      {seats.length > 0 && (
        <g className="seat-labels" pointerEvents="none">
          {showSeatNumbers && seats.map((g) => {
            const fill = tempColor(state?.regionTemps[g.regionId] ?? T_MIN);
            const ink = inkFor(fill);
            const halo = { stroke: fill, strokeWidth: 0.5, paintOrder: "stroke" as const };
            const x0 = g.box.x + MARGIN;
            const y0 = g.box.y + MARGIN;
            const foot = y0 + g.box.h;
            // The headroom number sits in the gap it measures when the gap is
            // tall enough to hold it, and just under the tick when it is not.
            const inGap = !g.clamped && g.tickY - g.limitY >= SEAT_FONT + 0.7;
            const headY = (inGap ? g.tickY - 0.45 : g.tickY + SEAT_FONT + 0.45) + MARGIN;
            const headX = x0 + (g.clamped ? (g.box.w - NOTCH_W) / 2 : g.box.w / 2);
            const riseMid = g.rise ? (g.rise.y1 + g.rise.y2) / 2 + MARGIN + SEAT_FONT * 0.35 : 0;
            const showRise =
              !!g.rise && riseMid - SEAT_FONT > headY + 0.6 && riseMid < foot - SEAT_FONT - 1.4;
            return (
              <g key={g.regionId} fontSize={SEAT_FONT} fontWeight={700} fill={ink}>
                <text className="seat-headroom" x={headX} y={headY} textAnchor="middle" {...halo}>
                  {g.headroomLabel}
                </text>
                {showRise && g.rise && (
                  <text className="seat-rise-label" x={g.rise.x + MARGIN + 0.7} y={riseMid} {...halo}>
                    {g.riseLabel}
                  </text>
                )}
                <text
                  className="seat-preheat-label"
                  x={g.preheatBar.x + g.preheatBar.w + MARGIN + 0.7} y={foot - 0.8}
                  {...halo}
                >
                  {g.preheatLabel}
                </text>
              </g>
            );
          })}
          {caption && (() => {
            const top = Math.min(...seats.map((g) => g.box.y));
            const first = seats.filter((g) => g.box.y === top);
            const left = Math.min(...first.map((g) => g.box.x));
            const right = Math.max(...first.map((g) => g.box.x + g.box.w));
            const y = first[0].box.y + first[0].box.h + MARGIN + 5.4;
            return (
              <text
                className="seat-chain-caption"
                x={(left + right) / 2 + MARGIN} y={y}
                textAnchor="middle" fill={NOTE} fontSize={SEAT_FONT}
                stroke={BG} strokeWidth={0.5} paintOrder="stroke"
              >
                {caption}
              </text>
            );
          })()}
          <text
            className="seat-key"
            x={W - MARGIN} y={H - 1.6}
            textAnchor="end" fill={NOTE} fontSize={SEAT_FONT}
            stroke={BG} strokeWidth={0.5} paintOrder="stroke"
          >
            column: preheat · tick: die · dashed: {limits[0]?.limitC.toFixed(0)} °C throttle · notch: clock lost
          </text>
        </g>
      )}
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
        {isRack && (() => {
          const capX = MARGIN + ((65 - T_MIN) / (T_MAX - T_MIN)) * 60;
          return (
            <g>
              <line x1={capX} y1={H + 0.6} x2={capX} y2={H + 4} stroke="#fff" strokeWidth={0.35} />
              <text x={capX} y={H + 6.6} textAnchor="middle" fill="#8fa3bd" fontSize={1.6}>
                coolant throttle
              </text>
            </g>
          );
        })()}
        {hasSeats && limits.length > 0 && (() => {
          const capX = MARGIN + ((limits[0].limitC - T_MIN) / (T_MAX - T_MIN)) * 60;
          return (
            <g className="seat-limit-key">
              <line x1={capX} y1={H + 0.6} x2={capX} y2={H + 4} stroke="#fff" strokeWidth={0.35} />
              <text x={capX} y={H + 6.6} textAnchor="middle" fill={NOTE} fontSize={1.6}>
                GPU throttle
              </text>
            </g>
          );
        })()}
        <text x={MARGIN} y={H + 6.6} fill="#8494aa" fontSize={1.7}>
          {T_MIN} °C
        </text>
        <text x={MARGIN + 62} y={H + 6.6} fill="#8494aa" fontSize={1.7}>
          {T_MAX} °C
        </text>
        <text x={W - MARGIN} y={isRack ? H + 9.4 : H + 6.6} textAnchor="end" fill="#8494aa" fontSize={1.7}>
          {isRack ? "front elevation (bezels are illustration) · click a zone" : "top-down, FRONT left · click a zone"}
        </text>
      </g>
    </svg>
    </MapFrame>
  );
}

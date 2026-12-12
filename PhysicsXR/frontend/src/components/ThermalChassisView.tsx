import type { ChassisMap, SimState, ThermalRegion } from "../types";
import { MapFrame, useAccessibleMap } from "@twinsim/twin-ui";
import {
  BAR_CLEAN_COLOR, BAR_DUST_COLOR, BAR_TRACK_COLOR, FILTER_CLEAN_FILL, FILTER_FOULED_FILL,
  GRAIN_COLOR, GRAIN_RADIUS, dustReadout, fanSplit, grainCount, grainDots,
} from "../filterGrain";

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

// The XR sled, painted as a thermal map: regions colored by temperature
// on a fixed 20–110 °C scale (color-blind-safe blue→yellow→red ramp),
// with airflow arrows whose speed class follows fan rpm. Clicking a fan
// toggles a kill switch; clicking the filter changes it (fouling → 0);
// clicking anything else pins its detail card.
//
// The dust is drawn where it is (DCI-071): the filter fills with a fixed
// grain whose density is the fouling and says what a change would save, and
// each live fan carries a bar split into the watts the air needs and the
// watts the dust adds. At the fan cap the dust part is hatched and the
// filter says heat, because then the dust costs temperature, not watts.

const MARGIN = 2.5;
const T_MIN = 20;
const T_MAX = 110;

// Blue → teal → yellow → orange → red; distinguishable under CVD because
// lightness rises monotonically toward yellow then falls with red kept
// dark. Fixed scale.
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

export function ThermalChassisView({
  anatomy,
  state,
  deadFans,
  selected,
  onSelect,
  onToggleFan,
  onCleanFilter,
  foulingCapPct = 50,
}: {
  anatomy: ChassisMap;
  state: SimState | null;
  deadFans: Set<number>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  onToggleFan?: (index: number) => void;
  onCleanFilter?: () => void;
  foulingCapPct?: number;
}) {
  // The keyboard and screen-reader structure of the map (twin-ui: a11y/).
  const a11yMap = useAccessibleMap({ name: anatomy.name, regions: anatomy.regions, selected, onSelect });
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: ThermalRegion) => r.x + MARGIN;
  const ry = (r: ThermalRegion) => r.y + MARGIN;
  const rpm = state?.fanRpmPct ?? 0;
  const fouling = state?.foulingPct ?? 0;
  // Airflow arrow dash animation speed classes by rpm.
  const flowClass = rpm > 66 ? "flow-fast" : rpm > 33 ? "flow-mid" : "flow-slow";
  const dust = state ? dustReadout(state) : null;
  const split = state ? fanSplit(state) : null;

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={`0 0 ${W} ${H + 10}`}
      aria-label={`${anatomy.name} thermal map`}
      onClick={() => onSelect?.(null)}
    >
      <defs>
        {/* The dust part of a fan bar when the fans are at their cap. */}
        <pattern
          id="xr-dust-hatch" width={0.8} height={0.8}
          patternUnits="userSpaceOnUse" patternTransform="rotate(45)"
        >
          <rect width={0.8} height={0.8} fill={BAR_TRACK_COLOR} />
          <rect width={0.4} height={0.8} fill={BAR_DUST_COLOR} />
        </pattern>
      </defs>
      <rect
        x={0.5} y={0.5} width={W - 1} height={H - 1} rx={1.5}
        fill="#0d1420" stroke="#1f2935" strokeWidth={0.6}
      />
      {/* Airflow arrows under the blocks: front (left) to rear (right). */}
      {state?.poweredOn && (
        <g
          className={flowClass}
          stroke={tempColor(state.inletEffectiveC)}
          strokeWidth={0.5}
          strokeDasharray="2.5 2"
          opacity={0.8}
        >
          {[8, 23, 38].map((y) => (
            <line key={y} x1={3} y1={y} x2={W - 3} y2={y} />
          ))}
        </g>
      )}
      {anatomy.regions.map((r) => {
        const temp = state?.regionTemps[r.id] ?? T_MIN;
        const isSel = r.id === selected;
        const isFan = r.kind === "cooling";
        const isFilter = r.kind === "filter";
        const fanIdx = isFan ? Number(r.id.split("-")[1]) : -1;
        const dead = isFan && deadFans.has(fanIdx);
        // The filter darkens with its fouling — dust is not hot, just there.
        const fill = dead
          ? "#20242a"
          : isFilter
            ? lerpColor(FILTER_CLEAN_FILL, FILTER_FOULED_FILL, Math.min(1, fouling / 50))
            : tempColor(temp);
        const ink = inkFor(fill);
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.42, (r.w - 1.4) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.4) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.2 && hSize >= 1.0;
        // The filter writes its own label and readout (below).
        const showVLabel = !isFilter && !showLabel && !!r.label && r.w >= 3 && vSize >= 1.0;
        const bar = isFan && !dead ? split : null;
        const barX = rx(r) + 0.5;
        const barW = r.w - 1.0;
        const barY = ry(r) + r.h - 1.5;
        return (
          <g
            key={r.id}
            {...a11yMap.region(r.id)}
            className="an-region"
            onClick={(e) => {
              e.stopPropagation();
              if (isFan && onToggleFan) onToggleFan(fanIdx);
              else if (isFilter && onCleanFilter && fouling > 0) onCleanFilter();
              else onSelect?.(isSel ? null : r.id);
            }}
          >
            <rect
              x={rx(r)} y={ry(r)} width={r.w} height={r.h} rx={0.8}
              fill={fill}
              stroke={isSel ? "var(--accent)" : dead ? "#c8281e" : "#0d1420"}
              strokeWidth={isSel ? 0.6 : 0.3}
              opacity={dead ? 0.9 : 1}
            />
            {(showLabel || dead) && !showVLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + (r.h < 6 ? r.h / 2 + hSize * 0.35 : 2.4)}
                textAnchor="middle"
                fill={dead ? "#e07b6a" : isFilter ? "#c3d0e2" : ink}
                fontSize={Math.max(hSize, 1.0)}
                fontWeight={600}
                letterSpacing={0.1}
              >
                {dead ? "✕ dead" : r.label}
              </text>
            )}
            {showVLabel && !dead && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h / 2}
                textAnchor="middle"
                fill={isFilter ? "#c3d0e2" : ink}
                fontSize={vSize}
                fontWeight={600}
                transform={`rotate(-90 ${rx(r) + r.w / 2} ${ry(r) + r.h / 2})`}
              >
                {r.label}
              </text>
            )}
            {/* The filter: grain whose density is the fouling, under a
                label that says what changing it would save. The dots are a
                fixed sequence, so they never move between ticks. */}
            {isFilter && (
              <g className="filter-dust" pointerEvents="none">
                <g className="filter-grain">
                  {grainDots(r.id, rx(r), ry(r), r.w, r.h, state ? grainCount(fouling, foulingCapPct) : 0).map((d, i) => (
                    <circle key={i} cx={d.x} cy={d.y} r={GRAIN_RADIUS} fill={GRAIN_COLOR} />
                  ))}
                </g>
                <text
                  x={rx(r) + r.w / 2} y={ry(r) + 5}
                  textAnchor="middle" fill="#c3d0e2" fontSize={1.5} fontWeight={600}
                  stroke={fill} strokeWidth={0.5} paintOrder="stroke"
                  transform={`rotate(-90 ${rx(r) + r.w / 2} ${ry(r) + 5})`}
                >
                  {r.label}
                </text>
                {dust && (
                  <text
                    className="filter-dust-pct"
                    x={rx(r) + (dust.line2 ? 1.25 : r.w / 2)} y={ry(r) + r.h / 2 + 4}
                    textAnchor="middle" fill="#ffffff" fontSize={1.35} fontWeight={700}
                    stroke={fill} strokeWidth={0.5} paintOrder="stroke"
                    transform={`rotate(-90 ${rx(r) + (dust.line2 ? 1.25 : r.w / 2)} ${ry(r) + r.h / 2 + 4})`}
                  >
                    {dust.line1}
                  </text>
                )}
                {dust?.line2 && (
                  <text
                    className={dust.atCeiling ? "filter-dust-save at-ceiling" : "filter-dust-save"}
                    x={rx(r) + 3.0} y={ry(r) + r.h / 2 + 4}
                    textAnchor="middle" fill={dust.atCeiling ? "#ffb4a2" : "#ffd08a"}
                    fontSize={dust.atCeiling ? 1.15 : 1.35} fontWeight={700}
                    stroke={fill} strokeWidth={0.5} paintOrder="stroke"
                    transform={`rotate(-90 ${rx(r) + 3.0} ${ry(r) + r.h / 2 + 4})`}
                  >
                    {dust.line2}
                  </text>
                )}
              </g>
            )}
            {/* A live fan's bar: its share of the fan watts, split into what
                the air needs and what the dust adds. A dead fan has none. */}
            {bar && (
              <g className="fan-split" pointerEvents="none">
                <text
                  x={rx(r) + r.w / 2} y={barY - 0.6}
                  textAnchor="middle" fill={ink} fontSize={1.2} fontWeight={600}
                >
                  {bar.perFanW.toFixed(1)} W
                </text>
                <rect
                  x={barX - 0.15} y={barY - 0.15} width={barW + 0.3} height={1.2} rx={0.2}
                  fill={BAR_TRACK_COLOR}
                />
                <rect
                  className="fan-split-clean"
                  x={barX} y={barY} width={barW * bar.cleanFrac} height={0.9}
                  fill={BAR_CLEAN_COLOR}
                />
                {bar.dustFrac > 0 && (
                  <rect
                    className={state?.fanCeiling ? "fan-split-dust hatched" : "fan-split-dust"}
                    x={barX + barW * bar.cleanFrac} y={barY}
                    width={barW * bar.dustFrac} height={0.9}
                    fill={state?.fanCeiling ? "url(#xr-dust-hatch)" : BAR_DUST_COLOR}
                  />
                )}
              </g>
            )}
            {/* Temperature readout on the larger blocks. */}
            {r.w >= 10 && r.h >= 8 && state && !dead && !isFilter && (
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
          </g>
        );
      })}
      {/* Fixed color legend, 20–110 °C. */}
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
          20 °C
        </text>
        <text x={MARGIN + 60} y={H + 6.6} textAnchor="end" fill="#8494aa" fontSize={1.7}>
          110 °C
        </text>
        <text x={W - MARGIN} y={H + 9.2} textAnchor="end" fill="#8494aa" fontSize={1.7}>
          FRONT (filter) → REAR · click a fan to kill it · click the filter to change it
        </text>
      </g>
    </svg>
    </MapFrame>
  );
}

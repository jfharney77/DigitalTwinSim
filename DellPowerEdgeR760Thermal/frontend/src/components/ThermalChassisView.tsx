import type { ChassisMap, SimState, ThermalRegion } from "../types";
import { MapFrame, useAccessibleMap } from "@twinsim/twin-ui";
import type { AirGrid } from "../airField";
import { marginText, type Margin } from "../margin";
import { psuText, type PsuView } from "../hotSpare";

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

// The R760 chassis, repainted as a thermal map: same geometry as the
// power-on twin's floorplan, regions colored by temperature on a fixed
// 20–110 °C scale (color-blind-safe blue→yellow→red ramp), with airflow
// arrows whose speed class follows fan rpm. Clicking a fan toggles a kill
// switch; clicking anything else pins its detail card.

const MARGIN = 2.5;
// A supply that is asleep under hot spare, and one that has failed: drawn
// dark, so neither reads as a temperature.
const PSU_ASLEEP_FILL = "#1b2431";
const PSU_ASLEEP_INK = "#c9d4e3";
const PSU_FAILED_INK = "#e07b6a";
const PSU_BAR_TRACK = "#0d1420";
const PSU_BAR_FILL = "#f2f5f9";
const T_MIN = 20;
const T_MAX = 110;

// Blue → teal → yellow → orange → red; distinguishable under CVD because
// lightness rises monotonically toward yellow then falls with red kept
// dark. Fixed scale per spec §7.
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
  air,
  airLabel,
  margins = [],
  psus = [],
  summary,
}: {
  anatomy: ChassisMap;
  state: SimState | null;
  deadFans: Set<number>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  onToggleFan?: (index: number) => void;
  // The illustrative air field for this tick, or null when it is off. With
  // null the map draws exactly what it drew before the layer existed.
  air?: AirGrid | null;
  airLabel?: string;
  // Throttle margins, the same objects the instrument bars use.
  margins?: Margin[];
  // What each supply is doing on this tick (hotSpare.ts psuViews).
  psus?: PsuView[];
  // Hottest air cell and tightest margin in words, for the text alternative.
  summary?: string;
}) {
  // The keyboard and screen-reader structure of the map (twin-ui: a11y/).
  const a11yMap = useAccessibleMap({ name: anatomy.name, regions: anatomy.regions, selected, onSelect });
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: ThermalRegion) => r.x + MARGIN;
  const ry = (r: ThermalRegion) => r.y + MARGIN;
  const rpm = state?.fanRpmPct ?? 0;
  // Airflow arrow dash animation speed classes by rpm.
  const ringFor = (id: string) => margins.find((m) => m.regionIds.includes(id));
  const summaryId = "thermal-map-summary";
  const describedBy = [a11yMap.svgProps["aria-describedby"], summary ? summaryId : null]
    .filter(Boolean)
    .join(" ");
  const flowClass = rpm > 66 ? "flow-fast" : rpm > 33 ? "flow-mid" : "flow-slow";

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={`0 0 ${W} ${H + 10}`}
      aria-label={`${anatomy.name} thermal map`}
      aria-describedby={describedBy}
      onClick={() => onSelect?.(null)}
    >
      <rect
        x={0.5} y={0.5} width={W - 1} height={H - 1} rx={1.5}
        fill="#0d1420" stroke="#1f2935" strokeWidth={0.6}
      />
      {/* Illustrative air temperature: the air arriving at each cell, on
          the same ramp as the parts, drawn under everything else. */}
      {air && (
        <g className="air-field" opacity={0.55} aria-hidden="true">
          {Array.from(air.cells, (t, i) => {
            const cw = anatomy.width / air.cols;
            const ch = anatomy.height / air.rows;
            return (
              <rect
                key={i}
                x={MARGIN + (i % air.cols) * cw}
                y={MARGIN + Math.floor(i / air.cols) * ch}
                width={cw + 0.05}
                height={ch + 0.05}
                fill={tempColor(t)}
              />
            );
          })}
        </g>
      )}
      {/* Airflow arrows under the blocks: front (left) to rear (right). */}
      {state?.poweredOn && (
        <g
          className={flowClass}
          stroke={air ? "#0d1420" : tempColor(state.inletEffectiveC)}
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
        const fanIdx = isFan ? Number(r.id.split("-")[1]) : -1;
        const dead = isFan && deadFans.has(fanIdx);
        const psu = r.kind === "power" ? psus.find((p) => p.id === r.id) : undefined;
        const psuDark = psu?.status === "asleep" || psu?.status === "failed";
        const fill = dead ? "#20242a" : psuDark ? PSU_ASLEEP_FILL : tempColor(temp);
        const ink = inkFor(fill);
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.42, (r.w - 1.4) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.4) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.2 && hSize >= 1.0;
        const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.0;
        const ring = dead ? undefined : ringFor(r.id);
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
            <rect
              x={rx(r)} y={ry(r)} width={r.w} height={r.h} rx={0.8}
              fill={fill}
              stroke={isSel ? "var(--accent)" : dead || psu?.status === "failed" ? "#c8281e" : psu?.status === "asleep" ? PSU_ASLEEP_INK : "#0d1420"}
              strokeWidth={isSel ? 0.6 : 0.3}
              strokeDasharray={psu?.status === "asleep" && !isSel ? "1 0.7" : undefined}
              opacity={dead ? 0.9 : 1}
            />
            {(showLabel || dead) && !showVLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + (r.h < 6 ? r.h / 2 + hSize * 0.35 : 2.4)}
                textAnchor="middle"
                fill={dead ? "#e07b6a" : psuDark ? PSU_ASLEEP_INK : ink}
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
                fill={ink}
                fontSize={vSize}
                fontWeight={600}
                transform={`rotate(-90 ${rx(r) + r.w / 2} ${ry(r) + r.h / 2})`}
              >
                {r.label}
              </text>
            )}
            {/* Temperature readout on the larger blocks. */}
            {/* The supply's own state: a load bar while it carries load,
                words while it sleeps or after it has failed. */}
            {psu && psu.status === "active" && (
              <g className="psu-state" data-psu={psu.id} data-status="active" data-load={psu.loadPct.toFixed(1)}>
                <title>{psuText(psu)}</title>
                <text
                  x={rx(r) + r.w / 2} y={ry(r) + 5.6} textAnchor="middle"
                  fill={ink} fontSize={1.5} fontWeight={600}
                >
                  {psu.loadPct.toFixed(0)}% load
                </text>
                <rect
                  x={rx(r) + 1.2} y={ry(r) + 6.5} width={r.w - 2.4} height={1.5} rx={0.4}
                  fill={PSU_BAR_TRACK}
                />
                <rect
                  className="psu-load"
                  x={rx(r) + 1.4} y={ry(r) + 6.7}
                  width={Math.max(0.2, (r.w - 2.8) * Math.min(1, psu.loadPct / 100))}
                  height={1.1} rx={0.3}
                  fill={PSU_BAR_FILL}
                />
              </g>
            )}
            {psu && psuDark && (
              <g className="psu-state" data-psu={psu.id} data-status={psu.status}>
                <title>{psuText(psu)}</title>
                <text
                  x={rx(r) + r.w / 2} y={ry(r) + 7.2} textAnchor="middle"
                  fill={psu.status === "failed" ? PSU_FAILED_INK : PSU_ASLEEP_INK}
                  fontSize={1.6} fontWeight={700}
                >
                  {psu.status === "failed" ? "failed" : "asleep"}
                </text>
                {psu.status === "asleep" && (
                  <text
                    x={rx(r) + r.w / 2} y={ry(r) + 9.4} textAnchor="middle"
                    fill={PSU_ASLEEP_INK} fontSize={1.4}
                  >
                    (hot spare)
                  </text>
                )}
                {/* A thin rect, so a browser test has something with size to wait on. */}
                <rect
                  className="psu-load"
                  x={rx(r) + 1.2} y={ry(r) + 11} width={r.w - 2.4} height={0.3}
                  fill={psu.status === "failed" ? PSU_FAILED_INK : PSU_ASLEEP_INK} opacity={0.5}
                />
              </g>
            )}
            {r.w >= 10 && r.h >= 8 && state && !dead && !psuDark && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h - 1.6}
                textAnchor="middle"
                fill={ink}
                fontSize={1.7}
                fontWeight={700}
              >
                {temp.toFixed(0)}°{ring ? ` · ${ring.marginC.toFixed(0)}° to throttle` : ""}
              </text>
            )}
            {/* Throttle margin ring: the lit part of the outline is the
                margin left, the same fraction the instrument bar leaves
                empty. A dark track keeps it readable over the air field. */}
            {ring && (
              <g
                className="margin-ring"
                data-margin={ring.id}
                data-margin-c={ring.marginC.toFixed(1)}
                data-warn={ring.warn ? "true" : "false"}
              >
                <title>{marginText(ring)}</title>
                <rect
                  x={rx(r) - 0.7} y={ry(r) - 0.7} width={r.w + 1.4} height={r.h + 1.4} rx={1.3}
                  fill="none" stroke="#0d1420" strokeWidth={1.0}
                />
                <rect
                  x={rx(r) - 0.7} y={ry(r) - 0.7} width={r.w + 1.4} height={r.h + 1.4} rx={1.3}
                  fill="none"
                  stroke={ring.warn ? "#ffb000" : "#f2f5f9"}
                  strokeWidth={ring.warn ? 0.8 : 0.5}
                  pathLength={100}
                  strokeDasharray={`${(ring.remaining * 100).toFixed(2)} 100`}
                />
              </g>
            )}
          </g>
        );
      })}
      {/* Fixed color legend, 20–110 °C (spec §7: legend required). */}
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
        <text x={W - MARGIN} y={H + 6.6} textAnchor="end" fill="#8494aa" fontSize={1.7}>
          FRONT (cold) → REAR (hot) · click a fan to kill it
        </text>
        {(air || margins.some((m) => m.regionIds.length > 0)) && (
          <text x={MARGIN} y={H + 9.2} fill="#8494aa" fontSize={1.7}>
            {[
              air ? `${airLabel ?? "Illustrative air temperature"} between the parts` : null,
              margins.some((m) => m.regionIds.length > 0)
                ? "outline = margin left before throttling"
                : null,
            ]
              .filter(Boolean)
              .join(" · ")}
          </text>
        )}
      </g>
    </svg>
    {summary && (
      <div id={summaryId} className="tw-sr-only">
        {summary}
      </div>
    )}
    </MapFrame>
  );
}

import type { DeviceMap, DeviceRegion, SimState } from "../types";
import { MapFrame, useAccessibleMap } from "@twinsim/twin-ui";
import {
  BATTERY_HELPING,
  SINK_LABEL,
  SOURCE_LABEL,
  batteryHelping,
  boostCaption,
  boostFraction,
  engineLabel,
  stepLabel,
  supplyLayout,
} from "../powerGlyphs";
import type { PowerGlyphs, SinkId, SourceId } from "../powerGlyphs";
import { SKIN_CAP_C, governedC, skinZoneLabel } from "../feel";
import type { SkinCapMode } from "../types";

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

// The device interior, painted as a thermal map on a fixed 15–105 °C
// scale (same color-blind-safe ramp as the R760 thermal twin). The skin
// zone gets its own annotation because its limit (46 °C) sits far below
// the silicon limits — the ramp alone would make a dangerous palm rest
// look reassuringly blue.

const MARGIN = 2.5;
const T_MIN = 15;
const T_MAX = 105;
const SKIN_CAP = SKIN_CAP_C;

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

// The supply bar (DCI-101): a panel under the map, loads over sources on one
// watt scale. Colours are fixed and opaque so inkFor picks each label's ink.
const SUPPLY_H = 11;          // the panel's height, in map units
const ROW_H = 2.2;
const WALL_FILL = "#5aa9d6";
const PACK_FILL = "#9db0c7";
const WARN_FILL = "#e8a33d";  // the pack discharging with the wall connected
const CHAR_W = 0.62;          // a label's width per character, per unit of font size
const BAR_FONT = 1.5;

const ENGINE_IDS = ["cpu", "gpu", "npu"];

export function DeviceView({
  anatomy,
  state,
  selected,
  onSelect,
  underlay,
  xray = "schematic",
  power,
  capMode = "surface",
  dustPct = 0,
}: {
  /** Airflow lost to dust (TI-031): hatches the cooling zones. */
  dustPct?: number;
  /** What the skin cap is compared with (DCI-105): the surface, or what the hand feels. */
  capMode?: SkinCapMode;
  anatomy: DeviceMap;
  state: SimState | null;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  underlay?: string | null;
  xray?: "schematic" | "hybrid" | "photo";
  /** Where the watts come from and go (DCI-101); the map draws none of it without this. */
  power?: PowerGlyphs | null;
}) {
  // The keyboard and screen-reader structure of the map (twin-ui: a11y/).
  const a11yMap = useAccessibleMap({ name: anatomy.name, regions: anatomy.regions, selected, onSelect });
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: DeviceRegion) => r.x + MARGIN;
  const ry = (r: DeviceRegion) => r.y + MARGIN;

  // --- Supply bar geometry ---------------------------------------------
  const pw = state && power ? power : null;
  const SUP = pw ? SUPPLY_H : 0;      // the legend moves down by this much
  const barX = MARGIN;
  const barW = anatomy.width;
  const sinkY = H + 1.2;
  const srcY = sinkY + ROW_H;
  const lay = pw && state ? supplyLayout(state, pw.desktop, pw.domainW, barW) : null;
  const helping = !!state && batteryHelping(state);
  const sourceFill = (id: string) => (id === "battery" ? (helping ? WARN_FILL : PACK_FILL) : WALL_FILL);
  const fits = (text: string, len: number) => text.length * CHAR_W * BAR_FONT + 0.8 <= len;
  const watts = (v: number) => `${Math.round(v)} W`;
  const wallName = pw?.desktop ? "PSU" : "charger";
  const ratingX = pw ? barX + Math.min(1, pw.ratingW / pw.domainW) * barW : 0;
  const showRating = !!pw && !!state && state.acInputW > 0;
  const supplySentence = lay
    ? lay.sources.length === 0
      ? "Power supply: the machine is off, nothing is drawn."
      : `Power supply. From: ${lay.sources
          .map((n) => `${SOURCE_LABEL[n.name as SourceId]} ${watts(n.value)}`)
          .join(", ")}${helping ? ` (${BATTERY_HELPING})` : ""}. To: ${lay.sinks
          .map((n) => `${SINK_LABEL[n.name as SinkId]} ${watts(n.value)}`)
          .join(", ")}. The two rows are the same length.`
    : "";
  // Where a ribbon meets its zone's bottom edge: of the two corners and the
  // middle, the x whose drop to the bar passes through the fewest labels of
  // the zones underneath (labels and temperatures are centred in a zone).
  const ribbonAnchor = (zone: DeviceRegion): number => {
    const bottom = zone.y + zone.h;
    const below = anatomy.regions.filter((r) => r.id !== zone.id && r.y >= bottom - 0.01);
    const hits = (x: number) =>
      below.filter((r) => {
        const half = Math.max(2.5, (r.label.length * 0.62 * 1.9) / 2) + 0.8;
        const cx = r.x + r.w / 2;
        return x >= r.x && x <= r.x + r.w && Math.abs(x - cx) <= Math.min(half, r.w / 2);
      }).length;
    const inset = Math.min(2.5, zone.w / 4);
    const options = [zone.x + inset, zone.x + zone.w - inset, zone.x + zone.w / 2];
    let best = options[0];
    for (const x of options) if (hits(x) < hits(best)) best = x;
    return best + MARGIN;
  };
  const cpuRegion = anatomy.regions.find((r) => r.id === "cpu");
  const frac = pw && state ? boostFraction(state, pw.boostWindowS) : 0;
  const engineWatts = (id: string): number | null => {
    if (!state || !pw) return null;
    if (id === "cpu") return state.cpuPowerW;
    if (id === "gpu") return pw.hasGpu ? state.gpuPowerW : null;
    return pw.hasNpu ? state.npuPowerW : null;
  };

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={`0 0 ${W} ${H + 10 + SUP}`}
      aria-label={`${anatomy.name} thermal map`}
      onClick={() => onSelect?.(null)}
    >
      {dustPct > 0 && (
        <defs>
          <pattern id="dust-hatch" width={1.2} height={1.2} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <line x1={0.3} y1={0} x2={0.3} y2={1.2} stroke="#d9c7a3" strokeWidth={0.45} />
          </pattern>
        </defs>
      )}
      <rect
        x={0.5} y={0.5} width={W - 1} height={H - 1} rx={1.5}
        fill="#0d1420" stroke="#1f2935" strokeWidth={0.6}
      />
      {underlay && xray !== "schematic" && (
        <image
          href={underlay}
          x={MARGIN}
          y={MARGIN}
          width={W - 2 * MARGIN}
          height={H - 2 * MARGIN}
          preserveAspectRatio="xMidYMid slice"
          opacity={xray === "photo" ? 1 : 0.85}
        />
      )}
      {state && state.poweredOn && state.fanRpmPct > 0 && xray !== "photo" && (
        <g
          className="flowline-group"
          stroke="#2596be"
          strokeWidth={0.5}
          opacity={0.7}
        >
          {[14, 30, 46].map((y) => (
            <line
              key={y}
              className="flowline"
              x1={4} y1={y} x2={W - 4} y2={y}
              style={{ animationDuration: `${Math.max(0.6, 6 - state.fanRpmPct / 20)}s` }}
            />
          ))}
        </g>
      )}
      <g opacity={xray === "photo" ? 0.12 : xray === "hybrid" ? 0.6 : 1}>
      {anatomy.regions.map((r) => {
        const temp = state?.regionTemps[r.id] ?? T_MIN;
        const isSel = r.id === selected;
        const isSkin = r.kind === "skin";
        // In contact mode the cap acts on what the hand feels, so that is
        // the number that puts the zone "at cap".
        const skinHot = isSkin && (state ? governedC(state, capMode) : temp) >= SKIN_CAP - 1;
        // Both numbers on the wide skin strip of the laptops (DCI-105).
        const skinLine = isSkin && state && state.poweredOn && r.w >= 60 && r.h >= 5.5 && r.h < 8;
        const fill = tempColor(temp);
        const ink = inkFor(fill);
        const isEngine = !!pw && ENGINE_IDS.includes(r.id);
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
              onSelect?.(isSel ? null : r.id);
            }}
          >
            <rect
              x={rx(r)} y={ry(r)} width={r.w} height={r.h} rx={0.8}
              fill={fill}
              stroke={isSel ? "var(--accent)" : skinHot ? "#ffffff" : "#0d1420"}
              strokeWidth={isSel ? 0.6 : skinHot ? 0.5 : 0.3}
              strokeDasharray={skinHot ? "1.2 0.8" : undefined}
            />
            {dustPct > 0 && r.kind === "cooling" && (
              <rect
                className="dust-hatch"
                x={rx(r)} y={ry(r)} width={r.w} height={r.h} rx={0.8}
                fill="url(#dust-hatch)"
                opacity={Math.min(0.75, 0.25 + dustPct / 100)}
              >
                <title>{`Dust: ${dustPct}% of the airflow lost`}</title>
              </rect>
            )}
            {showLabel && !showVLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + (r.h < 6 ? r.h / 2 + hSize * 0.35 : skinLine ? 2.2 : 2.4)}
                textAnchor="middle"
                fill={ink}
                fontSize={Math.max(hSize, 1.0)}
                fontWeight={600}
                letterSpacing={0.1}
              >
                {skinHot ? `${r.label} — AT CAP` : r.label}
              </text>
            )}
            {skinLine && (
              <text
                className="skin-feel"
                data-feel={state.skinContactC == null ? "not-stated" : state.onLap ? "long" : "brief"}
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h - 1.2}
                textAnchor="middle"
                fill={ink}
                fontSize={1.5}
                fontWeight={600}
              >
                {skinZoneLabel(state)}
              </text>
            )}
            {showVLabel && (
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
            {r.w >= 12 && r.h >= 8 && state && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h - (isEngine ? 3.7 : 1.6)}
                textAnchor="middle"
                fill={ink}
                fontSize={1.7}
                fontWeight={700}
              >
                {temp.toFixed(0)}°
              </text>
            )}
            {isEngine && r.w >= 12 && r.h >= 8 && state && (
              <text
                className="engine-watts"
                data-engine={r.id}
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h - 1.4}
                textAnchor="middle"
                fill={ink}
                fontSize={1.7}
                fontWeight={700}
              >
                {r.id === "cpu" && pw!.cpuStep ? stepLabel(pw!.cpuStep) : engineLabel(engineWatts(r.id))}
              </text>
            )}
            {isEngine && r.id === "cpu" && r.h >= 11 && state && state.poweredOn && frac > 0 && (
              <text
                className="boost-caption"
                x={rx(r) + r.w / 2}
                y={ry(r) + 4.7}
                textAnchor="middle"
                fill={ink}
                fontSize={1.4}
              >
                {boostCaption(pw!.level, state.boostLeftS, pw!.draining)}
              </text>
            )}
          </g>
        );
      })}
      </g>
      {/* The PL2 boost window on the CPU's top edge. Outside the fading group,
          so it stays at full strength over a photo. */}
      {pw && state && state.poweredOn && cpuRegion && (
        <g className="boost-bar" pointerEvents="none">
          <title>{`PL2 boost window: ${state.boostLeftS.toFixed(0)} of ${pw.boostWindowS} s left (the window is an estimate)`}</title>
          <rect
            className="boost-track"
            x={rx(cpuRegion) + 0.8} y={ry(cpuRegion) + 0.2}
            width={cpuRegion.w - 1.6} height={0.5} rx={0.25}
            fill="#0d1420" stroke="#ffffff" strokeWidth={0.12}
          />
          {frac > 0 && (
            <rect
              className="boost-fill"
              x={rx(cpuRegion) + 0.8} y={ry(cpuRegion) + 0.2}
              width={(cpuRegion.w - 1.6) * frac} height={0.5} rx={0.25}
              fill="#ffffff"
            />
          )}
        </g>
      )}
      {/* Where the watts come from and go: loads over sources, one scale. */}
      {pw && lay && (
        <g className="supply" role="img" aria-label={supplySentence}>
          <rect
            x={0.5} y={H + 0.2} width={W - 1} height={SUP - 0.6} rx={1.5}
            fill="#0d1420" stroke="#1f2935" strokeWidth={0.6}
          />
          {lay.sources.length === 0 && (
            <text x={barX} y={sinkY + ROW_H + 0.5} fill="#c9d4e3" fontSize={BAR_FONT}>
              Off: no watts in, none out
            </text>
          )}
          {/* Thin ribbons from each engine's share of the bar up to its zone,
              and to the battery while it charges. */}
          <g className="supply-ribbons" fill="none" pointerEvents="none">
            {lay.sinks
              .filter((n) => ["cpu", "gpu", "npu", "charge"].includes(n.name))
              .map((n, k) => {
                const target = anatomy.regions.find(
                  (r) => r.id === (n.name === "charge" ? "battery" : n.name),
                );
                if (!target) return null;
                const x0 = barX + n.y + n.height / 2;
                const x1 = ribbonAnchor(target);
                const y1 = ry(target) + target.h;
                // Each ribbon turns in its own lane under the lowest zone.
                const lane = H - 0.9 - k * 0.7;
                const dir = x0 >= x1 ? 1 : -1;
                const r = Math.min(0.8, Math.abs(x0 - x1) / 2);
                const d =
                  `M${x1},${y1} V${lane - r} Q${x1},${lane} ${x1 + dir * r},${lane} ` +
                  `H${x0 - dir * r} Q${x0},${lane} ${x0},${lane + r} V${sinkY}`;
                return (
                  <g key={n.name} data-ribbon={n.name}>
                    <path d={d} stroke="#0d1420" strokeWidth={0.8} opacity={0.6} />
                    <path d={d} stroke="#ffffff" strokeWidth={0.3} />
                    <circle cx={x1} cy={y1} r={0.5} fill="#ffffff" stroke="#0d1420" strokeWidth={0.15} />
                  </g>
                );
              })}
          </g>
          {/* Loads. Each is split by the source paying for it. */}
          {lay.bands.map((b) => (
            <rect
              key={`${b.from}-${b.to}`}
              data-supply="band" data-from={b.from} data-to={b.to}
              x={barX + b.y1} y={sinkY} width={b.width} height={ROW_H}
              fill={sourceFill(b.from)}
            />
          ))}
          {lay.sinks.map((n) => {
            const label = `${SINK_LABEL[n.name as SinkId]} ${watts(n.value)}`;
            const shown = fits(label, n.height) ? label : fits(watts(n.value), n.height) ? watts(n.value) : "";
            return (
              <g key={n.name}>
                <title>{`${label}${n.enlarged ? " (drawn wider than scale so it can be seen)" : ""}`}</title>
                <rect
                  data-supply="sink" data-id={n.name}
                  x={barX + n.y} y={sinkY} width={n.height} height={ROW_H}
                  fill="none" stroke="#0d1420" strokeWidth={0.25}
                  strokeDasharray={n.enlarged ? "0.3 0.3" : undefined}
                />
                {shown && (
                  <text
                    x={barX + n.y + n.height / 2} y={sinkY + ROW_H - 0.65}
                    textAnchor="middle" fontSize={BAR_FONT} fontWeight={600}
                    fill={inkFor(WALL_FILL)}
                  >
                    {shown}
                  </text>
                )}
              </g>
            );
          })}
          {/* Sources. */}
          {lay.sources.map((n) => {
            const label = `${SOURCE_LABEL[n.name as SourceId]} ${watts(n.value)}`;
            const fill = sourceFill(n.name);
            return (
              <g key={n.name}>
                <title>{label}</title>
                <rect
                  data-supply="source" data-id={n.name}
                  x={barX + n.y} y={srcY} width={n.height} height={ROW_H}
                  fill={fill} stroke="#0d1420" strokeWidth={0.25}
                />
                {fits(label, n.height) && (
                  <text
                    x={barX + n.y + n.height / 2} y={srcY + ROW_H - 0.65}
                    textAnchor="middle" fontSize={BAR_FONT} fontWeight={600}
                    fill={inkFor(fill)}
                  >
                    {label}
                  </text>
                )}
              </g>
            );
          })}
          {showRating && (
            <g className="supply-rating">
              <line
                x1={ratingX} y1={srcY - 0.4} x2={ratingX} y2={srcY + ROW_H + 0.9}
                stroke="#ffffff" strokeWidth={0.3}
              />
              <text
                x={ratingX > barX + barW / 2 ? ratingX - 0.6 : ratingX + 0.6}
                y={srcY + ROW_H + 2.2}
                textAnchor={ratingX > barX + barW / 2 ? "end" : "start"}
                fill="#c9d4e3" fontSize={BAR_FONT}
              >
                {`${wallName} rated ${pw.ratingW.toLocaleString("en-US")} W`}
              </text>
            </g>
          )}
          {helping && (() => {
            const pack = lay.sources.find((n) => n.name === "battery");
            if (!pack) return null;
            const end = barX + pack.y + pack.height;
            return (
              <text
                className="supply-helping"
                x={end} y={srcY + ROW_H + 4.3} textAnchor="end"
                fill={WARN_FILL} fontSize={BAR_FONT} fontWeight={600}
              >
                {BATTERY_HELPING}
              </text>
            );
          })()}
          <text
            x={barX} y={srcY + ROW_H + 4.3}
            fill="#c9d4e3" fontSize={BAR_FONT}
          >
            watts out, over watts in
          </text>
        </g>
      )}
      {/* Fixed color legend with the skin cap marked. */}
      <g transform={`translate(0 ${SUP})`}>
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
        {(() => {
          const capX = MARGIN + ((SKIN_CAP - T_MIN) / (T_MAX - T_MIN)) * 60;
          return (
            <g>
              <line x1={capX} y1={H + 0.6} x2={capX} y2={H + 4} stroke="#fff" strokeWidth={0.35} />
              <text x={capX} y={H + 6.6} textAnchor="middle" fill="#8fa3bd" fontSize={1.6}>
                skin cap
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
        <text x={W - MARGIN} y={H + 6.6} textAnchor="end" fill="#8494aa" fontSize={1.7}>
          service view · click a zone for its story
        </text>
      </g>
    </svg>
    </MapFrame>
  );
}

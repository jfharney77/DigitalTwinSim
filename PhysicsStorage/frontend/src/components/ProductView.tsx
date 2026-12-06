import type { MapRegion, ProductMap, SimState } from "../types";
import { MapFrame, useAccessibleMap } from "@twinsim/twin-ui";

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

export function ProductView({
  anatomy,
  state,
  selected,
  onSelect,
  underlay,
  xray = "schematic",
}: {
  anatomy: ProductMap;
  state: SimState | null;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  underlay?: string | null;
  xray?: "schematic" | "hybrid" | "photo";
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
      viewBox={`0 0 ${W} ${H + 10}`}
      aria-label={`${anatomy.name} load map`}
      onClick={() => onSelect?.(null)}
    >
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
      {state && state.iopsDeliveredK > 0 && xray !== "photo" && (
        <line
          className="flowline"
          x1={50} y1={5} x2={50} y2={H - 6}
          stroke="#7fbf5a"
          strokeWidth={0.9}
          opacity={0.8}
          style={{ animationDuration: `${Math.max(0.4, 6 / Math.max(state.iopsDeliveredK / 200, 0.4))}s` }}
        />
      )}
      {state?.rebuilding && (
        <g stroke="#e8c33d" strokeWidth={0.6} opacity={0.8}>
          {[30, 50, 70].map((x) => (
            <line
              key={x}
              className="flowline"
              x1={x} y1={H - 20} x2={x + 12} y2={H - 8}
              style={{ animationDuration: "1.2s" }}
            />
          ))}
        </g>
      )}
      <g opacity={xray === "photo" ? 0.12 : xray === "hybrid" ? 0.6 : 1}>
      {anatomy.regions.map((r) => {
        const load = state?.regionLoad[r.id] ?? 0;
        const isSel = r.id === selected;
        const over = load > 100;
        const fill = loadColor(load);
        const ink = inkFor(fill);
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.42, (r.w - 1.4) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.0 && hSize >= 0.95;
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
                {load.toFixed(0)}%
              </text>
            )}
          </g>
        );
      })}
      </g>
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

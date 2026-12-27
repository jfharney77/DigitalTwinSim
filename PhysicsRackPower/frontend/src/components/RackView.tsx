import type { Phase, RackMap, SimState } from "../types";
import { MapFrame, useAccessibleMap } from "@twinsim/twin-ui";

// The rack elevation: load slots painted by phase assignment (click to
// cycle A → B → C), phase strips and the UPS layer painted by live
// watts. The diagram stays dark — it is the diagram.

export const PHASE_COLOR: Record<Phase, string> = {
  A: "#2596be", // blue
  B: "#e8c33d", // amber
  C: "#4caf7d", // green
};

function loadFill(phase: Phase, watts: number, dark: boolean): string {
  if (dark || watts <= 0) return "#141b26";
  return PHASE_COLOR[phase];
}

export function RackView({
  anatomy,
  state,
  phases,
  labels,
  watts,
  selected,
  onSelect,
  onCycleLoad,
  cords,
}: {
  anatomy: RackMap;
  state: SimState | null;
  phases: Phase[]; // current phase per load slot (config-level truth)
  labels: string[];
  watts: number[];
  selected: string | null;
  onSelect: (id: string | null) => void;
  onCycleLoad: (index: number) => void;
  cords?: string[]; // two PDUs: "A+B", "A" or "B" per slot
}) {
  // The keyboard and screen-reader structure of the map (twin-ui: a11y/).
  const a11yMap = useAccessibleMap({ name: anatomy.name, regions: anatomy.regions, selected, onSelect });
  const rw = state?.regionWatts ?? {};
  const tripped = new Set(state?.trippedPhases ?? []);
  const rackDark = state ? !state.rackPowered : false;

  // A strip lit in its phase colour needs dark ink; amber in particular
  // swallows the light label colour used on the dark slots.
  const stripLit = (strip: Phase | null, live: number) =>
    strip !== null && !tripped.has(strip) && live > 0;
  const FOOTER = 3; // room under the map for the annotation line

  const phaseOf = (id: string): Phase | null =>
    id === "pdu-a" ? "A" : id === "pdu-b" ? "B" : id === "pdu-c" ? "C" : null;

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      className="rack-svg tw-map"
      viewBox={`0 0 ${anatomy.width} ${anatomy.height + FOOTER}`}
      aria-label="Rack power-layer elevation"
    >
      <rect
        x={0} y={0} width={anatomy.width} height={anatomy.height + FOOTER}
        rx={1.5} fill="#0d1420" stroke="#1f2935" strokeWidth={0.4}
      />
      {anatomy.regions.map((r) => {
        const isLoad = r.kind === "load";
        const idx = isLoad ? Number(r.id.split("-")[1]) - 1 : -1;
        const live = rw[r.id] ?? 0;
        const strip = phaseOf(r.id);
        let fill = "#141b26";
        let stroke = "#2a3644";
        if (isLoad && idx >= 0) {
          fill = loadFill(phases[idx] ?? "A", watts[idx] ?? 0, rackDark);
          if ((watts[idx] ?? 0) > 0 && !rackDark && state) {
            const p = phases[idx];
            // With two PDUs a trip on one leaves a two-cord slot lit: the
            // engine's live watts say which slots are dark.
            if (p && (state.feeds ? live <= 0 : tripped.has(p))) fill = "#3a1512";
          }
        } else if (strip) {
          fill = tripped.has(strip)
            ? "#3a1512"
            : live > 0
              ? PHASE_COLOR[strip]
              : "#141b26";
          stroke = PHASE_COLOR[strip];
        } else if (r.kind === "ups") {
          fill = state?.onBattery ? "#7a4a12" : live > 0 ? "#1d2a3a" : "#141b26";
        } else if (r.kind === "battery") {
          fill = (state?.batteryOutputW ?? 0) > 0 ? "#7a4a12" : "#141b26";
        }
        const isSel = selected === r.id;
        // Light text wears a dark halo: the slot under it is translucent and
        // amber when loaded, so no single text colour holds (DCI-035).
        const halo = { stroke: "#0d1420", strokeWidth: 0.55, strokeLinejoin: "round" as const, paintOrder: "stroke" as const };
        const lit = strip ? stripLit(strip, live) : false;
        const two = strip ? state?.feeds : undefined;
        return (
          <g
            key={r.id}
            {...a11yMap.region(r.id)}
            onClick={() => {
              onSelect(isSel ? null : r.id);
              if (isLoad && idx >= 0) onCycleLoad(idx);
            }}
            style={{ cursor: "pointer" }}
          >
            <rect
              x={r.x} y={r.y} width={r.w} height={r.h} rx={0.8}
              {...(two ? { "data-split": true } : {})}
              fill={fill}
              fillOpacity={isLoad && (watts[idx] ?? 0) > 0 && !rackDark ? 0.55 : 0.9}
              stroke={isSel ? "#ffffff" : stroke}
              strokeWidth={isSel ? 0.5 : 0.3}
            />
            {strip && two ? (
              <>
                {/* TI-046: the strip split between the two PDUs. */}
                {(["A", "B"] as const).map((f, i) => {
                  const half = r.w / 2;
                  const data = two[f];
                  const gone = data.trippedPhases.includes(strip);
                  const w = data.phaseW[strip];
                  const cx = r.x + half * i + half / 2;
                  return (
                    <g key={f} className="pdu-half" data-feed={f}>
                      <rect
                        x={r.x + half * i + 0.25} y={r.y + 0.25}
                        width={half - 0.5} height={r.h - 0.5} rx={0.6}
                        fill={gone ? "#3a1512" : w > 0 ? PHASE_COLOR[strip] : "#141b26"}
                      />
                      <text x={cx} y={r.y + r.h / 2} fontSize={1.4} textAnchor="middle"
                        fill={w > 0 && !gone ? "#0d1420" : "#d7dee8"}
                        fontFamily="ui-monospace, monospace">
                        PDU {f}
                      </text>
                      <text x={cx} y={r.y + r.h - 1.6} fontSize={1.5} textAnchor="middle"
                        fill={w > 0 && !gone ? "#0d1420" : "#d7dee8"}
                        fontFamily="ui-monospace, monospace">
                        {gone ? "TRIP" : !data.energised ? "OFF" : w.toFixed(0)}
                      </text>
                    </g>
                  );
                })}
                <text x={r.x + r.w / 2} y={r.y + 3.2} fontSize={1.6} textAnchor="middle"
                  fill="#d7dee8" {...halo} fontFamily="ui-monospace, monospace">
                  {r.label}
                </text>
              </>
            ) : strip ? (
              <>
                <text
                  x={r.x + r.w / 2}
                  y={r.y + r.h / 2 + 0.8}
                  fontSize={2.0}
                  textAnchor="middle"
                  fill={lit ? "#0d1420" : "#d7dee8"}
                  {...(lit ? {} : halo)}
                  fontFamily="ui-monospace, monospace"
                >
                  {r.label}
                </text>
                <text
                  x={r.x + r.w / 2}
                  y={r.y + r.h - 1.6}
                  fontSize={2.0}
                  textAnchor="middle"
                  fill={lit ? "#0d1420" : "#9fb0c3"}
                  {...(lit ? {} : halo)}
                  fontFamily="ui-monospace, monospace"
                >
                  {tripped.has(strip) ? "TRIPPED" : `${live.toFixed(0)} W`}
                </text>
              </>
            ) : (
              <>
                <text
                  x={r.x + 1.4}
                  y={r.y + r.h / 2 + 1.1}
                  fontSize={2.6}
                  fill="#d7dee8"
                  {...halo}
                  fontFamily="ui-monospace, monospace"
                >
                  {isLoad && idx >= 0
                    ? `${labels[idx] ?? r.label} · ${(watts[idx] ?? 0).toFixed(0)} W · ${phases[idx] ?? "?"}${
                        cords && (watts[idx] ?? 0) > 0 ? ` · PDU ${cords[idx]}` : ""
                      }`
                    : r.label}
                </text>
                {!isLoad && (
                  <text
                    x={r.x + r.w - 1.4}
                    y={r.y + r.h - 1.6}
                    fontSize={2.4}
                    textAnchor="end"
                    fill="#9fb0c3"
                    {...halo}
                    fontFamily="ui-monospace, monospace"
                  >
                    {`${live.toFixed(0)} W`}
                  </text>
                )}
              </>
            )}
          </g>
        );
      })}
      {/* Feed direction annotations */}
      <text x={2} y={anatomy.height + FOOTER - 1} fontSize={2.2} fill="#8494aa"
        fontFamily="ui-monospace, monospace">
        {state?.feeds
          ? "UPS BACKS PDU A ONLY · CLICK A SLOT TO CYCLE ITS PHASE"
          : "UPS FEEDS THE PHASES · CLICK A SLOT TO CYCLE ITS PHASE"}
      </text>
    </svg>
    </MapFrame>
  );
}

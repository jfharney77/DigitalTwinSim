import { MapFrame, useAccessibleMap } from "@twinsim/twin-ui";
import { useId, useMemo } from "react";
import type { ReactNode } from "react";
import {
  SCENES, ZONE_COLS, ZONE_COUNT, ZONE_ROWS, floorLevel, textGlyphs, zonePlan,
} from "../scenes";
import type { Scene } from "../scenes";
import type { PanelMap, PanelModel, PanelRegion, SimState, ViewingResponse } from "../types";
import { ViewingStrip } from "./ViewingStrip";

// DCI-062: the U4025QW class is a 5120 × 2160 (21:9) panel on a 2500R
// curve. The map's screen region is already wider than 21:9 (it is a
// stylized drawing for every class), so the class keeps it and the curve is
// drawn as a slight bow in the top and bottom bezel, labelled as face-on.
// DCI-312: the S3425DW class is 3440 × 1440 on an 1800R curve, drawn the
// same way. The value is the curve as Dell lists it, for the label.
const CURVED: Partial<Record<PanelModel, string>> = {
  "ipsblack-40": "2500R", "va-34c": "1800R",
};

// The monitor drawn face-on. The screen shows a small scene for the content
// profile (src/scenes.ts) and, on the mini-LED class, the backlight behind
// it: a 20×10 cell grid stands in for the 2,000 real zones (10× scale,
// labeled). The zones under the scene's bright parts are driven, the rest
// sit at the dimming floor, and a driven zone that is mostly black shows
// the light it spills as a halo. Edge-lit draws one uniform glow fed from a
// bottom strip. Standby goes dark.
//
// How MANY zones are driven comes from the trace's litFraction; the scene
// only decides which ones. Nothing here is random. The scenes and the halo
// are illustrations: the engine models no pixels and no halo optics.

// How much of the backlight the drawn LCD blocks where the picture is
// black (a drawing choice, so that lit zones still read behind black).
const SHUTTER = 0.35;
const PICTURE = "#f2f6ff";
// How much stronger than life the room-light veil is drawn (DCI-397).
const VEIL_GAIN = 40;

function Picture({ scene, panel, aspect }: {
  scene: Scene; panel: PanelRegion; aspect: number;
}) {
  const X = (x: number) => panel.x + x * panel.w;
  const Y = (y: number) => panel.y + y * panel.h;
  const out: ReactNode[] = [
    <rect key="bg" x={panel.x} y={panel.y} width={panel.w} height={panel.h}
          fill={PICTURE} fillOpacity={scene.background} />,
  ];
  scene.prims.forEach((p, i) => {
    const fill = p.ink ? "#000" : p.color ?? PICTURE;
    const fillOpacity = p.ink ? 1 - p.Y : p.Y;
    if (p.kind === "disc") {
      out.push(<circle key={i} cx={X(p.cx)} cy={Y(p.cy)} r={p.r * panel.h}
                       fill={fill} fillOpacity={fillOpacity} />);
    } else if (p.kind === "rect") {
      out.push(<rect key={i} x={X(p.x)} y={Y(p.y)} width={p.w * panel.w}
                     height={p.h * panel.h} fill={fill} fillOpacity={fillOpacity} />);
    } else {
      out.push(
        <g key={i} fill={fill} fillOpacity={fillOpacity}>
          {textGlyphs(p, aspect).map((g, k) => (
            <rect key={k} x={X(g.x)} y={Y(g.y)} width={g.w * panel.w}
                  height={g.h * panel.h} />
          ))}
        </g>,
      );
    }
  });
  return <>{out}</>;
}

interface Props {
  anatomy: PanelMap;
  state: SimState | null;
  model: PanelModel;
  isMiniled: boolean;
  dimming: boolean;
  // The engine's zone_floor_fraction (GET /api/constants); null until it
  // has loaded, and undriven zones are then drawn dark.
  zoneFloor: number | null;
  selected: string | null;
  onSelect: (id: string | null) => void;
  // DCI-312: GET /api/viewing; the strip under the panel is drawn only for
  // the class it describes, when the trace carries a seat.
  viewing?: ViewingResponse | null;
}

export function MonitorView({
  anatomy, state, model, isMiniled, dimming, zoneFloor, selected, onSelect, viewing,
}: Props) {
  // The keyboard and screen-reader structure of the map (twin-ui: a11y/).
  const a11yMap = useAccessibleMap({ name: anatomy.name, regions: anatomy.regions, selected, onSelect });
  const uid = useId().replace(/[^a-zA-Z0-9_-]/g, "");
  const on = state?.on ?? false;
  const lit = state?.litFraction ?? 0;
  const content = state?.content ?? "mixed";
  const brightness = (state?.brightnessPct ?? 0) / 100;
  const hdr = content === "hdr";
  const scene = SCENES[content];

  const panel = anatomy.regions.find((r) => r.id === "panel");
  const curved = !!CURVED[model];
  const shelf = anatomy.regions.filter((r) => r.y > 48);
  const backlight = anatomy.regions.find((r) => r.id === "backlight");
  const vb = `0 0 ${anatomy.width} ${anatomy.height}`;
  const aspect = panel ? panel.w / panel.h : undefined;

  const plan = useMemo(
    () => (isMiniled ? zonePlan(content, lit, dimming, aspect) : null),
    [isMiniled, content, lit, dimming, aspect],
  );

  const glow = on ? 0.15 + 0.75 * brightness * (isMiniled && dimming ? lit : 1) : 0;
  // Drawn level of the picture where its zone is driven, and the factor an
  // undriven zone sits at (from the engine's dimming floor).
  const level = 0.25 + 0.75 * brightness;
  const floor = floorLevel(zoneFloor ?? 0);
  const drivenAlpha = 0.85 * (0.25 + 0.65 * brightness);
  const zw = panel ? panel.w / ZONE_COLS : 0;
  const zh = panel ? panel.h / ZONE_ROWS : 0;
  const zx = (i: number) => (panel ? panel.x + (i % ZONE_COLS) * zw : 0);
  const zy = (i: number) => (panel ? panel.y + Math.floor(i / ZONE_COLS) * zh : 0);
  const cells = plan ? plan.driven.map((_, i) => i) : [];
  const haloCount = plan ? plan.halo.filter(Boolean).length : 0;

  const seen = state?.contrastSeen ?? null;
  const veil = seen !== null && (state?.reflectedNits ?? 0) > 0
    ? Math.min(0.6, VEIL_GAIN / seen) : 0;

  let caption = "";
  if (on && isMiniled && plan) {
    caption = dimming
      ? `${scene.caption}: ${Math.round(lit * 100)}% of zones lit`
      : `${scene.caption}: local dimming off, every zone lit`;
  } else if (on) {
    caption = `${scene.caption}: one edge strip lights the whole picture`;
  }

  return (
    <>
    <MapFrame map={a11yMap}>
    <svg {...a11yMap.svgProps} viewBox={vb} className="monitor-view tw-map"
         aria-label="Monitor front view"
         data-zones-driven={on && plan ? plan.n : undefined}>
      {panel && plan && on && (
        <defs>
          <radialGradient id={`${uid}-halo`}>
            <stop offset="0" stopColor="#dbe8ff" stopOpacity={1} />
            <stop offset="1" stopColor="#dbe8ff" stopOpacity={0} />
          </radialGradient>
          <clipPath id={`${uid}-driven`}>
            {cells.filter((i) => plan.driven[i]).map((i) => (
              <rect key={i} x={zx(i)} y={zy(i)} width={zw} height={zh} />
            ))}
          </clipPath>
          <clipPath id={`${uid}-floor`}>
            {cells.filter((i) => !plan.driven[i]).map((i) => (
              <rect key={i} x={zx(i)} y={zy(i)} width={zw} height={zh} />
            ))}
          </clipPath>
        </defs>
      )}
      {/* Bezel */}
      {panel && (
        <g {...a11yMap.region("panel")}
           onClick={() => onSelect(selected === "panel" ? null : "panel")}
           style={{ cursor: "pointer" }}>
          {curved ? (
            <path className="bezel-curved"
                  d={`M ${panel.x - 1.5} ${panel.y - 1.5}
                      Q ${panel.x + panel.w / 2} ${panel.y + 0.6} ${panel.x + panel.w + 1.5} ${panel.y - 1.5}
                      L ${panel.x + panel.w + 1.5} ${panel.y + panel.h + 1.5}
                      Q ${panel.x + panel.w / 2} ${panel.y + panel.h + 2.6} ${panel.x - 1.5} ${panel.y + panel.h + 1.5} Z`}
                  fill="#0b0e13" stroke={selected === "panel" ? "#3f8cff" : "#2a3140"}
                  strokeWidth={0.5} />
          ) : (
            <rect x={panel.x - 1.5} y={panel.y - 1.5}
                  width={panel.w + 3} height={panel.h + 3} rx={1.2}
                  fill="#0b0e13" stroke={selected === "panel" ? "#3f8cff" : "#2a3140"}
                  strokeWidth={0.5} />
          )}
          {/* Screen field */}
          <rect x={panel.x} y={panel.y} width={panel.w} height={panel.h}
                fill="#05070a" />
          {/* Edge-lit: one uniform backlight, the picture, the strip itself */}
          {!isMiniled && on && (
            <g className="edge-picture">
              <rect x={panel.x} y={panel.y} width={panel.w} height={panel.h}
                    fill={`rgba(190,215,255,${glow * 0.5})`} />
              <rect x={panel.x} y={panel.y} width={panel.w} height={panel.h}
                    fill="#000" fillOpacity={SHUTTER} />
              <g opacity={level}>
                <Picture scene={scene} panel={panel} aspect={aspect!} />
              </g>
              <rect x={panel.x} y={panel.y + panel.h - 1.2} width={panel.w}
                    height={1.2} fill={`rgba(120,190,255,${0.3 + brightness * 0.7})`} />
            </g>
          )}
          {/* Mini-LED: backlight zones, then the picture, then the halo */}
          {isMiniled && on && plan && (
            <>
              <g className="zone-backlight">
                {cells.map((i) => {
                  const driven = plan.driven[i];
                  return (
                    <rect key={i}
                          className={driven ? "zone-cell zone-driven" : "zone-cell zone-floor"}
                          x={zx(i) + 0.15} y={zy(i) + 0.15}
                          width={zw - 0.3} height={zh - 0.3} rx={0.2}
                          fill={hdr && driven
                            ? `rgba(255,250,230,${0.9 * brightness + 0.1})`
                            : `rgba(150,195,255,${drivenAlpha * (driven ? 1 : floor)})`} />
                  );
                })}
              </g>
              <rect x={panel.x} y={panel.y} width={panel.w} height={panel.h}
                    fill="#000" fillOpacity={SHUTTER} />
              <g className="zone-halos">
                {cells.filter((i) => plan.halo[i]).map((i) => (
                  <rect key={i} className="zone-halo"
                        x={zx(i)} y={zy(i)} width={zw} height={zh}
                        fill={`url(#${uid}-halo)`} fillOpacity={0.15 + 0.2 * brightness} />
                ))}
              </g>
              {plan.n > 0 && (
                <g className="zone-picture" clipPath={`url(#${uid}-driven)`} opacity={level}>
                  <Picture scene={scene} panel={panel} aspect={aspect!} />
                </g>
              )}
              {plan.n < ZONE_COUNT && floor > 0 && (
                <g clipPath={`url(#${uid}-floor)`} opacity={level * floor}>
                  <Picture scene={scene} panel={panel} aspect={aspect!} />
                </g>
              )}
            </>
          )}
          {/* DCI-397: the room's light on the screen, a grey veil over the
              whole picture that lifts the black. Its opacity is 40 times
              black over white as the viewer sees them (a drawing choice, so
              a 1:311 veil is visible at all), capped at 0.6. */}
          {on && veil > 0 && (
            <rect className="room-veil" x={panel.x} y={panel.y}
                  width={panel.w} height={panel.h}
                  fill="#c9ced6" fillOpacity={veil} pointerEvents="none" />
          )}
          {!on && (
            <text x={panel.x + panel.w / 2} y={panel.y + panel.h / 2}
                  textAnchor="middle" fontSize={2.6} fill="#3a4354"
                  fontFamily="ui-monospace, monospace">
              STANDBY · {state ? state.acPowerW.toFixed(1) : "0.3"} W
            </text>
          )}
          {/* DCI-132: the ambient light sensor on the bottom bezel, with the
              room's light. The lux-to-brightness law is an estimate. */}
          {state?.ambientLux != null && (
            <g className="als-glyph">
              <circle cx={panel.x + panel.w / 2} cy={panel.y + panel.h + 0.75}
                      r={0.55}
                      fill={state.ambientLux >= 200 ? "#f5c542" : "#8fa3c0"} />
              <text x={panel.x + panel.w / 2 + 1.2} y={panel.y + panel.h + 1.25}
                    fontSize={1.5} fill="#d5e0ef"
                    fontFamily="ui-monospace, monospace">
                {state.ambientLux >= 200 ? "sun" : "moon"} {state.ambientLux.toFixed(0)} lx
                {state.autoBrightnessPct != null
                  ? ` · auto ${state.autoBrightnessPct.toFixed(0)}% (estimate)`
                  : " · auto off"}
              </text>
            </g>
          )}
        </g>
      )}

      {/* Backlight band label */}
      {backlight && (
        <g onClick={() => onSelect(selected === "backlight" ? null : "backlight")}
           style={{ cursor: "pointer" }}>
          <rect x={backlight.x} y={backlight.y} width={backlight.w}
                height={backlight.h} rx={0.8}
                fill={on ? `rgba(120,190,255,${0.05 + glow * 0.3})` : "#0b0e13"}
                stroke={selected === "backlight" ? "#3f8cff" : "#232a38"}
                strokeWidth={0.4} />
          <text x={backlight.x + 2} y={backlight.y + backlight.h / 2 + 1}
                fontSize={2.4} fill="#d5e0ef"
                fontFamily="ui-monospace, monospace">
            {isMiniled
              ? `BACKLIGHT — 2,000 ZONES (drawn 200, 10× scale) · ${state?.zonesLit ?? 0} lit`
              : curved
                ? `BACKLIGHT — EDGE STRIP · 21:9, ${CURVED[model]} (face-on)`
                : "BACKLIGHT — EDGE STRIP · all or nothing"}
          </text>
        </g>
      )}

      {/* Electronics shelf */}
      {shelf.map((r) => (
        <g key={r.id}
           {...a11yMap.region(r.id)}
           onClick={() => onSelect(selected === r.id ? null : r.id)}
           style={{ cursor: "pointer" }}>
          <rect x={r.x} y={r.y} width={r.w} height={r.h} rx={0.8}
                fill={r.id === "hub" && ((state?.hubOutW ?? 0) > 0 || (state?.downstreamW ?? 0) > 0)
                  ? "rgba(90,200,140,0.18)"
                  : "#10141c"}
                stroke={selected === r.id ? "#3f8cff" : "#232a38"}
                strokeWidth={0.4} />
          <text x={r.x + r.w / 2} y={r.y + r.h / 2 + 0.9}
                textAnchor="middle" fontSize={2.1} fill="#8fa3c0"
                fontFamily="ui-monospace, monospace">
            {r.label}
          </text>
          {r.id === "hub" && (state?.hubOutW ?? 0) > 0 && (
            <text x={r.x + r.w / 2} y={r.y + r.h - 1.2} textAnchor="middle"
                  fontSize={1.9} fill="#5ac88c"
                  fontFamily="ui-monospace, monospace">
              → {state?.hubOutW.toFixed(0)} W to laptop
            </text>
          )}
          {r.id === "hub" && (state?.downstreamW ?? 0) > 0 && (
            <text x={r.x + r.w / 2} y={r.y + 2.2} textAnchor="middle"
                  fontSize={1.7} fill="#5ac88c"
                  fontFamily="ui-monospace, monospace">
              + {state?.downstreamW?.toFixed(0)} W downstream
            </text>
          )}
        </g>
      ))}
    </svg>
    </MapFrame>
    {viewing && viewing.model === model && on && (
      <ViewingStrip data={viewing} state={state} />
    )}
    {caption && (
      <div className="scene-caption">
        <span className="scene-caption-text">{caption}</span>
        {on && seen !== null && (
          <span className="scene-chip room-chip">
            {veil > 0
              ? `room light lifts the black: contrast ${Math.round(seen).toLocaleString("en-US")}:1 (the grey is drawn ${VEIL_GAIN}× too strong, to be visible)`
              : `dark room: contrast ${Math.round(seen).toLocaleString("en-US")}:1, the panel's own`}
          </span>
        )}
        {haloCount > 0 && (
          <span className="scene-chip">
            halo: light from a lit zone spilling onto black (drawn, not modelled)
          </span>
        )}
      </div>
    )}
    </>
  );
}

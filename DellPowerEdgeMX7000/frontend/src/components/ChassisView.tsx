import type {
  ChassisAnatomy,
  ChassisRegion,
  RegionKind,
  SlotState,
} from "../types";
import { ROLE_WORDS, cardWords, tieRows, tieTargets } from "../addressCard";
import type { SlotCard } from "../addressCard";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven chassis map: draws whatever regions the backend sends, so a
// different chassis is data (anatomy.py), not code. The `active` set lights
// regions during playback. The slot lanes are derived from the region ids
// (the `-sN` suffix), never hard-coded. A lane's bay (the sled and its
// mezzanine cards) carries the slot's state from `slotStates`: a failed
// sled's bay is outlined dashed in the error colour and an empty bay is
// drawn hollow. The slot's profile is never dimmed with the bay, because it
// belongs to the slot: that is the lesson. Short ticks, derived from region
// kinds, join each sled's cards to the first Ethernet module to show that
// nothing stands between them.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["profile", "compute", "mezzanine", "fabric", "distribution", "storagefabric", "external", "management", "pool", "cooling", "power"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const SLED_TAG: Record<SlotState, string> = {
  running: "running",
  failed: "FAULT",
  empty: "empty bay",
  standby: "standby, host off",
  deploying: "profile deploying",
  post: "self-test, logged in",
  booting: "booting from SAN",
};

const ERROR = "#e0685a";

function sledOf(id: string): number | null {
  const m = id.match(/-s(\d+)$/);
  return m ? Number(m[1]) : null;
}

interface Lane {
  sled: number;
  x: number;
  y: number;
  w: number;
  h: number;
}

function lanesOf(regions: ChassisRegion[]): Lane[] {
  const by = new Map<number, ChassisRegion[]>();
  for (const r of regions) {
    const s = sledOf(r.id);
    if (s === null || r.kind === "profile") continue;
    by.set(s, [...(by.get(s) ?? []), r]);
  }
  return [...by.entries()]
    .sort((a, b) => a[0] - b[0])
    .map(([sled, rs]) => {
      const x0 = Math.min(...rs.map((r) => r.x));
      const y0 = Math.min(...rs.map((r) => r.y));
      const x1 = Math.max(...rs.map((r) => r.x + r.w));
      const y1 = Math.max(...rs.map((r) => r.y + r.h));
      return { sled, x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
    });
}

// Where each sled's tag chip goes: in its bay, or between the two bays the
// swap involves while a person holds it.
function travellingSleds(tags: (string | null)[], inHand: string | null, lanes: Lane[]) {
  const seated = lanes.flatMap((lane) => {
    const tag = tags[lane.sled - 1];
    return tag ? [{ tag, lane, held: false }] : [];
  });
  const between = lanes[lanes.length - 1];
  return inHand && between
    ? [...seated, { tag: inHand, lane: between, held: true }].sort((a, b) =>
        a.tag.localeCompare(b.tag),
      )
    : seated.sort((a, b) => a.tag.localeCompare(b.tag));
}

export function ChassisView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  slotStates,
  sledTags,
  sledInHand,
  cards,
}: {
  // DCI-306: each slot's four addresses, drawn in its profile; a seated
  // sled's own addresses struck through on its cards. Omit and the map
  // draws as before.
  cards?: SlotCard[];
  anatomy: ChassisAnatomy;
  // What each sled is doing, sled 1 first; omit on pages with no trace.
  slotStates?: SlotState[];
  // Given by the test-by-swapping scenario: draw each sled's service tag where
  // the sled is, so it is seen to travel while the profiles stay put.
  sledTags?: (string | null)[];
  sledInHand?: string | null;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel. Without them the
  // map draws exactly as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
}) {
  // The reader's camera (pan, zoom) until a tour brings its own; then the
  // keyboard and screen-reader structure of the map (twin-ui: a11y/, panzoom/).
  const panZoom = usePanZoom({
    id: anatomy.name,
    width: anatomy.width,
    height: anatomy.height,
    tourCamera,
  });
  const camera = tourCamera ?? panZoom.camera;
  const a11yMap = useAccessibleMap({
    name: anatomy.name,
    regions: anatomy.regions,
    active,
    selected,
    onSelect,
    panZoom,
  });
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: { x: number }) => r.x + MARGIN;
  const ry = (r: { y: number }) => r.y + MARGIN;
  const lanes = lanesOf(anatomy.regions);
  const phaseOf = (sled: number): SlotState | undefined => slotStates?.[sled - 1];
  // A camera box maps to the same framing scaled down, so the whole-map box
  // reproduces the default viewBox exactly and a tween never jumps.
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name}: logical map. Four slot lanes, each a profile, a sled and its mezzanine cards; I/O modules at the right.${
        slotStates
          ? " Slots: " +
            slotStates.map((p, i) => `slot ${i + 1} ${SLED_TAG[p]}`).join(", ") +
            "."
          : ""
      }${cards ? " Addresses: " + cards.map(cardWords).join(". ") + "." : ""}`}
      onClick={() => onSelect?.(null)}
    >
      <rect
        x={0.5}
        y={0.5}
        width={W - 1}
        height={H - 1}
        rx={1.5}
        fill="#0d1420"
        stroke="#1f2935"
        strokeWidth={0.6}
      />
      {/* One band per sled, under everything: a lane is the sled's whole
          world. The plant strips are drawn over the bands because they are
          the only things that cross them. */}
      <g pointerEvents="none">
        {lanes.map((l) => {
          const p = phaseOf(l.sled);
          const failed = p === "failed";
          const removed = p === "empty";
          return (
            <g key={l.sled} className="sled-lane">
              <rect
                x={rx(l) - 0.8}
                y={ry(l) - 0.6}
                width={l.w + 1.6}
                height={l.h + 1.2}
                rx={1}
                fill={removed ? "#0a0f18" : "#111a28"}
                stroke={failed || removed ? ERROR : "#243246"}
                strokeWidth={failed || removed ? 0.35 : 0.2}
                strokeDasharray={failed || removed ? "1.2 0.8" : undefined}
              />
            </g>
          );
        })}
      </g>
      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const look = regionLook?.(r.id);
        const sled = sledOf(r.id);
        const sp =
          sled !== null && r.kind !== "profile" ? phaseOf(sled) : undefined;
        const gone = sp === "empty";
        const failed = sp === "failed" && !isActive;
        // Fit the label to the region: shrink to fit horizontally, fall back
        // to a rotated label for tall-narrow blocks, else tooltip only.
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.55, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.05;
        const showVLabel = !showLabel && !!r.label && r.w >= 2 && vSize >= 1.05;
        const fontSize = hSize;
        const stroke = isSel || isActive ? "var(--accent)" : failed ? ERROR : style.stroke;
        return (
          <g
            key={r.id}
            {...a11yMap.region(r.id)}
            className={isActive ? "an-region region-active" : "an-region"}
            onClick={(e) => {
              e.stopPropagation();
              onSelect?.(isSel ? null : r.id);
            }}
            onMouseMove={(e) => onHover?.(r.id, e.clientX, e.clientY)}
            onMouseLeave={() => onHover?.(null, 0, 0)}
            style={
              look
                ? {
                    opacity: look.opacity * (gone ? 0.25 : 1),
                    transform: `translate(${look.dx}px, ${look.dy}px)`,
                  }
                : gone
                  ? { opacity: 0.25 }
                  : undefined
            }
          >
            <rect
              x={rx(r)}
              y={ry(r)}
              width={r.w}
              height={r.h}
              rx={0.8}
              fill={isActive ? KIND_ACTIVE_FILL[r.kind] : style.fill}
              stroke={stroke}
              strokeWidth={isSel || isActive ? 0.5 : 0.25}
              strokeDasharray={failed || gone ? "1 0.7" : undefined}
            />
            {showVLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h / 2 + vSize * 0.35}
                textAnchor="middle"
                fill={isSel || isActive ? "var(--accent)" : style.text}
                fontSize={vSize}
                letterSpacing={0.2}
                transform={`rotate(-90 ${rx(r) + r.w / 2} ${ry(r) + r.h / 2})`}
              >
                {r.label}
              </text>
            )}
            {showLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + (r.h < 6 ? r.h / 2 + fontSize * 0.35 : 2.6)}
                textAnchor="middle"
                fill={isSel || isActive ? "var(--accent)" : style.text}
                fontSize={fontSize}
                letterSpacing={0.12}
              >
                {r.label}
              </text>
            )}
          </g>
        );
      })}
      {/* No midplane: a tick from each sled's cards straight to the first
          Ethernet module, derived from region kinds. */}
      <g pointerEvents="none" className="direct-ticks">
        {(() => {
          const fabrics = anatomy.regions
            .filter((r) => r.kind === "fabric")
            .sort((a, b) => a.x - b.x);
          const first = fabrics[0];
          if (!first) return null;
          return anatomy.regions
            .filter((r) => r.kind === "mezzanine")
            .map((m) => {
              const sled = sledOf(m.id);
              const st = sled !== null ? phaseOf(sled) : undefined;
              const on = active?.has(m.id) ?? false;
              if (st === "empty") return null;
              const look = regionLook?.(m.id);
              return [0.35, 0.65].map((f) => (
                <line
                  key={`${m.id}-${f}`}
                  x1={rx(m) + m.w}
                  x2={rx(first)}
                  y1={ry(m) + m.h * f}
                  y2={ry(m) + m.h * f}
                  stroke={on ? "var(--accent)" : "#3a6647"}
                  strokeWidth={on ? 0.45 : 0.25}
                  opacity={look ? look.opacity : 1}
                />
              ));
            });
        })()}
      </g>
      {/* DCI-306: the addresses the slot keeps. The card sits in the slot's
          profile and is never dimmed with the bay; a presented line is tied
          to the module that sees it. */}
      {cards && (
        <g pointerEvents="none" className="address-cards">
          {(() => {
            const targets = tieTargets(anatomy.regions);
            return cards.map((card) => {
              const profile = anatomy.regions.find((r) => r.id === `profile-s${card.slot}`);
              const mezz = anatomy.regions.find((r) => r.id === `mezz-s${card.slot}`);
              const lane = lanes.find((l) => l.sled === card.slot);
              if (!profile) return null;
              const pLook = regionLook?.(profile.id);
              const mLook = mezz ? regionLook?.(mezz.id) : undefined;
              const lookStyle = (k?: { opacity: number; dx: number; dy: number }) =>
                k ? { opacity: k.opacity, transform: `translate(${k.dx}px, ${k.dy}px)` } : undefined;
              const rows = lane ? tieRows(lane, [...targets.vmac, ...targets.vwwpn]) : [];
              return (
                <g key={card.slot} className="address-card" data-slot={card.slot} data-look={card.held ? "held" : "presented"}>
                  <g style={lookStyle(pLook)}>
                    {card.lines.map((l, i) => {
                      const y = ry(profile) + 4.6 + i * 1.35;
                      const shown = l.look === "presented";
                      return (
                        <g key={l.text} className="address-line" data-look={l.look}>
                          <rect
                            x={rx(profile) + 0.55}
                            y={y - 0.85}
                            width={0.8}
                            height={0.8}
                            rx={0.15}
                            fill={shown ? "var(--accent)" : "#0d1420"}
                            stroke={shown ? "var(--accent)" : "#aab8cc"}
                            strokeWidth={0.16}
                          />
                          <text
                            x={rx(profile) + 1.7}
                            y={y}
                            fontSize={1.15}
                            fill={shown ? "#f2f6fc" : "#bfcbdc"}
                            stroke="#0d1420"
                            strokeWidth={0.35}
                            strokeLinejoin="round"
                            paintOrder="stroke"
                          >
                            {l.short}
                          </text>
                        </g>
                      );
                    })}
                  </g>
                  {mezz && card.ghost.length > 0 && (
                    <g className="address-ghost" data-tag={card.ghostTag ?? ""} style={lookStyle(mLook)}>
                      {card.ghost.map((l, i) => {
                        const y = ry(mezz) + 4.7 + i * 1.3;
                        return (
                          <g key={l.text}>
                            <text
                              x={rx(mezz) + mezz.w / 2}
                              y={y}
                              textAnchor="middle"
                              fontSize={1.05}
                              fill="#f0b8b0"
                              stroke="#0d1420"
                              strokeWidth={0.35}
                              strokeLinejoin="round"
                              paintOrder="stroke"
                            >
                              {l.short}
                            </text>
                            <line
                              x1={rx(mezz) + 0.4}
                              x2={rx(mezz) + mezz.w - 0.4}
                              y1={y - 0.36}
                              y2={y - 0.36}
                              stroke={ERROR}
                              strokeWidth={0.12}
                            />
                          </g>
                        );
                      })}
                    </g>
                  )}
                  {mezz &&
                    rows.map((rowY, port) => {
                      const ends = (["vmac", "vwwpn"] as const).flatMap((role) => {
                        const line = card.lines.find((l) => l.role === role && l.port === port + 1);
                        const target = targets[role][port];
                        return line && target && line.look === "presented" ? [{ line, target }] : [];
                      });
                      if (ends.length === 0) return null;
                      const far = Math.max(...ends.map((e) => rx(e.target) + e.target.w / 2));
                      return (
                        <g key={port} className="address-tie" style={lookStyle(mLook)}>
                          <line
                            x1={rx(mezz) + mezz.w}
                            x2={far}
                            y1={rowY + MARGIN}
                            y2={rowY + MARGIN}
                            stroke="var(--accent)"
                            strokeWidth={0.16}
                            opacity={0.8}
                          />
                          {ends.map((e) => (
                            <circle
                              key={e.line.text}
                              cx={rx(e.target) + e.target.w / 2}
                              cy={rowY + MARGIN}
                              r={0.5}
                              fill="var(--accent)"
                              stroke="#0d1420"
                              strokeWidth={0.14}
                            >
                              <title>{`${e.line.short} (${ROLE_WORDS[e.line.role]} port ${e.line.port}) seen on ${e.target.id}`}</title>
                            </circle>
                          ))}
                        </g>
                      );
                    })}
                </g>
              );
            });
          })()}
        </g>
      )}
      {/* Each sled's own state, written in its own lane. */}
      {slotStates && (
        <g pointerEvents="none" className="sled-tags">
          {lanes.map((l) => {
            const p = phaseOf(l.sled);
            if (!p) return null;
            const bad = p === "failed" || p === "empty";
            const cpu = anatomy.regions.find((r) => r.id === `sled-s${l.sled}`);
            const tx = cpu ? rx(cpu) + cpu.w / 2 : rx(l) + l.w / 2;
            return (
              <text
                key={l.sled}
                x={tx}
                y={ry(l) + l.h - 1.8}
                textAnchor="middle"
                fontSize={1.7}
                letterSpacing={0.2}
                fill={bad ? ERROR : p === "running" ? "var(--accent)" : "#7d8ea6"}
                // A dark halo under the glyphs: the tag sits on whatever the
                // lane is painted, lit or not (DCI-035).
                stroke="#0d1420"
                strokeWidth={0.5}
                strokeLinejoin="round"
                paintOrder="stroke"
              >
                {SLED_TAG[p]}
              </text>
            );
          })}
        </g>
      )}
      {sledTags && (
        <g pointerEvents="none">
          {travellingSleds(sledTags, sledInHand ?? null, lanes).map(({ tag, lane, held }) => {
            const cpu = anatomy.regions.find((r) => r.id === `sled-s${lane.sled}`);
            if (!cpu) return null;
            // In hand: out in front of the bays, between lanes 3 and 4.
            const x = held ? MARGIN + cpu.x - 1 : rx(cpu) + cpu.w / 2;
            // Seated: between the sled's label above and its state below.
            const y = held ? ry(lane) - 0.6 : ry(lane) + lane.h * 0.47;
            return (
              <g key={tag} className="sled-chip" style={{ transform: `translate(${x}px, ${y}px)` }}>
                <rect
                  x={-6.5}
                  y={-1.7}
                  width={13}
                  height={3.2}
                  rx={0.6}
                  fill="#0d1420"
                  stroke="var(--accent)"
                  strokeWidth={0.3}
                  strokeDasharray={held ? "0.9 0.6" : undefined}
                />
                <text y={0.6} textAnchor="middle" fontSize={1.7} fill="#dbe6f5">
                  {held ? `${tag} in hand` : tag}
                </text>
              </g>
            );
          })}
        </g>
      )}
      {/* Orientation: a logical map, front at the left. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        FRONT — slots and sleds
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        REAR — I/O modules, then the array outside
      </text>
    </svg>
    </MapFrame>
  );
}

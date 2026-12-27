import type { Crossing, Holding, HoldingClass, RegionKind, SafeIdAnatomy, VaultRegion } from "../types";
import { linkLane, packetGlyphs, type Count, type Packet, type Tally } from "../linkGlyphs";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven credential map: draws whatever regions the backend sends, so
// the layout is data (anatomy.py), not code. The host and chip outlines are
// derived from each region's `zone` field, and the connectors are derived
// from region *kinds*: the host stack, the one link across the boundary, and
// the chip with its readers behind it. A connector is drawn heavy only while
// both of its ends are lit, so the link is visibly dark during the match.
//
// Holdings (the trace's ledger of what data sits where) are drawn as small
// pills inside the region that holds them, coloured by class, so the reader
// can see that every credential pill is right of the link.

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const ZONE_PAD = 1.3;

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["application", "os", "hostmemory", "hostdrive", "tpm", "link", "processor", "firmware", "securestore", "fingerprint", "smartcard", "nfc"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

type EdgePath = "host" | "cross" | "vault";

// Which kinds are wired to which.
const EDGES: { from: RegionKind; to: RegionKind; path: EdgePath }[] = [
  { from: "application", to: "os", path: "host" },
  { from: "os", to: "hostmemory", path: "host" },
  { from: "os", to: "hostdrive", path: "host" },
  { from: "os", to: "tpm", path: "host" },
  { from: "os", to: "link", path: "cross" },
  { from: "link", to: "processor", path: "cross" },
  { from: "processor", to: "firmware", path: "vault" },
  { from: "firmware", to: "securestore", path: "vault" },
  { from: "processor", to: "fingerprint", path: "vault" },
  { from: "processor", to: "smartcard", path: "vault" },
  { from: "processor", to: "nfc", path: "vault" },
];

const EDGE_COLOR: Record<EdgePath, string> = {
  host: "#8fa2d0",
  cross: "#c9a94f",
  vault: "#5ab585",
};

// "implant" is drawn only by the retirement page, when the reader supposes one.
export type MapHolding = Holding | (Omit<Holding, "klass"> & { klass: "implant" });

const CLASS_STYLE: Record<HoldingClass | "implant", { fill: string; stroke: string; text: string }> = {
  credential: { fill: "#4a1f2a", stroke: "#d0607a", text: "#f0b0c0" },
  reference: { fill: "#262c36", stroke: "#6a7688", text: "#b4bfce" },
  session: { fill: "#40330f", stroke: "#c9a94f", text: "#ecd58a" },
  implant: { fill: "#4a1f2a", stroke: "#ff8a5c", text: "#ffd0bd" },
};

const HOLDING_SHORT: Record<string, string> = {
  "device-keys": "device keys",
  "fingerprint-image": "finger image",
  template: "template",
  "hello-private-key": "Hello key",
  "object-handle": "handle",
  "session-handle": "session handle",
  "match-result": "result",
  "session-token": "session token",
  implant: "implant?",
};

// DCI-186: the strip under the map for the tally card, in anatomy units.
const TALLY_STRIP = 12.5;
const PACKET_FILL: Record<Crossing["klass"], string> = {
  command: EDGE_COLOR.cross,
  reference: CLASS_STYLE.reference.stroke,
  credential: CLASS_STYLE.credential.stroke, // the trace never uses it
};

function connectors(regions: VaultRegion[]) {
  const out: { a: VaultRegion; b: VaultRegion; path: EdgePath }[] = [];
  for (const e of EDGES) {
    for (const a of regions.filter((r) => r.kind === e.from)) {
      for (const b of regions.filter((r) => r.kind === e.to)) {
        out.push({ a, b, path: e.path });
      }
    }
  }
  return out;
}

// Join two boxes edge to edge: vertically where they share a span of x
// (stacked blocks), horizontally otherwise.
function ends(a: VaultRegion, b: VaultRegion) {
  const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));
  const x0 = Math.max(a.x, b.x);
  const x1 = Math.min(a.x + a.w, b.x + b.w);
  if (x1 - x0 > 1) {
    const [top, bottom] = a.y <= b.y ? [a, b] : [b, a];
    const x = (x0 + x1) / 2;
    return { x1: x, y1: top.y + top.h, x2: x, y2: bottom.y };
  }
  const [l, r] = a.x <= b.x ? [a, b] : [b, a];
  const y1 = clamp(r.y + r.h / 2, l.y + 0.8, l.y + l.h - 0.8);
  const y2 = clamp(l.y + l.h / 2, r.y + 0.8, r.y + r.h - 0.8);
  return { x1: l.x + l.w, y1, x2: r.x, y2 };
}

function zoneBoxes(regions: VaultRegion[]) {
  const boxes = new Map<string, { x0: number; y0: number; x1: number; y1: number }>();
  for (const r of regions) {
    if (r.zone !== "host" && r.zone !== "vault") continue;
    const b = boxes.get(r.zone);
    boxes.set(
      r.zone,
      b
        ? {
            x0: Math.min(b.x0, r.x),
            y0: Math.min(b.y0, r.y),
            x1: Math.max(b.x1, r.x + r.w),
            y1: Math.max(b.y1, r.y + r.h),
          }
        : { x0: r.x, y0: r.y, x1: r.x + r.w, y1: r.y + r.h },
    );
  }
  return [...boxes.entries()];
}

export function VaultView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  holdings,
  compromised,
  crossings,
  tally,
  smallCaptions,
}: {
  anatomy: SafeIdAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // The trace's ledger at the current step: what data sits in which region.
  holdings?: MapHolding[];
  // True while the trace says malware holds full host privileges.
  compromised?: boolean;
  // DCI-186: this step's messages, drawn as arrows on the link.
  crossings?: Crossing[];
  // What has crossed so far, drawn as a card under the map.
  tally?: Tally;
  // The smaller captions under the map, without the tally card.
  smallCaptions?: boolean;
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
  const rx = (r: VaultRegion) => r.x + MARGIN;
  const ry = (r: VaultRegion) => r.y + MARGIN;
  const strip = tally ? TALLY_STRIP : 0;
  const lane = crossings ? linkLane(anatomy.regions) : null;
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4 + strip) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4 + strip}`;

  const held = new Map<string, MapHolding[]>();
  for (const h of holdings ?? []) {
    held.set(h.regionId, [...(held.get(h.regionId) ?? []), h]);
  }

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name} credential map: the host on the left, the ControlVault chip and its readers on the right, one USB link between them`}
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
      {zoneBoxes(anatomy.regions).map(([zone, b]) => {
        const bad = zone === "host" && compromised;
        return (
          <g key={zone} className="zone-outline">
            <rect
              x={b.x0 + MARGIN - ZONE_PAD}
              y={b.y0 + MARGIN - ZONE_PAD}
              width={b.x1 - b.x0 + 2 * ZONE_PAD}
              height={b.y1 - b.y0 + 2 * ZONE_PAD}
              rx={1.2}
              fill={bad ? "#1f1418" : "#111a28"}
              stroke={bad ? "#d0607a" : "#34465e"}
              strokeWidth={bad ? 0.45 : 0.3}
              strokeDasharray="1 0.6"
            />
            <text
              x={b.x0 + MARGIN - ZONE_PAD + 0.6}
              y={b.y0 + MARGIN - ZONE_PAD - 0.4}
              fill={bad ? "#d0607a" : "#8494aa"}
              fontSize={1.2}
              letterSpacing={0.2}
            >
              {zone === "host"
                ? bad
                  ? "HOST — COMPROMISED"
                  : "HOST"
                : "CONTROLVAULT"}
            </text>
          </g>
        );
      })}
      {connectors(anatomy.regions).map(({ a, b, path }) => {
        const live = (active?.has(a.id) ?? false) && (active?.has(b.id) ?? false);
        const p = ends(a, b);
        const ghost =
          regionLook && (regionLook(a.id).opacity < 0.5 || regionLook(b.id).opacity < 0.5);
        return (
          <line
            key={`${a.id}-${b.id}`}
            className={live ? "vault-edge vault-edge-live" : "vault-edge"}
            x1={p.x1 + MARGIN}
            y1={p.y1 + MARGIN}
            x2={p.x2 + MARGIN}
            y2={p.y2 + MARGIN}
            stroke={live ? EDGE_COLOR[path] : "#2a3648"}
            strokeWidth={live ? 0.45 : 0.2}
            strokeDasharray={live ? undefined : "0.8 0.6"}
            opacity={ghost ? 0.25 : 1}
          />
        );
      })}
      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const look = regionLook?.(r.id);
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.4 && hSize >= 0.9;
        const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 0.9;
        const fontSize = hSize;
        const stroke = isSel || isActive ? "var(--accent)" : style.stroke;
        const pills = held.get(r.id) ?? [];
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
                    opacity: look.opacity,
                    transform: `translate(${look.dx}px, ${look.dy}px)`,
                  }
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
            />
            {showVLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h / 2}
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
            {pills.map((h, i) => {
              const c = CLASS_STYLE[h.klass];
              const ph = 1.7;
              const py = ry(r) + r.h - 0.7 - (pills.length - i) * (ph + 0.3) + 0.3;
              return (
                <g key={h.id} className={`holding holding-${h.klass}`}>
                  <title>
                    {h.klass === "implant" ? h.label : `${h.label}: ${h.sizeBytes.toLocaleString()} bytes (${h.klass})`}
                  </title>
                  <rect
                    x={rx(r) + 0.7}
                    y={py}
                    width={r.w - 1.4}
                    height={ph}
                    rx={0.85}
                    fill={c.fill}
                    stroke={c.stroke}
                    strokeWidth={0.18}
                  />
                  <text
                    x={rx(r) + r.w / 2}
                    y={py + 1.2}
                    textAnchor="middle"
                    fill={c.text}
                    fontSize={Math.min(1.05, (r.w - 2) / ((HOLDING_SHORT[h.id] ?? h.label).length * 0.58))}
                  >
                    {HOLDING_SHORT[h.id] ?? h.label}
                  </text>
                </g>
              );
            })}
          </g>
        );
      })}
      {lane && crossings && crossings.length > 0 && (
        <g className="link-packets" pointerEvents="none">
          {compromised && (
            <defs>
              <pattern id="hostile-hatch" width={1.2} height={1.2} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
                <rect width={0.45} height={1.2} fill={CLASS_STYLE.credential.stroke} />
              </pattern>
            </defs>
          )}
          {packetGlyphs(crossings, lane).map((p) => packet(p, !!compromised && p.toVault))}
        </g>
      )}
      {tally && (
        <>
          {zoneBoxes(anatomy.regions)
            .filter(([zone]) => zone === "vault")
            .map(([zone, b]) => (
              <text
                key={zone}
                x={b.x1 + MARGIN + ZONE_PAD}
                y={b.y0 + MARGIN - ZONE_PAD - 0.4}
                textAnchor="end"
                fill="#f0b0c0"
                fontSize={1.4}
              >
                {`held in the chip: ${tally.heldInVault.toLocaleString("en-US")} bytes`}
              </text>
            ))}
          {tallyCard(tally, H + 4.2, W)}
        </>
      )}
      {/* The two captions run into each other at 1.7; the trace page, which
          passes the tally, sets them smaller. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={tally || smallCaptions ? 1.45 : 1.7} letterSpacing={tally || smallCaptions ? 0.1 : 0.3}>
        HOST — what software on the laptop can read
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={tally || smallCaptions ? 1.45 : 1.7}
        letterSpacing={tally || smallCaptions ? 0.1 : 0.3}
      >
        CONTROLVAULT — its own processor, firmware and storage
      </text>
    </svg>
    </MapFrame>
  );
}

// DCI-186: one message as a block arrow across the link, its size above it.
// Commands sent by a compromised host take the rose, dashed treatment of the
// compromised host's own outline.
function packet(p: Packet, hostile: boolean) {
  const dir = p.toVault ? 1 : -1;
  const x1 = p.x1 + MARGIN;
  const x2 = p.x2 + MARGIN;
  const y = p.y + MARGIN;
  const neck = x2 - dir * p.h * 0.8;
  const half = p.h / 2;
  const points = [
    [x1, y - half * 0.6],
    [neck, y - half * 0.6],
    [neck, y - half],
    [x2, y],
    [neck, y + half],
    [neck, y + half * 0.6],
    [x1, y + half * 0.6],
  ]
    .map((q) => q.join(","))
    .join(" ");
  return (
    <g key={p.label} data-packet={p.toVault ? "to-vault" : "to-host"} data-hostile={hostile || undefined}>
      <title>{`${p.label}: ${p.bytes} bytes (${p.klass})`}</title>
      <polygon points={points} fill={PACKET_FILL[p.klass]} />
      {hostile && (
        <polygon points={points} fill="url(#hostile-hatch)" stroke="#d0607a" strokeWidth={0.4} strokeDasharray="1 0.6" />
      )}
      <rect x={(x1 + x2) / 2 - 3.2} y={y - half - 2} width={6.4} height={1.8} rx={0.4} fill="#0d1420" />
      <text x={(x1 + x2) / 2} y={y - half - 0.6} textAnchor="middle" fill="#cdd6e3" fontSize={1.3}>
        {`${p.bytes} B`}
      </text>
    </g>
  );
}

// Three rows under the map: what has crossed so far. The credential row is
// drawn even though it stays empty, so the zero is a visible absence.
function tallyCard(t: Tally, top: number, width: number) {
  const x = 22;
  const w = width - 2 * x;
  const barX = x + 34;
  const barW = w - 35.5;
  const most = 196; // the trace's largest total, commands in, sets the scale
  const rows: [string, Count, string][] = [
    ["commands in", t.commandsIn, PACKET_FILL.command],
    ["answers out", t.answersOut, PACKET_FILL.reference],
    ["credentials out", t.credentialsOut, PACKET_FILL.credential],
  ];
  return (
    <g className="link-tally" pointerEvents="none">
      <rect x={x} y={top} width={w} height={11.6} rx={0.8} fill="#111a28" stroke="#34465e" strokeWidth={0.3} />
      <text x={x + 1.2} y={top + 2.2} fill="#cdd6e3" fontSize={1.4}>
        Crossed the link so far (byte counts illustrative)
      </text>
      {rows.map(([name, c, color], i) => {
        const y = top + 3.6 + i * 2.6;
        const empty = c.bytes === 0;
        return (
          <g key={name}>
            <text x={x + 1.2} y={y + 1.4} fill={name === "credentials out" ? "#f0b0c0" : "#cdd6e3"} fontSize={1.4}>
              {`${name} · ${c.messages} ${c.messages === 1 ? "message" : "messages"} · ${c.bytes} B`}
            </text>
            <rect x={barX} y={y} width={barW} height={1.8} rx={0.3} fill="none" stroke={name === "credentials out" ? color : "#3a4a60"} strokeWidth={0.2} />
            {!empty && (
              <rect data-tally-bar={name} x={barX} y={y} width={barW * Math.min(1, c.bytes / most)} height={1.8} rx={0.3} fill={color} />
            )}
          </g>
        );
      })}
    </g>
  );
}

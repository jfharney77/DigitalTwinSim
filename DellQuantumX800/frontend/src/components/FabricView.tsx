import type { FabricAnatomy, FabricRegion, LinkState, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven topology renderer: draws whatever regions the backend sends,
// so a bigger or different fabric is data (anatomy.py), not code — same
// principle as the other twins' ChassisView/RackView/SiteView. The `active`
// set lights regions up during fabric playback. A dashed spur joins the
// subnet manager to the spine tier: control reaches the fabric, data never
// passes through the manager, and the line style says so.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["spine", "leaf", "endpoint", "manager", "optics", "cooling"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// --- The credit ledger (DCI-021) --------------------------------------------
// Geometry of what is drawn on a link, in the anatomy's own units.
const METER_W = 3;
const METER_H = 0.8;
// How far up its link, measured from the receiving block's edge, a meter sits.
const METER_RISE = 2.6;
// How far down its link, from the sending block's edge, a pause glyph sits.
const PAUSE_DROP = 2.4;

// A link's width follows its load.
const linkWidth = (loadPercent: number) =>
  Math.round((0.25 + (0.9 * loadPercent) / 100) * 1000) / 1000;

// A link's tone follows its load too, in three steps through the sending
// block's own family colours in the shared palette, dimmest to brightest:
// the lit fill when idle, the stroke under half load, the family's text
// colour above it. No colour is chosen here.
function linkTone(kind: RegionKind, loadPercent: number): string {
  if (loadPercent <= 0) return KIND_ACTIVE_FILL[kind];
  if (loadPercent < 50) return KIND_STYLE[kind].stroke;
  return KIND_STYLE[kind].text;
}

export function FabricView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  overlay,
  links,
  failure,
}: {
  anatomy: FabricAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here), and a per-region layer look — ghost opacity plus an explode
  // offset. Both optional; without them the topology draws as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // Drawn over the mesh and under the blocks (the FlowLayer's markers).
  overlay?: React.ReactNode;
  // The credit ledger: per-link load, free credits at the receiving end, and
  // whether the sender is waiting (FabricState.linkStates). Optional: without
  // it, or with an empty list, the mesh draws as the plain thin lines it
  // always was.
  links?: LinkState[];
  // What a failure scenario's step has broken (TI-064). Optional: without it
  // nothing extra is drawn.
  failure?: {
    // Region id of the subnet manager acting as master, or null for none.
    master: string | null;
    deadManagers: string[];
    absent: string[];
    deadLinks: string[];
    inactivePorts: string[];
  };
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
  const rx = (r: FabricRegion) => r.x + MARGIN;
  const ry = (r: FabricRegion) => r.y + MARGIN;

  // Draw the leaf/spine mesh: every leaf uplinks to every spine. The links
  // are derived from the region data, so a bigger fabric needs no code
  // change — the mesh is the topology's whole point, so it must be visible.
  const spines = anatomy.regions.filter((r) => r.kind === "spine");
  const leaves = anatomy.regions.filter((r) => r.kind === "leaf");
  const endpoints = anatomy.regions.filter((r) => r.kind === "endpoint");
  // The control spur starts at whichever manager is master; with none, no spur.
  const manager = anatomy.regions.find((r) =>
    failure ? r.id === failure.master : r.kind === "manager",
  );
  const mid = (r: FabricRegion) => rx(r) + r.w / 2;
  // The full view is W x (H + 4): the outline plus the orientation labels.
  // A camera box maps to the same framing scaled down, so the whole-map box
  // reproduces the default viewBox exactly and a tween never jumps.
  // The ledger's links, resolved against the regions. A link that names a
  // region the anatomy does not have is dropped, not guessed at.
  const byId = new Map(anatomy.regions.map((r) => [r.id, r]));
  const ledger = (links ?? []).flatMap((link) => {
    const a = byId.get(link.a);
    const b = byId.get(link.b);
    if (!a || !b) return [];
    // From the sending block's bottom edge to the receiving block's top edge:
    // the same endpoints the plain mesh uses.
    const x1 = mid(a);
    const y1 = ry(a) + a.h;
    const x2 = mid(b);
    const y2 = ry(b);
    const length = Math.hypot(x2 - x1, y2 - y1) || 1;
    const ux = (x2 - x1) / length;
    const uy = (y2 - y1) / length;
    return [{ link, a, b, x1, y1, x2, y2, length, ux, uy }];
  });
  const hasLedger = ledger.length > 0;
  const drawn = new Set(ledger.map((l) => `${l.a.id}>${l.b.id}`));
  const anyWaiting = ledger.some((l) => l.link.waiting);
  // Meters on a dense map clutter. Outside the burst, a link gets its meter
  // only if it touches a block the step lights; under the burst (a sender is
  // waiting somewhere) every meter is drawn, because the contrast is the point.
  const showMeter = (l: (typeof ledger)[number]) =>
    anyWaiting || !active || active.has(l.a.id) || active.has(l.b.id);
  // Links and meters fade with the blocks they join, so a tour stop that
  // ghosts a tier ghosts what hangs off it.
  const lookOf = (id: string) => regionLook?.(id) ?? { opacity: 1, dx: 0, dy: 0 };
  const linkOpacity = (l: (typeof ledger)[number]) =>
    Math.min(lookOf(l.a.id).opacity, lookOf(l.b.id).opacity);
  const percent = (fill: number) => Math.round(fill * 100);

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
      aria-label={`${anatomy.name} topology`}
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

      {/* Leaf-to-spine mesh, drawn under the blocks. */}
      <g stroke="#2b3950" strokeWidth={0.25} fill="none">
        {leaves.map((l) =>
          spines.map((s) => drawn.has(`${s.id}>${l.id}`) ? null : (
            <line
              key={`${l.id}-${s.id}`}
              x1={mid(l)}
              y1={ry(l)}
              x2={mid(s)}
              y2={ry(s) + s.h}
            />
          )),
        )}
        {/* Each leaf down to the rack it serves. */}
        {leaves.map((l, i) => {
          const e = endpoints[i];
          return e && !drawn.has(`${l.id}>${e.id}`) ? (
            <line
              key={`${l.id}-${e.id}`}
              x1={mid(l)}
              y1={ry(l) + l.h}
              x2={mid(e)}
              y2={ry(e)}
            />
          ) : null;
        })}
      </g>

      {/* The credit ledger's links: width and tone follow load; a link whose
          sender is waiting for a credit is dashed, and styles.css walks the
          dashes slowly backwards (not at all under reduced motion). */}
      {hasLedger && (
        <g className="credit-links" fill="none">
          {ledger.map((l) => (
            <line
              key={`${l.a.id}>${l.b.id}`}
              className={l.link.waiting ? "credit-link credit-link-waiting" : "credit-link"}
              data-link={`${l.a.id}>${l.b.id}`}
              data-link-load={l.link.loadPercent}
              data-link-waiting={l.link.waiting ? "" : undefined}
              x1={l.x1}
              y1={l.y1}
              x2={l.x2}
              y2={l.y2}
              stroke={linkTone(l.a.kind, l.link.loadPercent)}
              strokeWidth={linkWidth(l.link.loadPercent)}
              strokeDasharray={l.link.waiting ? "0.8 0.6" : undefined}
              opacity={linkOpacity(l)}
            />
          ))}
        </g>
      )}

      {/* The manager's control spur: dashed, to the spine tier — control
          reaches the fabric; data never passes through the manager. */}
      {manager && spines[0] && (
        <line
          x1={rx(manager) + manager.w}
          y1={ry(manager) + manager.h / 2}
          x2={rx(spines[0])}
          y2={ry(spines[0]) + spines[0].h / 2}
          stroke="#2e5666"
          strokeWidth={0.3}
          strokeDasharray="1 0.8"
          fill="none"
        />
      )}

      {overlay}

      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const look = regionLook?.(r.id);
        // Fit the label to the region: shrink to fit horizontally, fall back
        // to a rotated label for tall-narrow blocks, else tooltip only.
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.05;
        const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.05;
        const fontSize = hSize;
        const stroke = isSel
          ? "var(--accent)"
          : isActive
            ? "var(--accent)"
            : style.stroke;
        return (
          <g
            key={r.id}
            {...a11yMap.region(r.id)}
            opacity={failure?.absent.includes(r.id) ? 0.25 : undefined}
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
          </g>
        );
      })}
      {/* The ledger's meters and pause glyphs, over the blocks' edges so a
          lit block never hides one. They take no pointer events: a click
          lands on whatever is underneath. */}
      {hasLedger && (
        <g className="credit-marks">
          {ledger.map((l) => {
            const opacity = linkOpacity(l);
            const rise = Math.min(METER_RISE, l.length * 0.3);
            // The point on the link `rise` above the receiving edge (measured
            // vertically, so the meters of one tier sit on one line).
            const k = l.uy > 0 ? rise / l.uy : rise;
            const cx = l.x2 - l.ux * k;
            const cy = l.y2 - l.uy * k;
            const empty = l.link.creditFill <= 0;
            const title =
              `${l.a.label} to ${l.b.label}: ${percent(l.link.creditFill)} % credits free` +
              (l.link.waiting ? ", sender waiting" : `, link at ${l.link.loadPercent} %`);
            const bLook = lookOf(l.b.id);
            const aLook = lookOf(l.a.id);
            const drop = Math.min(PAUSE_DROP, l.length * 0.3);
            const kd = l.uy > 0 ? drop / l.uy : drop;
            const px = l.x1 + l.ux * kd;
            const py = l.y1 + l.uy * kd;
            return (
              <g key={`${l.a.id}>${l.b.id}`} opacity={opacity}>
                {showMeter(l) && (
                  <g
                    className={empty ? "credit-meter credit-meter-empty" : "credit-meter"}
                    data-credit-meter={`${l.a.id}>${l.b.id}`}
                    data-credit-fill={l.link.creditFill}
                    role="img"
                    aria-label={title}
                    transform={`translate(${bLook.dx} ${bLook.dy})`}
                  >
                    <title>{title}</title>
                    <rect
                      className="credit-meter-track"
                      x={cx - METER_W / 2}
                      y={cy - METER_H / 2}
                      width={METER_W}
                      height={METER_H}
                      rx={0.2}
                      fill={KIND_STYLE[l.b.kind].fill}
                      stroke={empty ? "var(--dell-error)" : KIND_STYLE[l.b.kind].text}
                      strokeWidth={0.14}
                    />
                    {!empty && (
                      <rect
                        className="credit-meter-fill"
                        x={cx - METER_W / 2}
                        y={cy - METER_H / 2}
                        width={METER_W * Math.min(1, l.link.creditFill)}
                        height={METER_H}
                        rx={0.2}
                        fill={KIND_STYLE[l.b.kind].text}
                      />
                    )}
                    {empty && (
                      <>
                        {/* The error token is a chrome colour, so it sits on
                            a chip of the chrome surface it was paired with. */}
                        <rect
                          x={cx + METER_W / 2 + 0.35}
                          y={cy - 0.8}
                          width={1.3}
                          height={1.6}
                          rx={0.25}
                          fill="var(--dell-surface)"
                        />
                        <text
                          className="credit-meter-zero"
                          x={cx + METER_W / 2 + 1}
                          y={cy + 0.47}
                          textAnchor="middle"
                          fontSize={1.3}
                          fontWeight={700}
                          fill="var(--dell-error)"
                        >
                          0
                        </text>
                      </>
                    )}
                  </g>
                )}
                {l.link.waiting && (
                  <g
                    className="credit-pause"
                    data-credit-pause={`${l.a.id}>${l.b.id}`}
                    transform={`translate(${aLook.dx} ${aLook.dy})`}
                    aria-hidden="true"
                  >
                    <circle cx={px} cy={py} r={1.05} fill={KIND_STYLE[l.a.kind].fill} stroke={KIND_STYLE[l.a.kind].text} strokeWidth={0.14} />
                    <rect x={px - 0.5} y={py - 0.55} width={0.36} height={1.1} fill={KIND_STYLE[l.a.kind].text} />
                    <rect x={px + 0.14} y={py - 0.55} width={0.36} height={1.1} fill={KIND_STYLE[l.a.kind].text} />
                  </g>
                )}
              </g>
            );
          })}
        </g>
      )}

      {/* A failure scenario's marks: dead links, dead managers, ports that
          are up and not activated. */}
      {failure && (
        <g className="failure-marks" pointerEvents="none" fill="none" stroke="var(--dell-error)">
          {failure.deadLinks.map((id) => {
            const [a, b] = id.split(">").map((rid) => byId.get(rid));
            if (!a || !b) return null;
            const cx = (mid(a) + mid(b)) / 2;
            const cy = (ry(a) + a.h + ry(b)) / 2;
            return (
              <g key={id} data-dead-link={id}>
                <line x1={mid(a)} y1={ry(a) + a.h} x2={mid(b)} y2={ry(b)} strokeWidth={0.6} strokeDasharray="0.5 0.9" />
                <path d={`M${cx - 1.1} ${cy - 1.1}l2.2 2.2m0 -2.2l-2.2 2.2`} strokeWidth={0.6} />
              </g>
            );
          })}
          {failure.deadManagers.map((id) => {
            const r = byId.get(id);
            return r ? (
              <path
                key={id}
                data-dead-manager={id}
                d={`M${rx(r)} ${ry(r)}l${r.w} ${r.h}m0 ${-r.h}l${-r.w} ${r.h}`}
                strokeWidth={0.45}
              />
            ) : null;
          })}
          {failure.inactivePorts.map((id) => {
            const r = byId.get(id);
            return r ? (
              <g key={id} data-inactive-port={id}>
                <rect x={rx(r) - 0.6} y={ry(r) - 0.6} width={r.w + 1.2} height={r.h + 1.2} rx={1} strokeWidth={0.45} strokeDasharray="1.2 0.8" />
                <text x={mid(r)} y={ry(r) + r.h - 2} textAnchor="middle" fontSize={1.6} fill="var(--txt-bright)" stroke="none">
                  port not active
                </text>
              </g>
            ) : null;
          })}
        </g>
      )}

      {/* Orientation: the two-hop path, top to bottom; the brain beside it. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        SM beside the tree — routes in, data never through
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        GPU RACKS ↓ — any pair, two hops
      </text>
    </svg>
    </MapFrame>
  );
}

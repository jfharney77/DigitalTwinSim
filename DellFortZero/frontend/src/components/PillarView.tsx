import type { Pillar, RegionKind, ZeroTrustMap } from "../types";
import {
  badgeBox,
  breachTag,
  confidenceLabel,
  confidenceNotches,
  grantedPillars,
  leaseBar,
  leaseLabel,
  leaseTrack,
  notchLabel,
  reachableText,
  stripBox,
  tickXs,
} from "../leaseGlyphs";
import type { StepLike } from "../leaseGlyphs";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven zero-trust map renderer: draws whatever pillars the backend
// sends, so a different architecture is data (anatomy.py), not code — same
// principle as the other twins' ChassisView/RackView/ClusterView.
//
// The derived geometry here is a set of spokes from every pillar to the
// policy engine, computed from region kinds. That is deliberately the
// *only* connective drawing: no ring, no enclosing box, no boundary of any
// kind. Every other map in this repo carries its lesson in a boundary; this
// one carries it in the absence of one, and adding a perimeter shape for
// visual tidiness would quietly reverse the whole argument.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["identity", "device", "network", "workload", "data", "visibility", "automation", "policy"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for pillars currently feeding a decision.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

export function PillarView({
  anatomy,
  active,
  selected,
  breached = false,
  engineDown = false,
  admitted = false,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  trace,
  cursor = 0,
}: {
  anatomy: ZeroTrustMap;
  active?: Set<string>;
  selected?: string | null;
  // True while an attacker holds a position inside the network. Nothing
  // about the drawing opens up — which is the point being made.
  breached?: boolean;
  // The engine-down scenario: the policy block is dimmed and says so.
  engineDown?: boolean;
  // True while a bypass rule is letting an intruder through.
  admitted?: boolean;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the map's own coordinates (the margin is
  // added here) and a per-region look (opacity + offset) from the player.
  // Without them the map draws exactly as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // The lease and the evidence (DCI-341): with the access trace and the
  // cursor the map carries a confidence strip beside the policy engine, a
  // lease bar in each pillar the grant rests on and, at a breach, a badge on
  // the network pillar. Without them the map draws exactly as before.
  trace?: StepLike[];
  cursor?: number;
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
  const rx = (r: Pillar) => r.x + MARGIN;
  const ry = (r: Pillar) => r.y + MARGIN;
  const cx = (r: Pillar) => rx(r) + r.w / 2;
  const cy = (r: Pillar) => ry(r) + r.h / 2;

  // The full view is W x (H + 4): the outline plus the orientation labels.
  // A camera box maps to the same framing scaled down, so the whole-map box
  // reproduces the default viewBox exactly and a tween never jumps.
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const policy = anatomy.regions.find((r) => r.kind === "policy") ?? null;
  const pillars = anatomy.regions.filter((r) => r.kind !== "policy");

  // Confidence and the lease, drawn from the trace's own counters. Every mark
  // sits inside one block or beside the engine; none joins two blocks.
  const evidenceOverlay = () => {
    const s = trace?.[cursor];
    if (!trace || !s || !policy) return null;
    const MUTED = "#8494aa";
    const DANGER = "#d98b8b";
    const pillarIds = pillars.map((p) => p.id);
    const strip = stripBox(policy);
    const sx = strip.x + MARGIN;
    const sy = strip.y + MARGIN;
    const yOf = (score: number) => sy + strip.h * (1 - Math.min(Math.max(score, 0), 100) / 100);
    const notches = confidenceNotches(trace, cursor, pillarIds);
    const lease = leaseBar(trace, cursor);
    const leased = lease !== null && lease.fraction > 0;
    const open = s.resourcesReachable > 0;
    const rowX = rx(policy) + 1.2;
    const network = pillars.find((p) => p.kind === "network") ?? null;
    const tag = network ? breachTag(s, breached, active?.has(network.id) ?? false) : null;
    const badge = network && tag ? badgeBox(network, tag, 1.2) : null;
    return (
      <g className="evidence-overlay" pointerEvents="none">
        <defs>
          <pattern id="fz-danger-hatch" width={0.7} height={0.7} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <line x1={0} y1={0} x2={0} y2={0.7} stroke={DANGER} strokeWidth={0.4} />
          </pattern>
        </defs>
        <g
          className="confidence-strip"
          role="img"
          aria-label={confidenceLabel(s)}
          data-score={s.trustScore}
          data-reachable={s.resourcesReachable}
        >
          {/* Hollow while nothing is reachable: evidence is not permission. */}
          <rect
            x={sx}
            y={sy}
            width={strip.w}
            height={strip.h}
            fill="#0d1420"
            stroke={open ? "var(--accent)" : MUTED}
            strokeWidth={0.16}
            strokeDasharray={open ? undefined : "0.5 0.4"}
          />
          <rect
            x={sx}
            y={yOf(s.trustScore)}
            width={strip.w}
            height={sy + strip.h - yOf(s.trustScore)}
            fill={open ? "var(--accent)" : MUTED}
          />
          {notches.map((n, i) => (
            <g key={n.step} className="confidence-notch" data-score={n.score}>
              <line x1={sx - 0.3} x2={sx + strip.w + 0.3} y1={yOf(n.score)} y2={yOf(n.score)} stroke="#c5d0de" strokeWidth={0.14} />
              <text x={sx + strip.w + 0.5} y={yOf(n.score) + 0.42} fill="#c5d0de" fontSize={1.15}>
                {n.score}
              </text>
              <text x={rowX} y={ry(policy) + policy.h - 2.9 - i * 1.85} fill="#c5d0de" fontSize={1.15}>
                {notchLabel(n, pillarIds.length)}
              </text>
            </g>
          ))}
          {leased && lease && (
            <line
              className="confidence-ruled"
              x1={sx - 0.6}
              x2={sx + strip.w + 0.6}
              y1={yOf(lease.ruledAt)}
              y2={yOf(lease.ruledAt)}
              stroke="var(--accent)"
              strokeWidth={0.2}
              strokeDasharray="0.4 0.3"
            />
          )}
          <text x={rowX} y={ry(policy) + policy.h - 0.9} fill={open ? "var(--accent)" : "#c5d0de"} fontSize={1.15}>
            {`${s.trustScore}% confident · ${reachableText(s)}`}
          </text>
        </g>
        {leased &&
          lease &&
          grantedPillars(trace, pillarIds).map((id) => {
            const p = pillars.find((x) => x.id === id);
            if (!p) return null;
            const t = leaseTrack(p);
            const left = t.w * (1 - lease.fraction);
            return (
              <g
                key={`lease-${id}`}
                className="lease-bar"
                role="img"
                aria-label={`${leaseLabel(lease)}${lease.every !== null ? `, one every ${lease.every} seconds` : ""}. One grant, drawn where its evidence came from.`}
                data-pillar={id}
                data-fraction={lease.fraction}
                data-ticks={lease.ticks}
              >
                <rect x={t.x + MARGIN} y={t.y + MARGIN} width={t.w} height={t.h} fill="#0d1420" stroke={MUTED} strokeWidth={0.1} />
                <rect x={t.x + MARGIN + left} y={t.y + MARGIN} width={t.w - left} height={t.h} fill="var(--accent)" />
                {tickXs(t, lease).map((x, i) => (
                  <line key={i} x1={x + MARGIN} x2={x + MARGIN} y1={t.y + MARGIN - 0.25} y2={t.y + MARGIN + t.h + 0.25} stroke="#c5d0de" strokeWidth={0.12} />
                ))}
                <text x={rx(p) + p.w / 2} y={t.y + MARGIN - 0.8} textAnchor="middle" fill="#c5d0de" fontSize={1.15}>
                  {`the grant: ${lease.ttl} of ${lease.ttlAtGrant} s left · ${lease.ticks} ${lease.ticks === 1 ? "check" : "checks"}`}
                </text>
              </g>
            );
          })}
        {badge && tag && (
          <g className="breach-badge" role="img" aria-label={`Intruder ${tag}`}>
            <rect x={badge.x + MARGIN} y={badge.y + MARGIN} width={badge.w} height={badge.h} rx={0.4} fill="#0d1420" stroke={DANGER} strokeWidth={0.16} />
            <rect x={badge.x + MARGIN + 0.3} y={badge.y + MARGIN + 0.3} width={1.8} height={badge.h - 0.6} fill="url(#fz-danger-hatch)" />
            <text x={badge.x + MARGIN + 2.5} y={badge.y + MARGIN + badge.h / 2 + 0.42} fill={DANGER} fontSize={1.2}>
              {tag}
            </text>
          </g>
        )}
      </g>
    );
  };

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name} architecture map`}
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

      {/* Spokes to the decision point. Every pillar feeds every ruling, so
          a lit pillar draws a lit spoke — the decision is visibly made
          from all of them at once at the decide step. */}
      {policy && (
        <g fill="none">
          {pillars.map((p) => {
            const lit = (active?.has(p.id) ?? false) && (active?.has(policy.id) ?? false);
            return (
              <line
                key={`spoke-${p.id}`}
                x1={cx(p)}
                y1={cy(p)}
                x2={cx(policy)}
                y2={cy(policy)}
                stroke={lit ? "var(--accent)" : "#2b3950"}
                strokeWidth={lit ? 0.4 : 0.18}
                strokeDasharray={lit ? undefined : "1.2 1.2"}
              />
            );
          })}
        </g>
      )}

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
            className={isActive ? "an-region region-active" : "an-region"}
            style={
              look
                ? { opacity: look.opacity, transform: `translate(${look.dx}px, ${look.dy}px)` }
                : engineDown && r.kind === "policy"
                  ? { opacity: 0.4 }
                  : undefined
            }
            onClick={(e) => {
              e.stopPropagation();
              onSelect?.(isSel ? null : r.id);
            }}
            onMouseMove={(e) => onHover?.(r.id, e.clientX, e.clientY)}
            onMouseLeave={() => onHover?.(null, 0, 0)}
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

      {evidenceOverlay()}

      {/* The intruder, drawn where a perimeter would have called them safe.
          Nothing about the map opens up around them. */}
      {breached && (
        <text
          x={W / 2}
          y={H - 2}
          textAnchor="middle"
          fill="#d98b8b"
          fontSize={1.8}
          letterSpacing={0.2}
        >
          intruder inside the network — reaching nothing
        </text>
      )}

      {engineDown && policy && (
        <text
          x={cx(policy)}
          y={ry(policy) + policy.h - 2}
          textAnchor="middle"
          fill="#d98b8b"
          fontSize={1.8}
        >
          not answering
        </text>
      )}
      {admitted && (
        <text
          x={W / 2}
          y={H - 2}
          textAnchor="middle"
          fill="#d98b8b"
          fontSize={1.8}
          letterSpacing={0.2}
        >
          intruder admitted by the bypass rule
        </text>
      )}

      {/* Orientation: what this diagram has, and what it deliberately lacks. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        SEVEN CO-EQUAL PILLARS
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        A CENTRE, BUT NO INSIDE
      </text>
    </svg>
    </MapFrame>
  );
}

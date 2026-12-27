import type { SledAnatomy, SledRegion, RegionKind } from "../types";
import {
  BADGE_WORDS,
  HOLD_TINT,
  UNSYNCED_TINT,
  badges,
  cages,
  jobColour,
  jobWords,
  litCages,
  regionSummary,
  ring,
  ringWords,
} from "../cageGlyphs";
import type { ClockState } from "../cageGlyphs";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven sled floorplan renderer: draws whatever regions the backend
// sends, so a different sled is data (anatomy.py), not code. The `active`
// set lights regions up during bring-up playback. The processor package's
// outline is derived from the region kinds: it is the bounding box of the
// cores and the accelerator, so "the accelerator is inside the processor" is
// drawn from the data, not asserted by the renderer.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["timing", "nic", "ports", "mgmt", "cores", "accelerator", "memory", "storage", "cooling", "power"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// The kinds that make up the processor package.
const SOC_KINDS: RegionKind[] = ["cores", "accelerator"];
const SOC_PAD = 1.2;

// DCI-311: what the bring-up page adds to the map. Absent (the tour, the
// anatomy page) the floorplan draws exactly as before.
export interface SledCells {
  cageJobs: Record<string, string[]>;
  sectors: number;
  transportLinksUp: number;
  state: ClockState;
}

const RING_R = 1.5;
const INK = "#0d1420";

export function SledView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  cells,
}: {
  cells?: SledCells;
  anatomy: SledAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel. Without them the
  // floorplan draws exactly as before.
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
  // Cage cells, lock ring and badges, all in the anatomy's own coordinates.
  const lit = cells
    ? litCages(cells.cageJobs, cells.state.fronthaulLinksUp, cells.transportLinksUp)
    : {};
  const cageCells = cells
    ? anatomy.regions.flatMap((r) =>
        cells.cageJobs[r.id] ? cages(r, cells.cageJobs[r.id], lit[r.id] ?? []) : [],
      )
    : [];
  const lock = cells ? ring(cells.state) : null;
  const sectorBadges = cells ? badges(cells.state, cells.sectors) : [];
  const timing = anatomy.regions.find((r) => r.kind === "timing");
  // The counts reach a screen reader through each port region's name.
  const namedRegions = cells
    ? anatomy.regions.map((r) =>
        cells.cageJobs[r.id]
          ? { ...r, label: regionSummary(r.label, cells.cageJobs[r.id], lit[r.id] ?? []) }
          : r.kind === "timing" && lock
            ? { ...r, label: `${r.label}: clock ${ringWords(lock)}` }
            : r,
      )
    : anatomy.regions;
  const a11yMap = useAccessibleMap({
    name: anatomy.name,
    regions: namedRegions,
    active,
    selected,
    onSelect,
    panZoom,
  });
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: SledRegion) => r.x + MARGIN;
  const ry = (r: SledRegion) => r.y + MARGIN;
  // The processor package: one box around the cores and the accelerator.
  const soc = anatomy.regions.filter((r) => SOC_KINDS.includes(r.kind));
  const socBox =
    soc.length > 0
      ? {
          x0: Math.min(...soc.map((r) => r.x)),
          y0: Math.min(...soc.map((r) => r.y)),
          x1: Math.max(...soc.map((r) => r.x + r.w)),
          y1: Math.max(...soc.map((r) => r.y + r.h)),
        }
      : null;
  const socLit = soc.some((r) => active?.has(r.id) ?? false);
  const socLook = soc[0] ? regionLook?.(soc[0].id) : undefined;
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
      aria-label={
        cells && lock
          ? `${anatomy.name} floorplan. ${cageCells.length} port cages, ${
              cageCells.filter((c) => c.lit).length
            } lit, ${cageCells.filter((c) => c.job === "spare").length} spare. Clock ${ringWords(
              lock,
            )}. ${sectorBadges.map((b) => `Sector ${b.sector} ${BADGE_WORDS[b.look]}`).join(", ")}.`
          : `${anatomy.name} floorplan`
      }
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
      {/* The processor package, outlined under its parts: the cores and,
          inside the same outline, the accelerator. */}
      <g
        className="soc-outline"
        pointerEvents="none"
        style={socLook ? { opacity: socLook.opacity } : undefined}
      >
        {socBox && (
          <>
            <rect
              x={socBox.x0 + MARGIN - SOC_PAD}
              y={socBox.y0 + MARGIN - SOC_PAD}
              width={socBox.x1 - socBox.x0 + 2 * SOC_PAD}
              height={socBox.y1 - socBox.y0 + 2 * SOC_PAD}
              rx={1}
              fill="#101a2a"
              stroke={socLit ? "var(--accent)" : "#6b4a2b"}
              strokeOpacity={socLit ? 0.7 : 0.8}
              strokeWidth={0.22}
              strokeDasharray={socLit ? undefined : "1 0.7"}
            />
            <text
              x={socBox.x1 + MARGIN}
              y={socBox.y1 + MARGIN - 1.2}
              textAnchor="end"
              fill="#c49a6c"
              fontSize={1.05}
              letterSpacing={0.1}
            >
              ONE PACKAGE
            </text>
          </>
        )}
      </g>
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
      {cells && lock && timing && (
        <g pointerEvents="none" className="sled-cells">
          {/* Ties: time arrives over the transport links, then goes out to
              the radios over fronthaul. One trunk beside the port column. */}
          {(() => {
            const trunkX = MARGIN + timing.x + timing.w + 0.75;
            const ringY = MARGIN + timing.y + timing.h / 2;
            const tied = anatomy.regions.filter((r) => {
              const jobs = cells.cageJobs[r.id];
              if (!jobs) return false;
              const fh = lock.ties === "all" || lock.ties === "fronthaul";
              const tr = lock.ties === "all" || lock.ties === "transport";
              return (fh && jobs.some((j) => j.startsWith("fh-"))) || (tr && jobs.includes("transport"));
            });
            if (tied.length === 0) return null;
            const stubY = (r: SledRegion) => MARGIN + r.y + r.h - 2.3;
            const bottom = Math.max(...tied.map(stubY));
            return (
              <g className="clock-ties" stroke="#8fb4d9" strokeWidth={0.22} fill="none">
                <line x1={trunkX} x2={trunkX} y1={ringY} y2={bottom} />
                {tied.map((r) => (
                  <line key={r.id} x1={MARGIN + r.x + r.w} x2={trunkX} y1={stubY(r)} y2={stubY(r)} />
                ))}
              </g>
            );
          })()}
          {cageCells.map((c) => (
            <rect
              key={`${c.region}-${c.index}`}
              className={c.lit ? "cage cage-lit" : "cage"}
              data-job={c.job}
              x={c.x + MARGIN}
              y={c.y + MARGIN}
              width={c.w}
              height={c.h}
              rx={0.25}
              fill={c.lit ? jobColour(c.job) : INK}
              stroke={c.lit ? INK : jobColour(c.job)}
              strokeWidth={c.lit ? 0.12 : 0.22}
              strokeDasharray={c.job === "spare" ? "0.5 0.35" : undefined}
            >
              <title>{`${c.region} cage ${c.index + 1}: ${jobWords(c.job)}, ${
                c.lit ? "link up" : c.job === "spare" ? "not used" : "link down"
              }`}</title>
            </rect>
          ))}
          {/* The lock ring: the left half closes on SyncE, the right on PTP. */}
          {(() => {
            const cx = MARGIN + timing.x + timing.w + 0.75 + RING_R + 0.9;
            const cy = MARGIN + timing.y + timing.h / 2;
            const half = (side: -1 | 1, closed: boolean) => (
              <path
                d={`M ${cx} ${cy - RING_R} A ${RING_R} ${RING_R} 0 0 ${side === 1 ? 1 : 0} ${cx} ${cy + RING_R}`}
                fill="none"
                stroke={closed ? "var(--accent)" : lock.holdover ? HOLD_TINT : "#4a5a70"}
                strokeWidth={closed ? 0.55 : 0.3}
                strokeDasharray={closed ? undefined : "0.6 0.5"}
                strokeLinecap="round"
              />
            );
            const words =
              lock.arc === 1 ? "SyncE + PTP locked" : lock.arc === 0.5 ? "SyncE only, no PTP" : "clock not locked";
            return (
              <g className="lock-ring" data-arc={lock.arc} data-holdover={lock.holdover ? "yes" : "no"}>
                <line
                  x1={MARGIN + timing.x + timing.w}
                  x2={cx - RING_R}
                  y1={cy}
                  y2={cy}
                  stroke="#8fb4d9"
                  strokeWidth={0.22}
                />
                {half(-1, lock.arc >= 0.5)}
                {half(1, lock.arc === 1)}
                <text x={cx + RING_R + 0.9} y={cy - 0.15} fill="#c9d6e8" fontSize={1.3}>
                  {words}
                </text>
                {lock.holdover && (
                  <text x={cx + RING_R + 0.9} y={cy + 1.55} fill={HOLD_TINT} fontSize={1.15}>
                    oscillator holding
                  </text>
                )}
              </g>
            );
          })()}
          {sectorBadges.map((b, i) => {
            const x = MARGIN + timing.x + timing.w + 2.2;
            const y = MARGIN + anatomy.height / 2 - (sectorBadges.length * 4.6) / 2 + i * 4.6;
            const tint = jobColour(`fh-${b.sector}`);
            const edge =
              b.look === "unsynced" ? UNSYNCED_TINT : b.look === "holding" ? HOLD_TINT : b.look === "on-air" ? "var(--accent)" : "#4a5a70";
            return (
              <g key={b.sector} className="sector-badge" data-look={b.look}>
                <rect
                  x={x}
                  y={y}
                  width={13}
                  height={3.8}
                  rx={0.7}
                  fill={INK}
                  stroke={edge}
                  strokeWidth={b.look === "off" ? 0.22 : 0.45}
                  strokeDasharray={b.look === "off" ? "0.7 0.5" : undefined}
                />
                <rect x={x + 0.8} y={y + 1.15} width={1.5} height={1.5} rx={0.25} fill={b.onAir ? tint : INK} stroke={tint} strokeWidth={0.22} />
                <text x={x + 3} y={y + 1.75} fill="#c9d6e8" fontSize={1.25}>
                  Sector {b.sector}
                </text>
                <text x={x + 3} y={y + 3.15} fill={b.look === "unsynced" ? UNSYNCED_TINT : b.look === "off" ? "#8494aa" : "#c9d6e8"} fontSize={1.1}>
                  {BADGE_WORDS[b.look]}
                </text>
              </g>
            );
          })}
        </g>
      )}
      {/* Orientation: top-down into the sled, front at the left. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        FRONT — every port and the timing connectors
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        REAR — fans and DC from the chassis
      </text>
    </svg>
    </MapFrame>
  );
}

import type { DetectAnatomy, DetectRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven detection-map renderer: draws whatever regions the backend
// sends, so a different timeline is data (anatomy.py), not code — same
// principle as the other twins' ChassisView/RackView/ClusterView.
//
// This view carries one idea the others do not have to. Corruption is
// *invisible* until content analysis reveals it, so snapshots are drawn
// identically until `revealed` goes true. Before that moment, a viewer
// looking at the timeline genuinely cannot tell which copies are ruined —
// which is exactly the position an administrator is in, and the reason the
// product exists. Marking them early would quietly undo the whole lesson.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["array", "snapshot", "inspect", "classifier", "models", "verdict", "recovery"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently doing work in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// Only ever applied once the analysis has established it.
const CORRUPT_FILL = "#3d1414";
const CORRUPT_STROKE = "#8c3a3a";

// A region that cannot do its job at this step (failure scenarios). The
// shared error token for dark diagrams, not a new colour.
const FAILED_STROKE = "var(--core-hot)";
const FAILED_FILL = "#2e1a10";

export function TimelineView({
  anatomy,
  active,
  selected,
  corruptedCount = 0,
  revealed = false,
  namedClean = -1,
  failed,
  notes,
  labels,
  noCleanCopy = false,
  removedCount = 0,
  evictedCount = 0,
  lockedCount = 0,
  beyondCount = 0,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
}: {
  anatomy: DetectAnatomy;
  active?: Set<string>;
  selected?: string | null;
  // How many of the newest snapshots contain corruption.
  corruptedCount?: number;
  // Whether content analysis has run. Until it has, corruption is drawn
  // exactly like health, because that is what it looks like.
  revealed?: boolean;
  // 1-based index of the snapshot the verdict named; -1 before a verdict.
  namedClean?: number;
  // Failure scenarios: regions that cannot do their job at this step, a
  // short status line per region id, and whether the verdict was that no
  // retained snapshot is clean.
  failed?: Set<string>;
  notes?: Record<string, string>;
  // Replacement labels by region id, for the same reason as `notes`.
  labels?: Record<string, string>;
  noCleanCopy?: boolean;
  // Failure scenarios: how many of the oldest drawn slots hold no copy any
  // more (exported for forensics and removed). Drawn as empty slots.
  removedCount?: number;
  // snapshot-flood: clean copies recycled off the old end; how many of the
  // drawn copies are locked; and copies held beyond the drawn row, all newer
  // than it and all of encrypted data.
  evictedCount?: number;
  lockedCount?: number;
  beyondCount?: number;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here), and a per-region layer look — ghost opacity plus an explode
  // offset. Both optional; without them the map draws as before.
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
  const rx = (r: DetectRegion) => r.x + MARGIN;
  const ry = (r: DetectRegion) => r.y + MARGIN;

  // The timeline, oldest to newest. Corruption always affects the newest
  // copies, so the boundary is derived rather than hard-coded.
  const snaps = anatomy.regions
    .filter((r) => r.kind === "snapshot")
    .sort((a, b) => a.x - b.x);
  const firstCorruptIdx = snaps.length - corruptedCount;
  const isCorrupt = (i: number) => corruptedCount > 0 && i >= firstCorruptIdx;
  const named = snaps[namedClean - 1] ?? null;
  const axisY = snaps.length > 0 ? ry(snaps[0]) + snaps[0].h + 0.7 : 0;
  // The full view is W x (H + 4): the outline plus the orientation labels.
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
      aria-label={`${anatomy.name} detection map`}
      onClick={() => onSelect?.(null)}
    >
      <rect
        x={0.5}
        y={0.5}
        width={W - 1}
        height={H + 3}
        rx={1.5}
        fill="#0d1420"
        stroke="#1f2935"
        strokeWidth={0.6}
      />

      {/* The time axis under the snapshot row. */}
      {snaps.length > 0 && (
        <g>
          <line
            x1={rx(snaps[0])}
            y1={axisY}
            x2={rx(snaps[snaps.length - 1]) + snaps[snaps.length - 1].w}
            y2={axisY}
            stroke="#2b3950"
            strokeWidth={0.2}
          />
          <text
            x={rx(snaps[0])}
            y={axisY + 2.0}
            fill="#8494aa"
            fontSize={1.5}
            letterSpacing={0.2}
          >
            OLDEST
          </text>
          <text
            x={rx(snaps[snaps.length - 1]) + snaps[snaps.length - 1].w}
            y={axisY + 2.0}
            textAnchor="end"
            fill="#8494aa"
            fontSize={1.5}
            letterSpacing={0.2}
          >
            {beyondCount > 0 && lockedCount > 0 ? "NEWEST LOCKED" : "NEWEST"}
          </text>
        </g>
      )}

      {/* Recycled copies leave at the left of the row. */}
      {evictedCount > 0 && snaps.length > 0 && (
        <g>
          {[1, 2, 3].map((n) => (
            <rect
              key={n}
              x={rx(snaps[0]) - n * 1.1}
              y={ry(snaps[0]) + n * 0.6}
              width={0.6}
              height={snaps[0].h - n * 1.2}
              fill="none"
              stroke="#8494aa"
              strokeWidth={0.15}
              strokeDasharray="0.6 0.6"
              opacity={1 - n * 0.25}
            />
          ))}
          <text
            x={rx(snaps[0])}
            y={ry(snaps[0]) - 1.2}
            fill="#c3cede"
            fontSize={1.5}
          >
            {`← ${evictedCount} clean ${evictedCount === 1 ? "copy" : "copies"} pushed off`}
          </text>
        </g>
      )}

      {beyondCount > 0 && snaps.length > 0 && (
        <text
          x={
            (rx(snaps[0]) +
              rx(snaps[snaps.length - 1]) +
              snaps[snaps.length - 1].w) /
            2
          }
          y={axisY + 2.0}
          textAnchor="middle"
          fill={revealed ? "#d98b8b" : "#c3cede"}
          fontSize={1.5}
        >
          {`+${beyondCount} newer ${beyondCount === 1 ? "copy" : "copies"} held beside these${
            // Only the flood's copies are ever this many; the one checked
            // copy taken after recovery is clean.
            revealed && beyondCount > 1 ? ", all encrypted" : ""
          }`}
        </text>
      )}

      {/* The verdict: a marker on the timeline, which is the whole output. */}
      {named && (
        <g>
          <line
            x1={rx(named) + named.w / 2}
            y1={ry(named) - 1.6}
            x2={rx(named) + named.w / 2}
            y2={ry(named)}
            stroke="var(--accent)"
            strokeWidth={0.5}
          />
          <text
            x={rx(named) + named.w / 2}
            y={ry(named) - 2.4}
            textAnchor="middle"
            fill="var(--accent)"
            fontSize={1.6}
            letterSpacing={0.15}
          >
            last clean
          </text>
        </g>
      )}

      {/* The other verdict: no marker to place, and the axis says so. */}
      {noCleanCopy && snaps.length > 0 && (
        <text
          x={
            (rx(snaps[0]) +
              rx(snaps[snaps.length - 1]) +
              snaps[snaps.length - 1].w) /
            2
          }
          y={ry(snaps[0]) - 1.2}
          textAnchor="middle"
          fill={FAILED_STROKE}
          fontSize={1.6}
          letterSpacing={0.15}
        >
          no clean copy on this array
        </text>
      )}

      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const snapIdx = snaps.indexOf(r);
        const look = regionLook?.(r.id);
        const corrupt = revealed && snapIdx >= 0 && isCorrupt(snapIdx);
        const isFailed = failed?.has(r.id) ?? false;
        const isRemoved = snapIdx >= 0 && snapIdx < removedCount;
        const note = notes?.[r.id];
        // The conclusion blocks are labelled for the incident that ends with
        // a named copy. When there is none, the label would be telling the
        // reader something the trace disproves, so the caller may swap it.
        const label = labels?.[r.id] ?? r.label;
        // Fit the label to the region: shrink to fit horizontally, fall back
        // to a rotated label for tall-narrow blocks, else tooltip only.
        const len = label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!label && r.h > 3.4 && hSize >= 1.05;
        const showVLabel = !showLabel && !!label && r.w >= 3 && vSize >= 1.05;
        const fontSize = hSize;
        const fill = corrupt
          ? CORRUPT_FILL
          : isFailed
            ? FAILED_FILL
            : isActive
            ? KIND_ACTIVE_FILL[r.kind]
            : style.fill;
        const stroke = corrupt
          ? CORRUPT_STROKE
          : isFailed
            ? FAILED_STROKE
            : isSel || isActive
            ? "var(--accent)"
            : style.stroke;
        const textFill = corrupt
          ? "#d98b8b"
          : isFailed
            ? FAILED_STROKE
            : isSel || isActive
            ? "var(--accent)"
            : style.text;
        return (
          <g
            key={r.id}
            {...a11yMap.region(r.id)}
            className={isActive ? "an-region region-active" : "an-region"}
            style={
              look
                ? {
                    opacity: look.opacity * (isRemoved ? 0.35 : 1),
                    transform: `translate(${look.dx}px, ${look.dy}px)`,
                  }
                : isRemoved
                  ? { opacity: 0.35 }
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
              fill={fill}
              stroke={stroke}
              strokeWidth={isSel || isActive || corrupt || isFailed ? 0.5 : 0.25}
              strokeDasharray={
                isFailed ? "1.2 0.8" : isRemoved ? "0.6 0.6" : undefined
              }
            />
            {showVLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h / 2}
                textAnchor="middle"
                fill={textFill}
                fontSize={vSize}
                letterSpacing={0.2}
                transform={`rotate(-90 ${rx(r) + r.w / 2} ${ry(r) + r.h / 2})`}
              >
                {label}
              </text>
            )}
            {showLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + (r.h < 6 ? r.h / 2 + fontSize * 0.35 : 2.6)}
                textAnchor="middle"
                fill={textFill}
                fontSize={fontSize}
                letterSpacing={0.12}
              >
                {label}
              </text>
            )}
            {note && r.h >= 8 && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h - 1.6}
                textAnchor="middle"
                fill={isFailed ? FAILED_STROKE : textFill}
                fontSize={1.5}
                letterSpacing={0.1}
              >
                {note}
              </text>
            )}
            {isRemoved && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h - 1.6}
                textAnchor="middle"
                fill={style.text}
                fontSize={1.5}
                letterSpacing={0.1}
              >
                removed
              </text>
            )}
            {snapIdx >= 0 && snapIdx < lockedCount && !corrupt && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h - 1.6}
                textAnchor="middle"
                fill={textFill}
                fontSize={1.5}
              >
                locked
              </text>
            )}
            {corrupt && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h - 1.6}
                textAnchor="middle"
                fill="#d98b8b"
                fontSize={1.5}
              >
                corrupt
              </text>
            )}
          </g>
        );
      })}
      {/* Orientation: what the diagram is actually navigating. */}
      <text x={MARGIN} y={H + 2.4} fill="#8494aa" fontSize={1.5} letterSpacing={0.1}>
        EVIDENCE — middle row, reads the bytes
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.4}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.5}
        letterSpacing={0.1}
      >
        {noCleanCopy
          ? "CONCLUSION — bottom row, and it names none"
          : "CONCLUSION — bottom row, names a copy"}
      </text>
    </svg>
    </MapFrame>
  );
}

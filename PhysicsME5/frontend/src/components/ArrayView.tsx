import type { ArrayMap, ArrayRegion, SimState } from "../types";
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

// The ME5 enclosure, painted by state: 24 drive slots across the top,
// controllers / cache / PSUs along the bottom. Clicking a healthy drive
// fails it; clicking a failed one replaces it; clicking a controller
// fails or restores it. Everything else pins its detail card.

const MARGIN = 2.5;

const STATE_FILL: Record<string, string> = {
  ok: "#2596be",
  failed: "#c8281e",
  rebuilding: "#e8c33d",
  queued: "#b58a2c",
  spare: "#3a4a5e",
  empty: "#141b26",
  offline: "#20242a",
  "write-through": "#e07b28",
  "read-cache": "#7a5fc4",
};

const STATE_BADGE: Record<string, string> = {
  failed: "✕",
  rebuilding: "…",
  queued: "…",
};

// The rebuild's fan-in (DCI-046): one line from every drive the rebuild reads
// to the drive it writes, and a dashed tie from the slot the lost member sat
// in. Which drives those are comes from the trace (rebuildReads,
// rebuildTarget, rebuildReplaces); nothing here guesses a RAID layout.
const slotNo = (id: string) => Number(id.split("-")[1]) + 1;

export function rebuildCaption(
  state: SimState,
  raidLevel: string,
  driveTb: number,
  adaptWidth = 8,
  allocatedPct = 100,
): string | null {
  if (state.rebuilding && state.rebuildDistributed && state.rebuildReads.length > 0) {
    // ADAPT (DCI-089): no target drive. Every survivor reads, and every
    // survivor takes a share of the rebuilt data into its spare space.
    const n = state.rebuildReads.length;
    const lost = state.rebuildReplaces ? slotNo(state.rebuildReplaces) : 0;
    const tb = +(driveTb * allocatedPct / 100).toFixed(2);
    return `ADAPT ${adaptWidth}+2 rebuild of slot ${lost}'s ${tb} TB reads all ${n} surviving drives and writes into the spare space on the same ${n}: each lost chunk costs ${adaptWidth} reads and 1 write, shared by every survivor. No hot spare, no target drive.`;
  }
  if (!state.rebuilding || !state.rebuildTarget || state.rebuildReads.length === 0) return null;
  const n = state.rebuildReads.length;
  const target = slotNo(state.rebuildTarget);
  const lost = state.rebuildReplaces ? slotNo(state.rebuildReplaces) : target;
  const where = lost === target
    ? `onto the fresh drive in slot ${target}`
    : `onto slot ${target}, which takes over from slot ${lost}`;
  const head = `RAID ${raidLevel} rebuild reads ${n} drive${n === 1 ? "" : "s"} × ${driveTb} TB to write 1 × ${driveTb} TB ${where}.`;
  if (raidLevel === "5" || raidLevel === "6") {
    return `${head} Until it finishes, every host read of the lost member is rebuilt from the same ${n} drives.`;
  }
  return `${head} The one drive read is its mirror partner, slot ${slotNo(state.rebuildReads[0])}. Pairs follow slot order here, which is a modelling convention and not Dell's published layout.`;
}

// A narrow region (a cache module) shrinks its state label to fit.
const stLabel = (st: string) => (st === "failed" ? "✕ failed" : st);

export function ArrayView({
  anatomy,
  state,
  selected,
  onSelect,
  onDriveClick,
  onControllerClick,
  showRebuildFlows,
  raidLevel,
  driveTb,
  adaptWidth,
  allocatedPct,
}: {
  anatomy: ArrayMap;
  state: SimState | null;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  onDriveClick?: (index: number) => void;
  onControllerClick?: (id: string) => void;
  // Draw what the running rebuild reads and writes, with a caption under
  // the map. The caption needs the build's RAID level and drive size.
  showRebuildFlows?: boolean;
  raidLevel?: string;
  driveTb?: number;
  adaptWidth?: number;
  allocatedPct?: number;
}) {
  // The keyboard and screen-reader structure of the map (twin-ui: a11y/).
  const a11yMap = useAccessibleMap({ name: anatomy.name, regions: anatomy.regions, selected, onSelect });
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: ArrayRegion) => r.x + MARGIN;
  const ry = (r: ArrayRegion) => r.y + MARGIN;

  const byId = new Map(anatomy.regions.map((r) => [r.id, r]));
  const caption =
    showRebuildFlows && state && raidLevel && driveTb
      ? rebuildCaption(state, raidLevel, driveTb, adaptWidth, allocatedPct)
      : null;
  // ADAPT: the drives the rebuild reads and writes, each with its spare space.
  const spread = caption && state?.rebuildDistributed
    ? state.rebuildReads.map((id) => byId.get(id)).filter((r): r is ArrayRegion => !!r)
    : [];
  const target = caption && state?.rebuildTarget ? byId.get(state.rebuildTarget) : undefined;
  const lost = caption && state?.rebuildReplaces ? byId.get(state.rebuildReplaces) : undefined;
  const reads = target && state
    ? state.rebuildReads.map((id) => byId.get(id)).filter((r): r is ArrayRegion => !!r)
    : [];
  const cx = (r: ArrayRegion) => rx(r) + r.w / 2;
  const span = Math.max(1, ...reads.map((r) => (target ? Math.abs(cx(r) - cx(target)) : 0)));
  // The dashes move toward the target as the rebuild advances. No timer:
  // the offset is a function of the state.
  const dashOffset = -(((state?.rebuildPct ?? 0) * 0.7) % 1.4);
  const showTie =
    !!target && !!lost && lost.id !== target.id &&
    state?.regionStates[lost.id] === "failed";

  return (
    <>
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={`0 0 ${W} ${H + 11}`}
      aria-label={`${anatomy.name} state map`}
      onClick={() => onSelect?.(null)}
    >
      <rect
        x={0.5} y={0.5} width={W - 1} height={H - 1} rx={1.5}
        fill="#0d1420" stroke="#1f2935" strokeWidth={0.6}
      />
      {anatomy.regions.map((r) => {
        const st = state?.regionStates[r.id] ?? "empty";
        const isSel = r.id === selected;
        const isDrive = r.kind === "drive";
        const fill = STATE_FILL[st] ?? "#2596be";
        const ink = inkFor(fill);
        const badge = STATE_BADGE[st];
        return (
          <g
            key={r.id}
            {...a11yMap.region(r.id)}
            className="an-region"
            onClick={(e) => {
              e.stopPropagation();
              if (isDrive && onDriveClick && st !== "empty" && st !== "read-cache") {
                onDriveClick(Number(r.id.split("-")[1]));
              } else if (r.kind === "controller" && onControllerClick) {
                onControllerClick(r.id);
              } else {
                onSelect?.(isSel ? null : r.id);
              }
            }}
          >
            <rect
              x={rx(r)} y={ry(r)} width={r.w} height={r.h} rx={0.6}
              fill={fill}
              stroke={isSel ? "var(--accent)" : st === "failed" ? "#c8281e" : "#0d1420"}
              strokeWidth={isSel ? 0.6 : 0.3}
              opacity={st === "empty" ? 0.6 : 1}
            />
            {isDrive ? (
              <>
                <text
                  x={rx(r) + r.w / 2} y={ry(r) + 3}
                  textAnchor="middle" fill={ink}
                  fontSize={1.6} fontWeight={600}
                >
                  {r.label}
                </text>
                {badge && (
                  <text
                    x={rx(r) + r.w / 2} y={ry(r) + r.h / 2 + 1}
                    textAnchor="middle"
                    fill={ink} fontSize={2.6} fontWeight={700}
                  >
                    {badge}
                  </text>
                )}
                {st === "rebuilding" && state && (
                  <rect
                    x={rx(r) + 0.4}
                    y={ry(r) + r.h - 2}
                    width={(r.w - 0.8) * Math.min(1, state.rebuildPct / 100)}
                    height={1.2}
                    fill="#0d1420"
                  />
                )}
              </>
            ) : (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + (r.h < 6 ? r.h / 2 + 0.7 : 3)}
                textAnchor="middle" fill={ink}
                fontSize={Math.min(1.9, (r.w - 1) / (r.label.length * 0.62))}
                fontWeight={600}
              >
                {r.label}
              </text>
            )}
            {!isDrive && st !== "ok" && st !== "empty" && (
              <text
                x={rx(r) + r.w / 2} y={ry(r) + r.h - 2}
                textAnchor="middle" fill={ink}
                fontSize={Math.min(1.7, (r.w - 1) / (stLabel(st).length * 0.62))}
                fontWeight={700}
              >
                {stLabel(st)}
              </text>
            )}
          </g>
        );
      })}
      {spread.length > 0 && (
        <g className="rebuild-flows rebuild-spread" aria-hidden="true" pointerEvents="none" fill="none">
          {/* A dashed ring on every survivor: its share of the spare space,
              which the rebuilt data is written into. */}
          {spread.map((r) => (
            <rect
              key={r.id}
              className="spare-space-ring"
              x={rx(r) - 0.35} y={ry(r) - 0.35} width={r.w + 0.7} height={r.h + 0.7} rx={0.8}
              stroke={STATE_FILL.rebuilding}
              strokeWidth={0.3}
              strokeDasharray="0.8 0.6"
              strokeDashoffset={dashOffset}
            />
          ))}
        </g>
      )}
      {target && (
        <g className="rebuild-flows" aria-hidden="true" pointerEvents="none" fill="none">
          {/* No <title>: the caption is the paragraph under the map, and a
              hover title here would repeat it to a screen reader. */}
          {reads.map((r) => {
            const x0 = cx(r);
            const x1 = cx(target);
            const y = ry(r) + r.h;
            // Far drives bow deeper, so 22 lines fan out instead of stacking.
            const depth = 1.5 + 4.5 * (Math.abs(x0 - x1) / span);
            return (
              <path
                key={r.id}
                className="rebuild-read"
                d={`M ${x0} ${y} Q ${(x0 + x1) / 2} ${y + depth} ${x1} ${ry(target) + target.h}`}
                stroke={STATE_FILL.rebuilding}
                strokeOpacity={0.55}
                strokeWidth={0.25}
                strokeDasharray="0.8 0.6"
                strokeDashoffset={dashOffset}
              />
            );
          })}
          {showTie && lost && (
            <>
              <path
                className="rebuild-tie"
                d={`M ${cx(lost)} ${ry(lost)} Q ${(cx(lost) + cx(target)) / 2} ${ry(lost) - 3.6} ${cx(target)} ${ry(target)}`}
                stroke={STATE_FILL.failed}
                strokeWidth={0.3}
                strokeDasharray="0.9 0.6"
              />
              <path
                d={`M ${cx(target) - 0.7} ${ry(target) - 1} L ${cx(target)} ${ry(target)} L ${cx(target) + 0.7} ${ry(target) - 1}`}
                stroke={STATE_FILL.failed}
                strokeWidth={0.3}
              />
            </>
          )}
        </g>
      )}
      {/* Legend. */}
      <g fontSize={1.7} fill="#8494aa">
        {(
          [
            ["ok", "healthy"],
            ["spare", "hot spare"],
            ["rebuilding", "rebuilding"],
            ["failed", "failed"],
            ["write-through", "write-through"],
            ["read-cache", "read cache"],
          ] as const
        ).map(([k, label], i) => (
          <g key={k}>
            <rect
              x={MARGIN + i * 17} y={H + 1.4} width={2.4} height={2.4}
              fill={STATE_FILL[k]}
            />
            <text x={MARGIN + i * 17 + 3.2} y={H + 3.4}>{label}</text>
          </g>
        ))}
        <text x={MARGIN} y={H + 7.6}>
          click a drive to fail / replace it · click a controller to fail it
        </text>
      </g>
    </svg>
    </MapFrame>
    {caption && <p className="mini rebuild-caption">{caption}</p>}
    </>
  );
}

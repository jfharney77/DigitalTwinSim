import { useId } from "react";
import { kindStyles } from "@twinsim/twin-ui";
import type { ObjectRegion, ObjectState, RegionKind } from "../types";
import {
  BADGE_SIZE,
  CAPTION_SIZE,
  MOVE_COLOR,
  captionLines,
  pipLayout,
} from "../chunkPips";

// One chunk drawn on the node columns (DCI-121): three outlined bars while it
// is open and mirrored, sixteen pips once it is sealed (coding pips hatched),
// a ring and "×2" where a node holds two, and on the rebalance step the pips
// that moved with an arc from the slot each one left. Every position comes
// from chunkPips.ts, which reads the engine's sampleChunk; nothing here
// decides where a piece lives. Passed to ObjectPathView through `overlay`.

const STYLE = kindStyles<RegionKind>(["datanode", "erasure"]);
// Pips take the node kind's text colour, copies the chunk layer's.
export const PIP_COLOR = STYLE.datanode.text;
export const COPY_COLOR = STYLE.erasure.text;

export function ChunkOverlay({
  regions,
  state,
  offset = 2.5,
}: {
  regions: readonly ObjectRegion[];
  state: ObjectState | null;
  // ObjectPathView's margin, as DiffOutline takes it.
  offset?: number;
}) {
  const hatch = `chunk-hatch-${useId().replace(/[^a-zA-Z0-9]/g, "")}`;
  if (!state) return null;
  const layout = pipLayout(state, regions);
  const lines = captionLines(state, regions);
  return (
    <g
      className="chunk-overlay"
      transform={`translate(${offset} ${offset})`}
      pointerEvents="none"
      data-step={state.step}
    >
      <defs>
        <pattern
          id={hatch}
          width={0.55}
          height={0.55}
          patternUnits="userSpaceOnUse"
          patternTransform="rotate(45)"
        >
          <rect width={0.55} height={0.55} fill={PIP_COLOR} fillOpacity={0.22} />
          <rect width={0.22} height={0.55} fill={PIP_COLOR} />
        </pattern>
      </defs>

      {layout.copies.map((c) => (
        <rect
          key={`copy-${c.node}`}
          className="chunk-copy"
          data-node={c.node}
          x={c.x}
          y={c.y}
          width={c.w}
          height={c.h}
          rx={0.3}
          fill={COPY_COLOR}
          fillOpacity={0.18}
          stroke={COPY_COLOR}
          strokeWidth={0.3}
        />
      ))}

      {layout.rings.map((r) => (
        <g key={`ring-${r.node}`} className="chunk-ring" data-node={r.node}>
          <rect
            x={r.x}
            y={r.y}
            width={r.w}
            height={r.h}
            rx={0.5}
            fill="none"
            stroke={PIP_COLOR}
            strokeWidth={0.22}
          />
          <text
            x={r.badgeX}
            y={r.badgeY}
            textAnchor="middle"
            fill={PIP_COLOR}
            fontSize={BADGE_SIZE}
          >
            ×{r.count}
          </text>
        </g>
      ))}

      {layout.arcs.map((a) => (
        <g key={`arc-${a.fragment}`} className="chunk-arc" data-from={a.from} data-to={a.to}>
          <rect
            x={a.left.x}
            y={a.left.y}
            width={a.left.w}
            height={a.left.h}
            rx={0.25}
            fill="none"
            stroke={PIP_COLOR}
            strokeOpacity={0.6}
            strokeWidth={0.14}
            strokeDasharray="0.4 0.3"
          />
          <path
            d={`M ${a.x1} ${a.y1} Q ${a.cx} ${a.cy} ${a.x2} ${a.y2 - 0.25}`}
            fill="none"
            stroke={MOVE_COLOR}
            strokeWidth={0.2}
            strokeOpacity={0.85}
          />
          <path
            d={`M ${a.x2 - 0.55} ${a.y2 - 0.95} L ${a.x2} ${a.y2 - 0.2} L ${a.x2 - 0.95} ${a.y2 - 0.3}`}
            fill="none"
            stroke={MOVE_COLOR}
            strokeWidth={0.2}
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </g>
      ))}

      {layout.pips.map((p) => (
        <rect
          key={`pip-${p.fragment}`}
          className={`chunk-pip chunk-pip-${p.kind}`}
          data-fragment={p.fragment}
          data-node={p.node}
          data-moved={p.moved ? "true" : undefined}
          x={p.x}
          y={p.y}
          width={p.w}
          height={p.h}
          rx={0.25}
          fill={p.kind === "data" ? PIP_COLOR : `url(#${hatch})`}
          stroke={p.moved ? MOVE_COLOR : PIP_COLOR}
          strokeWidth={p.moved ? 0.22 : 0.14}
        />
      ))}

      {lines.map((l) => (
        <text
          key={l.id}
          className={`chunk-caption chunk-caption-${l.id}`}
          x={l.x}
          y={l.y}
          fill={l.color}
          fontSize={CAPTION_SIZE}
        >
          {l.text}
        </text>
      ))}
    </g>
  );
}

// The key to the chunk drawing, for the side panel beside the map legend.
export function ChunkLegend() {
  const tile = (children: React.ReactNode) => (
    <svg className="chunk-swatch" viewBox="0 0 16 8" width={16} height={8} aria-hidden="true">
      <rect width={16} height={8} rx={1} fill={STYLE.datanode.fill} />
      {children}
    </svg>
  );
  return (
    <section className="tw-legend chunk-legend" aria-label="The chunk drawn on the nodes">
      <h2>The chunk</h2>
      <ul>
        <li>
          {tile(<rect x={2} y={2} width={12} height={4} rx={0.8} fill={PIP_COLOR} />)}
          <span>data fragment</span>
        </li>
        <li>
          {tile(
            <>
              <rect x={2} y={2} width={12} height={4} rx={0.8} fill={PIP_COLOR} fillOpacity={0.22} stroke={PIP_COLOR} strokeWidth={0.6} />
              <path d="M4 6 L8 2 M7 6 L11 2 M10 6 L14 2" stroke={PIP_COLOR} strokeWidth={1} />
            </>,
          )}
          <span>coding fragment</span>
        </li>
        <li>
          {tile(
            <rect x={2} y={1.5} width={12} height={5} rx={0.8} fill={COPY_COLOR} fillOpacity={0.18} stroke={COPY_COLOR} strokeWidth={1} />,
          )}
          <span>whole copy, while the chunk is open</span>
        </li>
      </ul>
      <p className="mini chunk-legend-note">
        One chunk is drawn and stands for all of them. A ring and ×2 mark a
        node holding two of its fragments. Which node holds which piece is
        this twin's round-robin illustration; Dell does not publish
        ObjectScale's placement rule.
      </p>
    </section>
  );
}

import type { AgentState, CounterfactualSend, StackAnatomy, StackRegion, RegionKind } from "../types";
import {
  bandBoxes,
  bandsVisible,
  dartText,
  darts,
  hiddenCalls,
  recordSentence,
  scaleTokens,
  tallyBar,
  tallyText,
} from "../callDarts";
import type { StackGeom } from "../callDarts";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven map renderer: draws whatever regions the backend sends, so
// the layout is data (anatomy.py), not code. Zone outlines are derived from
// each region's `zone` field. The `active` set lights regions up during
// playback, and three paths are derived from it by region kind: a model
// call (agent to the inference route), an allowed tool call (agent to the
// tools), and a refused outbound request, which is drawn dashed in the
// error colour and stops at the edge of the desk.
//
// With `record` (DCI-301) the tool calls are kept: every call made so far
// stays on the map as a dart, the model block carries the desk's token tally,
// and from the refusal on two dashed, empty bands show what two other
// configurations would have sent across the edge, on the tally's scale.
// Nothing solid is drawn across the edge of the desk.

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const TILE_PAD = 1.3;
const REFUSED = "#e0605a";
// What 29,400 tokens draw as: the tally's length and a band's thickness.
const TALLY_LEN = 15;
const MARK_FONT = 1.3;
const BAND_FONT = 1.1;

export interface CallRecord {
  trace: AgentState[];
  cursor: number;
  // The other configurations' totals; the bands wait for them.
  sends?: CounterfactualSend[] | null;
}

const ZONE_LABEL: Record<string, string> = {
  people: "THE WORKGROUP",
  workstation: "ON THE WORKSTATION",
  outside: "OUTSIDE",
};

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["workgroup", "queue", "operator", "agent", "policy", "tools", "data", "router", "model", "gpu", "boundary", "cloud"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

function tileBoxes(regions: StackRegion[]) {
  const boxes = new Map<string, { x0: number; y0: number; x1: number; y1: number }>();
  for (const r of regions) {
    if (r.zone === "edge") continue;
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

export function StackView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  record,
}: {
  anatomy: StackAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // The run so far, kept on the map. Without it only the current step's path
  // is drawn, as before.
  record?: CallRecord;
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
  const baseMap = useAccessibleMap({
    name: anatomy.name,
    regions: anatomy.regions,
    active,
    selected,
    onSelect,
    panZoom,
  });
  const said = record ? recordSentence(record.trace, record.cursor, record.sends ?? null) : "";
  const a11yMap = said ? { ...baseMap, description: `${baseMap.description} ${said}` } : baseMap;
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: StackRegion) => r.x + MARGIN;
  const ry = (r: StackRegion) => r.y + MARGIN;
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
      aria-label={`${anatomy.name}: the workgroup, the workstation behind its policy layer, the edge of the desk and a hosted model API outside it`}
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
      {tileBoxes(anatomy.regions).map(([tile, b]) => (
        <g key={tile} className="tile-outline">
          <rect
            x={b.x0 + MARGIN - TILE_PAD}
            y={b.y0 + MARGIN - TILE_PAD}
            width={b.x1 - b.x0 + 2 * TILE_PAD}
            height={b.y1 - b.y0 + 2 * TILE_PAD}
            rx={1.2}
            fill="#111a28"
            stroke="#34465e"
            strokeWidth={0.3}
            strokeDasharray="1 0.6"
          />
          <text
            x={b.x0 + MARGIN - TILE_PAD + 0.6}
            y={b.y0 + MARGIN - TILE_PAD - 0.4}
            fill="#8494aa"
            fontSize={1.2}
            letterSpacing={0.2}
          >
            {ZONE_LABEL[tile] ?? tile.toUpperCase()}
          </text>
        </g>
      ))}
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
      {(() => {
        const by = (kind: RegionKind) => anatomy.regions.find((r) => r.kind === kind);
        const agent = by("agent");
        const policy = by("policy");
        const router = by("router");
        const tools = by("tools");
        const edge = by("boundary");
        if (!agent || !policy || !active?.has(agent.id) || !active?.has(policy.id)) {
          return null;
        }
        const x0 = agent.x + agent.w + MARGIN;
        const path = (toX: number, y: number, label: string, refused = false) => {
          const colour = refused ? REFUSED : "var(--accent)";
          return (
            <g className="link-flow" pointerEvents="none">
              <line
                x1={x0}
                y1={y}
                x2={toX - 1.4}
                y2={y}
                stroke={colour}
                strokeWidth={refused ? 0.35 : 0.45}
                strokeDasharray={refused ? "0.9 0.7" : undefined}
              />
              {refused ? (
                <path
                  d={`M ${toX - 2} ${y - 1} l 2 2 m 0 -2 l -2 2`}
                  stroke={colour}
                  strokeWidth={0.5}
                  fill="none"
                />
              ) : (
                <path d={`M ${toX} ${y} l -1.6 -0.9 v 1.8 z`} fill={colour} />
              )}
              <text
                x={policy.x + policy.w + MARGIN + 1}
                y={y - 0.7}
                fill={colour}
                fontSize={1.3}
                letterSpacing={0.15}
              >
                {label}
              </text>
            </g>
          );
        };
        if (record && !(router && active.has(router.id))) return null;
        if (edge && active.has(edge.id)) {
          // Between the tools row and the inference route: the request
          // crosses the policy band and stops at the edge of the desk.
          const y = (tools ? tools.y + tools.h : policy.y) + MARGIN + 1.5;
          return path(edge.x + MARGIN, y, "outbound request refused, nothing sent", true);
        }
        if (router && active.has(router.id)) {
          return path(router.x + MARGIN, router.y + router.h / 2 + MARGIN, "");
        }
        if (tools && active.has(tools.id)) {
          return path(tools.x + MARGIN, tools.y + tools.h / 2 + MARGIN, "");
        }
        return null;
      })()}
      {record &&
        (() => {
          const by = (kind: RegionKind) => anatomy.regions.find((r) => r.kind === kind);
          const agent = by("agent");
          const policy = by("policy");
          const tools = by("tools");
          const router = by("router");
          const model = by("model");
          const edge = by("boundary");
          const cloud = by("cloud");
          const state = record.trace[record.cursor];
          if (!agent || !policy || !tools || !edge || !cloud || !state) return null;
          const geom: StackGeom = {
            agent,
            tools,
            boundary: edge,
            cloud,
            floorY: router ? router.y : tools.y + tools.h + 3,
          };
          const sends = record.sends ?? [];
          const scale = scaleTokens(record.trace, sends);
          const drawn = darts(record.trace, record.cursor, geom);
          const hidden = hiddenCalls(record.trace, record.cursor);
          const tally = tallyBar(state, scale, TALLY_LEN);
          const bands = bandsVisible(record.trace, record.cursor) ? bandBoxes(sends, scale, TALLY_LEN, geom) : [];
          const toolsText = KIND_STYLE.tools.text;
          const cloudText = KIND_STYLE.cloud.text;
          const zeroX = edge.x + edge.w + MARGIN + 0.5;
          const zeroY = (bands[0] ? bands[0].y + bands[0].h : cloud.y + 10.4) + MARGIN + 3.2;
          return (
            <g className="call-record" pointerEvents="none" fontSize={MARK_FONT} letterSpacing={0.1}>
              {/* A dart per tool call so far. Allowed: solid, ends on the
                  tools. Refused: dashed, stops at the edge with a cross. */}
              {drawn.map((d) => {
                const colour = d.allowed ? "var(--accent)" : REFUSED;
                const y = d.y + MARGIN;
                const x1 = d.startX + MARGIN;
                const x2 = d.endX + MARGIN;
                return (
                  <g
                    key={d.step}
                    className={d.allowed ? "dart dart-allowed" : "dart dart-refused"}
                    data-step={d.step}
                    data-current={d.current ? "true" : undefined}
                  >
                    <g opacity={d.current ? 1 : 0.5}>
                      <line
                        x1={x1}
                        y1={y}
                        x2={x2 - 1.4}
                        y2={y}
                        stroke={colour}
                        strokeWidth={d.current ? 0.5 : 0.35}
                        strokeDasharray={d.allowed ? undefined : "0.9 0.7"}
                      />
                      {d.allowed ? (
                        <path d={`M ${x2} ${y} l -1.6 -0.9 v 1.8 z`} fill={colour} />
                      ) : (
                        <path d={`M ${x2 - 2} ${y - 1} l 2 2 m 0 -2 l -2 2`} stroke={colour} strokeWidth={0.5} fill="none" />
                      )}
                    </g>
                    {d.allowed ? (
                      <text x={x2 + 1} y={y + 0.45} fill={toolsText}>
                        {dartText(d)}
                      </text>
                    ) : (
                      <text x={policy.x + policy.w + MARGIN + 1} y={y - 0.7} fill={REFUSED}>
                        {dartText(d)}
                      </text>
                    )}
                  </g>
                );
              })}
              {hidden > 0 && (
                <text x={tools.x + MARGIN + 1} y={tools.y + tools.h + MARGIN - 0.5} fill={toolsText}>
                  and {hidden} more
                </text>
              )}
              {/* The desk's tally: prompt tokens read, then tokens generated. */}
              {model && (
                <g className="token-tally">
                  <rect
                    x={model.x + MARGIN + 2}
                    y={model.y + MARGIN + 4.4}
                    width={TALLY_LEN + tallyBar(record.trace[record.trace.length - 1], scale, TALLY_LEN).generated}
                    height={1.5}
                    fill="none"
                    stroke={KIND_STYLE.model.text}
                    strokeWidth={0.12}
                  />
                  <rect
                    className="tally-read"
                    x={model.x + MARGIN + 2}
                    y={model.y + MARGIN + 4.4}
                    width={tally.read}
                    height={1.5}
                    fill={KIND_STYLE.model.text}
                  />
                  <rect
                    className="tally-generated"
                    x={model.x + MARGIN + 2 + tally.read}
                    y={model.y + MARGIN + 4.4}
                    width={tally.generated}
                    height={1.5}
                    fill={KIND_STYLE.model.text}
                    fillOpacity={0.45}
                  />
                  <text x={model.x + MARGIN + 2} y={model.y + MARGIN + 8.2} fill={KIND_STYLE.model.text}>
                    {tallyText(state)}
                  </text>
                </g>
              )}
              {/* What was sent: a bar of no width at the edge, and its number. */}
              <g className="sent-zero">
                <line
                  x1={zeroX}
                  y1={zeroY - 1.6}
                  x2={zeroX}
                  y2={zeroY + 0.5}
                  stroke={cloudText}
                  strokeWidth={0.15}
                />
                <text x={zeroX + 0.5} y={zeroY} fill={cloudText} fontSize={BAND_FONT}>
                  {state.tokensSentToCloud.toLocaleString("en-US")} tokens sent
                </text>
              </g>
              {/* What would have crossed: dashed and empty, never solid. */}
              {bands.map((b) => (
                <g key={b.label} className="ghost-band" fontSize={BAND_FONT}>
                  <rect
                    x={b.x + MARGIN}
                    y={b.y + MARGIN}
                    width={b.w}
                    height={b.h}
                    fill="none"
                    stroke={cloudText}
                    strokeWidth={0.2}
                    strokeDasharray="1 0.7"
                  />
                  {[...b.lines, `${b.tokens.toLocaleString("en-US")} tokens`].map((line, i, all) => (
                    <text
                      key={line}
                      x={b.x + MARGIN + b.w / 2}
                      y={b.y + MARGIN + b.h / 2 + (i - (all.length - 1) / 2) * 1.6 + 0.4}
                      textAnchor="middle"
                      fill={cloudText}
                    >
                      {line}
                    </text>
                  ))}
                </g>
              ))}
            </g>
          );
        })()}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        LEFT — the workgroup: requests arrive here
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        RIGHT — outside the desk: nothing is sent here
      </text>
    </svg>
    </MapFrame>
  );
}

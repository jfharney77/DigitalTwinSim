import type { NodeAnatomy, NodeRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";
import {
  RACK_POSITIONS,
  YARDSTICK_NOTE,
  bankReadout,
  bankTags,
  fmt,
  gapCaption,
  ledgerCaption,
  ledgerStrip,
  rackMarks,
} from "../nodeGlyphs";
import type { GlyphStep } from "../nodeGlyphs";

// Data-driven node map renderer: draws whatever regions the backend sends,
// so a different node is data (anatomy.py), not code — same principle as the
// GPU app's AnatomyView and the other twins' chassis views. The `active` set
// lights regions up during playback. The module outline is derived from the
// regions flagged `onModule`: it is their bounding box, and it holds the
// processors, the link between them and all of the memory, which is the
// lesson. Each memory bank draws short connections to the processor beside
// it. The rack strip at the bottom draws one tick per mounting position.
// Regions of kind "ghost" are the other design's parts: always dashed, drawn
// under everything else, and never lit, whatever the trace says.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["storage", "cooling", "cpu", "memory", "c2c", "riser", "network", "management", "power", "feed", "rack", "ghost"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const MODULE_PAD = 1.4;
// Connections drawn between each memory bank and its processor.
const LINES_PER_BANK = 5;
// Mounting positions drawn in the rack strip: RACK_POSITIONS, from nodeGlyphs.

export interface RackFill {
  racked: number;
  online: number;
  watts: number;
  budget: number;
}

export function NodeView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  rack,
  overlay,
  moduleCaption,
  ledger,
}: {
  anatomy: NodeAnatomy;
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
  // The rack's state at the current trace step; without it the strip is
  // drawn empty.
  rack?: RackFill;
  // Drawn over the regions, in the map's own coordinates (the compare
  // view's outlines).
  overlay?: React.ReactNode;
  // The line on the outline around the module. The compare view passes the
  // counterfactual's; without it the map prints its own, as before.
  moduleCaption?: string;
  // The trace step whose watts are drawn on the map (DCI-316): a watt tag
  // in each memory bank beside the DIMM yardstick's, connections as wide as
  // the bandwidth, the node's ledger on the module outline and the two
  // budget marks on the rack. Without it the map draws exactly as before.
  ledger?: GlyphStep;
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
  // Only memory on the module is wired straight to the processor beside it.
  const banks = anatomy.regions.filter((r) => r.kind === "memory" && r.onModule);
  const tags = ledger ? bankTags(ledger, banks.map((b) => b.id)) : [];
  const tagOf = (id: string) => tags.find((t) => t.id === id);
  const strip = ledger ? ledgerStrip(ledger) : null;
  const marks = ledger ? rackMarks(ledger) : null;
  // A screen reader hears each bank's watts after its name.
  const spoken = ledger
    ? anatomy.regions.map((r) => {
        const t = tagOf(r.id);
        return t ? { ...r, label: `${r.label}, ${bankReadout(t)}` } : r;
      })
    : anatomy.regions;
  const a11yMap = useAccessibleMap({
    name: anatomy.name,
    regions: spoken,
    active,
    selected,
    onSelect,
    panZoom,
  });
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: NodeRegion) => r.x + MARGIN;
  const ry = (r: NodeRegion) => r.y + MARGIN;
  // The module outline: one box around everything flagged onModule.
  const onModule = anatomy.regions.filter((r) => r.onModule);
  const cpus = anatomy.regions.filter((r) => r.kind === "cpu");
  const box =
    onModule.length > 0
      ? {
          x0: Math.min(...onModule.map((r) => r.x)),
          y0: Math.min(...onModule.map((r) => r.y)),
          x1: Math.max(...onModule.map((r) => r.x + r.w)),
          y1: Math.max(...onModule.map((r) => r.y + r.h)),
        }
      : null;
  const moduleLit = onModule.some((r) => active?.has(r.id) ?? false);
  const moduleLook = cpus[0] ? regionLook?.(cpus[0].id) : undefined;
  // Memory connections: from each bank to the processor in its own row.
  const links = banks.flatMap((bank) => {
    const cy = bank.y + bank.h / 2;
    const cpu = [...cpus].sort(
      (a, b) => Math.abs(a.y + a.h / 2 - cy) - Math.abs(b.y + b.h / 2 - cy),
    )[0];
    if (!cpu) return [];
    const left = bank.x < cpu.x;
    const x1 = left ? bank.x + bank.w : bank.x;
    const x2 = left ? cpu.x : cpu.x + cpu.w;
    const lit = (active?.has(bank.id) ?? false) && (active?.has(cpu.id) ?? false);
    // With the ledger, one band as tall as the bandwidth it carries.
    if (ledger) return [];
    return Array.from({ length: LINES_PER_BANK }, (_, k) => {
      const y = bank.y + (bank.h * (k + 1)) / (LINES_PER_BANK + 1);
      return { key: `${bank.id}-${k}`, x1, x2, y, lit };
    });
  });
  const bands = ledger
    ? banks.flatMap((bank) => {
        const cy = bank.y + bank.h / 2;
        const cpu = [...cpus].sort(
          (a, b) => Math.abs(a.y + a.h / 2 - cy) - Math.abs(b.y + b.h / 2 - cy),
        )[0];
        const tag = tagOf(bank.id);
        if (!cpu || !tag) return [];
        const left = bank.x < cpu.x;
        const x1 = left ? bank.x + bank.w : cpu.x + cpu.w;
        const x2 = left ? cpu.x : bank.x;
        const lit = (active?.has(bank.id) ?? false) && (active?.has(cpu.id) ?? false);
        return [{ id: bank.id, x: x1, w: x2 - x1, cy, h: bank.h * tag.bandFraction, lit, gbps: tag.gbps }];
      })
    : [];
  // The ledger strip runs along the outline's top edge. Its full width is
  // the same node with DIMMs, so the dashed overrun ends at the outline.
  const stripBox =
    box && strip && strip.segments.length > 0
      ? (() => {
          const x = box.x0 + MARGIN - MODULE_PAD;
          const full = box.x1 - box.x0 + 2 * MODULE_PAD;
          return { x, y: box.y0 + MARGIN - MODULE_PAD - 2.2, w: full / (1 + strip.dimmOverrun), full };
        })()
      : null;
  // A camera box maps to the same framing scaled down, so the whole-map box
  // reproduces the default viewBox exactly and a tween never jumps.
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + 2 * MARGIN * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H}`;
  const nodeBottom = Math.max(
    ...anatomy.regions
      .filter((r) => r.kind !== "feed" && r.kind !== "rack")
      .map((r) => r.y + r.h),
  );

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name} map`}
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
      {/* The module, outlined under its parts: processors, link and memory
          all sit inside it. */}
      <g
        className="module-outline"
        pointerEvents="none"
        style={moduleLook ? { opacity: moduleLook.opacity } : undefined}
      >
        {box && (
          <>
            <rect
              x={box.x0 + MARGIN - MODULE_PAD}
              y={box.y0 + MARGIN - MODULE_PAD - 1.6}
              width={box.x1 - box.x0 + 2 * MODULE_PAD}
              height={box.y1 - box.y0 + 2 * MODULE_PAD + 1.6}
              rx={1}
              fill="#101a2a"
              stroke={moduleLit ? "var(--accent)" : "#3a4a6b"}
              strokeOpacity={moduleLit ? 0.7 : 0.8}
              strokeWidth={0.22}
              strokeDasharray={moduleLit ? undefined : "1 0.7"}
            />
            <text
              x={box.x0 + MARGIN - MODULE_PAD + 0.8}
              // With the ledger strip on the top edge, the caption sits above it.
              y={box.y0 + MARGIN - MODULE_PAD - (stripBox ? 2.7 : 0.2)}
              fill={moduleLit ? "var(--accent)" : "#8fa3c0"}
              fontSize={1.25}
              letterSpacing={0.15}
            >
              {moduleCaption ?? "ONE MODULE · no DIMM slots"}
            </text>
          </>
        )}
        {links.map((c) => (
          <line
            key={c.key}
            x1={c.x1 + MARGIN}
            y1={c.y + MARGIN}
            x2={c.x2 + MARGIN}
            y2={c.y + MARGIN}
            stroke={c.lit ? "var(--accent)" : "#4a4066"}
            strokeOpacity={c.lit ? 0.9 : 0.7}
            strokeWidth={c.lit ? 0.35 : 0.2}
          />
        ))}
      </g>
      {[
        ...anatomy.regions.filter((r) => r.kind === "ghost"),
        ...anatomy.regions.filter((r) => r.kind !== "ghost"),
      ].map((r) => {
        const style = KIND_STYLE[r.kind];
        const ghost = r.kind === "ghost";
        const isSel = r.id === selected;
        const isActive = !ghost && (active?.has(r.id) ?? false);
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
              strokeDasharray={ghost ? "1.2 0.9" : undefined}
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
            {/* The feed: a bar of the budget in use. */}
            {r.kind === "feed" && (
              <g pointerEvents="none">
                <rect
                  x={rx(r) + 1.5}
                  y={ry(r) + r.h - 4.6}
                  width={r.w - 3}
                  height={2.2}
                  rx={0.4}
                  fill="#0d1420"
                  stroke={style.stroke}
                  strokeWidth={0.15}
                />
                {rack && rack.budget > 0 && rack.watts > 0 && (
                  <rect
                    className="feed-used"
                    x={rx(r) + 1.5}
                    y={ry(r) + r.h - 4.6}
                    width={(r.w - 3) * Math.min(rack.watts / rack.budget, 1)}
                    height={2.2}
                    rx={0.4}
                    fill="var(--accent)"
                    fillOpacity={0.75}
                  />
                )}
                <text
                  x={rx(r) + r.w / 2}
                  y={ry(r) + r.h - 0.9}
                  textAnchor="middle"
                  fill={style.text}
                  fontSize={1.2}
                >
                  {rack
                    ? `${rack.watts.toLocaleString("en-US")} W in use`
                    : "0 W in use"}
                </text>
              </g>
            )}
            {/* The rack: one tick per mounting position; racked nodes are
                filled and nodes at load are bright. */}
            {r.kind === "rack" && (
              <g pointerEvents="none">
                {Array.from({ length: RACK_POSITIONS }, (_, i) => {
                  const pitch = (r.w - 2) / RACK_POSITIONS;
                  const racked = rack ? i < rack.racked : false;
                  // The node in focus is position 0; it is the one that
                  // drops out during the fault.
                  const online = rack
                    ? racked &&
                      (rack.online >= rack.racked ? true : i > 0)
                    : false;
                  return (
                    <rect
                      key={i}
                      className={
                        online ? "rack-pos online" : racked ? "rack-pos racked" : "rack-pos"
                      }
                      x={rx(r) + 1 + i * pitch}
                      y={ry(r) + 4}
                      width={pitch * 0.72}
                      height={r.h - 5.2}
                      rx={0.2}
                      fill={online ? "var(--accent)" : racked ? "#34466b" : "none"}
                      fillOpacity={online ? 0.8 : 1}
                      stroke={racked ? "none" : "#2a364f"}
                      strokeWidth={0.12}
                    />
                  );
                })}
              </g>
            )}
          </g>
        );
      })}
      {ledger && (
        <>
          {/* Connections as wide as the bandwidth they carry. */}
          <g className="node-bands" pointerEvents="none">
            {bands.map((b) =>
              b.h > 0 ? (
                <rect
                  key={b.id}
                  className={b.lit ? "node-band lit" : "node-band"}
                  x={b.x + MARGIN}
                  y={b.cy + MARGIN - b.h / 2}
                  width={b.w}
                  height={b.h}
                  fill={b.lit ? "var(--accent)" : "#4a4066"}
                  fillOpacity={b.lit ? 0.85 : 0.7}
                >
                  <title>{`${fmt(b.gbps)} GB/s between this bank and its processor`}</title>
                </rect>
              ) : (
                <line
                  key={b.id}
                  className="node-band empty"
                  x1={b.x + MARGIN}
                  x2={b.x + b.w + MARGIN}
                  y1={b.cy + MARGIN}
                  y2={b.cy + MARGIN}
                  stroke="#4a4066"
                  strokeOpacity={0.7}
                  strokeWidth={0.2}
                />
              ),
            )}
          </g>
          {/* Each bank's watts, over a dashed bar of the same bank as DIMMs. */}
          <g className="node-bank-tags" pointerEvents="none">
            {banks.map((bank) => {
              const t = tagOf(bank.id);
              if (!t || t.watts <= 0) return null;
              const x = rx(bank) + 0.8;
              const w = bank.w - 1.6;
              const y = ry(bank) + bank.h;
              const st = KIND_STYLE.memory;
              return (
                <g key={bank.id} className="node-bank-tag">
                  <title>{YARDSTICK_NOTE}</title>
                  <text x={x} y={y - 7.9} fill={st.text} fontSize={1.05}>
                    {`${fmt(t.gbps)} GB/s`}
                  </text>
                  <text className="node-bank-watts" x={x} y={y - 5.3} fill={st.text} fontSize={1.7} fontWeight={600}>
                    {`${fmt(t.watts)} W`}
                  </text>
                  <rect
                    className="node-bank-ghost"
                    x={x}
                    y={y - 4.4}
                    width={w}
                    height={1.1}
                    fill="none"
                    stroke={KIND_STYLE.ghost.stroke}
                    strokeWidth={0.18}
                    strokeDasharray="0.7 0.5"
                  />
                  <rect x={x} y={y - 4.4} width={w * t.barFraction} height={1.1} fill={st.stroke} />
                  <text className="node-bank-dimm" x={x} y={y - 1.5} fill={st.text} fontSize={1.05}>
                    {`DIMMs ${fmt(t.dimmWatts)} W`}
                  </text>
                </g>
              );
            })}
          </g>
          {/* The node's ledger on the module's top edge: cores, memory, rest,
              and how much further the memory would reach in DIMM slots. */}
          {stripBox && strip && (
            <g className="node-ledger-strip" pointerEvents="none">
              <title>{YARDSTICK_NOTE}</title>
              {strip.segments.map((s) => (
                <rect
                  key={s.part}
                  className={`node-ledger-${s.part}`}
                  x={stripBox.x + stripBox.w * s.from}
                  y={stripBox.y}
                  width={stripBox.w * (s.to - s.from)}
                  height={1.2}
                  fill={
                    s.part === "cores"
                      ? KIND_STYLE.cpu.stroke
                      : s.part === "memory"
                        ? KIND_STYLE.memory.stroke
                        : KIND_STYLE.power.stroke
                  }
                  stroke="#0d1420"
                  strokeWidth={0.1}
                />
              ))}
              {strip.dimmOverrun > 0 && (
                <rect
                  className="node-ledger-overrun"
                  x={stripBox.x + stripBox.w}
                  y={stripBox.y}
                  width={stripBox.full - stripBox.w}
                  height={1.2}
                  fill="none"
                  stroke={KIND_STYLE.ghost.stroke}
                  strokeWidth={0.18}
                  strokeDasharray="0.7 0.5"
                />
              )}
              <text
                className="node-ledger-caption"
                x={stripBox.x + 0.8}
                y={stripBox.y + 2.7}
                fill="#8fa3c0"
                fontSize={1.1}
              >
                {ledgerCaption(strip)}
              </text>
            </g>
          )}
          {/* The rack: how many nodes fit the budget, how many would with
              DIMMs, and the positions between them hatched. */}
          {marks && marks.fits > 0 &&
            anatomy.regions
              .filter((r) => r.kind === "rack")
              .map((r) => {
                const pitch = (r.w - 2) / RACK_POSITIONS;
                const gap = pitch * 0.28;
                const at = (n: number) => rx(r) + 1 + n * pitch - gap / 2;
                const y0 = ry(r) + 3.6;
                const y1 = ry(r) + r.h - 0.7;
                const hatchId = `rack-gap-hatch-${r.id}`;
                return (
                  <g key={r.id} className="node-rack-marks" pointerEvents="none">
                    <title>{YARDSTICK_NOTE}</title>
                    <defs>
                      <pattern id={hatchId} width={0.7} height={0.7} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
                        <line x1={0} y1={0} x2={0} y2={0.7} stroke={KIND_STYLE.ghost.stroke} strokeWidth={0.22} />
                      </pattern>
                    </defs>
                    {marks.gapNodes > 0 && (
                      <rect
                        className="node-rack-gap"
                        x={at(marks.withDimms) + gap / 2}
                        y={ry(r) + 4}
                        width={at(marks.fits) - at(marks.withDimms) - gap}
                        height={r.h - 5.2}
                        fill={`url(#${hatchId})`}
                      />
                    )}
                    <line className="node-rack-fits" x1={at(marks.fits)} x2={at(marks.fits)} y1={y0} y2={y1} stroke="var(--accent)" strokeWidth={0.25} />
                    <line
                      className="node-rack-dimms"
                      x1={at(marks.withDimms)}
                      x2={at(marks.withDimms)}
                      y1={y0}
                      y2={y1}
                      stroke={KIND_STYLE.ghost.stroke}
                      strokeWidth={0.25}
                      strokeDasharray="0.7 0.5"
                    />
                    <text x={at(marks.fits) + 0.5} y={ry(r) + 3.4} fill="#8fa3c0" fontSize={1.05}>
                      {`${marks.fits} fit`}
                    </text>
                    <text x={at(marks.withDimms) + 0.5} y={ry(r) + 3.4} fill={KIND_STYLE.ghost.text} fontSize={1.05}>
                      {`${marks.withDimms} with DIMMs`}
                    </text>
                    <text
                      className="node-rack-gap-caption"
                      x={(at(marks.withDimms) + at(marks.fits)) / 2}
                      y={ry(r) + r.h + 1.5}
                      textAnchor="middle"
                      fill="#8fa3c0"
                      fontSize={1.15}
                    >
                      {gapCaption(marks)}
                    </text>
                  </g>
                );
              })}
        </>
      )}
      {/* Orientation, in the gap between the node and the rack strip. */}
      <text
        x={MARGIN}
        y={MARGIN + nodeBottom + 2.6}
        fill="#8494aa"
        fontSize={1.5}
        letterSpacing={0.3}
      >
        ONE NODE FROM ABOVE — front at the left
      </text>
      <text
        x={W - MARGIN}
        y={MARGIN + nodeBottom + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.5}
        letterSpacing={0.3}
      >
        BELOW — the rack these nodes share one power feed in
      </text>
      {overlay}
    </svg>
    </MapFrame>
  );
}

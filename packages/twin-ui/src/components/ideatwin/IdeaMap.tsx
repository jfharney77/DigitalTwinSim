import { useMemo } from "react";
import { MapFrame, useAccessibleMap } from "../a11y";
import { kindActiveFills, kindStyles } from "../legend";
import { usePanZoom } from "../panzoom";
import { CAPTION, MARGIN, SIGNS, TONES, cellMarks, layoutBar, layoutLines, layoutRegions, type BarLayout, type TextRow } from "./layout";
import type { IdeaAnatomy, IdeaBar, IdeaLine, IdeaLook } from "./types";

const NONE: never[] = [];

/** One row of map text. The halo keeps it readable over a gauge or a line. */
function Row({ row, fill, bold }: { row: TextRow; fill: string; bold?: boolean }) {
  return (
    <text x={row.x} y={row.y} textAnchor="middle" fill={fill} fontSize={row.size} fontWeight={bold ? 700 : 400}>
      {row.text}
    </text>
  );
}

const size = (b: { x: number; y: number; w: number; h: number }) => ({ x: b.x, y: b.y, width: b.w, height: b.h });

/** A block's stacked bar, its limits, and in outline what does not get a place. */
function Stack({ bar }: { bar: BarLayout }) {
  return (
    <g className="idea-stack">
      <rect {...size(bar.frame)} fill="#0d1420" stroke="#33425a" strokeWidth={0.2} />
      {bar.parts.map(({ tone, label, ...box }, i) => (
        <g key={i} data-tone={tone}>
          <rect {...size(box)} fill={TONES[tone].gauge} stroke={TONES[tone].stroke} strokeWidth={0.2} />
          {label.map((row, k) => <Row key={k} row={row} fill="#ffffff" />)}
        </g>
      ))}
      {bar.outlines.map(({ label, ...box }, i) => (
        <g key={i} className="idea-unplaced">
          <rect {...size(box)} fill="#0d1420" fillOpacity={0.75} stroke="#ffffff" strokeWidth={0.3} strokeDasharray="0.9 0.6" />
          {label.map((row, k) => <Row key={k} row={row} fill="#ffffff" />)}
        </g>
      ))}
      {bar.marks.map((m, i) => (
        <g key={i} className="idea-limit">
          <line x1={m.x} x2={m.x + m.w} y1={m.y} y2={m.y} stroke="#ffffff" strokeWidth={0.45} />
          {m.label.map((row, k) => <Row key={k} row={row} fill="#dbe4f0" />)}
        </g>
      ))}
    </g>
  );
}

/**
 * The map of a one-idea twin: blocks, what each reads on this step, and what
 * runs between them. It draws whatever the backend sends (twinkit/oneidea.py),
 * so a new product is data. With no `looks` it is the plain map of the Inside
 * page and the build sheets.
 */
export function IdeaMap({
  anatomy,
  active,
  looks = NONE,
  lines = NONE,
  bars = NONE,
  selected,
  highlighted,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
}: {
  anatomy: IdeaAnatomy;
  active?: Set<string>;
  looks?: readonly IdeaLook[];
  lines?: readonly IdeaLine[];
  bars?: readonly IdeaBar[];
  selected?: string | null;
  highlighted?: string | null;
  onSelect?: (id: string | null) => void;
  onHover?: (id: string | null, cx: number, cy: number) => void;
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
}) {
  const { styles, lit } = useMemo(() => {
    const kinds = [...new Set(anatomy.regions.map((r) => r.kind))];
    return { styles: kindStyles(kinds), lit: kindActiveFills(kinds) };
  }, [anatomy]);
  const blocks = useMemo(() => layoutRegions(anatomy, looks, new Set(bars.map((b) => b.regionId))), [anatomy, looks, bars]);
  const stacks = useMemo(() => new Map(bars.map((b) => [b.regionId, layoutBar(anatomy.regions.find((r) => r.id === b.regionId)!, b)])), [anatomy, bars]);
  const paths = useMemo(() => layoutLines(anatomy, lines), [anatomy, lines]);
  // A block's reading is part of its name for a screen reader.
  const named = useMemo(() => {
    const said = new Map(looks.map((k) => [k.regionId, k.text]));
    return anatomy.regions.map((r) => ({ ...r, label: said.get(r.id) ? `${r.label}: ${said.get(r.id)}` : r.label }));
  }, [anatomy, looks]);
  const panZoom = usePanZoom({ id: anatomy.name, width: anatomy.width, height: anatomy.height, tourCamera });
  const camera = tourCamera ?? panZoom.camera;
  const map = useAccessibleMap({
    name: anatomy.name,
    regions: named,
    active,
    selected,
    onSelect,
    kindLabel: (k) => anatomy.kindLabels[k] ?? k,
    panZoom,
  });
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${camera.h + (2 * MARGIN + CAPTION) * (camera.h / anatomy.height)}`
    : `0 0 ${W} ${H + CAPTION}`;

  return (
    <MapFrame map={map}>
      <svg {...map.svgProps} viewBox={viewBox} aria-label={`${anatomy.name} map`} onClick={() => onSelect?.(null)}>
        <rect x={0.5} y={0.5} width={W - 1} height={H - 1} rx={1.5} fill="#0d1420" stroke="#1f2935" strokeWidth={0.6} />
        <g transform={`translate(${MARGIN} ${MARGIN})`}>
          {blocks.map(({ region: r, look, holds, label, reading, gauge, cells }) => {
            const style = styles[r.kind];
            const tone = look ? TONES[look.tone] : null;
            const dark = look?.tone === "off";
            const isActive = active?.has(r.id) ?? false;
            const marked = r.id === selected || r.id === highlighted;
            const stroke = marked ? "#ffffff" : tone ? tone.stroke : isActive ? "var(--accent)" : style.stroke;
            const moved = regionLook?.(r.id);
            const words = dark ? TONES.off.text : isActive ? "#ffffff" : style.text;
            return (
              <g
                key={r.id}
                {...map.region(r.id)}
                className={isActive && !holds ? "an-region idea-lit" : "an-region"}
                style={moved ? { opacity: moved.opacity, transform: `translate(${moved.dx}px, ${moved.dy}px)` } : undefined}
                onClick={(e) => {
                  e.stopPropagation();
                  onSelect?.(r.id === selected ? null : r.id);
                }}
                onMouseMove={(e) => onHover?.(r.id, e.clientX, e.clientY)}
                onMouseLeave={() => onHover?.(null, 0, 0)}
              >
                <rect
                  x={r.x}
                  y={r.y}
                  width={r.w}
                  height={r.h}
                  rx={0.8}
                  fill={dark ? "#10161f" : holds ? "#111a28" : isActive ? lit[r.kind] : style.fill}
                />
                {gauge && <rect {...gauge} rx={0.8} fill={(tone ?? TONES.on).gauge} />}
                <rect
                  className="idea-edge"
                  x={r.x}
                  y={r.y}
                  width={r.w}
                  height={r.h}
                  rx={0.8}
                  fill="none"
                  stroke={stroke}
                  strokeWidth={marked ? 0.6 : isActive || tone ? 0.45 : 0.22}
                  strokeDasharray={dark ? "1.1 0.8" : undefined}
                />
                {cells.length > 0 && (
                  <g className="idea-cells">
                    {cells.map((c, i) => (
                      <rect
                        key={i}
                        x={c.x}
                        y={c.y}
                        width={c.w}
                        height={c.h}
                        rx={0.2}
                        fill={c.tone === null ? "#1c2736" : c.tone === "off" ? "#0d1420" : TONES[c.tone].stroke}
                        fillOpacity={c.tone === null || c.tone === "off" ? 1 : 0.85}
                        stroke={c.tone === null ? "#33425a" : TONES[c.tone].stroke}
                        strokeWidth={0.12}
                      />
                    ))}
                    <path d={cellMarks(cells)} fill="none" stroke="#0d1420" strokeWidth={Math.min(cells[0].w, cells[0].h) * 0.16} strokeLinecap="round" />
                  </g>
                )}
                {stacks.has(r.id) && <Stack bar={stacks.get(r.id)!} />}
                {!onHover && <title>{r.label}</title>}
                {label.map((row, i) => (
                  <Row key={`l${i}`} row={row} fill={words} />
                ))}
                {reading.map((row, i) => (
                  <Row key={`r${i}`} row={row} fill={tone?.text ?? "#ffffff"} bold />
                ))}
              </g>
            );
          })}
          {paths.map(({ line, points, width, head, label }, i) => {
            const tone = TONES[line.tone];
            const d = points.map(([x, y], k) => `${k ? "L" : "M"} ${x} ${y}`).join(" ");
            return (
              <g key={`${line.source}-${line.target}-${i}`} className="idea-line" aria-hidden="true">
                <path d={d} fill="none" stroke={tone.stroke} strokeWidth={width} strokeOpacity={line.moving ? 0.45 : 0.3}
                      strokeDasharray={line.moving ? undefined : "0.8 1"} strokeLinejoin="round" />
                {line.moving && (
                  <g className="flow-mid">
                    <path d={d} fill="none" stroke={tone.text} strokeWidth={Math.min(width * 0.45, 0.6)} strokeDasharray={SIGNS[line.tone].dash} />
                  </g>
                )}
                {line.moving && <polygon points={head.map((p) => p.join(",")).join(" ")} fill={tone.stroke} />}
                {label && <Row row={label} fill={tone.text} />}
              </g>
            );
          })}
          {/* Each tone's second sign, over the arrowheads so that none hides it. */}
          <g className="idea-signs" aria-hidden="true" pointerEvents="none">
            {blocks.map(({ region: r, look }) => {
              if (!look || look.tone === "off") return null;
              const { stroke } = TONES[look.tone];
              const sign = SIGNS[look.tone];
              const moved = regionLook?.(r.id);
              return (
                <g key={r.id} style={moved ? { opacity: moved.opacity, transform: `translate(${moved.dx}px, ${moved.dy}px)` } : undefined}>
                  <g className="idea-sign" transform={`translate(${r.x + r.w - 2} ${r.y - 0.9})`}>
                    <circle cx={0.9} cy={0.9} r={1} fill="#0d1420" stroke={stroke} strokeWidth={0.2} />
                    <path
                      d={sign.glyph}
                      transform="translate(0.3 0.3) scale(0.12)"
                      fill={sign.filled ? stroke : "none"}
                      fillRule="evenodd"
                      stroke={sign.filled ? "none" : stroke}
                      strokeWidth={1.9}
                    />
                  </g>
                </g>
              );
            })}
          </g>
        </g>
        <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7}>
          {anatomy.leftCaption}
        </text>
        <text x={W - MARGIN} y={H + 2.6} textAnchor="end" fill="#8494aa" fontSize={1.7}>
          {anatomy.rightCaption}
        </text>
      </svg>
    </MapFrame>
  );
}

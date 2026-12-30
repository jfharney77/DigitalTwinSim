import { useMemo } from "react";
import { MapFrame, useAccessibleMap } from "../a11y";
import { kindActiveFills, kindStyles } from "../legend";
import { usePanZoom } from "../panzoom";
import { CAPTION, MARGIN, TONES, layoutLines, layoutRegions, type TextRow } from "./layout";
import type { IdeaAnatomy, IdeaLine, IdeaLook } from "./types";

const NONE: never[] = [];

/** One row of map text. The halo keeps it readable over a gauge or a line. */
function Row({ row, fill, bold }: { row: TextRow; fill: string; bold?: boolean }) {
  return (
    <text x={row.x} y={row.y} textAnchor="middle" fill={fill} fontSize={row.size} fontWeight={bold ? 700 : 400}>
      {row.text}
    </text>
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
  const blocks = useMemo(() => layoutRegions(anatomy, looks), [anatomy, looks]);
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
                  </g>
                )}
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
                    <path d={d} fill="none" stroke={tone.text} strokeWidth={Math.min(width * 0.45, 0.6)} strokeDasharray="1.2 1.8" />
                  </g>
                )}
                {line.moving && <polygon points={head.map((p) => p.join(",")).join(" ")} fill={tone.stroke} />}
                {label && <Row row={label} fill={tone.text} />}
              </g>
            );
          })}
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

import type {
  FabricAnatomy,
  FabricRegion,
  LinkStatus,
  PausedLink,
  RegionKind,
} from "../types";
import { useMemo } from "react";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";
import {
  HOT_COLOUR,
  colourFor,
  demandSentence,
  demandSplit,
  pauseMarks,
  pauseSentence,
  splitBar,
  strokeFor,
} from "../linkLoads";

// Data-driven topology renderer: draws whatever regions the backend sends,
// so a bigger or different fabric is data (anatomy.py), not code — same
// principle as the other twins' ChassisView/RackView/SiteView. The `active`
// set lights regions up during fabric playback.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["spine", "leaf", "endpoint", "optics", "telemetry", "cooling", "management"];
const KIND_STYLE = kindStyles(KINDS);

// "leaf-l2:spine-s1" is flow path "uplink-l2-s1"; a leaf-to-rack link is "rack-2".
export function flowPathId(link: string): string {
  const [leaf, other] = link.split(":");
  const n = leaf.replace("leaf-l", "");
  return other.startsWith("spine-s")
    ? `uplink-l${n}-s${other.replace("spine-s", "")}`
    : `rack-${n}`;
}

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

export function FabricView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  sick,
  hot,
  storm,
  overlay,
  loads,
}: {
  // Per-link loads (DCI-291): each leaf-spine line drawn as thick as its
  // load, the uplinks PFC is pausing, and the leaf whose two uplinks are
  // drawn as one demand. Absent, the map draws exactly as it did before.
  loads?: {
    linkLoadPercent: Record<string, number>;
    pfcPausedLinks: string[];
    demandLeaf: string;
  } | null;
  // The pause storm: links held by pause, and the port the watchdog cut off.
  storm?: { pausedLinks?: PausedLink[]; isolatedPort?: string | null } | null;
  // The saturated leaf-spine link ("<leaf id>:<spine id>") and its load, drawn
  // in amber so the busiest-link number has a place on the map.
  hot?: { hotLink: string | null; peakLinkPercent: number } | null;
  // Failure scenarios: the link under suspicion. It is drawn exactly like
  // the other links until telemetry has located it — before that the
  // operator cannot tell it apart either, and marking it early would undo
  // the lesson (the Cyber Detect twin's `revealed` rule).
  sick?: {
    sickLink: string | null;
    sickLinkStatus: LinkStatus | null;
    sickLinkLocated: boolean;
    trafficSteered: boolean;
    linkState: "healthy" | "watch" | "drain" | null;
  } | null;
  anatomy: FabricAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look (layer peel). Both optional; without
  // them the view draws exactly as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // Drawn over the regions, inside the map's margin (the FlowLayer's markers).
  overlay?: React.ReactNode;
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
  const hasLoads = !!loads && Object.keys(loads.linkLoadPercent).length > 0;
  // The split bar and the pause marks are drawn marks with no element of
  // their own to focus, so their text goes on the regions they belong to.
  const describedRegions = useMemo(() => {
    if (!loads || Object.keys(loads.linkLoadPercent).length === 0) return anatomy.regions;
    const demand = demandSentence(loads.linkLoadPercent, loads.demandLeaf);
    const pause = pauseSentence(loads.pfcPausedLinks);
    const pausedSpine = loads.pfcPausedLinks[0]?.split(":")[1];
    return anatomy.regions.map((r) =>
      r.id === loads.demandLeaf && demand
        ? { ...r, label: `${r.label}, ${demand}` }
        : r.id === pausedSpine && pause
          ? { ...r, label: `${r.label}, ${pause}` }
          : r,
    );
  }, [anatomy.regions, loads]);
  const a11yMap = useAccessibleMap({
    name: anatomy.name,
    regions: describedRegions,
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
  const mid = (r: FabricRegion) => rx(r) + r.w / 2;

  const faulty =
    !!sick &&
    sick.sickLinkLocated &&
    // A healthy link corrects millions of symbols a second, so the count
    // itself is no verdict; the margin policy's drain state is (DCI-033).
    (sick.linkState === "drain" || sick.sickLinkStatus !== "up");
  const sickId = faulty ? sick!.sickLink : null;
  const sickLeaf = leaves.find((l) => sickId?.startsWith(`${l.id}:`));
  const sickSpine = spines.find((s) => sickId?.endsWith(`:${s.id}`));
  // Carrying job traffic: solid. Routed around, shut down or retraining: dashed.
  const sickCarrying =
    faulty && sick!.sickLinkStatus === "up" && !sick!.trafficSteered;
  const sickLabel = !faulty
    ? ""
    : sick!.sickLinkStatus === "up"
      ? sick!.trafficSteered
        ? "UP · NO TRAFFIC"
        : "UP · ERRING"
      : sick!.sickLinkStatus === "admin-down"
        ? "SHUT DOWN"
        : "RETRAINING";

  const hotId = hot?.hotLink ?? null;
  const hotLeaf = leaves.find((l) => hotId?.startsWith(`${l.id}:`));
  const hotSpine = spines.find((s) => hotId?.endsWith(`:${s.id}`));

  // The pause storm draws each held link along the same line the flow markers
  // travel (anatomy.flowPaths), so a held link and a moving one never disagree.
  const linePoints = (id: string) => {
    const path = anatomy.flowPaths?.find((p) => p.id === flowPathId(id));
    if (!path) return null;
    const [[x1, y1], [x2, y2]] = path.points;
    return { x1: x1 + MARGIN, y1: y1 + MARGIN, x2: x2 + MARGIN, y2: y2 + MARGIN };
  };
  const paused = storm?.pausedLinks ?? [];
  const newestHop = Math.max(-1, ...paused.map((p) => p.hop));
  const cut = storm?.isolatedPort ? linePoints(storm.isolatedPort) : null;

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
          spines.map((s) => (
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
          return e ? (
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
                ? {
                    opacity: look.opacity,
                    transform: `translate(${look.dx}px, ${look.dy}px)`,
                  }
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
      {/* Per-link loads: every uplink as thick as its load, drawn over the
          blocks like the saturated link below (the optics band lies across
          the uplinks). The saturated link itself is left to that group. */}
      {hasLoads && (
        <g className="link-loads" pointerEvents="none" aria-hidden="true">
          {/* The load lines pass behind the label row of any band they cross. */}
          <defs>
            <mask id="link-load-mask" maskUnits="userSpaceOnUse" x={0} y={0} width={W} height={H}>
              <rect x={0} y={0} width={W} height={H} fill="#fff" />
              {anatomy.regions
                .filter((r) => r.kind === "optics")
                .map((r) => (
                  <rect key={r.id} x={rx(r)} y={ry(r) + 0.9} width={r.w} height={2.5} fill="#000" />
                ))}
            </mask>
          </defs>
          <g mask="url(#link-load-mask)">
          {leaves.map((l) =>
            spines.map((s) => {
              const id = `${l.id}:${s.id}`;
              const pct = loads!.linkLoadPercent[id];
              if (pct === undefined || id === hotId) return null;
              // Never single a sick link out before telemetry has located it.
              if (sick?.sickLink === id && !sick.sickLinkLocated && sick.linkState) return null;
              return (
                <line
                  key={id}
                  className="link-load"
                  data-link={id}
                  data-load={pct}
                  x1={mid(l)}
                  y1={ry(l)}
                  x2={mid(s)}
                  y2={ry(s) + s.h}
                  stroke={colourFor(pct)}
                  strokeWidth={strokeFor(pct).width}
                  strokeOpacity={0.85}
                />
              );
            }),
          )}
          </g>
          {pauseMarks(loads!.pfcPausedLinks, (link) => {
            const l = leaves.find((x) => link.startsWith(`${x.id}:`));
            const sp = spines.find((x) => link.endsWith(`:${x.id}`));
            return l && sp
              ? { x1: mid(l), y1: ry(l), x2: mid(sp), y2: ry(sp) + sp.h }
              : null;
          }).map((m) => (
            <g key={m.link} className="pfc-pause-mark" data-link={m.link}>
              {m.bars.map((b, i) => (
                <line key={i} {...b} stroke="#0d1420" strokeWidth={0.95} />
              ))}
              {m.bars.map((b, i) => (
                <line key={`f${i}`} {...b} stroke={HOT_COLOUR} strokeWidth={0.42} />
              ))}
            </g>
          ))}
          {(() => {
            const leaf = leaves.find((l) => l.id === loads!.demandLeaf);
            if (!leaf) return null;
            const { parts, total } = demandSplit(loads!.linkLoadPercent, leaf.id);
            if (parts.length === 0) return null;
            const frame = { x: rx(leaf), w: leaf.w };
            const y = ry(leaf) + leaf.h + 0.75;
            const segs = splitBar(parts, frame);
            const rack = leaf.label.replace(/\D+/g, "");
            return (
              <g className="demand-bar" data-total={total}>
                <rect
                  x={frame.x}
                  y={y}
                  width={frame.w}
                  height={1.15}
                  fill="#0d1420"
                  stroke="#3a4a66"
                  strokeWidth={0.15}
                />
                {segs.map((seg, i) => (
                  <rect
                    key={seg.spine}
                    className="demand-part"
                    data-spine={seg.spine}
                    x={seg.x}
                    y={y}
                    width={seg.w}
                    height={1.15}
                    fill={seg.pct >= 90 ? HOT_COLOUR : i === 0 ? "#a9c1e6" : "#5f7fb0"}
                  />
                ))}
                {/* Two labels, either side of the leaf-to-rack line and its marker. */}
                <text
                  x={frame.x}
                  y={y + 2.55}
                  textAnchor="start"
                  fill="#c8d4e6"
                  fontSize={1.3}
                  letterSpacing={0.12}
                  stroke="#0d1420"
                  strokeWidth={0.45}
                  paintOrder="stroke"
                >
                  INTO RACK {rack}
                </text>
                <text
                  x={frame.x + frame.w}
                  y={y + 2.55}
                  textAnchor="end"
                  fill="#c8d4e6"
                  fontSize={1.3}
                  letterSpacing={0.12}
                  stroke="#0d1420"
                  strokeWidth={0.45}
                  paintOrder="stroke"
                >
                  {parts.map((p) => p.pct).join(" / ")} · {total}%
                </text>
              </g>
            );
          })()}
        </g>
      )}
      {/* The saturated link, drawn over the blocks in amber with its load. */}
      {hotLeaf && hotSpine && (
        <g className="hot-link" pointerEvents="none">
          <line
            x1={mid(hotLeaf)}
            y1={ry(hotLeaf)}
            x2={mid(hotSpine)}
            y2={ry(hotSpine) + hotSpine.h}
            stroke="#e8a33d"
            strokeWidth={hasLoads ? strokeFor(hot!.peakLinkPercent).width : 0.7}
          />
          <text
            x={(mid(hotLeaf) + mid(hotSpine)) / 2 + 1.2}
            y={(ry(hotLeaf) + ry(hotSpine) + hotSpine.h) / 2 - 1}
            fill="#e8a33d"
            fontSize={1.5}
            letterSpacing={0.2}
            stroke="var(--bg, #0d1320)"
            strokeWidth={0.5}
            paintOrder="stroke"
          >
            {hot!.peakLinkPercent}% · BUSIEST
          </text>
        </g>
      )}
      {/* The located sick link, drawn over the blocks (the optics band sits across
          the uplinks), in the diagram's error colour. */}
      {sickLeaf && sickSpine && (
        <g className="sick-link" pointerEvents="none" data-status={sick!.sickLinkStatus ?? ""}>
          <line
            x1={mid(sickLeaf)}
            y1={ry(sickLeaf)}
            x2={mid(sickSpine)}
            y2={ry(sickSpine) + sickSpine.h}
            stroke="var(--core-hot)"
            strokeWidth={0.6}
            strokeDasharray={sickCarrying ? undefined : "1.2 1"}
          />
          <circle cx={mid(sickLeaf)} cy={ry(sickLeaf)} r={0.8} fill="var(--core-hot)" />
          <circle
            cx={mid(sickSpine)}
            cy={ry(sickSpine) + sickSpine.h}
            r={0.8}
            fill="var(--core-hot)"
          />
          <text
            x={(mid(sickLeaf) + mid(sickSpine)) / 2 + 1.2}
            y={(ry(sickLeaf) + ry(sickSpine) + sickSpine.h) / 2 + 2.4}
            fill="var(--core-hot)"
            fontSize={1.5}
            letterSpacing={0.2}
            stroke="var(--bg, #0d1320)"
            strokeWidth={0.5}
            paintOrder="stroke"
          >
            {sickLabel}
          </text>
        </g>
      )}

      {/* Paused links in the order they paused: the newest hop is drawn
          heaviest and solid, earlier hops thinner and dashed. */}
      {paused.length > 0 && (
        <g className="paused-links" pointerEvents="none">
          {paused.map((p) => {
            const ends = linePoints(p.link);
            const fresh = p.hop === newestHop;
            return ends ? (
              <line
                key={p.link}
                className="paused-link"
                data-hop={p.hop}
                {...ends}
                stroke="#e8a33d"
                strokeWidth={fresh ? 0.9 : 0.45}
                strokeDasharray={fresh ? undefined : "1.2 0.7"}
              />
            ) : null;
          })}
          <text
            x={MARGIN + 1}
            y={MARGIN + 13.5}
            fill="#e8a33d"
            fontSize={1.7}
            letterSpacing={0.2}
            stroke="#0d1420"
            strokeWidth={0.5}
            paintOrder="stroke"
          >
            {paused.length} OF 12 LINKS PAUSED
          </text>
        </g>
      )}
      {overlay}
      {cut && (
        <g className="isolated-port" pointerEvents="none">
          <line {...cut} stroke="var(--core-hot)" strokeWidth={0.9} strokeDasharray="1 0.8" />
          <text
            x={cut.x1 + 1.2}
            y={(cut.y1 + cut.y2) / 2 + 0.6}
            fill="var(--core-hot)"
            fontSize={1.6}
            letterSpacing={0.2}
            stroke="#0d1420"
            strokeWidth={0.5}
            paintOrder="stroke"
          >
            PORT CUT OFF
          </text>
        </g>
      )}
      {/* Orientation: the two-hop path, top to bottom. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        SPINE ↑ — every leaf reaches every spine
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

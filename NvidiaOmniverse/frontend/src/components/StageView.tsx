import type {
  ComposeState,
  RegionKind,
  StageAnatomy,
  StageRegion,
} from "../types";
import { fmtSpeed } from "../speed";
import { ARC_LABEL, FILE_NAME } from "../arcs";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven composition map: draws whatever regions the backend sends, so
// a different stage is data (anatomy.py), not code — same principle as the
// other twins' map components.
//
// Three pieces of derived drawing carry the argument, all computed from
// region kinds and, when a trace step is supplied, from that step:
//
//   1. Every layer file is drawn the same; what changes with the trace is
//      a status line under its name: not written yet, written and not on
//      the stage, muted, or holding the strongest opinion. A file that is
//      shadowed or muted is never hidden — it is still on disk, unchanged,
//      and that is the lesson.
//   2. Each layer that has an opinion on the watched value shows it in the
//      row, so the stack of opinions can be read top to bottom, strongest
//      first, straight off the map.
//   3. The asset is joined to the stack by a dashed reference line, not by
//      the root layer's strip: it is reached, not listed.
//   4. On the inherits-and-specializes trace the stage shows every robot
//      beside the others, with the class they inherit above them and the
//      base their grippers specialize below. Both are prims, not files, so
//      neither is a row in the stack. A line from each to a robot is solid
//      where its opinion wins there and dashed where it arrives and loses.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["runtime", "tool", "rootlayer", "sublayer", "asset", "resolver", "stage", "storage"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions doing work at this step.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const FILE_KINDS: RegionKind[] = ["rootlayer", "sublayer", "asset"];

export function StageView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  state,
}: {
  anatomy: StageAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region layer look. Without them the map draws
  // exactly as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // A trace step: when given, files carry their status and their opinion.
  state?: ComposeState | null;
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
  const rx = (r: StageRegion) => r.x + MARGIN;
  const ry = (r: StageRegion) => r.y + MARGIN;
  const cy = (r: StageRegion) => ry(r) + r.h / 2;

  const byKind = (k: RegionKind) => anatomy.regions.filter((r) => r.kind === k);
  const tools = byKind("tool");
  const sublayers = byKind("sublayer").sort((a, b) => a.y - b.y);
  const asset = byKind("asset")[0];
  const root = byKind("rootlayer")[0];
  const resolver = byKind("resolver")[0];
  const stage = byKind("stage")[0];
  const runtime = byKind("runtime")[0];
  const rows = [...sublayers, ...(asset ? [asset] : [])];
  const weakest = sublayers[sublayers.length - 1];

  const onDisk = state ? new Set(state.layersOnDisk) : null;
  const onStage = state ? new Set(state.layersOnStage) : null;
  const muted = state ? new Set(state.layersMuted) : null;
  // Strongest first, so the first opinion a layer has is the one it shows
  // (a layer can hold two: its own and a variant's).
  const opinion = new Map(
    [...(state?.opinions ?? [])].reverse().map((o) => [o.layer, o] as const),
  );

  // The status line under a file's name, from the trace step.
  const status = (r: StageRegion): string | null => {
    // The root layer's strip is too narrow for a line of text; it fades
    // like the others and says nothing.
    if (!state || !FILE_KINDS.includes(r.kind) || r.kind === "rootlayer") {
      return null;
    }
    if (!onDisk!.has(r.id)) return "not written yet";
    if (muted!.has(r.id)) return "muted — on disk, ignored";
    if (!onStage!.has(r.id)) return "on disk — not on the stage";
    if (state.robots) {
      // Several robots: a file can hold the strongest opinion on one robot
      // and a shadowed one on another.
      const speaks = state.robots.filter((b) =>
        b.speedOpinions.some((o) => o.layer === r.id),
      );
      const wins = speaks.filter((b) => b.speedLayer === r.id);
      if (speaks.length === 0) return null;
      if (wins.length === 0) return "shadowed — still on disk";
      return wins.length === state.robots.length
        ? "strongest opinion"
        : `strongest on ${wins.map((b) => b.name).join(", ")}`;
    }
    if (state.winningLayer === r.id) return "strongest opinion";
    if (opinion.has(r.id)) return "shadowed — still on disk";
    return null;
  };
  const faded = (r: StageRegion): boolean =>
    !!state &&
    FILE_KINDS.includes(r.kind) &&
    (!onDisk!.has(r.id) || muted!.has(r.id) || !onStage!.has(r.id));

  // A camera box maps to the same framing scaled down, so the whole-map box
  // reproduces the default viewBox exactly and a tween never jumps.
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const winner = state?.winningLayer
    ? anatomy.regions.find((r) => r.id === state.winningLayer)
    : null;

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name} composition map`}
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

      <g stroke="#2b3950" strokeWidth={0.3} fill="none">
        {/* Ownership: each tool to the one row beside it. */}
        {tools.map((t) => {
          const row = rows.find((l) => l.y === t.y);
          return row ? (
            <line
              key={`own-${t.id}`}
              x1={rx(t) + t.w}
              y1={cy(t)}
              x2={rx(row)}
              y2={cy(row)}
            />
          ) : null;
        })}
        {/* The sublayer list: each sublayer to the root layer's strip. */}
        {root &&
          sublayers.map((l) => (
            <line
              key={`list-${l.id}`}
              x1={rx(l) + l.w}
              y1={cy(l)}
              x2={rx(root)}
              y2={cy(l)}
            />
          ))}
        {/* The root layer is what composition opens. */}
        {root && resolver && (
          <line
            x1={rx(root) + root.w}
            y1={cy(root)}
            x2={rx(resolver)}
            y2={cy(root)}
          />
        )}
        {/* Composition produces the stage; the runtime reads only that. */}
        {resolver && stage && (
          <line
            x1={rx(resolver) + resolver.w}
            y1={cy(resolver)}
            x2={rx(stage)}
            y2={cy(resolver)}
          />
        )}
        {stage && runtime && (
          <line
            x1={rx(stage) + stage.w / 2}
            y1={ry(stage)}
            x2={rx(stage) + stage.w / 2}
            y2={ry(runtime) + runtime.h}
          />
        )}
      </g>

      {/* The reference arc: dashed, from the weakest sublayer down to the
          asset and across to composition. Reached, not listed. */}
      {weakest && asset && resolver && (
        <g
          stroke="#4fa0c9"
          strokeWidth={0.3}
          fill="none"
          strokeDasharray="1.2 1.2"
          opacity={!state || onStage!.has(asset.id) ? 0.9 : 0.3}
        >
          <line
            x1={rx(weakest) + weakest.w * 0.7}
            y1={ry(weakest) + weakest.h}
            x2={rx(asset) + asset.w * 0.7}
            y2={ry(asset)}
          />
          <line
            x1={rx(asset) + asset.w}
            y1={cy(asset)}
            x2={rx(resolver)}
            y2={cy(asset)}
          />
          <text
            x={rx(asset) + asset.w * 0.7 + 1}
            y={(ry(weakest) + weakest.h + ry(asset)) / 2 + 0.5}
            fill="#4fa0c9"
            stroke="none"
            fontSize={1.4}
          >
            reference
          </text>
        </g>
      )}

      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const dim = faded(r);
        const line = status(r);
        const op = opinion.get(r.id);
        // Fit the label to the region: shrink to fit horizontally, fall back
        // to a rotated label for tall-narrow blocks, else tooltip only.
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.05;
        const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.05;
        const look = regionLook?.(r.id);
        const baseOpacity = dim ? 0.45 : 1;
        const stroke = isSel || isActive ? "var(--accent)" : style.stroke;
        return (
          <g
            key={r.id}
            {...a11yMap.region(r.id)}
            className={isActive ? "an-region region-active" : "an-region"}
            opacity={look ? undefined : baseOpacity}
            style={
              look
                ? {
                    opacity: baseOpacity * look.opacity,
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
              strokeDasharray={dim ? "1 1" : undefined}
            />
            {showVLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h / 2}
                textAnchor="middle"
                dominantBaseline="middle"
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
                y={ry(r) + (r.h < 6 ? r.h / 2 + hSize * 0.35 : 2.6)}
                textAnchor="middle"
                fill={isSel || isActive ? "var(--accent)" : style.text}
                fontSize={hSize}
                letterSpacing={0.12}
              >
                {r.label}
              </text>
            )}
            {op && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + 5.3}
                textAnchor="middle"
                fill={op.wins ? "#e6edf7" : "#a3afc0"}
                fontSize={1.6}
                fontFamily="ui-monospace, Menlo, Consolas, monospace"
              >
                speed limit = {fmtSpeed(op.value)}
              </text>
            )}
            {line && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h - 1.3}
                textAnchor="middle"
                fill={state?.winningLayer === r.id ? "var(--accent)" : "#a3afc0"}
                fontSize={1.35}
              >
                {line}
              </text>
            )}
          </g>
        );
      })}

      {/* What the stage reads, drawn in the stage: the one number the
          trace follows, and which file it came from. */}
      {state?.robots && stage && (
        <RobotsOnStage
          state={state}
          x={rx(stage)}
          y={ry(stage)}
          w={stage.w}
          opacity={regionLook ? regionLook(stage.id).opacity : 1}
        />
      )}

      {state && !state.robots && stage && (
        <g
          textAnchor="middle"
          pointerEvents="none"
          style={
            regionLook
              ? { opacity: regionLook(stage.id).opacity }
              : undefined
          }
        >
          <text
            x={rx(stage) + stage.w / 2}
            y={cy(stage) - 4}
            fill="#a3b0d6"
            fontSize={1.5}
          >
            robot speed limit
          </text>
          <text
            className="stage-value"
            x={rx(stage) + stage.w / 2}
            y={cy(stage) + 1.5}
            fill="#e6edf7"
            fontSize={4.4}
            fontFamily="ui-monospace, Menlo, Consolas, monospace"
          >
            {state.composedMaxSpeed === null
              ? "—"
              : `${fmtSpeed(state.composedMaxSpeed)} m/s`}
          </text>
          <text
            x={rx(stage) + stage.w / 2}
            y={cy(stage) + 5}
            fill="#a3b0d6"
            fontSize={1.4}
          >
            {winner
              ? `from ${winner.label.split(" — ")[0]}`
              : state.layersOnStage.length
                ? "no robot on the stage yet"
                : "no stage yet"}
          </text>
          <text
            x={rx(stage) + stage.w / 2}
            y={cy(stage) + 10}
            fill="#a3afc0"
            fontSize={1.3}
          >
            stored in no file
          </text>
        </g>
      )}

      {/* The robot's variant set and payload, on the composed stage: the
          selected variant solid, the others hollow; the geometry box empties
          when the payload is unloaded. */}
      {state?.variantSets && stage && (
        <g textAnchor="middle" pointerEvents="none" className="stage-variants">
          {state.variantSets.map((v) => {
            const w = (stage.w - 2) / v.options.length;
            return (
              <g key={v.name}>
                <text x={rx(stage) + stage.w / 2} y={cy(stage) + 13.2} fill="#a3b0d6" fontSize={1.3}>
                  robot variant set: {v.name}
                </text>
                {v.options.map((option, i) => {
                  const on = option === v.selection;
                  const x = rx(stage) + 1 + i * w;
                  return (
                    <g key={option} className={on ? "variant-chip variant-on" : "variant-chip"}>
                      <rect x={x + 0.2} y={cy(stage) + 14.2} width={w - 0.4} height={3} rx={1.5}
                        fill={on ? "#e6edf7" : "#0d1420"} stroke="#e6edf7" strokeWidth={0.2} />
                      <text x={x + w / 2} y={cy(stage) + 16.15} fill={on ? "#0d1420" : "#e6edf7"} fontSize={1.2}>
                        {option}
                      </text>
                    </g>
                  );
                })}
              </g>
            );
          })}
          <rect x={rx(stage) + 1.2} y={cy(stage) + 18.2} width={stage.w - 2.4} height={3.2} rx={0.6}
            fill={state.payloadLoaded ? "#24405c" : "#0d1420"} stroke="#4fa0c9" strokeWidth={0.2}
            strokeDasharray={state.payloadLoaded ? undefined : "0.8 0.8"} />
          <text x={rx(stage) + stage.w / 2} y={cy(stage) + 20.25} fill="#e6edf7" fontSize={1.2}>
            {state.payloadLoaded
              ? `geometry payload: ${state.payloadPrims?.length ?? 0} meshes loaded`
              : "geometry payload: not loaded"}
          </text>
        </g>
      )}

      {/* The flat copy (flattened-handoff): a file on shared storage, with
          no stack under it and no line to any other file. */}
      {state?.flatFile && stage && (
        <g className="flat-box" textAnchor="middle" pointerEvents="none">
          <rect
            x={rx(stage) + 1.2}
            y={ry(stage) + stage.h + 2.3}
            width={stage.w - 1.4}
            height={5.4}
            rx={0.8}
            fill="#0d1420"
            stroke={
              state.files.some((f) => f.layer === "layer-flat" && f.changed)
                ? "var(--accent)"
                : "#e6edf7"
            }
            strokeWidth={0.35}
          />
          <text x={rx(stage) + (stage.w + 1) / 2} y={ry(stage) + stage.h + 4.4} fill="#e6edf7" fontSize={1.35}>
            {state.flatFile} · no layers
          </text>
          <text
            x={rx(stage) + (stage.w + 1) / 2}
            y={ry(stage) + stage.h + 6.7}
            fill="#e6edf7"
            fontSize={1.6}
            fontFamily="ui-monospace, Menlo, Consolas, monospace"
          >
            {state.flatMaxSpeed == null ? "—" : `${fmtSpeed(state.flatMaxSpeed)} m/s`}
            {state.flatMassKg == null ? "" : ` · ${state.flatMassKg.toFixed(0)} kg`}
          </text>
        </g>
      )}

      {/* Orientation: the two directions the map reads in. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        AUTHORS → FILES → COMPOSITION → STAGE
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        HIGHER IN THE STACK IS STRONGER ↑
      </text>
    </svg>
    </MapFrame>
  );
}

const MONO = "ui-monospace, Menlo, Consolas, monospace";

// The line from a class or base prim to one robot: solid in the accent
// colour where its opinion is the robot's value, dashed where the opinion
// arrives and loses, faint where the arc exists and carries nothing.
function fanLook(reaches: boolean, wins: boolean) {
  if (wins) return { stroke: "var(--accent)", strokeWidth: 0.45, dash: undefined, cls: "fan fan-wins" };
  if (reaches) return { stroke: "#a3afc0", strokeWidth: 0.3, dash: "0.9 0.7", cls: "fan fan-shadowed" };
  return { stroke: "#3a4a63", strokeWidth: 0.25, dash: undefined, cls: "fan" };
}

// The composed stage on the inherits-and-specializes trace: the class the
// robots inherit, each robot's two values with the file and arc that
// supplied them, and the base the grippers specialize. Higher is stronger
// here too: the class sits above the robots' referenced values and the
// specialized default below everything.
function RobotsOnStage({
  state,
  x,
  y,
  w,
  opacity,
}: {
  state: ComposeState;
  x: number;
  y: number;
  w: number;
  opacity: number;
}) {
  const robots = state.robots ?? [];
  const gap = 0.8;
  const colW = (w - 1.6 - (robots.length - 1) * gap) / Math.max(robots.length, 1);
  const colX = (i: number) => x + 0.8 + i * (colW + gap);
  const mid = x + w / 2;
  const chipTop = y + 4.6;
  const chipH = 6.2;
  const colTop = y + 13.6;
  const colH = 18.4;
  const baseTop = y + 34.8;
  const ruleOn =
    state.classRule != null && !state.classRuleMuted && (state.classRuleReaches ?? 0) > 0;
  const defaultWins = (state.defaultWinsOn ?? 0) > 0;
  return (
    <g className="robots-on-stage" textAnchor="middle" pointerEvents="none" style={{ opacity }}>
      {state.classInherited && (
        <g className={ruleOn ? "class-chip class-chip-on" : "class-chip"}>
          {robots.map((r, i) => {
            const mine = r.speedOpinions.find(
              (o) => o.path === state.classPath && o.layer === state.classRuleLayer,
            );
            const look = fanLook(!!mine, !!mine?.wins);
            return (
              <line
                key={r.prim}
                className={look.cls}
                x1={mid}
                y1={chipTop + chipH}
                x2={colX(i) + colW / 2}
                y2={colTop}
                stroke={look.stroke}
                strokeWidth={look.strokeWidth}
                strokeDasharray={look.dash}
              />
            );
          })}
          <rect
            x={x + 2.4}
            y={chipTop}
            width={w - 4.8}
            height={chipH}
            rx={0.8}
            fill="#0d1420"
            stroke={ruleOn ? "var(--accent)" : "#e6edf7"}
            strokeWidth={ruleOn ? 0.4 : 0.2}
            strokeDasharray={state.classRuleMuted ? "0.8 0.8" : undefined}
          />
          <text x={mid} y={chipTop + 2.4} fill="#e6edf7" fontSize={1.3} fontFamily={MONO}>
            class {state.classPath}
          </text>
          <text x={mid} y={chipTop + 4.7} fill="#a3b0d6" fontSize={1.15}>
            {state.classRule == null
              ? "inherited by the robots, no opinion"
              : state.classRuleMuted
                ? `${fmtSpeed(state.classRule)} m/s, ${FILE_NAME[state.classRuleLayer ?? ""]} muted`
                : `speed limit ${fmtSpeed(state.classRule)} m/s, ${FILE_NAME[state.classRuleLayer ?? ""]}`}
          </text>
        </g>
      )}

      {robots.map((r, i) => {
        const cx = colX(i) + colW / 2;
        return (
          <g key={r.prim} className="robot-col">
            <rect
              x={colX(i)}
              y={colTop}
              width={colW}
              height={colH}
              rx={0.8}
              fill="#16202f"
              stroke="#4a5b78"
              strokeWidth={0.2}
            />
            <text x={cx} y={colTop + 2.3} fill="#a3b0d6" fontSize={1.4}>
              {r.name}
            </text>
            <text
              className="stage-value"
              x={cx}
              y={colTop + 6.2}
              fill="#e6edf7"
              fontSize={robots.length > 1 ? 2 : 3.4}
              fontFamily={MONO}
            >
              {r.maxSpeed === null ? "—" : `${fmtSpeed(r.maxSpeed)} m/s`}
            </text>
            <text x={cx} y={colTop + 8.3} fill="#a3b0d6" fontSize={1.15}>
              {r.speedLayer ? FILE_NAME[r.speedLayer] : "no opinion"}
            </text>
            <text x={cx} y={colTop + 10} fill="#a3b0d6" fontSize={1.15}>
              {r.speedArc ? ARC_LABEL[r.speedArc] : ""}
            </text>
            <text x={cx} y={colTop + 13.4} fill="#e6edf7" fontSize={1.3} fontFamily={MONO}>
              grip {r.gripForce === null ? "—" : r.gripForce.toFixed(0)}
            </text>
            <text x={cx} y={colTop + 15.3} fill="#a3b0d6" fontSize={1.15}>
              {r.gripLayer ? FILE_NAME[r.gripLayer] : "no opinion"}
            </text>
            <text x={cx} y={colTop + 17} fill="#a3b0d6" fontSize={1.15}>
              {r.gripArc ? ARC_LABEL[r.gripArc] : ""}
            </text>
          </g>
        );
      })}

      {state.defaultSpecialized && (
        <g className={defaultWins ? "default-chip default-chip-on" : "default-chip"}>
          {robots.map((r, i) => {
            const mine = r.gripOpinions.find((o) => o.path === state.defaultPath);
            const look = fanLook(!!mine, !!mine?.wins);
            return (
              <line
                key={r.prim}
                className={look.cls}
                x1={mid}
                y1={baseTop}
                x2={colX(i) + colW / 2}
                y2={colTop + colH}
                stroke={look.stroke}
                strokeWidth={look.strokeWidth}
                strokeDasharray={look.dash}
              />
            );
          })}
          <rect
            x={x + 2.4}
            y={baseTop}
            width={w - 4.8}
            height={chipH}
            rx={0.8}
            fill="#0d1420"
            stroke={defaultWins ? "var(--accent)" : "#e6edf7"}
            strokeWidth={defaultWins ? 0.4 : 0.2}
          />
          <text x={mid} y={baseTop + 2.4} fill="#e6edf7" fontSize={1.3} fontFamily={MONO}>
            class {state.defaultPath}
          </text>
          <text x={mid} y={baseTop + 4.7} fill="#a3b0d6" fontSize={1.15}>
            {state.defaultValue == null
              ? "no default"
              : `default grip ${state.defaultValue.toFixed(0)}, specialized`}
          </text>
        </g>
      )}
    </g>
  );
}

import type { ArmAnatomy, ArmLoad, ArmRegion, FitRow, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Side elevation of one arm. The blocks are data (anatomy.py): each is the
// space its part moves in. On top of them this draws the one arm the trace is
// looking at: the sprung upper arm at its angle, the spring from its anchor,
// and the head, plate and monitor at the height the arm puts them. Beside the
// arm are the two torque curves across the swing and the tension setting on
// Dell's 2.2 to 10 kg range. Every number drawn comes from the trace; the
// only arithmetic here is placing it on the page.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

const KINDS: readonly RegionKind[] = [
  "desk",
  "clamp",
  "post",
  "arm",
  "tension",
  "spring",
  "head",
  "plate",
  "monitor",
];
const KIND_STYLE = kindStyles(KINDS);
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const INK = "#c5d0de";
const DIM = "#8494aa";

const DRIFT_TEXT: Record<ArmLoad["drift"], string> = {
  empty: "nothing mounted",
  holds: "holds",
  rises: "rises",
  sinks: "sinks",
};

const rad = (deg: number) => (deg * Math.PI) / 180;

// A coil drawn as a zigzag between two points.
function coil(x1: number, y1: number, x2: number, y2: number, teeth = 9, amp = 0.55): string {
  const dx = x2 - x1;
  const dy = y2 - y1;
  const len = Math.hypot(dx, dy) || 1;
  const nx = -dy / len;
  const ny = dx / len;
  const pts = [`${x1},${y1}`];
  for (let i = 1; i < teeth; i++) {
    const t = i / teeth;
    const s = i % 2 === 0 ? -amp : amp;
    pts.push(`${x1 + dx * t + nx * s},${y1 + dy * t + ny * s}`);
  }
  pts.push(`${x2},${y2}`);
  return pts.join(" ");
}

function kg(v: number): string {
  return `${Number(v.toFixed(2))} kg`;
}

export function ArmView({
  anatomy,
  active,
  arm,
  loadMinKg,
  loadMaxKg,
  swingDeg,
  poleMomentNm,
  offered,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
}: {
  anatomy: ArmAnatomy;
  active?: Set<string>;
  // The arm the trace is looking at. Without it the arm is drawn level, as a
  // plain picture of the parts.
  arm?: ArmLoad | null;
  loadMinKg?: number;
  loadMaxKg?: number;
  swingDeg?: number;
  poleMomentNm?: number;
  // A monitor offered and judged without being mounted.
  offered?: FitRow | null;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
}) {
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
  const byId = new Map(anatomy.regions.map((r) => [r.id, r] as const));
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: ArmRegion) => r.x + MARGIN;
  const ry = (r: ArmRegion) => r.y + MARGIN;
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  // --- the linkage, placed from the upper arm's block ---
  const upper = byId.get("upper-arm");
  const head = byId.get("tilt-head");
  const plate = byId.get("qr-plate");
  const monitor = byId.get("monitor");
  const desk = byId.get("desk");
  const theta = rad(arm?.thetaDeg ?? 0);
  const loaded = arm ? arm.massKg > 0 : true;
  const lit = (id: string) => active?.has(id) ?? false;
  const seen = (id: string) => regionLook?.(id).opacity ?? 1;

  let linkage: JSX.Element | null = null;
  if (upper && head && plate && monitor) {
    const px = rx(upper);
    const py = ry(upper) + upper.h / 2;
    const len = upper.w;
    const tx = px + len * Math.cos(theta);
    const ty = py - len * Math.sin(theta);
    const bar = 1.2;
    // The spring anchor rides up the shoulder as the tension is raised.
    const offset = arm?.anchorOffset ?? 2;
    const ax = px;
    const ay = py - bar - 1.6 * offset;
    const sx = px + 0.55 * len * Math.cos(theta);
    const sy = py - 0.55 * len * Math.sin(theta) - bar;
    const swing = swingDeg ?? 0;
    const armInk = lit("upper-arm") ? "var(--accent)" : INK;
    const springInk = lit("spring") ? "var(--accent)" : INK;
    const monInk = lit("monitor") ? "var(--accent)" : INK;
    const mx = rx(monitor) + 2.4;
    const drift = arm?.drift ?? "holds";
    linkage = (
      <g className="arm-linkage" pointerEvents="none">
        <g opacity={seen("upper-arm")}>
          {swing > 0 &&
            [swing, -swing].map((s) => (
              <line
                key={s}
                x1={px}
                y1={py}
                x2={px + len * Math.cos(rad(s))}
                y2={py - len * Math.sin(rad(s))}
                stroke={DIM}
                strokeWidth={0.15}
                strokeDasharray="0.6 0.6"
              />
            ))}
          {/* the shoulder: the slot the spring anchor moves in */}
          <line x1={ax} y1={py - bar - 1.6} x2={ax} y2={py - bar - 1.6 * 4.6} stroke={DIM} strokeWidth={0.5} />
          {/* the two bars of the parallelogram */}
          <line x1={px} y1={py - bar} x2={tx} y2={ty - bar} stroke={armInk} strokeWidth={0.55} strokeLinecap="round" />
          <line x1={px} y1={py + bar} x2={tx} y2={ty + bar} stroke={armInk} strokeWidth={0.55} strokeLinecap="round" />
          <line x1={px} y1={py - bar} x2={px} y2={py + bar} stroke={armInk} strokeWidth={0.55} />
          <line x1={tx} y1={ty - bar} x2={tx} y2={ty + bar} stroke={armInk} strokeWidth={0.55} />
          <g opacity={seen("spring")}>
            <polyline
              className="arm-spring"
              points={coil(ax, ay, sx, sy)}
              fill="none"
              stroke={springInk}
              strokeWidth={0.3}
              strokeLinejoin="round"
            />
            <circle className="arm-anchor" cx={ax} cy={ay} r={0.6} fill={lit("tension") ? "var(--accent)" : INK} />
          </g>
          <circle cx={px} cy={py} r={0.7} fill="#0d1420" stroke={armInk} strokeWidth={0.3} />
        </g>
        {/* head and plate ride at the height the arm puts them */}
        <rect
          x={tx}
          y={ty - 2}
          width={rx(head) + head.w - tx}
          height={4}
          rx={0.5}
          fill="none"
          stroke={lit("tilt-head") ? "var(--accent)" : INK}
          strokeWidth={0.35}
          opacity={seen("tilt-head")}
        />
        <rect
          x={rx(plate) + 1}
          y={ty - 3.5}
          width={2}
          height={7}
          rx={0.3}
          fill="none"
          stroke={lit("qr-plate") ? "var(--accent)" : INK}
          strokeWidth={0.35}
          opacity={seen("qr-plate")}
        />
        <g opacity={seen("monitor")}>
          {loaded && (
            <rect
              className="arm-monitor"
              x={mx}
              y={ty - 10}
              width={2.2}
              height={20}
              rx={0.4}
              fill={monInk}
              fillOpacity={0.25}
              stroke={monInk}
              strokeWidth={0.35}
            />
          )}
          {loaded && arm && (drift === "rises" || drift === "sinks") && (
            <path
              className="arm-drift"
              d={
                drift === "rises"
                  ? `M${mx + 4.2},${ty + 3} V${ty - 3} m-1.1,1.6 l1.1,-1.6 l1.1,1.6`
                  : `M${mx + 4.2},${ty - 3} V${ty + 3} m-1.1,-1.6 l1.1,1.6 l1.1,-1.6`
              }
              fill="none"
              stroke="var(--accent)"
              strokeWidth={0.4}
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          )}
          {offered && (
            <rect
              className="arm-offered"
              x={rx(monitor) + 0.8}
              y={ry(monitor) + 5}
              width={monitor.w - 1.6}
              height={monitor.h - 6}
              rx={0.5}
              fill="none"
              stroke="var(--accent)"
              strokeWidth={0.3}
              strokeDasharray="1 0.7"
            />
          )}
        </g>
      </g>
    );
  }

  // --- the torque curves and the tension setting, beside the arm ---
  let readout: JSX.Element | null = null;
  if (arm && loadMinKg !== undefined && loadMaxKg !== undefined) {
    const x0 = MARGIN + 5;
    const x1 = MARGIN + 33;
    const yTop = MARGIN + 7;
    const yBot = MARGIN + 20;
    const curve = arm.curve;
    const span = Math.max(swingDeg ?? 0, 1);
    const peak = Math.max(1, ...curve.map((p) => Math.max(p.weightNm, p.springNm))) * 1.1;
    const cx = (deg: number) => x0 + ((deg + span) / (2 * span)) * (x1 - x0);
    const cy = (nm: number) => yBot - (nm / peak) * (yBot - yTop);
    const line = (f: (p: (typeof curve)[number]) => number) =>
      curve.map((p) => `${cx(p.thetaDeg)},${cy(f(p))}`).join(" ");
    const b0 = MARGIN + 9;
    const b1 = MARGIN + 28;
    const by = MARGIN + 30.4;
    const kx = (v: number) =>
      b0 + ((Math.min(loadMaxKg, Math.max(loadMinKg, v)) - loadMinKg) / (loadMaxKg - loadMinKg)) * (b1 - b0);
    const lo = kx(arm.settingKg - arm.holdBandKg);
    const hi = kx(arm.settingKg + arm.holdBandKg);
    const sxp = kx(arm.settingKg);
    readout = (
      <g className="arm-readout" pointerEvents="none">
        <text x={x0} y={MARGIN + 4.6} fill={INK} fontSize={1.5}>
          Torque about the shoulder, N·m
        </text>
        <line x1={x0} y1={yBot} x2={x1} y2={yBot} stroke={DIM} strokeWidth={0.15} />
        <line x1={x0} y1={yTop} x2={x0} y2={yBot} stroke={DIM} strokeWidth={0.15} />
        {curve.length > 0 ? (
          <>
            <text x={x0 - 0.6} y={cy(peak / 1.1) + 0.5} textAnchor="end" fill={DIM} fontSize={1.2}>
              {(peak / 1.1).toFixed(1)}
            </text>
            <polyline className="arm-curve-weight" points={line((p) => p.weightNm)} fill="none" stroke={INK} strokeWidth={0.45} />
            <polyline
              className="arm-curve-spring"
              points={line((p) => p.springNm)}
              fill="none"
              stroke="var(--accent)"
              strokeWidth={0.3}
              strokeDasharray="0.9 0.6"
            />
            <line x1={cx(arm.thetaDeg)} y1={yTop} x2={cx(arm.thetaDeg)} y2={yBot} stroke={DIM} strokeWidth={0.2} />
          </>
        ) : (
          <text x={(x0 + x1) / 2} y={(yTop + yBot) / 2} textAnchor="middle" fill={DIM} fontSize={1.3}>
            No monitor on this arm
          </text>
        )}
        <text x={x0} y={yBot + 1.8} fill={DIM} fontSize={1.2}>
          bottom of travel
        </text>
        <text x={x1} y={yBot + 1.8} textAnchor="end" fill={DIM} fontSize={1.2}>
          top
        </text>
        <line x1={x0} y1={yBot + 3.7} x2={x0 + 2.4} y2={yBot + 3.7} stroke={INK} strokeWidth={0.45} />
        <text x={x0 + 3} y={yBot + 4.1} fill={DIM} fontSize={1.2}>
          monitor's weight
        </text>
        <line
          x1={x0 + 15}
          y1={yBot + 3.7}
          x2={x0 + 17.4}
          y2={yBot + 3.7}
          stroke="var(--accent)"
          strokeWidth={0.3}
          strokeDasharray="0.9 0.6"
        />
        <text x={x0 + 18} y={yBot + 4.1} fill={DIM} fontSize={1.2}>
          spring
        </text>

        <text className="arm-setting" x={x0} y={MARGIN + 26.8} fill={INK} fontSize={1.5}>
          Tension set for {kg(arm.settingKg)}
        </text>
        <text className="arm-carrying" x={x0} y={MARGIN + 28.8} fill={DIM} fontSize={1.3}>
          {arm.massKg > 0 ? `Carrying ${kg(arm.massKg)}: ${DRIFT_TEXT[arm.drift]}` : "Nothing mounted"}
        </text>
        <text x={b0 - 0.6} y={by + 1.1} textAnchor="end" fill={DIM} fontSize={1.2}>
          {loadMinKg}
        </text>
        <text x={b1 + 0.6} y={by + 1.1} fill={DIM} fontSize={1.2}>
          {loadMaxKg} kg
        </text>
        <rect x={b0} y={by} width={b1 - b0} height={1.2} rx={0.3} fill="none" stroke={DIM} strokeWidth={0.2} />
        <rect x={lo} y={by} width={Math.max(hi - lo, 0.2)} height={1.2} fill="var(--accent)" fillOpacity={0.35} />
        <line x1={sxp} y1={by - 0.5} x2={sxp} y2={by + 1.7} stroke="var(--accent)" strokeWidth={0.3} />
        {arm.massKg > 0 && (
          <circle cx={kx(arm.massKg)} cy={by + 0.6} r={0.45} fill={INK} />
        )}
        {desk && poleMomentNm !== undefined && (
          <>
            <text x={rx(desk)} y={ry(desk) + desk.h + 2.6} fill={INK} fontSize={1.5}>
              Moment on the clamp {poleMomentNm.toFixed(1)} N·m
            </text>
            <text x={rx(desk)} y={ry(desk) + desk.h + 4.6} fill={DIM} fontSize={1.2}>
              both arms, on the twin's estimated reach
            </text>
          </>
        )}
      </g>
    );
  }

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
      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const look = regionLook?.(r.id);
        const len = r.label.length || 1;
        const hSize = Math.min(1.7, r.h * 0.45, (r.w - 1.2) / (len * 0.6));
        const inside = !!r.label && hSize >= 1.05;
        const stroke = isSel || isActive ? "var(--accent)" : style.stroke;
        const ink = isSel || isActive ? "var(--accent)" : style.text;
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
            {inside ? (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + (r.h < 7 ? r.h / 2 + hSize * 0.35 : 2.4)}
                textAnchor="middle"
                fill={ink}
                fontSize={hSize}
              >
                {r.label}
              </text>
            ) : (
              // Too narrow for its name: the name goes under the block.
              <text x={rx(r) + r.w - 0.6} y={ry(r) + r.h + 2} textAnchor="end" fill={ink} fontSize={1.4}>
                {r.label}
              </text>
            )}
          </g>
        );
      })}
      {linkage}
      {readout}
      <text x={MARGIN} y={H + 2.6} fill={DIM} fontSize={1.6}>
        {arm ? `Side view of the ${arm.id} arm` : "Side view of one arm"}
      </text>
      <text x={W - MARGIN} y={H + 2.6} textAnchor="end" fill={DIM} fontSize={1.6}>
        Proportions and the spring are the twin's model, not Dell's drawing
      </text>
    </svg>
    </MapFrame>
  );
}

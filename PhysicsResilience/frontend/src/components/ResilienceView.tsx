import { useId, useLayoutEffect, useRef, useState } from "react";
import type { CopyMark, MapRegion, ResilienceMap, SimState } from "../types";
import { MapFrame, useAccessibleMap } from "@twinsim/twin-ui";
import {
  describeGate,
  describeShelf,
  gateDrawn,
  gateOpen,
  isSweep,
  ringFraction,
  shelfCaption,
  shelfCounts,
  shelfSlots,
  shelfSummary,
  sweepShelf,
  type Slot,
} from "../shelf";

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

// The product architecture diagram, painted by LOAD (0–100%+) rather
// than temperature: blue idle → green working → yellow busy → red
// saturated; loads past 100% (over-demand) clip into deep red.

const MARGIN = 2.5;

const STOPS: [number, string][] = [
  [0.0, "#2c4fd8"],
  [0.35, "#2596be"],
  [0.6, "#7fbf5a"],
  [0.8, "#e8c33d"],
  [0.92, "#e07b28"],
  [1.0, "#c8281e"],
];

function lerpColor(a: string, b: string, f: number): string {
  const pa = [1, 3, 5].map((i) => parseInt(a.slice(i, i + 2), 16));
  const pb = [1, 3, 5].map((i) => parseInt(b.slice(i, i + 2), 16));
  const c = pa.map((v, i) => Math.round(v + (pb[i] - v) * f));
  return `#${c.map((v) => v.toString(16).padStart(2, "0")).join("")}`;
}

export function loadColor(pct: number): string {
  const f = Math.max(0, Math.min(1, pct / 100));
  for (let i = 1; i < STOPS.length; i++) {
    if (f <= STOPS[i][0]) {
      const [f0, c0] = STOPS[i - 1];
      const [f1, c1] = STOPS[i];
      return lerpColor(c0, c1, (f - f0) / (f1 - f0));
    }
  }
  return STOPS[STOPS.length - 1][1];
}

// --- Copy shelves and the gap gate (DCI-056) -------------------------------
// The repository and the vault are drawn in a neutral panel colour and carry
// one tile per retained copy: solid when clean, hatched with a cross when
// corrupt, a dashed outline for a slot not yet filled. The gap is a gate whose
// leaves part only in a sync hour.
const SHELF_FILL = "#16202e";
const SHELF_EDGE = "#3a4a60";
const TILE_INTACT = "#7fbf5a";
const TILE_CORRUPT = "#c8281e";
const TILE_H = 4;
const SHELF_PAD = 1.2;
// The shelf's top edge, measured up from the block's bottom edge.
const SHELF_RISE = 7.8;
const GATE_HALF_OPENING = 2.6;
const SWEEP_FRAME_MS = 150;
const SWEEP_FRAMES = 3;

const SHELF_BLOCKS: Record<string, "repoShelf" | "vaultShelf"> = {
  backup: "repoShelf",
  vault: "vaultShelf",
};

function reducedMotion(): boolean {
  return typeof window !== "undefined" && !!window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
}

function Tile({ slot, y, hatch, bare }: { slot: Slot; y: number; hatch: string; bare?: boolean }) {
  const { x, w, state } = slot;
  const title = slot.collapsed
    ? `${slot.count} ${state === "empty" ? "empty slots" : `${state} copies`}${slot.ageLabel ? `, ${slot.ageLabel}` : ""}`
    : state === "empty"
      ? "slot not yet filled"
      : `${state === "intact" ? "clean" : "corrupt"}, ${slot.ageLabel}`;
  if (state === "empty") {
    return (
      <rect
        className="rv-tile" data-copy-state="empty"
        x={x} y={y} width={w} height={TILE_H} rx={0.3}
        fill="none" stroke="#8494aa" strokeWidth={0.16} strokeDasharray="0.5 0.4"
      >
        {!bare && <title>{title}</title>}
      </rect>
    );
  }
  if (state === "intact") {
    return (
      <rect
        className="rv-tile" data-copy-state="intact"
        x={x} y={y} width={w} height={TILE_H} rx={0.3}
        fill={TILE_INTACT} stroke="#0d1420" strokeWidth={0.12}
      >
        {!bare && <title>{title}</title>}
      </rect>
    );
  }
  // Corrupt: the fault colour, a diagonal hatch and a cross, so the state
  // never rests on colour alone.
  const cx = x + w / 2;
  const cy = y + TILE_H / 2;
  const arm = Math.min(w * 0.3, 0.85);
  return (
    <g className="rv-tile" data-copy-state="corrupt">
      {!bare && <title>{title}</title>}
      <rect x={x} y={y} width={w} height={TILE_H} rx={0.3} fill={TILE_CORRUPT} />
      <rect
        x={x} y={y} width={w} height={TILE_H} rx={0.3}
        fill={`url(#${hatch})`} stroke="#ffffff" strokeWidth={0.12}
      />
      <path
        d={`M${cx - arm} ${cy - arm} L${cx + arm} ${cy + arm} M${cx - arm} ${cy + arm} L${cx + arm} ${cy - arm}`}
        stroke="#ffffff" strokeWidth={Math.min(0.32, w * 0.2)} strokeLinecap="round" fill="none"
      />
    </g>
  );
}

// What each block's number means. A bare percentage reads as "fill", which
// made the healthy vault look empty and the corrupted repository look busy.
function caption(id: string, load: number, s: SimState): string {
  switch (id) {
    case "estate":
      return `${load.toFixed(0)}% corrupted`;
    case "backup":
      return s.repoCopiesIntact === 0 && load === 0
        ? "no copies yet"
        : `${s.repoCopiesIntact} copies intact`;
    case "vault":
      return s.vaultCopiesIntact > 0
        ? `${s.vaultCopiesIntact} copies intact`
        : "no copies held";
    case "gap":
      return load > 0 ? "open for sync" : "closed";
    case "analytics":
      return `corruption score ${load.toFixed(0)}`;
    case "queue":
      return `${s.alertsBacklog} alerts waiting`;
    case "responder":
      return s.contained ? "contained" : s.detected ? "alerted" : "idle";
    default:
      return `${load.toFixed(0)}%`;
  }
}

export function ResilienceView({
  anatomy,
  state,
  selected,
  onSelect,
  syncEveryH,
}: {
  anatomy: ResilienceMap;
  state: SimState | null;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  /** The configured hours between vault syncs: what a full countdown ring means. */
  syncEveryH?: number;
}) {
  // The keyboard and screen-reader structure of the map (twin-ui: a11y/).
  const a11yMap = useAccessibleMap({ name: anatomy.name, regions: anatomy.regions, selected, onSelect });
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: MapRegion) => r.x + MARGIN;
  const ry = (r: MapRegion) => r.y + MARGIN;

  const uid = useId().replace(/[^A-Za-z0-9_-]/g, "");
  const hatchId = `rv-hatch-${uid}`;
  const clipId = `rv-gate-${uid}`;

  const repoShelf: CopyMark[] = state?.repoShelf ?? [];
  const vaultShelf: CopyMark[] = state?.vaultShelf ?? [];
  const retention = state?.retentionCopies ?? 0;
  const nextSync = state?.nextSyncInH ?? -1;
  const suspended = state?.syncSuspended ?? false;

  // The attack moment. The trace has one state for it; the tiles turn
  // hatched newest first over three short frames inside that one tick, and
  // not at all when the reader has asked for reduced motion.
  const seen = useRef<{ before: SimState | null; cur: SimState | null }>({ before: null, cur: null });
  const [sweep, setSweep] = useState<{ at: SimState; step: number } | null>(null);
  useLayoutEffect(() => {
    if (seen.current.cur !== state) seen.current = { before: seen.current.cur, cur: state };
    const before = seen.current.before;
    if (
      !state || !before || reducedMotion() ||
      !isSweep(before.repoShelf ?? [], before.tH, state.repoShelf ?? [], state.tH)
    ) {
      setSweep(null);
      return;
    }
    setSweep({ at: state, step: 1 });
    const timers = Array.from({ length: SWEEP_FRAMES - 1 }, (_, i) =>
      window.setTimeout(
        () => setSweep((s) => (s && s.at === state ? (i + 2 >= SWEEP_FRAMES ? null : { at: state, step: i + 2 }) : s)),
        (i + 1) * SWEEP_FRAME_MS,
      ),
    );
    return () => timers.forEach((t) => clearTimeout(t));
  }, [state]);
  const before = seen.current.before;
  const repoDrawn =
    sweep && state && sweep.at === state && before
      ? sweepShelf(before.repoShelf ?? [], before.tH, repoShelf, state.tH, sweep.step, SWEEP_FRAMES)
      : repoShelf;

  const byId = new Map(anatomy.regions.map((r) => [r.id, r]));
  const shelfBox = (r: MapRegion) => ({ x: rx(r) + SHELF_PAD, w: r.w - 2 * SHELF_PAD });
  const shelfTop = (r: MapRegion) => ry(r) + r.h - SHELF_RISE;
  const backupR = byId.get("backup");
  const vaultR = byId.get("vault");
  const gapR = byId.get("gap");
  const hasGate = !!state && gateDrawn(nextSync);
  const open = hasGate && gateOpen(nextSync, suspended);
  // The height the sync crosses the gap at: just above both shelves.
  const crossY =
    backupR && vaultR ? Math.min(shelfTop(backupR), shelfTop(vaultR)) - 0.75 : gapR ? ry(gapR) + gapR.h / 2 : 0;

  // The sync arrow: from the newest repository tile to the vault's newest
  // slot, drawn only on a tick where a copy crossed, clean or not.
  let arrow: { sx: number; sy: number; tx: number; ty: number } | null = null;
  if (state?.vaultCopied && backupR && vaultR) {
    const from = shelfSlots(repoShelf, retention, shelfBox(backupR));
    const to = shelfSlots(vaultShelf, retention, shelfBox(vaultR));
    const crossed = vaultShelf[vaultShelf.length - 1]?.intact ? "intact" : "corrupt";
    const src = from.some((s) => s.collapsed)
      ? from.find((s) => s.state === crossed)
      : from[from.length - 1];
    const dst = to.some((s) => s.collapsed) ? to.find((s) => s.state === crossed) : to[to.length - 1];
    if (src && dst) {
      arrow = {
        sx: src.x + src.w / 2, sy: shelfTop(backupR),
        tx: dst.x + dst.w / 2, ty: shelfTop(vaultR) - 0.25,
      };
    }
  }

  const describe = (id: string): string | null => {
    if (!state) return null;
    if (id === "backup") return describeShelf(repoShelf, retention);
    if (id === "vault") return describeShelf(vaultShelf, retention);
    if (id === "gap") return describeGate(nextSync, suspended);
    return null;
  };

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={`0 0 ${W} ${H + 10}`}
      aria-label={`${anatomy.name} load map`}
      onClick={() => onSelect?.(null)}
    >
      <rect
        x={0.5} y={0.5} width={W - 1} height={H - 1} rx={1.5}
        fill="#0d1420" stroke="#1f2935" strokeWidth={0.6}
      />
      <defs>
        <pattern id={hatchId} width={0.9} height={0.9} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <rect x={0} y={0} width={0.4} height={0.9} fill="#0d1420" fillOpacity={0.7} />
        </pattern>
        {gapR && (
          <clipPath id={clipId}>
            <rect x={rx(gapR)} y={ry(gapR) + 9.5} width={gapR.w} height={gapR.h - 13.7} />
          </clipPath>
        )}
      </defs>
      {anatomy.regions.map((r) => {
        const load = state?.regionLoad[r.id] ?? 0;
        const isSel = r.id === selected;
        const shelfKey = state ? SHELF_BLOCKS[r.id] : undefined;
        const over = load > 100 && !shelfKey;
        const fill = shelfKey ? SHELF_FILL : loadColor(load);
        const ink = inkFor(fill);
        const regionProps = a11yMap.region(r.id);
        const extra = describe(r.id);
        const isGate = r.id === "gap" && hasGate;
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.42, (r.w - 1.4) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.0 && hSize >= 0.95;
        return (
          <g
            key={r.id}
            {...regionProps}
            aria-label={extra ? `${regionProps["aria-label"]}: ${extra}` : regionProps["aria-label"]}
            className="an-region"
            onClick={(e) => {
              e.stopPropagation();
              onSelect?.(isSel ? null : r.id);
            }}
          >
            <rect
              x={rx(r)} y={ry(r)} width={r.w} height={r.h} rx={0.8}
              fill={fill}
              stroke={isSel ? "var(--accent)" : over ? "#ffffff" : shelfKey ? SHELF_EDGE : "#0d1420"}
              strokeWidth={isSel ? 0.6 : over ? 0.5 : 0.3}
              strokeDasharray={over ? "1.2 0.8" : undefined}
            />
            {showLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + (r.h < 6 ? r.h / 2 + hSize * 0.35 : 2.4)}
                textAnchor="middle"
                fill={ink}
                fontSize={Math.max(hSize, 0.95)}
                fontWeight={600}
                letterSpacing={0.1}
              >
                {over ? `${r.label} — SATURATED` : r.label}
              </text>
            )}
            {r.w >= 20 && r.h >= 7 && state && !shelfKey && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h - 1.6}
                textAnchor="middle"
                fill={ink}
                fontSize={1.7}
                fontWeight={700}
              >
                {caption(r.id, load, state)}
              </text>
            )}
            {shelfKey && state && (() => {
              const truth = shelfKey === "repoShelf" ? repoShelf : vaultShelf;
              const drawn = shelfKey === "repoShelf" ? repoDrawn : vaultShelf;
              const slots = shelfSlots(drawn, retention, shelfBox(r));
              const top = shelfTop(r);
              const sum = shelfSummary(truth);
              const whenEmpty =
                r.id === "vault" ? (gateDrawn(nextSync) ? "no copies held yet" : "no vault") : "no copies yet";
              const line = shelfCaption(truth, whenEmpty);
              const wide = r.w >= 45;
              return (
                <g
                  className="rv-shelf"
                  data-shelf={r.id}
                  data-intact={sum.intact}
                  data-corrupt={sum.corrupt}
                  data-slots={retention}
                >
                  {slots.map((slot, i) => (
                    <g key={i}>
                      <Tile slot={slot} y={top} hatch={hatchId} />
                      {slot.collapsed && (
                        <text x={slot.x + slot.w + 0.6} y={top + TILE_H / 2 + 0.55} fill={ink} fontSize={1.5} fontWeight={600}>
                          × {slot.count}
                        </text>
                      )}
                    </g>
                  ))}
                  <line
                    x1={rx(r) + SHELF_PAD - 0.3} x2={rx(r) + r.w - SHELF_PAD + 0.3}
                    y1={top + TILE_H + 0.4} y2={top + TILE_H + 0.4}
                    stroke="#8494aa" strokeWidth={0.25}
                  />
                  {!wide && sum.total > 0 && (
                    <text x={rx(r) + SHELF_PAD} y={top - 2.2} fill={ink} fontSize={1.5} fontWeight={600}>
                      {shelfCounts(truth)}
                    </text>
                  )}
                  <text
                    className="rv-shelf-caption"
                    x={rx(r) + r.w / 2}
                    y={ry(r) + r.h - 1.2}
                    textAnchor="middle"
                    fill={ink}
                    fontSize={1.5}
                    fontWeight={700}
                  >
                    {wide && sum.total > 0 ? `${shelfCounts(truth)} · ${line}` : line}
                  </text>
                </g>
              );
            })()}
            {isGate && (() => {
              const x = rx(r) + 1;
              const w = r.w - 2;
              const top = ry(r) + 9.5;
              const bottom = ry(r) + r.h - 4.2;
              const shift = open ? GATE_HALF_OPENING : 0;
              const frac = syncEveryH ? (suspended ? 0 : ringFraction(nextSync, syncEveryH)) : null;
              const ringR = 1.5;
              const ringC = 2 * Math.PI * ringR;
              const cx = rx(r) + r.w / 2;
              const cy = ry(r) + 6.2;
              return (
                <g className="rv-gate" data-gate={open ? "open" : "closed"} data-next-sync-in-h={nextSync}>
                  <title>{`Gate ${describeGate(nextSync, suspended)}`}</title>
                  {frac !== null && (
                    <g className="rv-ring">
                      <circle cx={cx} cy={cy} r={ringR} fill="#0d1420" stroke="#3a4a60" strokeWidth={0.7} />
                      <circle
                        cx={cx} cy={cy} r={ringR} fill="none" stroke="#ffffff" strokeWidth={0.7}
                        strokeDasharray={`${ringC * frac} ${ringC}`}
                        transform={`rotate(-90 ${cx} ${cy})`}
                      />
                    </g>
                  )}
                  <g clipPath={`url(#${clipId})`}>
                    <rect x={x} y={top} width={w} height={bottom - top} fill="#0d1420" fillOpacity={0.55} />
                    <g className="rv-leaf" style={{ transform: `translateY(${-shift}px)` }}>
                      <rect x={x} y={top - 2 * GATE_HALF_OPENING} width={w} height={crossY - top + 2 * GATE_HALF_OPENING} fill="#1b2740" stroke="#cdd6e3" strokeWidth={0.2} />
                      <line x1={x} x2={x + w} y1={crossY - 0.3} y2={crossY - 0.3} stroke="#cdd6e3" strokeWidth={0.5} />
                    </g>
                    <g className="rv-leaf" style={{ transform: `translateY(${shift}px)` }}>
                      <rect x={x} y={crossY} width={w} height={bottom - crossY + 2 * GATE_HALF_OPENING} fill="#1b2740" stroke="#cdd6e3" strokeWidth={0.2} />
                      <line x1={x} x2={x + w} y1={crossY + 0.3} y2={crossY + 0.3} stroke="#cdd6e3" strokeWidth={0.5} />
                    </g>
                  </g>
                  <text
                    className="rv-gate-state"
                    x={cx} y={ry(r) + r.h - 1.5}
                    textAnchor="middle" fill={ink} fontSize={1.3} fontWeight={700}
                  >
                    {open ? "open" : "closed"}
                  </text>
                </g>
              );
            })()}
          </g>
        );
      })}
      {arrow && (
        <g className="rv-sync-arrow" pointerEvents="none">
          <path
            d={`M${arrow.sx} ${arrow.sy} V${crossY} H${arrow.tx} V${arrow.ty - 0.9}`}
            fill="none" stroke="#ffffff" strokeWidth={0.3} strokeLinejoin="round"
          />
          <path
            d={`M${arrow.tx - 0.7} ${arrow.ty - 1.1} L${arrow.tx + 0.7} ${arrow.ty - 1.1} L${arrow.tx} ${arrow.ty} Z`}
            fill="#ffffff"
          />
        </g>
      )}
      <g>
        {Array.from({ length: 30 }, (_, i) => (
          <rect
            key={i}
            x={MARGIN + i * 2}
            y={H + 1.2}
            width={2}
            height={2.2}
            fill={loadColor(((i + 0.5) / 30) * 100)}
          />
        ))}
        <text x={MARGIN} y={H + 6.6} fill="#8494aa" fontSize={1.7}>
          quiet / intact
        </text>
        <text x={MARGIN + 60} y={H + 6.6} textAnchor="end" fill="#8494aa" fontSize={1.7}>
          corrupt / saturated
        </text>
        <g className="rv-key">
          {(
            [
              ["intact", "clean copy", 66],
              ["corrupt", "corrupt copy", 78],
              ["empty", "empty slot", 91.5],
            ] as const
          ).map(([st, label, x]) => (
            <g key={st}>
              <g transform={`translate(0 ${H + 0.6}) scale(1 0.7)`}>
                <Tile slot={{ x, w: 2, state: st, ageLabel: "", count: 1, collapsed: false }} y={0} hatch={hatchId} bare />
              </g>
              <text x={x + 2.6} y={H + 2.7} fill="#8494aa" fontSize={1.5}>
                {label}
              </text>
            </g>
          ))}
        </g>
        <text x={W - MARGIN} y={H + 6.6} textAnchor="end" fill="#8494aa" fontSize={1.7}>
          click a block
        </text>
      </g>
    </svg>
    </MapFrame>
  );
}

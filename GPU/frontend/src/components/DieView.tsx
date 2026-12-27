import { MapFrame, useAccessibleMap } from "@twinsim/twin-ui";
import { useMemo, useState } from "react";
import type { LaneHeat } from "../laneHeat";
import type { CoreState, GpuProfile, SimState } from "../types";

// Geometry constants (px in SVG user units). The viewBox is computed from the
// profile so any die size renders; the SVG scales to its container via CSS.
const MARGIN = 8;
const MEM_W = 40;
const MEM_GAP = 16;
const TOP = 110; // top offset for the SM grid (room for DIE label + L2 bus)
const FOOTER = 30;
const SM_GAP = 10;
const SM_PAD_X = 14;
const SM_HEAD = 50; // SM header: label + shared-mem strip
const SM_PAD_BOTTOM = 14;
const CS = 30; // core square
const CGAP = 6; // gap between cores

// Density rule (spec_07): above this lane count, per-core rects are unreadable
// and heavy — render per-SM aggregate tiles instead; click a tile to inspect
// that SM's lanes per-core in a detail strip below the die.
const DENSE_LIMIT = 512;
const TILE_W = 116;
const TILE_H = 66;
const DETAIL_CS = 10; // core square in the dense-mode detail strip
const DETAIL_CGAP = 3;

const CORE_FILL: Record<CoreState, string> = {
  idle: "var(--core-off)",
  loading: "var(--sm-edge)",
  computing: "var(--core-on)",
  wrote: "var(--core-hot)",
  mma: "var(--core-mma)", // spec_23: the whole SM flashes as one MMA block
};

export function DieView({
  profile,
  state,
  label = "DIE",
  dimmed = false,
  heat = null,
  hostLink = null,
}: {
  profile: GpuProfile;
  state: SimState | null;
  // spec_27: two-die mode names each schematic ("GPU 0 · DIE") and dims the
  // die whose states are not currently playing (and both during exchange).
  label?: string;
  dimmed?: boolean;
  // DCI-003: lane afterglow, derived from the trace and the cursor by
  // useLaneHeat. null (the trail is off) draws exactly what was drawn before.
  heat?: LaneHeat | null;
  // TI-001: the host link's label when the run's operands start on the host.
  // It draws the IO block, lit during upload and download. null draws nothing.
  hostLink?: string | null;
}) {
  const { sm, coresPerSM } = profile;
  const coresPerSMCount = coresPerSM.rows * coresPerSM.cols;
  const totalCores = sm.rows * sm.cols * coresPerSMCount;
  const dense = totalCores > DENSE_LIMIT;

  // Dense mode: which SM the detail strip inspects.
  const [inspected, setInspected] = useState(0);

  const smW = dense
    ? TILE_W
    : SM_PAD_X * 2 + coresPerSM.cols * CS + (coresPerSM.cols - 1) * CGAP;
  const smH = dense
    ? TILE_H
    : SM_HEAD + coresPerSM.rows * CS + (coresPerSM.rows - 1) * CGAP + SM_PAD_BOTTOM;
  const gridW = sm.cols * smW + (sm.cols - 1) * SM_GAP;
  const gridH = sm.rows * smH + (sm.rows - 1) * SM_GAP;

  const gx = MARGIN + MEM_W + MEM_GAP;
  const gy = TOP;
  const detailH = dense
    ? 44 + coresPerSM.rows * (DETAIL_CS + DETAIL_CGAP) + 10
    : 0;
  const W = gx + gridW + MEM_GAP + MEM_W + MARGIN;
  const H = gy + gridH + detailH + FOOTER;

  const memActive = state?.memActive ?? false;
  const memFill = memActive ? "var(--mem-active)" : "var(--mem)";

  const stalled = state?.stalled ?? false;
  const fillFor = (flatIndex: number): string => {
    const cs = state?.coreState[flatIndex] ?? "idle";
    // While stalled (waiting on HBM), "loading" cores show the stall color.
    if (stalled && cs === "loading") return "var(--stall)";
    return CORE_FILL[cs];
  };

  // DCI-003: a lane that is idle now but worked within the trail window gets
  // an overlay in the colour of what it last did, at an opacity equal to its
  // heat. The current state always wins: a busy lane gets no overlay.
  const glowFor = (
    flatIndex: number,
    x: number,
    y: number,
    size: number,
    rx: number,
  ) => {
    if (!heat) return null;
    const h = heat.heat[flatIndex] ?? 0;
    const was = heat.lastState[flatIndex];
    if (h <= 0 || !was) return null;
    if ((state?.coreState[flatIndex] ?? "idle") !== "idle") return null;
    return (
      <rect
        key={`glow-${flatIndex}`}
        className="lane-glow"
        x={x}
        y={y}
        width={size}
        height={size}
        rx={rx}
        fill={CORE_FILL[was]}
        opacity={h}
        pointerEvents="none"
      />
    );
  };

  // Dense mode: aggregate one SM's lanes into {active count, dominant state}.
  const smSummary = (smIndex: number) => {
    const base = smIndex * coresPerSMCount;
    const counts: Record<CoreState, number> = {
      idle: 0,
      loading: 0,
      computing: 0,
      wrote: 0,
      mma: 0,
    };
    for (let i = 0; i < coresPerSMCount; i++) {
      counts[state?.coreState[base + i] ?? "idle"]++;
    }
    const active = coresPerSMCount - counts.idle;
    const dominant: CoreState =
      counts.mma > 0 // spec_23: an MMA SM is all-or-nothing by construction
        ? "mma"
        : counts.wrote >= counts.computing && counts.wrote >= counts.loading && counts.wrote > 0
          ? "wrote"
          : counts.computing >= counts.loading && counts.computing > 0
            ? "computing"
            : counts.loading > 0
              ? "loading"
              : "idle";
    return { active, dominant };
  };

  // spec_23: whole-SM MMA flash — an SM is either fully "mma" or not at all,
  // so one lane's state answers for the block; the badge shows ranks/step.
  const mmaRanks = state?.ranksPerStep ?? null;
  const smHasMma = (idx: number) => {
    const base = idx * coresPerSMCount;
    for (let i = 0; i < coresPerSMCount; i++) {
      if (state?.coreState[base + i] === "mma") return true;
    }
    return false;
  };

  // The die as a structure a keyboard and a screen reader can use: each SM is
  // a named region, "lit" when any of its lanes is busy (twin-ui: a11y/).
  const smCount = sm.rows * sm.cols;
  const smRegions = useMemo(
    () =>
      Array.from({ length: smCount }, (_, i) => ({
        id: `sm-${i}`,
        label: `SM ${i}`,
        kind: "streaming multiprocessor",
        x: gx + (i % sm.cols) * (smW + SM_GAP),
        y: gy + Math.floor(i / sm.cols) * (smH + SM_GAP),
        w: smW,
        h: smH,
      })),
    [smCount, sm.cols, gx, gy, smW, smH],
  );
  const busySms = useMemo(() => {
    const out = new Set<string>();
    if (!state) return out;
    for (let i = 0; i < smCount; i++) {
      for (let k = 0; k < coresPerSMCount; k++) {
        if ((state.coreState[i * coresPerSMCount + k] ?? "idle") !== "idle") {
          out.add(`sm-${i}`);
          break;
        }
      }
    }
    return out;
  }, [state, smCount, coresPerSMCount]);
  const a11yMap = useAccessibleMap({
    name: `GPU die${label !== "DIE" ? ` (${label})` : ""}`,
    regions: smRegions,
    active: busySms,
  });

  const sms = [];
  let smIndex = 0;
  for (let r = 0; r < sm.rows; r++) {
    for (let c = 0; c < sm.cols; c++) {
      const x = gx + c * (smW + SM_GAP);
      const y = gy + r * (smH + SM_GAP);
      if (dense) {
        const { active, dominant } = smSummary(smIndex);
        const frac = active / coresPerSMCount;
        const barW = smW - 20;
        const idx = smIndex;
        sms.push(
          <g
            key={smIndex}
            {...a11yMap.region(`sm-${smIndex}`)}
            onClick={() => setInspected(idx)}
            style={{ cursor: "pointer" }}
          >
            <rect
              x={x}
              y={y}
              width={smW}
              height={smH}
              rx={8}
              fill="var(--sm-idle)"
              stroke={inspected === idx ? "var(--core-on)" : "var(--sm-edge)"}
              strokeWidth={inspected === idx ? 2.5 : 1.5}
            />
            <text x={x + 10} y={y + 18} fill="#8a9bb5" fontSize={10} letterSpacing="1">
              SM {smIndex}
            </text>
            {/* aggregate activity bar: fill fraction of lanes, dominant color */}
            <rect
              x={x + 10}
              y={y + 28}
              width={barW}
              height={14}
              rx={3}
              fill="#16203040"
              stroke="#243042"
            />
            {/* DCI-003: the most lanes this SM had busy at once in the trail
                window, fading with how long ago it last worked */}
            {heat &&
              (heat.smPeak[idx] ?? 0) > active &&
              (heat.smHeat[idx] ?? 0) > 0 &&
              heat.smLastState[idx] && (
                <rect
                  className="lane-glow sm-glow"
                  x={x + 10}
                  y={y + 28}
                  width={Math.max(2, (barW * heat.smPeak[idx]) / coresPerSMCount)}
                  height={14}
                  rx={3}
                  fill={CORE_FILL[heat.smLastState[idx]!]}
                  opacity={heat.smHeat[idx]}
                  pointerEvents="none"
                />
              )}
            {frac > 0 && (
              <rect
                x={x + 10}
                y={y + 28}
                width={Math.max(2, barW * frac)}
                height={14}
                rx={3}
                fill={
                  stalled && dominant === "loading"
                    ? "var(--stall)"
                    : CORE_FILL[dominant]
                }
              />
            )}
            <text x={x + 10} y={y + 56} fill="#738db4" fontSize={9}>
              {active}/{coresPerSMCount} lanes
            </text>
            {smHasMma(idx) && (
              <text
                x={x + smW - 8}
                y={y + 56}
                fill="var(--core-mma)"
                fontSize={9}
                textAnchor="end"
              >
                MMA{mmaRanks != null ? ` ×${mmaRanks}` : ""}
              </text>
            )}
          </g>,
        );
      } else {
        const baseCore = smIndex * coresPerSMCount;
        const coreRects = [];
        const cx0 = x + SM_PAD_X;
        const cy0 = y + SM_HEAD;
        for (let i = 0; i < coresPerSM.rows; i++) {
          for (let j = 0; j < coresPerSM.cols; j++) {
            const flat = baseCore + i * coresPerSM.cols + j;
            coreRects.push(
              <rect
                key={flat}
                x={cx0 + j * (CS + CGAP)}
                y={cy0 + i * (CS + CGAP)}
                width={CS}
                height={CS}
                rx={4}
                fill={fillFor(flat)}
                stroke="#11161f"
              />,
            );
            const glow = glowFor(
              flat,
              cx0 + j * (CS + CGAP),
              cy0 + i * (CS + CGAP),
              CS,
              4,
            );
            if (glow) coreRects.push(glow);
          }
        }
        sms.push(
          <g key={smIndex} {...a11yMap.region(`sm-${smIndex}`)}>
            <rect
              x={x}
              y={y}
              width={smW}
              height={smH}
              rx={8}
              fill="var(--sm-idle)"
              stroke="var(--sm-edge)"
              strokeWidth={1.5}
            />
            <text x={x + 10} y={y + 18} fill="#8a9bb5" fontSize={10} letterSpacing="1">
              SM {smIndex}
            </text>
            <rect
              x={x + 8}
              y={y + 26}
              width={smW - 16}
              height={14}
              rx={3}
              fill="#16203040"
              stroke="#243042"
            />
            <text x={x + 12} y={y + 37} fill="#738db4" fontSize={8}>
              shared mem
            </text>
            {/* warp scheduler tick */}
            <rect x={x + smW - 30} y={y + 6} width={22} height={8} rx={2} fill="#243042" />
            {smHasMma(smIndex) && (
              <text
                x={x + smW - 8}
                y={y + 22}
                fill="var(--core-mma)"
                fontSize={9}
                textAnchor="end"
              >
                MMA{mmaRanks != null ? ` ×${mmaRanks}` : ""}
              </text>
            )}
            {coreRects}
          </g>,
        );
      }
      smIndex++;
    }
  }

  // Dense mode: detail strip — the inspected SM's lanes, per-core.
  let detail = null;
  if (dense) {
    const base = inspected * coresPerSMCount;
    const dy = gy + gridH + 20;
    const detailW =
      coresPerSM.cols * (DETAIL_CS + DETAIL_CGAP) - DETAIL_CGAP;
    const cores = [];
    for (let i = 0; i < coresPerSM.rows; i++) {
      for (let j = 0; j < coresPerSM.cols; j++) {
        const flat = base + i * coresPerSM.cols + j;
        cores.push(
          <rect
            key={flat}
            x={gx + j * (DETAIL_CS + DETAIL_CGAP)}
            y={dy + 24 + i * (DETAIL_CS + DETAIL_CGAP)}
            width={DETAIL_CS}
            height={DETAIL_CS}
            rx={2}
            fill={fillFor(flat)}
            stroke="#11161f"
          />,
        );
        const glow = glowFor(
          flat,
          gx + j * (DETAIL_CS + DETAIL_CGAP),
          dy + 24 + i * (DETAIL_CS + DETAIL_CGAP),
          DETAIL_CS,
          2,
        );
        if (glow) cores.push(glow);
      }
    }
    detail = (
      <g>
        <text x={gx} y={dy + 12} fill="#8a9bb5" fontSize={10} letterSpacing="1">
          SM {inspected} · {coresPerSMCount} lanes (click any SM tile to inspect)
        </text>
        <rect
          x={gx - 8}
          y={dy + 16}
          width={detailW + 16}
          height={coresPerSM.rows * (DETAIL_CS + DETAIL_CGAP) + 14}
          rx={6}
          fill="var(--sm-idle)"
          stroke="var(--sm-edge)"
        />
        {cores}
      </g>
    );
  }

  // Memory stacks/controllers on left + right edges.
  const memY = gy;
  const memH = gridH;
  const mem = [MARGIN, W - MARGIN - MEM_W].map((mx, idx) => (
    <g key={`mem-${idx}`}>
      <rect
        x={mx}
        y={memY}
        width={MEM_W}
        height={memH}
        rx={6}
        fill={memFill}
        stroke="#2b3a4f"
      />
      <text x={mx + 6} y={memY - 6} fill="#6b93ff" fontSize={11} letterSpacing="2">
        {profile.memory.label}
      </text>
    </g>
  ));

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={`0 0 ${W} ${H}`}
      aria-label={`GPU die schematic${label !== "DIE" ? ` (${label})` : ""}`}
      style={dimmed ? { opacity: 0.45, transition: "opacity 0.2s" } : undefined}
    >
      <rect
        x={MARGIN}
        y={MARGIN}
        width={W - 2 * MARGIN}
        height={H - 2 * MARGIN}
        rx={14}
        fill="#0d1420"
        stroke="#1f2935"
        strokeWidth={2}
      />
      <text x={gx} y={34} fill="#6581a7" letterSpacing="4" fontSize={11}>
        {label}
      </text>
      {hostLink && (() => {
        // Sized with the die: a wide die is scaled down to fit the card.
        const size = Math.max(11, Math.round(W / 56));
        const boxW = Math.min(gridW - 60, size * 27);
        const lit = state?.phase === "upload" || state?.phase === "download";
        const way =
          state?.phase === "upload" ? " · A, B in" :
          state?.phase === "download" ? " · C out" : "";
        return (
          <g className="host-io" data-lit={lit ? "1" : "0"}>
            <rect
              x={gx + gridW - boxW}
              y={14}
              width={boxW}
              height={46}
              rx={6}
              fill={lit ? "#ffd166" : "#141d2c"}
              stroke="#5b7299"
              strokeWidth={2}
            />
            <text
              x={gx + gridW - boxW / 2}
              y={37 + size / 3}
              fill={lit ? "#0d1420" : "#a9b8d0"}
              fontSize={size}
              textAnchor="middle"
            >
              HOST LINK{way}
              <title>{hostLink}</title>
            </text>
          </g>
        );
      })()}
      {profile.hasL2Bus && (
        <>
          <rect
            x={gx}
            y={64}
            width={gridW}
            height={26}
            rx={5}
            fill="#141d2c"
            stroke="#243042"
          />
          <text x={gx + 10} y={82} fill="#7288a5" fontSize={11}>
            L2 CACHE · INTERCONNECT
          </text>
        </>
      )}
      {mem}
      {sms}
      {detail}
      <text x={gx} y={H - 12} fill="#6581a7" fontSize={10}>
        {sm.rows * sm.cols} SM · {coresPerSMCount} cores each = {totalCores} lanes
        {dense ? " · aggregate view (per-SM tiles)" : ""}
      </text>
    </svg>
    </MapFrame>
  );
}

import { useId } from "react";
import type { LogEntry, MapRegion, LifecycleMap, SimState } from "../types";
import { MapFrame, useAccessibleMap } from "@twinsim/twin-ui";
import {
  barLayout,
  blocksTotalKg,
  crisisPins,
  ledgerBlocks,
  ledgerCaption,
  ledgerScaleKg,
  partLetter,
  spreadLabels,
} from "../ledgerBlocks";
import type { BarSegment, CrisisPin, LedgerBlock } from "../ledgerBlocks";
import { LEDGER_PANEL, circularPaint, loadColor, loadPaint } from "../regionPaint";
import { PIN_COLOR } from "./Timeline";

export { loadColor } from "../regionPaint";

// The product architecture diagram. The telecom personality paints every
// block by LOAD (0–100%+): blue idle → green working → yellow busy → red
// saturated. The circular-design personality keeps that for the blocks that
// are loads and draws the carbon ledger and the crisis strip (DCI-091).

const MARGIN = 2.5;

/** A second run drawn under the first on one scale (the A/B compare). */
export interface LedgerCompare {
  name: string;
  trace: SimState[];
  log: LogEntry[];
}

/** What the circular-design drawing needs beyond the state under the cursor. */
export interface LedgerRun {
  trace: SimState[];
  log: LogEntry[];
  cursor: number;
  /** kgCO2e per kWh of the configured grid; null until the constants arrive. */
  gridKgPerKwh: number | null;
  compare?: LedgerCompare | null;
}

// Ledger fills. Devices alternate two blues so neighbouring 280 kg blocks
// read as separate; white numerals reach 4.9:1 and 7.0:1 on them.
const DEVICE_FILL = ["#0672cb", "#0a5596"];
const PART_FILL = "#a9d4f7";
const INK = "#e6edf7";
const INK_SOFT = "#b8c4d6";
const TRACK = "#0d1420";
// Crisis outcomes. Red and yellow are the Timeline's critical and warning
// pins; green is the Timeline's second-life band.
const PIN_GREEN = "#7fbf5a";

function blockTitle(b: LedgerBlock): string {
  if (b.kind === "use") return `use carbon so far: ${b.kg.toFixed(1)} kgCO2e`;
  if (b.kind === "part") return `day ${b.day}: ${b.label}, part fitted, ${b.kg.toFixed(1)} kgCO2e`;
  return b.n === 1
    ? `device 1, embodied ${b.kg.toFixed(1)} kgCO2e`
    : `day ${b.day}: ${b.label ? `${b.label}, ` : ""}device ${b.n} bought, embodied ${b.kg.toFixed(1)} kgCO2e`;
}

function ledgerSentence(blocks: LedgerBlock[], s: SimState): string {
  const devices = blocks.filter((b) => b.kind === "device").length;
  const parts = blocks.filter((b) => b.kind === "part").length;
  return (
    `one possible outcome: total ${s.totalCarbonKg.toFixed(1)} kgCO2e over ${s.usefulYears.toFixed(1)} useful years, ` +
    `${s.carbonPerUsefulYear.toFixed(1)} kg per useful-year: ` +
    `${devices} ${devices === 1 ? "device" : "devices"}, ` +
    `${parts} replacement ${parts === 1 ? "part" : "parts"}, ` +
    `use ${s.useKgCum.toFixed(1)} kg`
  );
}

function Bar({
  x, y, h, trackW, scaleKg, blocks, totalKg, endLabel, letters, hatch, row,
}: {
  x: number;
  y: number;
  h: number;
  trackW: number;
  scaleKg: number;
  blocks: LedgerBlock[];
  totalKg: number;
  endLabel: string;
  letters: "above" | "below";
  hatch: string;
  row: string;
}) {
  const { segments, length, overflow } = barLayout(blocks, scaleKg, trackW);
  const parts = segments.filter((s) => s.block.kind === "part");
  const letterX = spreadLabels(parts.map((s) => x + s.x + s.w / 2), 1.25);
  const letterY = letters === "above" ? y - 0.5 : y + h + 1.35;
  const leaderFrom = letters === "above" ? y - 0.4 : y + h + 0.45;
  const leaderTo = letters === "above" ? y : y + h;
  // The bar's own total sits at its end when there is room inside the track,
  // otherwise just past the track.
  const total = `${totalKg.toFixed(1)} kg${endLabel ? ` · ${endLabel}` : ""}`;
  const totalFits = trackW - length >= total.length * 0.72 + 1;
  const totalX = totalFits ? x + length + 0.7 : x + trackW + (overflow ? 1.8 : 0.7);
  const fillOf = (s: BarSegment) =>
    s.block.kind === "device"
      ? DEVICE_FILL[(s.block.n - 1) % 2]
      : s.block.kind === "part"
        ? PART_FILL
        : `url(#${hatch})`;
  return (
    <g className="ledger-bar" data-ledger-row={row} data-ledger-length={length.toFixed(3)}>
      <rect x={x} y={y} width={trackW} height={h} fill={TRACK} stroke="#2a3648" strokeWidth={0.12} />
      {segments.map((s, i) => (
        <rect
          key={i}
          className={`ledger-block ledger-${s.block.kind}`}
          data-kg={s.block.kg.toFixed(1)}
          x={x + s.x} y={y} width={s.w} height={h}
          fill={fillOf(s)}
          stroke={s.block.kind === "use" ? "none" : LEDGER_PANEL}
          strokeWidth={s.block.kind === "device" ? 0.12 : 0.04}
        >
          <title>{blockTitle(s.block)}</title>
        </rect>
      ))}
      {segments.map((s, i) =>
        s.block.kind === "device" && s.w >= 1.6 ? (
          <text
            key={`n${i}`}
            x={x + s.x + s.w / 2} y={y + h / 2 + Math.min(h * 0.3, 0.55)}
            textAnchor="middle" fill="#ffffff"
            fontSize={Math.min(1.5, h * 0.8)} fontWeight={700}
          >
            {s.block.n}
          </text>
        ) : null,
      )}
      {/* Where a sealed crisis bought a whole device: the bar jumps here. */}
      {segments.map((s, i) =>
        s.block.kind === "device" && s.block.n > 1 ? (
          <line
            key={`c${i}`}
            className="ledger-cascade"
            x1={x + s.x} y1={y - 0.45} x2={x + s.x} y2={y + h + 0.3}
            stroke={PIN_COLOR.critical} strokeWidth={0.22}
          />
        ) : null,
      )}
      {parts.map((s, i) => (
        <g key={`p${i}`}>
          <line
            x1={letterX[i]} y1={leaderFrom} x2={x + s.x + s.w / 2} y2={leaderTo}
            stroke={PART_FILL} strokeWidth={0.1}
          />
          <text
            className="ledger-letter"
            x={letterX[i]} y={letterY} textAnchor="middle"
            fill={INK} fontSize={1.15} fontWeight={700}
          >
            {s.block.kind === "part" ? partLetter(s.block.label) : ""}
          </text>
        </g>
      ))}
      {overflow && (
        <path
          className="ledger-overflow"
          d={`M${x + trackW + 0.2},${y} l1.1,${h / 2} l-1.1,${h / 2} z`}
          fill={INK}
        />
      )}
      <text
        className="ledger-total"
        x={totalX} y={y + h / 2 + 0.42}
        fill={INK} fontSize={1.25} fontWeight={600}
      >
        {total}
      </text>
    </g>
  );
}

function Ledger({
  r, x, y, run, state, hatch, useColor,
}: {
  r: MapRegion;
  x: number;
  y: number;
  run: LedgerRun;
  state: SimState;
  hatch: string;
  useColor: string;
}) {
  const blocks = ledgerBlocks(run.trace, run.log, run.cursor);
  const cmp = run.compare && run.compare.trace.length > 0 ? run.compare : null;
  const cmpCursor = cmp ? Math.min(run.cursor, cmp.trace.length - 1) : 0;
  const cmpBlocks = cmp ? ledgerBlocks(cmp.trace, cmp.log, cmpCursor) : [];
  const finals = [run.trace[run.trace.length - 1]?.totalCarbonKg ?? 0];
  if (cmp) finals.push(cmp.trace[cmp.trace.length - 1].totalCarbonKg);
  const scaleKg = ledgerScaleKg(finals);

  const left = x + 1.2;
  // Room after the track for the bar's own total (and, in a compare, its name).
  const trackW = r.w - 2.4 - (cmp ? 21 : 9);
  const barH = cmp ? 1.3 : 2.6;
  const yA = y + (cmp ? 3.9 : 4.0);
  const yB = yA + barH + 0.4;
  const axisY = (cmp ? yB : yA) + barH;
  const ticks = [0, 0.25, 0.5, 0.75, 1];
  return (
    <g className="ledger">
      <defs>
        <pattern id={hatch} patternUnits="userSpaceOnUse" width={0.7} height={0.7}
          patternTransform="rotate(45)">
          <rect width={0.7} height={0.7} fill={TRACK} />
          <rect width={0.38} height={0.7} fill={useColor} />
        </pattern>
      </defs>
      <text x={left} y={y + 1.9} fill={INK} fontSize={1.5} fontWeight={600} letterSpacing={0.1}>
        {r.label}
      </text>
      <text
        className="ledger-scale"
        x={x + r.w - 1.2} y={y + 1.9} textAnchor="end" fill={INK_SOFT} fontSize={1.1}
      >
        {`bar axis 0 to ${scaleKg.toFixed(0)} kgCO2e${cmp ? ", shared by both runs" : ""}`}
      </text>
      <Bar
        x={left} y={yA} h={barH} trackW={trackW} scaleKg={scaleKg}
        blocks={blocks} totalKg={blocksTotalKg(blocks)}
        endLabel={cmp ? "this build" : ""} letters="above" hatch={hatch} row="a"
      />
      {cmp && (
        <Bar
          x={left} y={yB} h={barH} trackW={trackW} scaleKg={scaleKg}
          blocks={cmpBlocks} totalKg={blocksTotalKg(cmpBlocks)}
          endLabel={cmp.name} letters="below" hatch={hatch} row="b"
        />
      )}
      {ticks.map((f) => (
        <line
          key={f}
          x1={left + f * trackW} y1={axisY} x2={left + f * trackW} y2={axisY + 0.35}
          stroke={INK_SOFT} strokeWidth={0.1}
        />
      ))}
      <text className="ledger-caption" x={left} y={y + r.h - 0.5} fill={INK} fontSize={1.3}>
        {ledgerCaption(state)}
        <tspan fill={INK_SOFT}> · one outcome, estimate</tspan>
      </text>
    </g>
  );
}

const PIN_WORDS: Record<CrisisPin["outcome"], string> = {
  part: "a part was fitted",
  device: "a whole device was bought",
  "second-life": "handed on for a second life",
  recycled: "handed back and recycled",
};

function CrisisStrip({
  r, x, y, run,
}: {
  r: MapRegion;
  x: number;
  y: number;
  run: LedgerRun;
}) {
  const lastDay = run.trace[run.trace.length - 1]?.tD ?? 0;
  const today = run.trace[run.cursor]?.tD ?? 0;
  const pins = crisisPins(run.trace, run.log);
  const bandX = x + 0.8;
  const bandY = y + r.h - 4.6;
  const bandW = r.w - 1.6;
  const axisX = bandX + 1.2;
  const axisW = bandW - 2.4;
  const axisY = bandY + 1.35;
  const at = (day: number) => axisX + (lastDay > 0 ? day / lastDay : 0) * axisW;
  return (
    <g className="crisis-strip">
      <rect x={bandX} y={bandY} width={bandW} height={3.8} rx={0.5} fill={TRACK} />
      <line x1={axisX} y1={axisY} x2={axisX + axisW} y2={axisY} stroke={INK_SOFT} strokeWidth={0.12} />
      <line
        className="crisis-today"
        x1={at(today)} y1={axisY - 1} x2={at(today)} y2={axisY + 1}
        stroke="#ffffff" strokeWidth={0.2}
      />
      {pins.map((p, i) => {
        const cx = at(p.day);
        // A crisis the playback has not reached yet is drawn faint.
        const opacity = p.day <= today ? 1 : 0.4;
        const title = <title>{`day ${p.day}: ${p.label} — ${PIN_WORDS[p.outcome]}`}</title>;
        const common = { className: `crisis-pin crisis-${p.outcome}`, "data-day": p.day, opacity };
        if (p.outcome === "device") {
          return (
            <circle key={i} {...common} cx={cx} cy={axisY} r={0.62} fill={PIN_COLOR.critical}
              stroke="#ffffff" strokeWidth={0.1}>{title}</circle>
          );
        }
        if (p.outcome === "part") {
          return (
            <circle key={i} {...common} cx={cx} cy={axisY} r={0.56} fill={TRACK}
              stroke={PIN_GREEN} strokeWidth={0.26}>{title}</circle>
          );
        }
        if (p.outcome === "second-life") {
          return (
            <circle key={i} {...common} cx={cx} cy={axisY} r={0.78} fill={PIN_GREEN}
              stroke="#ffffff" strokeWidth={0.16}>{title}</circle>
          );
        }
        return (
          <g key={i} {...common}>
            {title}
            <circle cx={cx} cy={axisY} r={0.78} fill={TRACK} stroke={PIN_COLOR.warning} strokeWidth={0.2} />
            <path
              d={`M${cx - 0.5},${axisY - 0.5} l1,1 M${cx - 0.5},${axisY + 0.5} l1,-1`}
              stroke={PIN_COLOR.warning} strokeWidth={0.2}
            />
          </g>
        );
      })}
      <text x={axisX} y={bandY + 3.4} fill={INK_SOFT} fontSize={1.05}>day 0</text>
      <text x={axisX + axisW} y={bandY + 3.4} textAnchor="end" fill={INK_SOFT} fontSize={1.05}>
        {`day ${lastDay}`}
      </text>
    </g>
  );
}

function deviceLine(s: SimState): string {
  const where = !s.deviceAlive ? "recycled" : s.onSecondLife ? "second life" : "first owner";
  return `device ${s.devicesConsumed} · ${where}`;
}

export function LifecycleView({
  anatomy,
  state,
  selected,
  onSelect,
  ledger,
}: {
  anatomy: LifecycleMap;
  state: SimState | null;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  /** Present for the circular-design personality only. */
  ledger?: LedgerRun | null;
}) {
  // The keyboard and screen-reader structure of the map (twin-ui: a11y/).
  const a11yMap = useAccessibleMap({ name: anatomy.name, regions: anatomy.regions, selected, onSelect });
  const hatch = `use-hatch-${useId().replace(/[^a-zA-Z0-9]/g, "")}`;
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: MapRegion) => r.x + MARGIN;
  const ry = (r: MapRegion) => r.y + MARGIN;
  const circular = !!ledger;
  const drawn = circular && state && ledger.trace.length > 0 ? ledger : null;
  const useColor = loadColor(state?.regionLoad.grid ?? 0);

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
      {anatomy.regions.map((r) => {
        const isSel = r.id === selected;
        const paint = circular
          ? circularPaint(r, state, ledger.gridKgPerKwh)
          : loadPaint(r, state);
        const { fill, ink, over } = paint;
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.42, (r.w - 1.4) / (len * 0.62));
        const isLedger = circular && r.id === "ledger";
        const showLabel = !isLedger && !!r.label && r.h > 3.0 && hSize >= 0.95;
        const regionProps = a11yMap.region(r.id);
        const name =
          isLedger && drawn && state
            ? `${regionProps["aria-label"]}: ${ledgerSentence(ledgerBlocks(drawn.trace, drawn.log, drawn.cursor), state)}`
            : regionProps["aria-label"];
        return (
          <g
            key={r.id}
            {...regionProps}
            aria-label={name}
            className="an-region"
            onClick={(e) => {
              e.stopPropagation();
              onSelect?.(isSel ? null : r.id);
            }}
          >
            <rect
              x={rx(r)} y={ry(r)} width={r.w} height={r.h} rx={0.8}
              fill={fill}
              stroke={isSel ? "var(--accent)" : over ? "#ffffff" : isLedger ? "#3a4a61" : "#0d1420"}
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
                {paint.label}
              </text>
            )}
            {paint.figure !== null && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h - 1.6}
                textAnchor="middle"
                fill={ink}
                fontSize={1.7}
                fontWeight={700}
              >
                {paint.figure}
              </text>
            )}
            {isLedger && !drawn && (
              <text x={rx(r) + 1.2} y={ry(r) + 1.9} fill={INK} fontSize={1.5} fontWeight={600}
                letterSpacing={0.1}>
                {r.label}
              </text>
            )}
            {isLedger && drawn && state && (
              <Ledger r={r} x={rx(r)} y={ry(r)} run={drawn} state={state} hatch={hatch}
                useColor={useColor} />
            )}
            {drawn && state && r.id === "device" && (
              <>
                <text
                  className="device-line"
                  x={rx(r) + r.w / 2} y={ry(r) + 5.4} textAnchor="middle"
                  fill={ink} fontSize={1.5} fontWeight={600}
                >
                  {deviceLine(state)}
                </text>
                <CrisisStrip r={r} x={rx(r)} y={ry(r)} run={drawn} />
              </>
            )}
          </g>
        );
      })}
      {circular ? (
        <g className="ledger-legend">
          {Array.from({ length: 20 }, (_, i) => (
            <rect
              key={i}
              x={MARGIN + i * 1.5}
              y={H + 1.2}
              width={1.5}
              height={2.2}
              fill={loadColor(((i + 0.5) / 20) * 100)}
            />
          ))}
          <text x={MARGIN} y={H + 6.6} fill="#8494aa" fontSize={1.7}>
            idle
          </text>
          <text x={MARGIN + 30} y={H + 6.6} textAnchor="end" fill="#8494aa" fontSize={1.7}>
            saturated
          </text>
          <defs>
            <pattern id={`${hatch}-key`} patternUnits="userSpaceOnUse" width={0.7} height={0.7}
              patternTransform="rotate(45)">
              <rect width={0.7} height={0.7} fill={TRACK} />
              <rect width={0.38} height={0.7} fill={useColor} />
            </pattern>
          </defs>
          <rect x={38} y={H + 1.2} width={3} height={2.2} fill={DEVICE_FILL[0]} />
          <text x={41.8} y={H + 3} fill="#8494aa" fontSize={1.7}>whole device</text>
          <rect x={56} y={H + 1.2} width={1} height={2.2} fill={PART_FILL} />
          <text x={57.8} y={H + 3} fill="#8494aa" fontSize={1.7}>replacement part</text>
          <rect x={76} y={H + 1.2} width={3} height={2.2} fill={`url(#${hatch}-key)`} />
          <text x={79.8} y={H + 3} fill="#8494aa" fontSize={1.7}>use carbon</text>
          <text x={W - MARGIN} y={H + 6.6} textAnchor="end" fill="#8494aa" fontSize={1.7}>
            ramp colors load; on Grid, intensity against coal · click a block
          </text>
        </g>
      ) : (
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
          idle
        </text>
        <text x={MARGIN + 62} y={H + 6.6} fill="#8494aa" fontSize={1.7}>
          saturated
        </text>
        <text x={W - MARGIN} y={H + 6.6} textAnchor="end" fill="#8494aa" fontSize={1.7}>
          colored by load / fill · click a block
        </text>
      </g>
      )}
    </svg>
    </MapFrame>
  );
}

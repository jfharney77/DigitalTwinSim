import { useMemo } from "react";
import { kindStyles } from "@twinsim/twin-ui";
import type { PowerOnState } from "../types";
import { STRIP, minuteTicks, stripSummary, trustStrip, xAt } from "../trustStrip";

// DCI-256: the power-on trace on its own clock. The management card has a
// thin lane with its own scale, the host and peripherals a tall one, and one
// vertical line marks the moment the firmware is verified. Every number comes
// from the trace through trustStrip().

const STYLE = kindStyles(["scm", "cpu", "riser"] as const);
const PERIPHERAL = "#7d8ca3";
const TEXT = "#c3cede";
const GATE = "#74d291";

const CHIPS = { y: 22, size: 15, gap: 5 };
const SCM = { y: 96, h: 34 };
const MAIN = { y: 146, h: 122 };
const BOTTOM = MAIN.y + MAIN.h;

export function TrustStrip({ trace, cursor }: { trace: PowerOnState[]; cursor: number }) {
  const d = useMemo(() => trustStrip(trace), [trace]);
  const now = trace[Math.min(cursor, trace.length - 1)];
  const x = (t: number) => xAt(t, d.end);
  const gateX = x(d.gate);
  const hostX = x(d.firstHost);
  const nowX = x(now.elapsedSeconds);
  const scmH = (w: number) => (w / d.scmMax) * SCM.h;
  const mainH = (w: number) => (w / d.mainMax) * MAIN.h;
  const identified = now.modulesIdentified;
  const summary = stripSummary(d);
  const nowAnchor = nowX < 340 ? "start" : nowX > 800 ? "end" : "middle";
  return (
    <section className="trust-strip" aria-labelledby="trust-strip-title">
      <h2 id="trust-strip-title">Trust before power, on the clock</h2>
      <div className="trust-strip-scroll" tabIndex={0} role="group" aria-label="Trust gate timeline">
        <svg viewBox={`0 0 ${STRIP.width} ${STRIP.height}`} role="img" aria-label={summary}>
          <rect width={STRIP.width} height={STRIP.height} rx={8} fill="#0d1420" />
          <g fill={TEXT} fontSize={13}>
            <text x={14} y={CHIPS.y + 12}>Modules identified</text>
            <text x={14} y={SCM.y + 14}>DC-SCM</text>
            <text x={14} y={SCM.y + 31}>0 to {d.scmMax} W</text>
            <rect x={14} y={MAIN.y + 4} width={10} height={10} fill={STYLE.cpu.stroke} />
            <text x={30} y={MAIN.y + 14}>Host</text>
            <rect x={14} y={MAIN.y + 24} width={10} height={10} fill={PERIPHERAL} />
            <text x={30} y={MAIN.y + 34}>Peripherals</text>
            <text x={14} y={MAIN.y + 54}>0 to {d.mainMax} W</text>
          </g>
          <rect x={STRIP.left} y={SCM.y} width={STRIP.right - STRIP.left} height={SCM.h} fill="#141d2c" />
          <rect x={STRIP.left} y={MAIN.y} width={STRIP.right - STRIP.left} height={MAIN.h} fill="#141d2c" />
          {/* Verified, and the host still at 0 W. */}
          <rect
            className="ts-dark"
            x={gateX}
            y={SCM.y}
            width={hostX - gateX}
            height={BOTTOM - SCM.y}
            fill={GATE}
            fillOpacity={0.16}
          />
          {d.segments.map((s) => {
            const w = x(s.t1) - x(s.t0);
            const h = mainH(s.host);
            const p = mainH(s.peripheral);
            return (
              <g key={s.step} opacity={s.step <= cursor ? 1 : 0.45}>
                {s.scm > 0 && (
                  <rect x={x(s.t0)} y={SCM.y + SCM.h - scmH(s.scm)} width={w} height={scmH(s.scm)} fill={STYLE.scm.stroke} />
                )}
                {s.host > 0 && (
                  <rect className="ts-host" x={x(s.t0)} y={BOTTOM - h} width={w} height={h} fill={STYLE.cpu.stroke} />
                )}
                {s.peripheral > 0 && (
                  <rect x={x(s.t0)} y={BOTTOM - h - p} width={w} height={p} fill={PERIPHERAL} />
                )}
              </g>
            );
          })}
          {/* The chips start at the inventory time and fill when it passes. */}
          {Array.from({ length: d.moduleCount }, (_, i) => (
            <rect
              key={i}
              className={i < identified ? "ts-chip ts-chip-on" : "ts-chip"}
              x={x(d.inventory) + i * (CHIPS.size + CHIPS.gap)}
              y={CHIPS.y}
              width={CHIPS.size}
              height={CHIPS.size}
              rx={2}
              fill={i < identified ? STYLE.scm.stroke : "none"}
              stroke={STYLE.scm.stroke}
            />
          ))}
          <line x1={x(d.inventory)} x2={x(d.inventory)} y1={CHIPS.y + CHIPS.size} y2={SCM.y} stroke={STYLE.scm.stroke} strokeDasharray="3 3" />
          <g fontSize={13}>
            <text
              x={x(d.inventory) + d.moduleCount * (CHIPS.size + CHIPS.gap) + 6}
              y={CHIPS.y + 12}
              fill={TEXT}
            >
              {identified} of {d.moduleCount}, at {d.inventory} s
            </text>
            <text x={gateX - 8} y={SCM.y - 12} textAnchor="end" fill={GATE}>
              firmware verified, {d.gate} s
            </text>
            <text x={hostX + 8} y={SCM.y - 12} fill={TEXT}>
              host first draws, {d.firstHost} s
            </text>
            <text x={gateX - 8} y={MAIN.y + 52} textAnchor="end" fill={TEXT}>
              verified, still dark: {d.darkSeconds} s
            </text>
          </g>
          <line className="ts-gate" x1={gateX} x2={gateX} y1={SCM.y - 24} y2={BOTTOM} stroke={GATE} strokeWidth={6} />
          <g fill={TEXT} fontSize={13}>
            {minuteTicks(d.end).map((t) => (
              <text key={t} x={x(t)} y={BOTTOM + 18} textAnchor={t === d.end ? "end" : "middle"}>
                {t} s
              </text>
            ))}
          </g>
          <line className="ts-cursor" x1={nowX} x2={nowX} y1={SCM.y - 6} y2={BOTTOM + 4} stroke="#ffffff" strokeWidth={1.5} />
          <text className="ts-now" x={nowX} y={BOTTOM + 42} textAnchor={nowAnchor} fill="#ffffff" fontSize={13}>
            {now.elapsedSeconds} s: DC-SCM {now.scmWatts} W, host {now.hostWatts} W, peripherals {now.peripheralWatts} W
          </text>
        </svg>
      </div>
      <p className="mini an-hint">
        {summary} The two lanes use different scales: the DC-SCM&apos;s {d.scmMax} W would barely
        show on the host&apos;s. Each step&apos;s watts are held until the next step. Times and
        watts are illustrative.
      </p>
    </section>
  );
}

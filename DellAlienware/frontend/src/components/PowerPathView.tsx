import {
  flowWidth,
  gaugeFill,
  gaugeScale,
  gaugeSentence,
  squeeze,
} from "../budgetGlyphs";
import { shortDuration } from "../duration";
import type { AdapterOption, PowerState } from "../types";

// The centerpiece dark diagram: a stylized schematic of the m18's AC power
// path — wall → adapter brick → DC-in jack → EC/charger → battery below,
// CPU/GPU/fans on the board. Painted from the current PowerState: flows light
// up with wattage labels, components in `activeRegions` pulse, the battery
// bar tracks batteryPct, fans spin with fanPct. Not the anatomy floorplan —
// this is the electrical mental model, drawn left (wall) to right (silicon).

function fmtW(w: number): string {
  return `${Math.round(w * 10) / 10} W`;
}

// One power flow: a dim base path always visible, plus an animated dashed
// overlay in the flow color while power is actually moving. With `width` the
// overlay is as wide as its watts (budgetGlyphs.flowWidth); `ghost` is the
// width the flow would have with no budget limit, drawn as an outline behind.
function Flow({
  d,
  on,
  color,
  reverse,
  width,
  ghost,
}: {
  d: string;
  on: boolean;
  color: string;
  reverse?: boolean;
  width?: number;
  ghost?: number;
}) {
  return (
    <g>
      <path
        d={d}
        className={width !== undefined ? "pp-flow-base pp-flow-base-hair" : "pp-flow-base"}
      />
      {ghost !== undefined && (
        <>
          <path d={d} className="pp-flow-ghost" style={{ stroke: color, strokeWidth: ghost }} />
          <path d={d} className="pp-flow-ghost-core" style={{ strokeWidth: ghost - 0.16 }} />
        </>
      )}
      {on && (
        <path
          d={d}
          className={
            (reverse ? "pp-flow-on pp-flow-rev" : "pp-flow-on") +
            (width !== undefined ? " pp-flow-watt" : "")
          }
          style={width !== undefined ? { stroke: color, strokeWidth: width } : { stroke: color }}
        />
      )}
    </g>
  );
}

// The adapter's budget, drawn under the brick: a bar as long as the rating,
// filled to the watts drawn, with what the pack adds continuing past its end
// and what the EC will not budget hatched.
const GAUGE_X = 1.5;
const GAUGE_Y = 37.2;
const GAUGE_H = 2.2;
const GAUGE_SPAN = 25;

function BudgetGauge({ state, adapter }: { state: PowerState; adapter: AdapterOption }) {
  const g = gaugeFill(state, adapter);
  const k = gaugeScale(g, GAUGE_SPAN);
  const ratingLen = g.ratingW * k;
  const fillLen = g.fillW * k;
  const withheldLen = g.withheldW * k;
  const overLen = g.overflowW * k;
  const end = GAUGE_X + ratingLen;
  return (
    <g className="pp-gauge">
      <text x={GAUGE_X} y={GAUGE_Y - 1.1} className="pp-watts pp-gauge-read">
        {`${fmtW(g.fillW).replace(" W", "")} of ${g.ratingW} W`}
      </text>
      <rect x={GAUGE_X} y={GAUGE_Y} width={ratingLen} height={GAUGE_H} className="pp-gauge-well" />
      {fillLen > 0 && (
        <rect x={GAUGE_X} y={GAUGE_Y} width={fillLen} height={GAUGE_H} className="pp-gauge-fill" />
      )}
      {withheldLen > 0 && (
        <rect
          x={end - withheldLen}
          y={GAUGE_Y}
          width={withheldLen}
          height={GAUGE_H}
          className="pp-gauge-withheld"
          fill="url(#pp-hatch)"
        />
      )}
      {overLen > 0 && (
        <rect x={end} y={GAUGE_Y} width={overLen} height={GAUGE_H} className="pp-gauge-over" />
      )}
      {/* The rating itself: a tick at the bar's end. */}
      <path d={`M ${end} ${GAUGE_Y - 0.6} L ${end} ${GAUGE_Y + GAUGE_H + 0.6}`} className="pp-gauge-tick" />
      {overLen > 0 && (
        <text x={GAUGE_X} y={GAUGE_Y + GAUGE_H + 2.6} className="pp-watts pp-gauge-over-label">
          {`+${fmtW(g.overflowW)} from the pack`}
        </text>
      )}
      {withheldLen > 0 && (
        <g className="pp-gauge-withheld-label">
          <text x={GAUGE_X} y={GAUGE_Y + GAUGE_H + 2.6} className="pp-watts">
            {`${fmtW(g.withheldW)} withheld`}
          </text>
          <text x={GAUGE_X} y={GAUGE_Y + GAUGE_H + 4.9} className="pp-sub">
            the EC won't budget
          </text>
          <text x={GAUGE_X} y={GAUGE_Y + GAUGE_H + 6.9} className="pp-sub">
            power it can't verify
          </text>
        </g>
      )}
    </g>
  );
}

// Failed wins over active: a part that is stopping the charge is drawn in the
// error colour with a dashed edge, whether or not it is also doing work.
function blockClass(on: boolean, bad: boolean): string {
  if (bad) return "pp-block region-failed";
  return on ? "pp-block pp-active" : "pp-block";
}

// A named block on the schematic. Lights up while its region id is in the
// current state's activeRegions.
function Block({
  id,
  active,
  failed,
  x,
  y,
  w,
  h,
  label,
  sub,
}: {
  id: string;
  active: Set<string>;
  failed?: Set<string>;
  x: number;
  y: number;
  w: number;
  h: number;
  label: string;
  sub?: string;
}) {
  const on = active.has(id);
  const bad = failed?.has(id) ?? false;
  return (
    <g className={blockClass(on, bad)}>
      <rect x={x} y={y} width={w} height={h} rx={0.8} />
      <text x={x + w / 2} y={y + h / 2 + (sub ? -0.4 : 0.7)} textAnchor="middle">
        {label}
      </text>
      {sub && (
        <text className="pp-sub" x={x + w / 2} y={y + h / 2 + 2.2} textAnchor="middle">
          {sub}
        </text>
      )}
    </g>
  );
}

function Fan({
  id,
  active,
  cx,
  cy,
  fanPct,
}: {
  id: string;
  active: Set<string>;
  cx: number;
  cy: number;
  fanPct: number;
}) {
  const on = active.has(id) || fanPct > 0;
  // Faster spin and stronger presence as fanPct rises.
  const dur = fanPct > 0 ? Math.max(0.5, 3 - 2.4 * (fanPct / 100)) : 0;
  const opacity = 0.35 + 0.65 * (fanPct / 100);
  return (
    <g className={on ? "pp-fan pp-fan-on" : "pp-fan"} opacity={opacity}>
      <circle cx={cx} cy={cy} r={3.6} className="pp-fan-ring" />
      <g
        className="pp-fan-blades"
        style={
          dur > 0
            ? { animationDuration: `${dur}s`, transformOrigin: `${cx}px ${cy}px` }
            : undefined
        }
      >
        {[0, 120, 240].map((a) => (
          <path
            key={a}
            d={`M ${cx} ${cy} l 2.6 -1 a 3 3 0 0 1 -2.6 2.4 z`}
            transform={`rotate(${a} ${cx} ${cy})`}
          />
        ))}
      </g>
      <text x={cx} y={cy + 6.4} textAnchor="middle" className="pp-fan-label">
        {Math.round(fanPct)}%
      </text>
    </g>
  );
}

// With `adapter` (and a trace that carries budgetW) the schematic draws the
// budget: the gauge, flows as wide as their watts, the squeezed charge flow
// and the identity. Without it the drawing is what it always was.
export function PowerPathView({
  state,
  adapter,
  machine = "Alienware m18",
}: {
  state: PowerState | null;
  adapter?: AdapterOption | null;
  // The machine the drawing is captioned and described as.
  machine?: string;
}) {
  const active = new Set(state?.activeRegions ?? []);
  const failed = new Set(state?.failedRegions ?? []);
  const acOn = (state?.acW ?? 0) > 0;
  const chargeOn = (state?.chargeW ?? 0) > 0;
  const hybridOn = (state?.batteryW ?? 0) > 0;
  const sysOn = (state?.systemW ?? 0) > 0;
  const batteryPct = state?.batteryPct ?? 0;
  const plugged = state !== null && state.phase !== "off";

  // System rail color: amber while the battery is supplementing, blue on AC.
  const sysColor = hybridOn ? "var(--flow-hybrid)" : "var(--flow-ac)";

  // The budget drawing needs the adapter and the engine's own budget fields.
  const budget = state && adapter && state.budgetW != null ? { state, adapter } : null;
  const wide = (watts: number | undefined) =>
    budget ? flowWidth(watts ?? 0) : undefined;
  const squeezed = budget ? squeeze(budget.state) : null;
  const r1 = (w: number) => Math.round(w * 10) / 10;

  return (
    <div className="pp-wrap">
      <svg
        viewBox="0 0 100 64"
        role="img"
        // The schematic is a fixed drawing with no selectable parts, so it is
        // one image whose name says what the current step has live.
        aria-label={`${machine} power path schematic. ${
          active.size ? `Live on this step: ${[...active].join(", ")}` : "Nothing is live on this step"
        }.${budget ? ` ${gaugeSentence(gaugeFill(budget.state, budget.adapter))}` : ""}`}
      >
        {budget && (
          <defs>
            <pattern
              id="pp-hatch"
              width={0.9}
              height={0.9}
              patternUnits="userSpaceOnUse"
              patternTransform="rotate(45)"
            >
              <path d="M 0 0 L 0 0.9" className="pp-hatch-line" />
            </pattern>
          </defs>
        )}
        {/* Wall outlet */}
        <g className="pp-block">
          <rect x={1} y={20.5} width={5} height={9} rx={0.8} />
          <circle cx={3.5} cy={23.5} r={0.6} fill="var(--wire)" stroke="none" />
          <circle cx={3.5} cy={26.5} r={0.6} fill="var(--wire)" stroke="none" />
          <text x={3.5} y={32.6} textAnchor="middle" className="pp-sub">
            AC mains
          </text>
        </g>

        {/* Adapter brick — lit as soon as it is producing DC. */}
        <g className={plugged ? "pp-block pp-active" : "pp-block"}>
          <rect x={9.5} y={20.5} width={14} height={9} rx={1} />
          <text x={16.5} y={24.2} textAnchor="middle">
            adapter
          </text>
          <text x={16.5} y={26.8} textAnchor="middle" className="pp-sub">
            19.5 VDC out
          </text>
          {/* LED ring on the plug — lit means the brick has DC output. */}
          <circle
            cx={22.2}
            cy={22.2}
            r={0.7}
            fill={plugged ? "var(--flow-ac)" : "var(--core-off)"}
            stroke="none"
          />
        </g>

        {/* Laptop outline */}
        <rect x={29} y={1.5} width={69.5} height={61} rx={1.5} className="pp-chassis" />
        <text x={31} y={60.4} className="pp-sub">
          {machine} (schematic, not to scale)
        </text>

        {/* Wall → adapter (always carrying when plugged) */}
        <Flow d="M 6 25 L 9.5 25" on={plugged} color="var(--flow-ac)" width={wide(state?.acW)} />

        {budget && <BudgetGauge state={budget.state} adapter={budget.adapter} />}

        {/* Adapter → DC-in, with live AC wattage */}
        <Flow d="M 23.5 25 L 31 25" on={acOn} color="var(--flow-ac)" width={wide(state?.acW)} />
        <text
          x={26.5}
          y={22.6}
          textAnchor="middle"
          className="pp-watts"
          fill={acOn ? "var(--flow-ac)" : "var(--txt-dim)"}
        >
          {fmtW(state?.acW ?? 0)}
        </text>

        {/* DC-in jack */}
        <Block id="dc-in" active={active} failed={failed} x={31} y={22} w={6} h={6} label="DC-in" />

        {/* DC-in → charger */}
        <Flow d="M 37 25 L 41 25" on={acOn} color="var(--flow-ac)" width={wide(state?.acW)} />

        {/* EC above the charger — it owns the handshake and the policy. */}
        <Block
          id="ec"
          active={active}
          x={41}
          y={7}
          w={12}
          h={8}
          label="EC"
          sub="embedded ctrl"
        />
        {/* EC ↔ charger control link (not a power flow) */}
        <path d="M 47 15 L 47 21" className="pp-ctrl" />

        {/* Charger / power-path IC */}
        <Block
          id="charger"
          active={active}
          x={41}
          y={21}
          w={12}
          h={8}
          label="charger"
          sub="power path"
        />

        {/* Charger → system rail (board) */}
        <Flow
          d="M 53 25 L 58 25 L 58 14 L 60.5 14"
          on={sysOn}
          color={sysColor}
          width={wide(state?.systemW)}
        />
        {/* A watt-wide rail is too wide to sit under the label: keep it left. */}
        <text
          x={budget ? 56.4 : 56}
          y={19.4}
          textAnchor={budget ? "end" : "middle"}
          className="pp-watts"
          fill={sysOn ? sysColor : "var(--txt-dim)"}
        >
          {fmtW(state?.systemW ?? 0)}
        </text>

        {/* Charger → battery (charging, down) */}
        <Flow
          d="M 44.5 29 L 44.5 43"
          on={chargeOn}
          color="var(--flow-charge)"
          width={wide(state?.chargeW)}
          ghost={squeezed ? flowWidth(squeezed.ghostW) : undefined}
        />
        {/* Battery → charger (hybrid supplement, up) */}
        <Flow
          d="M 50 43 L 50 29"
          on={hybridOn}
          color="var(--flow-hybrid)"
          reverse
          width={wide(state?.batteryW)}
        />
        {squeezed && (
          <g className="pp-squeeze">
            <text x={41.5} y={39.3} textAnchor="end" className="pp-sub">
              {`of ${fmtW(squeezed.ghostW)}`}
            </text>
            <text x={41.5} y={41.3} textAnchor="end" className="pp-sub">
              {`limit: ${squeezed.reason}`}
            </text>
          </g>
        )}
        {/* The identity the widths show at the jack, written once. */}
        {budget && (
          <g className="pp-identity">
            <text x={30.5} y={3.9} className="pp-sub">
              adapter = system + charge − pack
            </text>
            <text x={30.5} y={5.9} className="pp-sub">
              {`${r1(budget.state.acW)} = ${r1(budget.state.systemW)} + ${r1(
                budget.state.chargeW,
              )} − ${r1(budget.state.batteryW)} W`}
            </text>
          </g>
        )}
        <text
          x={41.5}
          y={37}
          textAnchor="end"
          className="pp-watts"
          fill={chargeOn ? "var(--flow-charge)" : "var(--txt-dim)"}
        >
          {chargeOn ? `+${fmtW(state?.chargeW ?? 0)}` : "0 W"}
        </text>
        <text
          x={53}
          y={37}
          className="pp-watts"
          fill={hybridOn ? "var(--flow-hybrid)" : "var(--txt-dim)"}
        >
          {hybridOn ? `−${fmtW(state?.batteryW ?? 0)}` : "0 W"}
        </text>

        {/* Hybrid countdown, beside the battery bar */}
        {state?.hybrid && state.minutesToFloor != null && (
          <g className="pp-countdown">
            <text x={70} y={50.5} className="pp-watts" fill="var(--flow-hybrid)">
              {state.minutesToFloor === 0
                ? "at 20% floor"
                : `${shortDuration(state.minutesToFloor)} to 20%`}
            </text>
            <text x={70} y={54} className="pp-watts" fill="var(--flow-hybrid)">
              {`${Math.round(state.drainPctPerHour ?? 0)}% an hour`}
            </text>
          </g>
        )}

        {/* Battery pack with fill bar */}
        <g className={blockClass(active.has("battery"), failed.has("battery"))}>
          <rect x={35} y={43} width={33} height={13} rx={1} />
          <rect x={36.5} y={49} width={30} height={5} rx={0.6} className="pp-batt-well" />
          <rect
            x={36.5}
            y={49}
            width={Math.max(0, Math.min(30, (batteryPct / 100) * 30))}
            height={5}
            rx={0.6}
            className={
              chargeOn ? "pp-batt-fill pp-batt-charging" : "pp-batt-fill"
            }
            style={{
              fill: hybridOn
                ? "var(--flow-hybrid)"
                : batteryPct < 20
                  ? "var(--core-hot)"
                  : "var(--flow-charge)",
            }}
          />
          <text x={38} y={46.8} className="pp-batt-label">
            battery · {Math.round(batteryPct)}%
          </text>
          <text x={66.5} y={46.8} textAnchor="end" className="pp-sub">
            {state?.packTempC !== undefined ? `${state.packTempC} °C · ` : ""}
            {state?.chargeStage ?? "idle"}
          </text>
        </g>

        {/* Board with CPU / heat pipes / GPU / memory / fans */}
        <g className={active.has("board") ? "pp-block pp-active" : "pp-block"}>
          <rect x={60.5} y={3.5} width={36.5} height={38} rx={1} className="pp-board" />
        </g>
        <Block id="cpu" active={active} x={63} y={7} w={12} h={11} label="CPU" sub={fmtW(state?.cpuW ?? 0)} />
        <Block id="heatpipes" active={active} x={75} y={10.5} w={7} h={4} label="pipes" />
        <Block id="gpu" active={active} x={82} y={7} w={13} h={11} label="GPU" sub={fmtW(state?.gpuW ?? 0)} />
        <Block id="vram" active={active} x={82} y={19.5} w={13} h={4} label="VRAM" />
        <Block id="dimm" active={active} x={63} y={19.5} w={12} h={4} label="DDR5" />
        <Block id="ssd" active={active} x={70} y={31} w={9} h={5.5} label="SSD" />
        <Fan id="fan-left" active={active} cx={66} cy={31.5} fanPct={state?.fanPct ?? 0} />
        <Fan id="fan-right" active={active} cx={90} cy={31.5} fanPct={state?.fanPct ?? 0} />
      </svg>

      {/* Stage caption: what this step of the trace is doing. */}
      {state && (
        <div className="pp-desc">
          <strong>{state.label}.</strong> {state.description}
        </div>
      )}
    </div>
  );
}

// The layers PowerMapView draws over the map when a page passes them: the
// load split, the "alone for" dial, the bay thermometers and the delivery
// strip. SVG only; the arithmetic is in ../powerGlyphs.ts.
import { kindStyles } from "@twinsim/twin-ui";
import {
  LEDGER_SCALE_WH,
  aloneSweep,
  aloneText,
  splitSegments,
  watts,
  type LoadStep,
  type PackShare,
} from "../powerGlyphs";

const STYLE = kindStyles(["battery", "cpu", "display", "radio"] as const);

/** The split bar's full 26 W width, in the map's units. */
const BAR_W = 82;

export function LoadSplitBar({ x, y, load }: { x: number; y: number; load: LoadStep }) {
  const segments = splitSegments(load);
  const end = x + BAR_W * segments.reduce((n, s) => n + s.width, 0);
  return (
    <g className="load-split" pointerEvents="none">
      {segments.map((s) => {
        const w = BAR_W * s.width;
        const full = `${s.name} ${watts(s.watts)}`;
        // About 0.85 map units a character at this size.
        const fits = (t: string) => w >= t.length * 0.85;
        const text = fits(full) ? full : fits(watts(s.watts)) ? watts(s.watts) : "";
        return (
          <g key={s.kind}>
            <rect
              x={x + BAR_W * s.start}
              y={y}
              width={w}
              height={2.4}
              fill={STYLE[s.kind].fill}
              stroke={STYLE[s.kind].stroke}
              strokeWidth={0.2}
            />
            {text && (
              <text x={x + BAR_W * s.start + w / 2} y={y + 1.75} textAnchor="middle" fill={STYLE[s.kind].text} fontSize={1.5}>
                {text}
              </text>
            )}
          </g>
        );
      })}
      <text x={end + 1.2} y={y + 1.85} fill="#e6edf7" fontSize={1.7}>
        {watts(load.systemWatts)}
      </text>
    </g>
  );
}

/** How long the feeding pack would last alone, as a sweep of an 8-hour turn. */
export function AloneDial({ x, y, hours, otherOpen }: { x: number; y: number; hours: number; otherOpen: boolean }) {
  const r = 2.8;
  const sweep = aloneSweep(hours);
  const a = 2 * Math.PI * sweep;
  const path = `M ${x} ${y - r} A ${r} ${r} 0 ${sweep > 0.5 ? 1 : 0} 1 ${x + r * Math.sin(a)} ${y - r * Math.cos(a)}`;
  return (
    <g className="alone-dial" pointerEvents="none">
      {otherOpen && <circle cx={x} cy={y} r={r + 0.9} fill="none" stroke="var(--accent)" strokeWidth={0.45} />}
      <circle cx={x} cy={y} r={r} fill="#0d1420" stroke="#34465e" strokeWidth={0.8} />
      {sweep >= 1 ? (
        <circle cx={x} cy={y} r={r} fill="none" stroke="#e6edf7" strokeWidth={0.8} />
      ) : (
        <path d={path} fill="none" stroke="#e6edf7" strokeWidth={0.8} />
      )}
      <text x={x + r + 1.8} y={y + 0.6} fill="#e6edf7" fontSize={1.6}>
        {aloneText(hours)}
      </text>
    </g>
  );
}

const T_MIN = -30;
const T_MAX = 35;

export interface BayTemp {
  tempC: number;
  availW: number;
}

/** A pack's temperature, with the boot threshold as a line across the tube. */
export function Thermometer({ right, y, temp, bootC }: { right: number; y: number; temp: BayTemp; bootC: number }) {
  const h = 10;
  const level = (t: number) => h * Math.max(0, Math.min(1, (t - T_MIN) / (T_MAX - T_MIN)));
  const x = right - 2.6;
  return (
    <g className="bay-temp" pointerEvents="none">
      <rect x={x} y={y} width={1.3} height={h} rx={0.6} fill="#0d1420" stroke="#8494aa" strokeWidth={0.2} />
      <rect x={x} y={y + h - level(temp.tempC)} width={1.3} height={level(temp.tempC)} rx={0.4} fill="#7fb4ff" />
      <line x1={x - 0.9} x2={x + 2.2} y1={y + h - level(bootC)} y2={y + h - level(bootC)} stroke="#e6edf7" strokeWidth={0.35} />
      <text x={x - 1.4} y={y + 3} textAnchor="end" fill="#e6edf7" fontSize={1.6}>
        {temp.tempC.toFixed(1)} °C
      </text>
      <text x={x - 1.4} y={y + 5.6} textAnchor="end" fill="#e6edf7" fontSize={1.6}>
        {Math.round(temp.availW)} W max
      </text>
    </g>
  );
}

export interface LedgerStrip {
  shares: PackShare[];
  installedWh: number;
  /** Said once the bar passes the tick. */
  note: string;
}

export const STRIP_HEIGHT = 11;

export function DeliveryStrip({ x, y, width, strip }: { x: number; y: number; width: number; strip: LedgerStrip }) {
  const unit = width / LEDGER_SCALE_WH;
  const total = strip.shares.reduce((n, s) => n + s.wh, 0);
  let at = 0;
  const tick = x + unit * strip.installedWh;
  return (
    <g className="delivery-strip" pointerEvents="none">
      <text x={x} y={y + 1.8} fill="#e6edf7" fontSize={1.7}>
        Delivered {total.toFixed(1)} Wh, by pack (watts illustrative){strip.note ? ` · ${strip.note}` : ""}
      </text>
      <rect x={x} y={y + 3} width={width} height={3.2} fill="#0d1420" stroke="#34465e" strokeWidth={0.2} />
      {strip.shares.map((s) => {
        const left = x + unit * at;
        at += s.wh;
        const w = unit * s.wh;
        return (
          <g key={s.pack}>
            <rect x={left} y={y + 3} width={w} height={3.2} fill={STYLE.battery.fill} stroke={STYLE.battery.text} strokeWidth={0.25} />
            {w >= 9 && (
              <text x={left + w / 2} y={y + 5.2} textAnchor="middle" fill={STYLE.battery.text} fontSize={1.5}>
                {s.pack} · {s.wh.toFixed(1)}
              </text>
            )}
          </g>
        );
      })}
      <line x1={tick} x2={tick} y1={y + 2.4} y2={y + 7} stroke="#e6edf7" strokeWidth={0.45} />
      <text x={tick} y={y + 9.2} textAnchor="middle" fill="#8494aa" fontSize={1.6}>
        installed at start, {strip.installedWh} Wh
      </text>
    </g>
  );
}

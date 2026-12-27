import "../charts/vizpalette.css";
import "./herocounter.css";
import {
  formatValue,
  heroAccessibleName,
  heroCountersFromTrace,
  isExpected,
  sparkGeometry,
} from "./heroLogic";
import type { HeroCounterData, HeroCounterSpec } from "./heroLogic";

const W = 120;
const H = 26;

function Sparkline({ data }: { data: HeroCounterData }) {
  const cf = data.counterfactual?.history;
  if (data.history.length < 2) return null;
  const geo = sparkGeometry(cf ? [data.history, cf] : [data.history], data.expected, W, H);
  const at = data.cursor ?? data.history.length - 1;
  return (
    <svg className="tw-hc-spark" viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" aria-hidden="true">
      <line className="tw-hc-baseline" x1={0} x2={W} y1={geo.baselineY} y2={geo.baselineY} />
      {cf && <path className="tw-hc-line cf" d={geo.paths[1]} />}
      <path className="tw-hc-line" d={geo.paths[0]} />
      <line className="tw-hc-cursor" x1={geo.x(at)} x2={geo.x(at)} y1={0} y2={H} />
    </svg>
  );
}

/** A circle with a tick when the value is the expected one; a triangle with a bar when it is not. */
function Glyph({ ok }: { ok: boolean }) {
  return ok ? (
    <svg className="tw-hc-glyph" viewBox="0 0 20 20" aria-hidden="true">
      <circle cx="10" cy="10" r="8" />
      <path d="M6 10.5l2.8 2.8L14.2 7.5" />
    </svg>
  ) : (
    <svg className="tw-hc-glyph" viewBox="0 0 20 20" aria-hidden="true">
      <path d="M10 2.5l8 15H2z" />
      <path d="M10 8v4.5M10 14.8v.4" />
    </svg>
  );
}

/**
 * The counter a twin exists to show.
 *
 * Props are data. The value is read against `expected`: when they differ the
 * tile changes shape as well as colour (the glyph turns from a circle to a
 * triangle, the edge thickens, and the expected value is printed), so the
 * state reads without colour vision. The sparkline is the value over the
 * whole trace with the current step marked; a counterfactual with its own
 * history is drawn dashed on the same scale.
 */
export function HeroCounter(props: HeroCounterData) {
  const ok = isExpected(props.value, props.expected);
  const expected = formatValue(props.expected, props.unit);
  return (
    <div
      className={ok ? "tw-viz tw-hero-counter is-expected" : "tw-viz tw-hero-counter is-off"}
      role="group"
      aria-label={heroAccessibleName(props)}
      data-state={ok ? "expected" : "off"}
    >
      <div className="tw-hc-label">{props.label}</div>
      <div className="tw-hc-main">
        <Glyph ok={ok} />
        <span className="tw-hc-value">{formatValue(props.value, props.unit)}</span>
        {!ok && <span className="tw-hc-expected">expected {expected}</span>}
      </div>
      {props.counterfactual && (
        <div className="tw-hc-cf">
          <span className="tw-hc-cf-key" aria-hidden="true" />
          <span>{props.counterfactual.label}</span>
          <span className="tw-hc-cf-value">{formatValue(props.counterfactual.value, props.unit)}</span>
        </div>
      )}
      <Sparkline data={props} />
      <div className="tw-hc-meaning">
        {ok ? `Anything but ${expected} would mean ${props.meaning}.` : `This means ${props.meaning}.`}
      </div>
    </div>
  );
}

/** A short row of hero counters: one, two or three lay out side by side and wrap when narrow. */
export function HeroCounterRow({ counters }: { counters: readonly HeroCounterData[] }) {
  if (counters.length === 0) return null;
  return (
    <div className="tw-hero-row" data-count={counters.length}>
      {counters.map((c) => (
        <HeroCounter key={c.label} {...c} />
      ))}
    </div>
  );
}

/** The row, read straight off a trace by the backend's declaration (`viz.heroCounters`). */
export function TraceHeroCounters({
  specs,
  trace,
  cursor,
}: {
  specs: readonly HeroCounterSpec[] | null | undefined;
  trace: readonly object[];
  cursor: number;
}) {
  return <HeroCounterRow counters={heroCountersFromTrace(specs, trace, cursor)} />;
}

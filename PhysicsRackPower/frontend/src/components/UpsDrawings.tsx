import { useId } from "react";
import { PACK_FULL_UNITS, niceMax, packGeometry } from "../upsGlyph";
import type { Countdown } from "../upsGlyph";

// DCI-095: the battery truth gap, drawn. The pack glyph makes the fade a
// size; the countdown makes the front panel's fast clock a slope. Geometry
// is in upsGlyph.ts (tested under node); this file only places it. Both
// drawings stay dark, like the rack elevation and the phasor rose.

const BG = "#0d1420";
const FRAME = "#1f2935";
const LABEL = "#9fb0c3";
const GUIDE = "#5d6f83";
const TRUE_BLOCK = "#1b2634";
export const CHARGE_COLOR = "#4caf7d"; // charge left, and the honest clock
export const PANEL_COLOR = "#e8c33d"; // what the front panel believes
const MONO = "ui-monospace, monospace";

const wh = (x: number) => `${Math.round(x).toLocaleString("en-US")} Wh`;

export function PackGlyph({
  nameplateWh,
  capacityFraction,
  chargePct,
  whRemaining,
  selfTested,
}: {
  nameplateWh: number;
  capacityFraction: number;
  chargePct: number;
  whRemaining: number;
  selfTested: boolean;
}) {
  const uid = useId();
  const titleId = `${uid}-t`;
  const hatchId = `${uid}-h`;
  const W = 260;
  const H = 40;
  const X0 = 10;
  const Y0 = 8;
  const BODY_H = 24;
  const PX = 2.3; // px per unit: the largest pack is 230 px of the 260
  const g = packGeometry(nameplateWh, capacityFraction, chargePct, selfTested);
  const outline = g.outlineW * PX;
  const trueW = g.trueW * PX;
  const fill = g.fillW * PX;
  const band = outline - trueW;
  const trueWh = nameplateWh * capacityFraction;
  const gapWh = nameplateWh - trueWh;
  const title =
    `Battery pack: nameplate ${wh(nameplateWh)}, true capacity ${wh(trueWh)}, ` +
    `${wh(whRemaining)} left (${chargePct.toFixed(1)}% of true capacity). ` +
    (selfTested
      ? `A self-test measured the ${wh(gapWh)} that is gone.`
      : `The front panel still counts ${wh(gapWh)} that is not there.`);

  return (
    <div className="ups-pack-wrap">
      <svg
        className="ups-pack"
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-labelledby={titleId}
        data-nameplate-wh={nameplateWh}
        data-true-wh={Math.round(trueWh)}
        data-charge-pct={chargePct.toFixed(1)}
      >
        <title id={titleId}>{title}</title>
        <defs>
          <pattern
            id={hatchId} width={5} height={5}
            patternUnits="userSpaceOnUse" patternTransform="rotate(45)"
          >
            <rect width={5} height={5} fill={BG} />
            <rect width={2} height={5} fill={PANEL_COLOR} />
          </pattern>
        </defs>
        <rect x={0} y={0} width={W} height={H} rx={4} fill={BG} stroke={FRAME} />
        {/* What a pack of the largest tier would span, for scale. */}
        <rect
          x={X0} y={Y0} width={PACK_FULL_UNITS * PX} height={BODY_H}
          fill="none" stroke={FRAME} strokeDasharray="2 3"
        />
        {band > 0.5 && (
          <rect
            className={selfTested ? "pack-band pack-band-measured" : "pack-band pack-band-hatched"}
            x={X0 + trueW} y={Y0} width={band} height={BODY_H}
            fill={selfTested ? BG : `url(#${hatchId})`}
          />
        )}
        <rect
          className="pack-true"
          x={X0} y={Y0} width={trueW} height={BODY_H}
          fill={TRUE_BLOCK}
        />
        <rect
          className="pack-fill"
          x={X0} y={Y0} width={fill} height={BODY_H}
          fill={CHARGE_COLOR}
        />
        {/* The nameplate outline, with its terminal. */}
        <rect
          className="pack-outline"
          x={X0} y={Y0} width={outline} height={BODY_H}
          fill="none" stroke={LABEL} strokeWidth={1.2}
        />
        <rect x={X0 + outline} y={Y0 + 8} width={3} height={8} fill={LABEL} />
        {/* The edge of the true block: where "full" really is. */}
        <rect
          className="pack-true-edge"
          x={X0 + trueW - 0.6} y={Y0 - 3} width={1.2} height={BODY_H + 6}
          fill={selfTested ? CHARGE_COLOR : LABEL}
        />
      </svg>
      <div className="mini ups-pack-caption">
        <span className="tw-swatch" style={{ ["--tw-swatch" as string]: LABEL }}>
          nameplate {wh(nameplateWh)}
        </span>
        <span className="tw-swatch" style={{ ["--tw-swatch" as string]: TRUE_BLOCK }}>
          true {wh(trueWh)}
        </span>
        <span className="tw-swatch" style={{ ["--tw-swatch" as string]: CHARGE_COLOR }}>
          left {wh(whRemaining)}
        </span>
        {band > 0.5 && (
          <span
            className="tw-swatch ups-pack-band-label"
            style={{ ["--tw-swatch" as string]: selfTested ? BG : PANEL_COLOR }}
          >
            {selfTested
              ? `measured: ${wh(gapWh)} gone`
              : `believed, not there: ${wh(gapWh)}`}
          </span>
        )}
      </div>
    </div>
  );
}

export function CountdownChart({ c }: { c: Countdown }) {
  const titleId = `${useId()}-t`;
  const W = 260;
  const H = 150;
  const PX0 = 30; // plot origin (left)
  const PY0 = 8; // plot top
  const S = 120; // the plot is square: one scale for both axes
  const M = niceMax(c.axisMax);
  const sx = (min: number) => PX0 + (Math.min(Math.max(min, 0), M) / M) * S;
  const sy = (min: number) => PY0 + S - (Math.min(Math.max(min, 0), M) / M) * S;
  const path = (pts: [number, number][]) =>
    pts.map(([x, y], i) => `${i === 0 ? "M" : "L"}${sx(x).toFixed(1)},${sy(y).toFixed(1)}`).join(" ");
  const shown = c.dot
    ? { predicted: c.dot.predicted, actual: c.dot.actual }
    : c.ticks;
  const p0 = c.predicted[0]?.[1] ?? 0;
  const LX = PX0 + S + 10; // legend column
  const min1 = (v: number) => `${v.toFixed(1)} min`;

  const title = !c.started
    ? shown
      ? `No outage yet. On battery the front panel would predict ${min1(shown.predicted)} and the pack would deliver ${min1(shown.actual)}.`
      : "No outage yet."
    : `Minutes left against minutes into the outage. The front panel started at ${min1(p0)}, the pack at ${min1(c.actual[0]?.[1] ?? 0)}` +
      (c.dark !== null ? `; both reach zero ${min1(c.dark)} in, when the rack goes dark.` : ".") +
      (c.dot ? ` At the cursor, ${min1(c.dot.x)} in: panel ${min1(c.dot.predicted)}, actual ${min1(c.dot.actual)}.` : "");

  return (
    <svg
      className="ups-countdown"
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-labelledby={titleId}
      data-started={c.started ? "yes" : "no"}
    >
      <title id={titleId}>{title}</title>
      <rect x={0} y={0} width={W} height={H} rx={4} fill={BG} stroke={FRAME} />
      {/* Axes: minutes into the outage across, minutes left up. */}
      <rect x={PX0} y={PY0} width={S} height={S} fill="none" stroke={FRAME} />
      <rect x={PX0 - 0.5} y={PY0} width={1} height={S} fill={GUIDE} />
      <rect x={PX0} y={PY0 + S - 0.5} width={S} height={1} fill={GUIDE} />
      {[0, M / 2, M].map((v) => (
        <g key={v}>
          <text x={PX0 - 4} y={sy(v) + 3} fontSize={8} textAnchor="end" fill={LABEL} fontFamily={MONO}>
            {Number.isInteger(v) ? v : v.toFixed(1)}
          </text>
          {v > 0 && (
            <text x={sx(v)} y={PY0 + S + 10} fontSize={8} textAnchor="middle" fill={LABEL} fontFamily={MONO}>
              {Number.isInteger(v) ? v : v.toFixed(1)}
            </text>
          )}
        </g>
      ))}
      <text x={PX0 + S / 2} y={H - 3} fontSize={8} textAnchor="middle" fill={LABEL} fontFamily={MONO}>
        min into outage
      </text>

      {c.started ? (
        <>
          {/* What the panel's clock would do if it ran true. */}
          <path
            className="countdown-guide"
            d={`M${sx(0)},${sy(p0)} L${sx(p0)},${sy(0)}`}
            fill="none" stroke={GUIDE} strokeWidth={1} strokeDasharray="3 3"
          />
          <path className="countdown-line countdown-predicted" d={path(c.predicted)} fill="none" stroke={PANEL_COLOR} strokeWidth={1.6} />
          <path className="countdown-line countdown-actual" d={path(c.actual)} fill="none" stroke={CHARGE_COLOR} strokeWidth={1.6} />
          {c.dark !== null && (
            <rect className="countdown-dark" x={sx(c.dark) - 1} y={PY0 + S - 6} width={2} height={12} fill="var(--alarm)" />
          )}
          {c.dot && (
            <>
              <circle className="countdown-dot countdown-dot-predicted" cx={sx(c.dot.x)} cy={sy(c.dot.predicted)} r={3.2} fill={PANEL_COLOR} stroke={BG} />
              <circle className="countdown-dot countdown-dot-actual" cx={sx(c.dot.x)} cy={sy(c.dot.actual)} r={3.2} fill={CHARGE_COLOR} stroke={BG} />
            </>
          )}
        </>
      ) : (
        c.ticks && (
          <>
            <rect className="countdown-tick countdown-tick-predicted" x={PX0 - 3} y={sy(c.ticks.predicted) - 1} width={14} height={2} fill={PANEL_COLOR} />
            <rect className="countdown-tick countdown-tick-actual" x={PX0 - 3} y={sy(c.ticks.actual) - 1} width={14} height={2} fill={CHARGE_COLOR} />
          </>
        )
      )}

      {/* Legend, beside the plot. */}
      <text x={LX} y={PY0 + 8} fontSize={8} fill={LABEL} fontFamily={MONO}>min left</text>
      <rect x={LX} y={PY0 + 19} width={10} height={2} fill={PANEL_COLOR} />
      <text x={LX + 14} y={PY0 + 23} fontSize={8} fill={PANEL_COLOR} fontFamily={MONO}>front panel</text>
      <text x={LX + 14} y={PY0 + 34} fontSize={10} fill={PANEL_COLOR} fontFamily={MONO}>
        {shown ? shown.predicted.toFixed(1) : "0.0"}
      </text>
      <rect x={LX} y={PY0 + 47} width={10} height={2} fill={CHARGE_COLOR} />
      <text x={LX + 14} y={PY0 + 51} fontSize={8} fill={CHARGE_COLOR} fontFamily={MONO}>actual</text>
      <text x={LX + 14} y={PY0 + 62} fontSize={10} fill={CHARGE_COLOR} fontFamily={MONO}>
        {shown ? shown.actual.toFixed(1) : "0.0"}
      </text>
      {c.started && (
        <>
          <path d={`M${LX},${PY0 + 76} h10`} stroke={GUIDE} strokeWidth={1} strokeDasharray="3 3" />
          <text x={LX + 14} y={PY0 + 79} fontSize={8} fill={LABEL} fontFamily={MONO}>1 min per min</text>
        </>
      )}
      {c.started && c.dark !== null && (
        <>
          <rect x={LX + 4} y={PY0 + 89} width={2} height={10} fill="var(--alarm)" />
          <text x={LX + 14} y={PY0 + 97} fontSize={8} fill={LABEL} fontFamily={MONO}>
            dark at {c.dark.toFixed(1)}
          </text>
        </>
      )}
    </svg>
  );
}

import { useState } from "react";
import {
  CHART,
  boundBy,
  formatIntensity,
  intensityOf,
  ridge,
  roofGflops,
  roofPath,
  socketRatio,
  xAt,
  yAt,
} from "../rooflineMath";
import type { Roofline } from "../types";

const X_TICKS = [0.01, 0.1, 1, 10, 100];
const Y_TICKS = [1, 10, 100, 1000, 10000];

// Two rooflines on log-log axes and the dashed MRDIMM counterfactual. The
// sliders are what-ifs on this page only; the trace does not read them.
export function RooflineChart({ roofline }: { roofline: Roofline }) {
  const byId = Object.fromEntries(roofline.roofs.map((r) => [r.id, r]));
  const r770 = byId["r770"];
  const ap = byId["r770ap"];
  const mrdimm = byId["mrdimm"];

  const triad = roofline.triadFlopPerByte;
  const [exponent, setExponent] = useState(() => Math.round(Math.log10(triad) * 100) / 100);
  const [clock, setClock] = useState<number | null>(null);
  if (!r770 || !ap || !mrdimm) return null;

  const r770Clock = clock ?? r770.clockGhz;
  const equalClocks = Math.abs(r770Clock - ap.clockGhz) < 1e-9;
  const intensity = intensityOf(exponent);
  const ratio = socketRatio(ap, r770, intensity, r770Clock);
  const apRidge = ridge(ap);
  const r770Ridge = ridge(r770, r770Clock);
  const mrRidge = ridge(mrdimm);
  const mrLabelAt = 0.2;

  return (
    <div className="an-card uc-build roofline">
      <h3>{roofline.title}</h3>
      <p className="roofline-text">{roofline.text}</p>

      <svg
        viewBox={`0 0 ${CHART.width} ${CHART.height}`}
        role="img"
        aria-label={
          `Roofline of one socket, both axes logarithmic. Ridge at ${r770Ridge.toFixed(2)} FLOP per byte ` +
          `on the R770, ${apRidge.toFixed(2)} on the R770AP, ${mrRidge.toFixed(2)} with MRDIMM, which Dell does not sell.`
        }
      >
        <rect className="rl-bg" x={0} y={0} width={CHART.width} height={CHART.height} rx={4} />
        {Y_TICKS.map((g) => (
          <g key={g}>
            <path className="rl-grid" d={`M ${CHART.left} ${yAt(g)} H ${CHART.right}`} />
            <text className="rl-tick" x={CHART.left - 8} y={yAt(g) + 4} textAnchor="end">
              {g.toLocaleString("en-US")}
            </text>
          </g>
        ))}
        {X_TICKS.map((i) => (
          <text key={i} className="rl-tick" x={xAt(i)} y={CHART.bottom + 18} textAnchor="middle">
            {i}
          </text>
        ))}
        <text className="rl-tick" x={(CHART.left + CHART.right) / 2} y={CHART.height - 12} textAnchor="middle">
          arithmetic intensity, FLOP per byte
        </text>
        <text
          className="rl-tick"
          transform={`translate(18 ${(CHART.top + CHART.bottom) / 2}) rotate(-90)`}
          textAnchor="middle"
        >
          GFLOP/s, one socket
        </text>
        <text className="rl-estimate" x={CHART.left + 10} y={CHART.top + 20}>
          {`Estimates: clock ${ap.clockGhz.toFixed(1)} GHz (AP), ${r770Clock.toFixed(1)} GHz (R770);`}
        </text>
        <text className="rl-estimate" x={CHART.left + 10} y={CHART.top + 38}>
          {`${Math.round(roofline.eta * 100)}% of peak bandwidth sustained`}
        </text>

        <path className="rl-roof rl-mrdimm" d={roofPath(mrdimm)} />
        <path className="rl-roof rl-r770" d={roofPath(r770, r770Clock)} />
        <path className="rl-roof rl-ap" d={roofPath(ap)} />

        <path className="rl-ridge rl-mrdimm" d={`M ${xAt(mrRidge)} ${yAt(roofGflops(mrdimm, mrRidge))} V ${CHART.bottom}`} />
        <path className="rl-ridge rl-r770" d={`M ${xAt(r770Ridge)} ${yAt(roofGflops(r770, r770Ridge, r770Clock))} V ${CHART.bottom}`} />
        <path className="rl-ridge rl-ap" d={`M ${xAt(apRidge)} ${yAt(roofGflops(ap, apRidge))} V ${CHART.bottom}`} />
        <text className="rl-label" x={xAt(mrRidge) - 6} y={CHART.bottom - 10} textAnchor="end">
          {`MRDIMM ridge ${mrRidge.toFixed(2)}`}
        </text>
        <text className="rl-label" x={xAt(Math.max(apRidge, r770Ridge)) + 8} y={CHART.bottom - 28}>
          {`AP ridge ${apRidge.toFixed(2)}`}
        </text>
        <text className="rl-label" x={xAt(Math.max(apRidge, r770Ridge)) + 8} y={CHART.bottom - 10}>
          {`R770 ridge ${r770Ridge.toFixed(2)}`}
        </text>

        <text className="rl-label" x={CHART.right - 4} y={yAt(roofGflops(ap, CHART.maxI)) - 8} textAnchor="end">
          {ap.label}
        </text>
        <text
          className="rl-label"
          x={CHART.right - 4}
          // Always below, so it stays clear of the AP's label when a what-if
          // clock brings the two flats together.
          y={yAt(roofGflops(r770, CHART.maxI, r770Clock)) + 18}
          textAnchor="end"
        >
          {r770.label}
        </text>
        <text className="rl-label" x={xAt(mrLabelAt) - 8} y={yAt(roofGflops(mrdimm, mrLabelAt)) - 8} textAnchor="end">
          dashed: MRDIMM 8800, not sold by Dell
        </text>

        <circle className="rl-dot rl-r770" cx={xAt(triad)} cy={yAt(roofGflops(r770, triad, r770Clock))} r={4} />
        <circle className="rl-dot rl-ap" cx={xAt(triad)} cy={yAt(roofGflops(ap, triad))} r={4} />
        <text className="rl-label" x={xAt(triad) + 10} y={yAt(roofGflops(r770, triad, r770Clock)) + 20}>
          {`triad, ${triad.toFixed(3)} FLOP/byte`}
        </text>

        <path className="rl-cursor" d={`M ${xAt(intensity)} ${CHART.top + 48} V ${CHART.bottom}`} />
        <circle className="rl-ring" cx={xAt(intensity)} cy={yAt(roofGflops(r770, intensity, r770Clock))} r={6} />
        <circle className="rl-ring" cx={xAt(intensity)} cy={yAt(roofGflops(ap, intensity))} r={6} />
      </svg>

      <div className="roofline-controls">
        <label className="field">
          <span>Arithmetic intensity: {formatIntensity(intensity)} FLOP/byte</span>
          <input
            className="roofline-intensity"
            type="range"
            min={-2}
            max={2}
            step={0.01}
            value={exponent}
            onChange={(e) => setExponent(Number(e.target.value))}
          />
        </label>
        <label className="field">
          <span>R770 all-core clock: {r770Clock.toFixed(1)} GHz</span>
          <input
            className="roofline-clock"
            type="range"
            min={1.5}
            max={3}
            step={0.1}
            value={r770Clock}
            onChange={(e) => setClock(Number(e.target.value))}
          />
        </label>
      </div>

      <p className="roofline-readout" aria-live="polite">
        <strong>AP socket / R770 socket = {ratio.toFixed(2)}</strong>{" "}
        {equalClocks
          ? "at equal all-core clocks"
          : `with the R770 at ${r770Clock.toFixed(1)} GHz and the AP at ${ap.clockGhz.toFixed(1)} GHz, a what-if`}
        ; {boundBy(ap, r770, intensity, r770Clock)}.
      </p>
      <p className="mini">{roofline.estimateNote}</p>
    </div>
  );
}

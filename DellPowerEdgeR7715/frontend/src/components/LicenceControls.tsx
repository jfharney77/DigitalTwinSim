import type { Assumptions } from "../types";
import { LICENCE_MAX, SLIDER_STEPS, licenceToSlider, sliderToLicence, usd } from "../licenceCurve";

// The reader's own licence and assumptions. The slider is the chart's
// keyboard control: arrow keys move the licence along the same scale.
export function LicenceControls({
  licence,
  assumptions,
  onLicence,
  onAssumptions,
}: {
  licence: number;
  assumptions: Assumptions;
  onLicence: (licence: number) => void;
  onAssumptions: (a: Assumptions) => void;
}) {
  const a = assumptions;
  return (
    <div className="an-panel order-panel licence-controls">
      <h2>Your licence</h2>
      <label className="field">
        Licence: {usd(licence).replace(/\.00$/, "")} per core per year
        <input
          type="range"
          aria-label="Licence in dollars per core per year"
          aria-valuetext={`${usd(licence).replace(/\.00$/, "")} per core per year`}
          min={0}
          max={SLIDER_STEPS}
          value={licenceToSlider(licence)}
          onChange={(e) => onLicence(sliderToLicence(Number(e.target.value)))}
        />
      </label>
      <label className="field">
        Or type it
        <input
          type="number"
          aria-label="Licence, typed"
          min={0}
          max={LICENCE_MAX}
          step={10}
          value={licence}
          onChange={(e) => onLicence(Math.min(LICENCE_MAX, Math.max(0, Number(e.target.value) || 0)))}
        />
      </label>
      <label className="field">
        Years the hardware is spread over
        <select
          aria-label="Years the hardware is spread over"
          value={a.years}
          onChange={(e) => onAssumptions({ ...a, years: Number(e.target.value) })}
        >
          {[1, 2, 3, 4, 5, 6, 7].map((y) => (
            <option key={y} value={y}>
              {y}
            </option>
          ))}
        </select>
      </label>
      <label className="field">
        Electricity, dollars per kWh (0 leaves energy out)
        <select
          aria-label="Electricity price"
          value={a.energyUsdPerKwh}
          onChange={(e) => onAssumptions({ ...a, energyUsdPerKwh: Number(e.target.value) })}
        >
          {[0, 0.05, 0.1, 0.15, 0.2, 0.3].map((p) => (
            <option key={p} value={p}>
              {p === 0 ? "0 (left out)" : p.toFixed(2)}
            </option>
          ))}
        </select>
      </label>
      <label className="field check">
        <input
          type="checkbox"
          checked={a.liquidOverLimit}
          onChange={(e) => onAssumptions({ ...a, liquidOverLimit: e.target.checked })}
        />{" "}
        Add Dell&apos;s $851.96 liquid cooling to parts over 240 W
      </label>
      <div className="mini">
        Energy is the processor at its full rated watts all year, an upper estimate. The licence is a point on an axis,
        not any vendor&apos;s price.
      </div>
    </div>
  );
}

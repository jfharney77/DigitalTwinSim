// DCI-055: keep or replace. A working laptop, a more efficient new one:
// is the swap better on carbon? Every number here comes from the run's
// summary (backend/app/engine.py `replacement`, derivation in MODEL.md);
// this file only words them.

import type { Explain, RefreshPoint, Replacement } from "../types";

const pct = (fraction: number) => `${Math.round(fraction * 100)}%`;
const kg = (v: number) => `${Math.round(v).toLocaleString("en-US")} kg`;
const years = (n: number) => `${n} ${n === 1 ? "year" : "years"}`;

export function ReplacePanel({
  replacement: r,
  curve,
  explain,
  explainOn,
}: {
  replacement: Replacement;
  curve: RefreshPoint[];
  explain: Explain | null;
  explainOn: boolean;
}) {
  const max = Math.max(...curve.map((p) => p.kg), 1);
  const never = r.bestRefreshYears >= r.horizonYears;
  const verdict = r.canPayBack
    ? `A new laptop would have to use about ${pct(r.breakevenSaving)} less electricity to repay its manufacture in ${years(r.paybackYears)}.`
    : "No replacement can repay its manufacture on this grid at this usage.";
  const best = curve.find((p) => p.years === r.bestRefreshYears);
  const summary =
    `${verdict} Over ${years(r.horizonYears)}, the lowest-carbon policy is ` +
    (never
      ? "to keep one device the whole time"
      : `to replace every ${years(r.bestRefreshYears)}`) +
    (best ? `, ${kg(best.kg)} of CO2e.` : ".");

  return (
    <div className="an-panel replace-panel">
      <h2>Keep or replace</h2>
      <p className="replace-verdict">{verdict}</p>
      <p>
        Making one costs about {kg(r.embodiedKg)} of CO2e. This laptop's
        electricity causes {r.useKgPerYear.toFixed(1)} kg a year, so
        over {years(r.paybackYears)} the most a new one could save is{" "}
        {kg(r.maxSavingKg)}
        {r.canPayBack
          ? "."
          : `, less than its manufacture. Even a laptop that drew nothing would fall short (break-even ${pct(r.breakevenSaving)}).`}
      </p>
      {r.verdictRestsOnEstimate ? (
        <p className="rule-warning">
          This answer rests on a guess. Across the {kg(r.embodiedLowKg)} to{" "}
          {kg(r.embodiedHighKg)} range for making a laptop, the break-even
          runs from {pct(r.breakevenSavingLow)} to {pct(r.breakevenSavingHigh)},
          which crosses 100%.
        </p>
      ) : (
        <p className="replace-note">
          Across the {kg(r.embodiedLowKg)} to {kg(r.embodiedHighKg)} range
          for making a laptop, the break-even runs from{" "}
          {pct(r.breakevenSavingLow)} to {pct(r.breakevenSavingHigh)}; the
          answer is the same at both ends.
        </p>
      )}
      <p className="replace-note">
        If the old laptop goes to a second owner: this design's
        refurbishment odds are {pct(r.secondLifeOdds)}. Assuming every
        refurbished laptop saves one new one from being made, and not
        counting the second owner's electricity, the break-even falls to{" "}
        {pct(r.breakevenSavingDisplaced)}
        {r.canPayBackDisplaced !== r.canPayBack
          ? ", which changes the answer. That assumption is the largest judgement here."
          : ". That assumption is the largest judgement here."}
      </p>
      {explainOn && explain && (
        <div className="mini explain-card">
          <div className="explain-eq">{explain.equation}</div>
          <div className="explain-live">
            {r.embodiedKg.toFixed(0)} ÷ ({r.useKgPerYear.toFixed(1)} ×{" "}
            {r.paybackYears}) = {r.breakevenSaving.toFixed(2)}
          </div>
          <div>{explain.explanation}</div>
          <div className="explain-chain">{explain.inputs.join(" → ")}</div>
        </div>
      )}
      <table className="replace-table" aria-describedby="replace-summary">
        <caption>
          Fleet policy over {years(r.horizonYears)}, kg CO2e per seat
        </caption>
        <tbody>
          {curve.map((p) => {
            const isBest = p.years === r.bestRefreshYears;
            return (
              <tr key={p.years} className={isBest ? "replace-best" : undefined}>
                <th scope="row">
                  {p.years >= r.horizonYears
                    ? "Keep one device"
                    : `Replace every ${years(p.years)}`}
                </th>
                <td className="replace-bar-cell" aria-hidden="true">
                  <div
                    className="replace-bar"
                    style={{ width: `${(100 * p.kg) / max}%` }}
                  />
                </td>
                <td className="replace-kg">
                  {kg(p.kg)}
                  {isBest ? " · lowest" : ""}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <p id="replace-summary" className="replace-note">
        {summary}
      </p>
      <p className="replace-note">
        The table assumes laptops on sale use{" "}
        {(100 * r.efficiencyGainPerYear).toFixed(1)}% less electricity each
        year{r.efficiencyGainEstimated ? ", an estimate from two Dell carbon footprint reports and not a measured trend" : ""}.
        Every figure is illustrative. This is carbon only: performance,
        security support and repair cost are separate reasons to replace a
        machine.
      </p>
    </div>
  );
}

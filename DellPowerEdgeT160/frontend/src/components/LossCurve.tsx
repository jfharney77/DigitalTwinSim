// DCI-369. The fitted loss curve below 20% load, beside the held figure the
// year uses. The curve is the twin's fit to Dell's three targets.
import type { LossCurveResponse } from "../types";

const TERM: Record<string, string> = { a: "fixed", b: "proportional", c: "squared" };
const SOURCE_NAME = ["Dell technical guide", "80 PLUS ratings"];

export function LossCurve({ loss }: { loss: LossCurveResponse }) {
  return (
    <div data-panel="losscurve">
      <h3>{loss.introTitle}</h3>
      <p className="mini">{loss.intro}</p>
      <table>
        <thead>
          <tr>
            <th>Supply</th>
            <th>Load</th>
            <th>20% figure held (the year above)</th>
            <th>Fitted curve (estimate)</th>
          </tr>
        </thead>
        <tbody>
          {loss.supplies.flatMap((s) =>
            s.loads.map((l) => (
              <tr key={`${s.id}-${l.id}`} data-loss-load={`${s.id}-${l.id}`}>
                <td>
                  {s.name} {s.efficiencyClass}
                </td>
                <td>
                  {l.name}, {l.dcWatts} W DC, {l.loadPercent}% load
                  {l.published ? "" : ", below Dell's table"}
                </td>
                <td>
                  {l.holdEfficiencyPercent}%, {l.holdWallWatts} W at the wall
                </td>
                <td>
                  {l.published
                    ? "the same: Dell publishes this load"
                    : `${l.fittedEfficiencyPercent}%, ${l.fittedWallWatts} W at the wall`}
                </td>
              </tr>
            )),
          )}
        </tbody>
      </table>
      <p className="mini" data-loss="saving">
        Over the year the larger supply saves {loss.savingKwhFitted} kWh on
        the fitted curve and {loss.savingKwhHold} kWh with the 20% figure
        held, counting whole watts as the tables above do (
        {loss.savingKwhFittedUnrounded} and {loss.savingKwhHoldUnrounded} kWh
        from unrounded watts).
      </p>
      <table>
        <thead>
          <tr>
            <th>Supply</th>
            <th>Fitted loss, in watts at P watts of output</th>
            <th>Fitted against Dell&apos;s target at 20 / 50 / 100% load</th>
            <th>kWh in the year, held and fitted</th>
          </tr>
        </thead>
        <tbody>
          {loss.supplies.map((s) => (
            <tr key={s.id} data-loss-fit={s.id}>
              <td>
                {s.name} {s.efficiencyClass}
              </td>
              <td>
                {s.fixedWatts} fixed + {s.proportionalPercent}% of P +{" "}
                {s.squarePerKilowatt} x P² / 1000.{" "}
                {s.exact
                  ? "Passes through all three targets."
                  : `The curve through all three has a negative term, so the ${s.heldAtZero.map((k) => TERM[k] ?? k).join(" and ")} term is held at zero and the rest fitted by least squares.`}{" "}
                Most efficient near {s.peakEfficiencyWatts} W.
              </td>
              <td>
                {s.residuals
                  .map(
                    (r) =>
                      `${r.fittedPercent}% against ${r.publishedPercent}% (${r.gapPoints > 0 ? "+" : ""}${r.gapPoints} point)`,
                  )
                  .join("; ")}
              </td>
              <td>
                {s.yearKwhHold} and {s.yearKwhFitted}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {loss.notes.map((n) => (
        <p className="mini" key={n}>
          {n}
        </p>
      ))}
      <table>
        <thead>
          <tr>
            <th>Input</th>
            <th>Value</th>
            <th>Basis</th>
          </tr>
        </thead>
        <tbody>
          {loss.constants.map((c, i) => (
            <tr key={c.name}>
              <td>{c.name}</td>
              <td>
                {c.value} {c.unit}
              </td>
              <td>
                {c.estimated ? (
                  c.source
                ) : (
                  <>
                    <a href={c.source.split(" ")[0]} target="_blank" rel="noreferrer">
                      {SOURCE_NAME[i] ?? "source"}
                    </a>
                    {c.source.slice(c.source.indexOf(" "))}
                  </>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

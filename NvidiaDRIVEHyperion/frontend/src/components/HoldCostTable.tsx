import { barFraction, errorText, shareText } from "../holdCost";
import type { HoldCostResponse } from "../types";

// What the command hold costs in four manoeuvres (DCI-354): sideways error
// in millimetres, lost following gap in metres. Shown under the trace on the
// fault and handover steps of the default drive. Every figure is the
// backend's (GET /api/holdcost); nothing is computed here but the wording.

export function HoldCostTable({ cost }: { cost: HoldCostResponse }) {
  return (
    <section className="holdcost" aria-label="What the command hold costs">
      <h2>What the {cost.holdMs} ms hold costs, by what the car was doing</h2>
      <p>{cost.summary}</p>
      <table>
        <thead>
          <tr>
            <th scope="col">Doing at the fault</th>
            <th scope="col">What the hold keeps</th>
            <th scope="col">After {cost.holdMs} ms</th>
            <th scope="col">After {cost.budgetMs} ms (the budget)</th>
          </tr>
        </thead>
        <tbody>
          {cost.rows.map((row) => (
            <tr key={row.id} data-hold-row={row.id} data-kind={row.errorKind}>
              <th scope="row">
                {row.manoeuvre}
                <span className="holdcost-kind">
                  {row.errorKind === "lateral" ? "off its line, sideways" : "closer to the car ahead"}
                </span>
              </th>
              <td>
                {row.frozen}
                <span className="holdcost-assume">{row.assumption}</span>
              </td>
              {(["hold", "budget"] as const).map((which) => (
                <td key={which} className="holdcost-num">
                  <strong>{errorText(row, which, cost.speedMps)}</strong>
                  <span className="holdcost-share">{shareText(row, which)}</span>
                  <span className="holdcost-bar" aria-hidden="true">
                    <i
                      style={{
                        width: `${barFraction(which === "hold" ? row.share : row.shareAtBudget) * 100}%`,
                      }}
                    />
                  </span>
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="holdcost-note">
        {cost.note} For scale: {cost.contrast.label.toLowerCase()} is {cost.contrast.value},
        where none of these small-hold sums applies.
      </p>
      <div className="an-sources">
        {cost.sources.map((src) => (
          <a key={src.url} href={src.url} target="_blank" rel="noreferrer">
            {src.label} ↗
          </a>
        ))}
      </div>
    </section>
  );
}

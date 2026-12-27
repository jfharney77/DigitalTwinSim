// TI-048: the headline for a laptop's eight years. A second life is a chance,
// so the figure is the expectation over both outcomes; the map and the
// instruments draw one of them. Every number comes from the run's summary.

import type { LifeBranch, Summary } from "../types";

const kg = (v: number) => `${Math.round(v).toLocaleString("en-US")} kg`;

export function ExpectedPanel({
  summary,
  firstOwnerYears,
}: {
  summary: Summary;
  firstOwnerYears: number;
}) {
  const s = summary.secondLife;
  const expected = summary.expectedCarbonPerUsefulYear;
  if (!s || expected == null) return null;
  const of100 = Math.round(s.odds * 100);
  const rows: { id: "yes" | "no"; name: string; devices: number; b: LifeBranch }[] = [
    { id: "yes", name: "Second life", devices: of100, b: s.refurbished },
    { id: "no", name: "Recycled", devices: 100 - of100, b: s.recycled },
  ];
  return (
    <div className="an-panel expected-panel">
      <h2>Expected carbon per useful-year</h2>
      <p className="expected-figure">
        {expected.toFixed(1)} <span>kg CO2e</span>
      </p>
      {s.handoffReached ? (
        <>
          <p>
            Of 100 laptops like this one, {of100} get a second life after{" "}
            {firstOwnerYears} years and {100 - of100} are recycled. Averaged
            over all 100, each gives {summary.expectedUsefulYears?.toFixed(1)}{" "}
            useful years for {kg(s.expectedTotalCarbonKg)} of CO2e.
          </p>
          <table className="replace-table">
            <thead>
              <tr>
                <th scope="col">Outcome</th>
                <th scope="col">Of 100</th>
                <th scope="col">Total</th>
                <th scope="col">Years</th>
                <th scope="col">kg a year</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id} data-outcome={r.id}>
                  <th scope="row">{r.name}</th>
                  <td>{r.devices}</td>
                  <td>{kg(r.b.totalCarbonKg)}</td>
                  <td>{r.b.usefulYears.toFixed(1)}</td>
                  <td>{r.b.carbonPerUsefulYear.toFixed(1)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="replace-note">
            The map, charts and instruments show one possible outcome:{" "}
            {s.path === "yes" ? "a second life" : "recycling"}.
          </p>
        </>
      ) : (
        <p>
          This run ends before the first owner is done, so there is only one
          outcome so far.
        </p>
      )}
      <p className="replace-note">
        The odds and every carbon figure are estimates.
      </p>
    </div>
  );
}

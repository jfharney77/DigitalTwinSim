import type { SparesReport } from "../types";

// TI-083: how many spare units are worth holding. "This run" is the engine's
// evenly spaced failures; the other columns are Poisson arithmetic.

function pct(p: number): string {
  const v = p * 100;
  return `${v >= 1 ? v.toFixed(1) : v.toFixed(3)}%`;
}

function usd(v: number | null): string {
  return v === null ? "—" : `$${v.toFixed(3)}`;
}

function best(units: number | null): string {
  return units === null ? "none priced" : `${units} spare unit${units === 1 ? "" : "s"}`;
}

export function SparesPanel({ report }: { report: SparesReport }) {
  const chosen = Math.floor(report.chosenGpus / report.unitGpus);
  return (
    <div className="an-panel spares-panel">
      <h2>How many spares</h2>
      <div className="mini">{report.about}</div>
      <table className="mini spares-table">
        <thead>
          <tr>
            <th rowSpan={2}>Spare units</th>
            <th colSpan={2}>This run</th>
            <th colSpan={3}>Random failures (Poisson)</th>
          </tr>
          <tr>
            <th>hours short</th>
            <th>$/Mtok</th>
            <th>time short</th>
            <th>$/Mtok, job runs short</th>
            <th>$/Mtok, job stops</th>
          </tr>
        </thead>
        <tbody>
          {report.rows.map((r) => (
            <tr key={r.units} className={r.units === chosen ? "spares-chosen" : ""}>
              <td>{r.units}{r.units === chosen ? " (yours)" : ""}</td>
              <td>{r.runShortfallH}</td>
              <td>{usd(r.runUsdPerMtok)}</td>
              <td>{pct(r.pShort)}</td>
              <td>{usd(r.avgUsdPerMtok)}</td>
              <td>{usd(r.waitUsdPerMtok)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="mini">
        On average {report.meanInRepair.toFixed(3)} units are in repair
        ({report.repairH} h each, {report.unitGpus} GPU{report.unitGpus === 1 ? "" : "s"} a unit).
        Cheapest token in this table: {best(report.bestUnitsContinue)} if the job runs
        short, {best(report.bestUnitsWait)} if it stops.
      </div>
    </div>
  );
}

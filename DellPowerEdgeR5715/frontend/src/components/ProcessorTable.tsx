import type { Measured, ProcessorRow } from "../types";
import { duration } from "../backupClock";

const usd = (x: number) => (x === 0 ? "selected" : `+$${x.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`);

// Dell's four processors in the scenario's build: four rows, one set of times.
export function ProcessorTable({ rows, current }: { rows: ProcessorRow[]; current: string }) {
  return (
    <section className="an-panel processor-card">
      <h2 className="grid-title">Dell&apos;s four processors in this build</h2>
      <div className="table-scroll">
        <table className="plain-table processor-table">
          <thead>
            <tr>
              <th scope="col">Processor</th>
              <th scope="col" className="num">Cores</th>
              <th scope="col" className="num">TDP</th>
              <th scope="col" className="num">Dell US price</th>
              <th scope="col" className="num">Ingest</th>
              <th scope="col" className="num">Restore 1 TB</th>
              <th scope="col" className="num">Verify</th>
              <th scope="col" className="num">Busiest stage</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id} className={r.id === current ? "row-current" : undefined}>
                <th scope="row">{r.model}</th>
                <td className="num">{r.cores}</td>
                <td className="num">{r.tdpW} W</td>
                <td className="num">{usd(r.priceDeltaUsd)}</td>
                <td className="num">{duration(r.ingestMinutes / 60)}</td>
                <td className="num">{duration(r.restoreHoursPerTb)}</td>
                <td className="num">{duration(r.verifyDays * 24)}</td>
                <td className="num">
                  {r.cpuPeakCores} of {r.cores} cores
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mini">
        Cores, TDP and prices are Dell&apos;s US page, read 2026-12-19. The times and the busy cores are the
        twin&apos;s estimates. The three time columns are the same in every row.
      </p>
    </section>
  );
}

// StorageReview's published figures for this array beside the model's.
export function MeasuredTable({ rows, estimates }: { rows: Measured[]; estimates: string[] }) {
  return (
    <section className="an-panel measured-card">
      <h2 className="grid-title">What was measured, and what the twin assumes</h2>
      <div className="table-scroll">
        <table className="plain-table measured-table">
          <thead>
            <tr>
              <th scope="col">Test</th>
              <th scope="col">Published (StorageReview, on Dell InfoHub)</th>
              <th scope="col">The twin&apos;s model</th>
              <th scope="col">Read it as</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((m) => (
              <tr key={m.what}>
                <th scope="row">{m.what}</th>
                <td>{m.measured}</td>
                <td>{m.model}</td>
                <td>{m.note}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mini">The twin&apos;s estimates:</p>
      <ul className="mini estimate-list">
        {estimates.map((e) => (
          <li key={e}>{e}</li>
        ))}
      </ul>
    </section>
  );
}

import type { RewriteResponse } from "../types";
import { netSavedS, ordinal, paybackLine, rewriteLine, savingLine } from "../rewriteView";

// DCI-304: the CSV returns table rewritten once as Iceberg. Every number is the
// backend's /api/rewrite answer; the panel sits under the map while the
// rewritten trace is the one playing.

const num = (x: number, digits = 2) => x.toLocaleString("en-US", { maximumFractionDigits: digits });

export function RewritePanel({ data }: { data: RewriteResponse }) {
  const c = data.rewrite;
  return (
    <section className="rw-panel">
      <h3>{data.title}</h3>
      <div className="rw-totals">
        <div>
          One-time rewrite: <strong className="rw-cost">{rewriteLine(c)}</strong> (estimate). Each later
          query saves <strong>{savingLine(c)}</strong>.
        </div>
        <div>
          Paid back after <strong className="rw-payback">{paybackLine(c)}</strong>. After one query the
          rewrite is still {num(-netSavedS(c, 1), 1)} s behind; after two it is {num(netSavedS(c, 2), 1)} s
          ahead.
        </div>
      </div>
      <table>
        <thead>
          <tr>
            <th></th>
            <th>CSV files, as traced</th>
            <th>Iceberg, partitioned by reason</th>
          </tr>
        </thead>
        <tbody>
          {data.comparison.map((row) => (
            <tr key={row.label}>
              <td>{row.label}</td>
              <td>{row.today}</td>
              <td>
                {row.after}
                {row.estimate ? " (estimate)" : ""}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">{data.note}</p>
      <h4>What is assumed</h4>
      <table>
        <thead>
          <tr>
            <th>Input</th>
            <th>Value</th>
            <th>Where it comes from</th>
          </tr>
        </thead>
        <tbody>
          {data.assumptions.map((a) => (
            <tr key={a.label}>
              <td>{a.label}</td>
              <td>{a.value}</td>
              <td>{a.basis}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <h4>The payback at other write paces</h4>
      <table className="rw-rates">
        <thead>
          <tr>
            <th>Write pace (estimate)</th>
            <th>Rewrite takes</th>
            <th>Paid back after</th>
            <th>During the</th>
          </tr>
        </thead>
        <tbody>
          {data.writeRates.map((r) => (
            <tr key={r.writeGbPerS} className={r.seconds === c.seconds ? "rw-used" : undefined}>
              <td>{num(r.writeGbPerS)} GB/s</td>
              <td>{num(r.seconds, 1)} s</td>
              <td>{num(r.paybackQueries)} queries</td>
              <td>{ordinal(r.paysBackOnRun)} run</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">
        The old system keeps exporting CSV. One day's rows, about {num(c.dailyAppendRows, 0)} (estimate),
        are {num(c.dailyAppendReadGb, 3)} GB to read and append, which is small beside one query.
      </p>
      <h4>What is left</h4>
      <p className="mini rw-next">{data.nextLever}</p>
      <p className="mini">
        The join panels on this page price the CSV design and close while this trace is showing.
      </p>
      <p className="mini">
        {data.sources.map((s) => (
          <a key={s.url} href={s.url} target="_blank" rel="noreferrer">
            {s.label}
          </a>
        ))}
      </p>
    </section>
  );
}

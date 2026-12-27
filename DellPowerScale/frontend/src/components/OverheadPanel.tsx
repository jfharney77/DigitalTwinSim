import { fmtTb, HAPPY_SCENARIO } from "../overhead";
import type { OverheadResponse, Scenario } from "../types";

// DCI-394: what protection costs. Dell's +2d:1n table with this cluster's
// row named, the expansion priced both ways, and the two scenario buttons.
// Every number is from GET /api/overhead.
export function OverheadPanel({
  overhead,
  scenarios,
  scenario,
  nodes,
  onScenario,
}: {
  overhead: OverheadResponse;
  scenarios: Scenario[];
  scenario: string;
  nodes: number;
  onScenario: (id: string) => void;
}) {
  const e = overhead.expansion;
  const info = scenarios.find((s) => s.id === scenario) ?? null;
  return (
    <section className="an-card oh-card" data-scenario={scenario}>
      <h2>What protection costs</h2>
      <p className="oh-intro">{overhead.intro}</p>
      <div className="oh-cols">
        <div className="oh-table-wrap">
          <table className="oh-table">
            <caption>
              Dell's layouts at {overhead.protection}, by node count
            </caption>
            <thead>
              <tr>
                <th scope="col">Nodes</th>
                <th scope="col">Data + protection</th>
                <th scope="col">Overhead (Dell)</th>
                <th scope="col">Usable share</th>
              </tr>
            </thead>
            <tbody>
              {overhead.table
                .filter((r) => r.nodes <= 10)
                .map((r) => (
                  <tr
                    key={r.nodes}
                    data-nodes={r.nodes}
                    className={r.nodes === nodes ? "oh-here" : undefined}
                    aria-current={r.nodes === nodes ? "true" : undefined}
                  >
                    <th scope="row">
                      {r.nodes}
                      {r.nodes === nodes ? " (this cluster now)" : ""}
                    </th>
                    <td>
                      {r.dataUnits} + {r.fecUnits}
                    </td>
                    <td>{r.dellOverhead}</td>
                    <td>{fmtTb(r.usableSharePct)}%</td>
                  </tr>
                ))}
            </tbody>
          </table>
          <p className="mini">
            Dell's table stops widening at 16 + 2, from nine nodes up.{" "}
            {overhead.guideNote}
          </p>
        </div>
        <div className="oh-table-wrap">
          <table className="oh-table oh-both">
            <caption>
              The same {fmtTb(e.fileTb)} TB of files at six nodes, both ways
            </caption>
            <thead>
              <tr>
                <td />
                <th scope="col">Files keep {e.oldLayout}</th>
                <th scope="col">Files rewritten at {e.newLayout}</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <th scope="row">Raw space they take</th>
                <td>{fmtTb(e.keptOnDiskTb)} TB</td>
                <td data-oh="reprotected-tb">{fmtTb(e.reprotectedOnDiskTb)} TB</td>
              </tr>
              <tr>
                <th scope="row">Used, of {fmtTb(e.rawAfterTb)} TB raw</th>
                <td>{fmtTb(e.keptPercent)}%</td>
                <td data-oh="reprotected-pct">{fmtTb(e.reprotectedPercent)}%</td>
              </tr>
              <tr>
                <th scope="row">Raw space returned</th>
                <td>0 TB</td>
                <td>{fmtTb(e.freedTb)} TB</td>
              </tr>
              <tr>
                <th scope="row">Background job writes</th>
                <td>{fmtTb(e.movedTb)} TB</td>
                <td>
                  {fmtTb(e.rewrittenTb)} TB ({fmtTb(e.writeRatio)} times)
                </td>
              </tr>
              <tr>
                <th scope="row">
                  Job time, estimate at {fmtTb(e.assumedGbPerS)} GB/s
                </th>
                <td>about {fmtTb(e.movedHours)} h</td>
                <td>about {fmtTb(e.rewrittenHours)} h</td>
              </tr>
            </tbody>
          </table>
          <p className="mini">
            Usable capacity goes from {fmtTb(e.usableBeforeTb)} TB of{" "}
            {fmtTb(e.rawBeforeTb)} TB raw to {fmtTb(e.usableAfterTb)} TB of{" "}
            {fmtTb(e.rawAfterTb)} TB once every file is at {e.newLayout}. It
            would be {fmtTb(e.usableIfLayoutStayedTb)} TB if every file, new
            ones included, stayed at {e.oldLayout}. {overhead.hoursNote}
          </p>
        </div>
      </div>
      <div className="oh-pick">
        <h3>Play the expansion either way</h3>
        <div className="oh-buttons">
          {scenarios.map((s) => (
            <button
              key={s.id}
              className={s.id === scenario ? "primary" : ""}
              aria-pressed={s.id === scenario}
              data-scenario-button={s.id}
              onClick={() => onScenario(s.id)}
            >
              {s.id === HAPPY_SCENARIO
                ? `Existing files keep ${e.oldLayout}`
                : `Existing files rewritten at ${e.newLayout}`}
            </button>
          ))}
        </div>
        {info && (
          <p className="oh-summary">
            <strong>{info.title}</strong> {info.summary}
          </p>
        )}
        <p className="mini">{overhead.restripeNote}</p>
        <ul className="mini oh-sources">
          {overhead.sources.map((s) => (
            <li key={s.url}>
              <a href={s.url} target="_blank" rel="noreferrer">
                {s.label}
              </a>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

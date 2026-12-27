import { chargeCell, coverCell, coverageLead, graphicsCell, sweepCell } from "../coverage";
import type { ProfileCoverage } from "../types";

// Which adapter covers this machine: the backend's coverage table
// (GET /api/coverage) for one profile. Every number is the backend's.
export function BrickCoverage({ coverage }: { coverage: ProfileCoverage }) {
  const { rows, sweep, floorPct } = coverage;
  return (
    <div className="brick-coverage">
      <h2 style={{ marginTop: 16 }}>Which adapter covers the game</h2>
      <div className="mini">{coverageLead(coverage)}</div>
      <table className="hybrid-table">
        <thead>
          <tr>
            <th>adapter</th>
            <th>graphics it covers</th>
            <th>game</th>
            <th>full load</th>
            <th>left to charge in a game</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.adapterId}>
              <td>{r.adapterName}</td>
              <td>{graphicsCell(r, coverage)}</td>
              <td>{coverCell(r.game, floorPct)}</td>
              <td>{coverCell(r.fullLoad, floorPct)}</td>
              <td>{chargeCell(r)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="mini">
        Game and full load are the twin's two workloads in Full Speed mode, from
        a full {coverage.batteryWh} Wh battery. Hours run to the {floorPct}%
        level where the twin stops the battery helping.
      </div>
      <h2 style={{ marginTop: 16 }}>If the graphics chip drew</h2>
      <table className="hybrid-table">
        <thead>
          <tr>
            <th>graphics</th>
            {rows.map((r) => (
              <th key={r.adapterId}>{r.adapterName}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {sweep.map((p) => (
            <tr key={p.gpuW}>
              <td>
                {p.gpuW} W{p.withinLimits ? "" : " *"}
              </td>
              {p.cells.map((c) => (
                <td key={c.adapterId}>{sweepCell(c.shortfallW, c.hoursToFloor)}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {sweep.some((p) => !p.withinLimits) && (
        <div className="mini">
          * More than Dell's limits allow beside a {coverage.cpuBaseW} W
          processor. Shown for the arithmetic only.
        </div>
      )}
      {coverage.note && <div className="mini">{coverage.note}</div>}
    </div>
  );
}

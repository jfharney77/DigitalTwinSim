import type { CallTable } from "../types";

// The two ways a call can run, side by side. Every figure is computed by the
// backend (app/call_panel.py); nothing is worked out here.
export function CallPanel({ table, scenario }: { table: CallTable; scenario: string }) {
  return (
    <section className="call-panel" aria-labelledby="call-title">
      <h3 id="call-title">What the call costs, each way</h3>
      <table className="drops-table">
        <thead>
          <tr>
            <th scope="col">The call</th>
            <th scope="col">Your link, both directions</th>
            <th scope="col">Desktop cores</th>
            <th scope="col">Thin client processor</th>
          </tr>
        </thead>
        <tbody>
          {table.rows.map((r) => (
            <tr key={r.id} className={r.id === scenario ? "call-current" : undefined}>
              <th scope="row">{r.name}</th>
              <td>{r.linkMbps.toFixed(1)} Mbit/s</td>
              <td>{r.desktopCpuCores.toFixed(1)}</td>
              <td>{r.endpointCpuPct.toFixed(0)} %</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">
        Uncompressed, the camera would be {table.cameraRawMbps.toFixed(0)} Mbit/s, so it is never
        sent that way. The fanless box's budget: Intel rates the processor at {table.basePowerW} W,
        and one modelled case ({table.budgetBox}) reaches its touch limit at{" "}
        {table.sustainedBudgetW.toFixed(2)} W. <a href="#anatomy/heat">Where the heat goes</a>
      </p>
      <p className="mini">{table.note}</p>
    </section>
  );
}

import type { BuildRow } from "../types";
import { AIRFLOW_NAME } from "../ports";

// The builds of the switch side by side: what the port check says for each
// and whether it survives a pulled supply. Every figure is read off that
// build's own trace by the backend.
export function BuildsTable({ builds, current }: { builds: BuildRow[]; current?: string | null }) {
  return (
    <div className="budget-scroll">
      <table className="builds-table">
        <thead>
          <tr>
            <th>Build</th>
            <th>Airflow</th>
            <th>Feed</th>
            <th>Optics plugged</th>
            <th>Optics powered</th>
            <th>Refused</th>
            <th>Links</th>
            <th>One supply pulled</th>
            <th className="note">Note</th>
          </tr>
        </thead>
        <tbody>
          {builds.map((b) => (
            <tr key={b.id} className={b.id === current ? "current" : undefined}>
              <td>{b.name}</td>
              <td>{AIRFLOW_NAME[b.airflow]}</td>
              <td>{b.lineVoltage.replace("-", " to ")} V</td>
              <td>{b.opticsAskedWatts} W</td>
              <td>{b.opticsWatts} W</td>
              <td>
                {b.opticsOverBudget}
                {b.opticsToConfirm > 0 ? `, ${b.opticsToConfirm} to confirm` : ""}
              </td>
              <td>{b.linksUp}</td>
              <td>{b.survivesSupplyLoss ? "stays on" : "powers off"}</td>
              <td className="note">{b.note}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

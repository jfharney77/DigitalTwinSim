import type { BuildRow } from "../types";
import { ratioText } from "../uplinks";

// The builds of the rack side by side: what each leaves a switch, and the
// rack. Every figure is computed by the backend (app/budget.py).
export function BuildsTable({ builds, current }: { builds: BuildRow[]; current?: string | null }) {
  return (
    <div className="budget-scroll">
      <table className="builds-table">
        <thead>
          <tr>
            <th>Build</th>
            <th>Servers</th>
            <th>Down per switch</th>
            <th>Up per switch</th>
            <th>Ratio</th>
            <th>Up for the rack</th>
            <th>Each server</th>
            <th className="note">Note</th>
          </tr>
        </thead>
        <tbody>
          {builds.map((b) => (
            <tr key={b.id} className={b.id === current ? "current" : undefined}>
              <td>{b.name}</td>
              <td>{b.servers}</td>
              <td>{b.downGbps} Gb/s</td>
              <td>{b.uplinkGbps} Gb/s</td>
              <td>{ratioText(b.oversub)}</td>
              <td>{b.rackUplinkGbps} Gb/s</td>
              <td>{b.serverGbpsAvailable} Gb/s</td>
              <td className="note">{b.note}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

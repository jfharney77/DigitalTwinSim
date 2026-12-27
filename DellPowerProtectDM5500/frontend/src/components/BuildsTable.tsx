import type { BuildRow } from "../types";

// Dell's hardware builds, what each holds and what each allows.
export function BuildsTable({ builds }: { builds: BuildRow[] }) {
  return (
    <table className="builds-table">
      <thead>
        <tr>
          <th>Build</th>
          <th>Backup drives</th>
          <th>Fitted</th>
          <th>Allowed</th>
          <th>Added</th>
          <th>Allowed ÷ fitted</th>
          <th>Cache per TB</th>
          <th className="note">Where the limit was read</th>
        </tr>
      </thead>
      <tbody>
        {builds.map((b) => (
          <tr key={b.id}>
            <td>{b.name}</td>
            <td>{b.drives}</td>
            <td>{b.rawTb} TB</td>
            <td>{b.allowedTb} TB</td>
            <td>+{b.addedTb}</td>
            <td>{b.usableOverRaw.toFixed(2)}</td>
            <td>{b.cacheGbPerTb} GB</td>
            <td className="note">{b.source}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

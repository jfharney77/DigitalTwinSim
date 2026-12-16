import type { PsuRow, PsuSupply } from "../types";

const w = (n: number) => `${n.toLocaleString("en-US")} W`;

// Supply rating against the 1 ms peak, for both kinds of supply.
export function PsuTable({
  rows,
  supply,
  note,
}: {
  rows: PsuRow[];
  supply: PsuSupply;
  note: string;
}) {
  const cell = (trips: boolean, allowed: number) => (
    <td className={trips ? "fit-no" : "fit-yes"}>
      {trips ? "trips" : "rides"}, {w(allowed)}
    </td>
  );
  return (
    <div className="an-panel psu-table">
      <h2>Which supply rides out the peak</h2>
      <p className="mini">
        Playing: {supply.name}, {w(supply.ratedWatts)}. {supply.basis}
      </p>
      <table className="fit-table">
        <thead>
          <tr>
            <th>Rating</th>
            <th>ATX 3.x, 1 ms</th>
            <th>Older, trips above</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.ratedWatts} className={r.fitted ? "fit-row fit-fitted" : "fit-row"}>
              <td>
                {w(r.ratedWatts)}
                {r.averageOverRating ? " (below the average)" : ""}
              </td>
              {cell(r.atxTrips, r.atxAllowedWatts)}
              {cell(r.olderTrips, r.olderAllowedWatts)}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini" style={{ marginTop: 8 }}>
        {note}
      </p>
    </div>
  );
}

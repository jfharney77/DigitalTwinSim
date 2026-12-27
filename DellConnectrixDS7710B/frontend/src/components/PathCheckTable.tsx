import type { PathCheck, PathStatus } from "../types";

// One row per host, one column per fabric, as the backend's engine counts
// paths (backend/app/scenarios.py). The table to read before maintenance.
const CELL: Record<PathStatus, string> = {
  path: "path",
  "switch-down": "switch down",
  none: "no path",
};

function hostName(id: string): string {
  return id.replace("host-", "Host ");
}

export function PathCheckTable({ rows }: { rows: PathCheck[] }) {
  return (
    <section className="path-check">
      <h2>Path check</h2>
      <p className="mini">
        Read this before working on either switch: every host needs a path in
        both columns. "Switch down" means the zone is there and the switch is
        not running; "no path" means this fabric has nothing for that host.
      </p>
      <table className="cmp-table">
        <thead>
          <tr>
            <th>host</th>
            <th>fabric A</th>
            <th>fabric B</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.host}>
              <td>{hostName(r.host)}</td>
              <td className={`path-${r.fabricA}`}>{CELL[r.fabricA]}</td>
              <td className={`path-${r.fabricB}`}>{CELL[r.fabricB]}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

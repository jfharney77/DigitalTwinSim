import { hostedHref } from "@twinsim/twin-ui";
import type { ContrastRow } from "../types";

// The trace's capacity target on this machine, two ways, and on the two
// sibling twins. Rows come from the backend engine (contrast()); each one
// carries its own basis, and a row with no published capacity says so.
export function ContrastTable({ rows, targetGb }: { rows: ContrastRow[]; targetGb: number }) {
  if (rows.length === 0) return null;
  return (
    <div className="an-card uc-build pop-contrast">
      <h3>The same {targetGb.toLocaleString("en-US")} GB on three machines</h3>
      <p className="mini">
        Ceilings are arithmetic (channels × MT/s × 8 bytes) at each
        machine&apos;s highest published speed, not measurements. The R7725
        and R9810 rows use the figures those twins cite.
      </p>
      <table>
        <thead>
          <tr>
            <th scope="col">Machine</th>
            <th scope="col">Build</th>
            <th scope="col">Channels</th>
            <th scope="col">Speed and ceiling</th>
            <th scope="col">Basis</th>
            <th scope="col">What to know</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id}>
              <th scope="row" className="uc-part">
                {r.twinDirectory ? (
                  <a href={hostedHref(r.twinDirectory, r.twinPort)}>{r.machine} twin</a>
                ) : (
                  r.machine
                )}
              </th>
              <td>
                {r.how}
                {r.capacityGb > 0 ? ` = ${r.capacityGb.toLocaleString("en-US")} GB` : ""}
              </td>
              <td>
                {r.channels} on {r.sockets} {r.sockets === 1 ? "socket" : "sockets"}
              </td>
              <td>
                {r.mts.toLocaleString("en-US")} MT/s · {r.bandwidthGbps.toFixed(1)} GB/s
              </td>
              <td className="uc-cat">{r.basis}</td>
              <td className="uc-why">{r.note}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

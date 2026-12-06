import type { KitRow } from "../types";

function gb(n: number): string {
  return `${n.toLocaleString("en-US")} GB`;
}

// Every module size in Dell's supported memory matrix, at twelve DIMMs and
// at twenty-four. All values are computed by the backend engine (kits()).
export function KitTable({ kits, traceDimmGb }: { kits: KitRow[]; traceDimmGb: number }) {
  if (kits.length === 0) return null;
  return (
    <div className="an-card uc-build pop-kits">
      <h3>Every module Dell lists, at 12 and at 24 DIMMs</h3>
      <p className="mini">
        Speeds are from Dell&apos;s supported memory matrix. The ceilings are
        arithmetic, twelve channels × MT/s × 8 bytes, and not measurements.
        The trace plays the {traceDimmGb} GB row.
      </p>
      <table>
        <thead>
          <tr>
            <th scope="col">Module</th>
            <th scope="col">12 DIMMs</th>
            <th scope="col">Speed and ceiling</th>
            <th scope="col">24 DIMMs</th>
            <th scope="col">Speed and ceiling</th>
            <th scope="col">Bandwidth given up</th>
            <th scope="col">Fans</th>
          </tr>
        </thead>
        <tbody>
          {kits.map((k) => (
            <tr key={k.dimmGb}>
              <th scope="row" className="uc-part">
                {k.dimmGb} GB ({k.rank})
              </th>
              <td>{gb(k.oneDpcCapacityGb)}</td>
              <td className="uc-why">
                {k.oneDpcMts.toLocaleString("en-US")} MT/s · {k.oneDpcBandwidthGbps.toFixed(1)} GB/s
              </td>
              <td>{gb(k.twoDpcCapacityGb)}</td>
              <td className="uc-why">
                {k.twoDpcMts.toLocaleString("en-US")} MT/s · {k.twoDpcBandwidthGbps.toFixed(1)} GB/s
              </td>
              <td>{k.bandwidthLossPercent.toFixed(1)}%</td>
              <td className="uc-why">
                {k.needsHighPerformanceFans ? "high-performance silver" : "standard or silver, by configuration"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

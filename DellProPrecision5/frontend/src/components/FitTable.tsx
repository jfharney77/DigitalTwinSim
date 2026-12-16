import type { FitCell, FitResponse } from "../types";

// Where a model of each size runs on each module, and the most tokens a
// second it can produce there (TI-020). Every figure comes from the backend.

function ceilingText(cell: FitCell): string {
  const t = cell.tokensPerSecond;
  if (t === null) return "speed not computed";
  const value = t < 1 ? t.toFixed(2) : t.toFixed(1);
  return cell.estimate
    ? `about ${value} tokens/s ceiling (estimate)`
    : `${value} tokens/s ceiling`;
}

const WHERE: Record<FitCell["where"], string> = {
  gpu: "Graphics card",
  system: "System memory",
  pages: "Pages to the SSD",
};

export function FitTable({ fit }: { fit: FitResponse }) {
  const sizes = fit.rows[0]?.cells.map((c) => c.memoryGb) ?? [];
  return (
    <section className="fit">
      <h3>{fit.title}</h3>
      <p>{fit.intro}</p>
      <p className="fit-peak">
        Peak memory bandwidth: {fit.peakGbps.toFixed(1)} GB/s on every module
        ({fit.memorySpeedMtps} MT/s × {fit.busWidthBits} bits). Soldered
        memory: {fit.solderedPeerGbps.toFixed(1)} GB/s.
      </p>
      <div className="fit-scroll">
        <table className="fit-table">
          <thead>
            <tr>
              <th scope="col">Model weights</th>
              {sizes.map((gb) => (
                <th key={gb} scope="col">
                  {gb} GB module
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {fit.rows.map((row) => (
              <tr
                key={row.modelGb}
                className={row.sameSizeAsWorkingSet ? "fit-own" : undefined}
              >
                <th scope="row">
                  {row.modelGb} GB
                  {row.sameSizeAsWorkingSet && (
                    <span>same size as this laptop's working set</span>
                  )}
                </th>
                {row.cells.map((cell) => (
                  <td key={cell.memoryGb}>
                    {WHERE[cell.where]}
                    <span>{ceilingText(cell)}</span>
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="fit-note">{fit.note}</p>
    </section>
  );
}

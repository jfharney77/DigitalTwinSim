import type { FitRow, Verdict } from "../types";

const VERDICT_LABEL: Record<Verdict, string> = {
  fits: "fits",
  "fits-by-one-limit": "fits by one of Dell's two size limits",
  unknown: "not settled",
  out: "outside the limits",
};

// Every monitor with a mount record in this repo, against the arm's limits.
export function FitPanel({ fits }: { fits: FitRow[] }) {
  if (fits.length === 0) return null;
  return (
    <div className="an-card figures-panel">
      <h2>Which monitors it takes</h2>
      <table className="data-table fit-table">
        <thead>
          <tr>
            <th>Monitor</th>
            <th>Without stand</th>
            <th>Size</th>
            <th>Mounting pattern</th>
            <th>On this arm</th>
          </tr>
        </thead>
        <tbody>
          {fits.map((row) => (
            <tr key={row.model}>
              <td>
                <a href={row.sourceUrl} target="_blank" rel="noreferrer">
                  {row.model}
                </a>
                <span className="row-terms">read {row.readOn}</span>
              </td>
              <td>
                {row.panelKg} kg
                {row.kgConverted && <span className="row-terms">converted from Dell's pounds</span>}
              </td>
              <td>{row.diagonalIn !== null ? `${row.diagonalIn} in.` : "not read"}</td>
              <td>{row.vesa}</td>
              <td>
                {VERDICT_LABEL[row.verdict]}
                <span className="row-terms">
                  {row.checks
                    .filter((c) => c.passes !== true)
                    .map((c) => c.text)
                    .join(" ")}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="figures-text" style={{ marginTop: 8 }}>
        Each weight, size and mounting pattern was read from that monitor's
        Dell page on the date shown. Dell gives the arm two size limits, 27
        in. in its table and 34 in. in its text, so a monitor between them is
        marked as fitting by one limit.
      </p>
    </div>
  );
}

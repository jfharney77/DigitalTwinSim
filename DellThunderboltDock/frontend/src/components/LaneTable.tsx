import type { DisplayFitRow } from "../types";

// Dell's resolution table beside the lane arithmetic (DCI-202).
export function LaneTable({
  rows,
  budget,
  dscRatio,
  notes,
}: {
  rows: DisplayFitRow[];
  budget: number;
  dscRatio: number;
  notes: string[];
}) {
  return (
    <div className="an-card lane-table">
      <h3>What two lanes can carry</h3>
      <p className="mini">
        Two HBR3 lanes give {budget.toFixed(2)} Gb/s to streams. Each row is
        what the screens reserve at 24 bits a pixel; rows marked DSC assume{" "}
        {dscRatio}:1 compression.
      </p>
      <table className="contract-table">
        <thead>
          <tr>
            <th>Screens</th>
            <th>Needs</th>
            <th>Two lanes</th>
            <th>Four lanes</th>
            <th>Dell&apos;s table</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={`${r.screens}-${r.mode}-${r.dsc}`}>
              <td>
                {r.screens} × {r.mode}
                {r.dsc ? ", DSC" : ""}
                <span className="contract-terms">{r.timing}</span>
              </td>
              <td>{r.needGbps.toFixed(2)} Gb/s</td>
              <td>{r.fitsTwoLanes ? "fits" : "no"}</td>
              <td>{r.fitsFourLanes ? "fits" : "no"}</td>
              <td>{r.dell}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {notes.map((n) => (
        <p className="mini" key={n}>
          {n}
        </p>
      ))}
    </div>
  );
}

import type { Bound, FigureRow, FigureStatus } from "../types";

const STATUS_LABEL: Record<FigureStatus, string> = {
  read: "Dell, read from the page",
  quoted: "Dell, quoted and not re-read",
  estimate: "the twin's estimate",
};

// Every number the twin uses, with whose it is. Under the drawing, so the
// estimates are never further away than the picture they shape.
export function FiguresPanel({
  figures,
  bounds,
  mechanismNote,
}: {
  figures: FigureRow[];
  bounds: Bound[];
  mechanismNote: string;
}) {
  if (figures.length === 0) return null;
  return (
    <div className="an-card figures-panel">
      <h2>Whose numbers these are</h2>
      <p className="figures-text">{mechanismNote}</p>
      <table className="data-table figures-table">
        <thead>
          <tr>
            <th>Figure</th>
            <th>Value</th>
            <th>Whose</th>
          </tr>
        </thead>
        <tbody>
          {figures.map((f) => (
            <tr key={f.id} title={f.printed || f.source}>
              <td>{f.label}</td>
              <td>{f.value}</td>
              <td>
                {STATUS_LABEL[f.status]}
                <span className="row-terms">{f.source}</span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <h2 style={{ marginTop: 16 }}>What follows from them</h2>
      <table className="data-table bounds-table">
        <tbody>
          {bounds.map((b) => (
            <tr key={b.id}>
              <td>{b.label}</td>
              <td>{b.value}</td>
              <td>{b.formula}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

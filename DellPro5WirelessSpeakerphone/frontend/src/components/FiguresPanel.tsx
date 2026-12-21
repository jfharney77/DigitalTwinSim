import type { Figure } from "../types";

const BASIS_LABEL: Record<Figure["basis"], string> = {
  dell: "Dell",
  derived: "Dell's figures converted",
  assumed: "the twin's estimate",
};

// Every figure of the trace with whose it is.
export function FiguresPanel({ figures, figuresNote }: { figures: Figure[]; figuresNote: string }) {
  if (figures.length === 0) return null;
  return (
    <section className="an-card line-panel">
      <h2>Whose numbers these are</h2>
      <table className="host-table figures-table">
        <thead>
          <tr>
            <th>Figure</th>
            <th>Value</th>
            <th>Whose</th>
          </tr>
        </thead>
        <tbody>
          {figures.map((f) => (
            <tr key={f.id} className={`basis-${f.basis}`}>
              <td>
                {f.label}
                {f.note && <span className="host-terms">{f.note}</span>}
              </td>
              <td>{f.value}</td>
              <td>{BASIS_LABEL[f.basis]}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">{figuresNote}</p>
    </section>
  );
}

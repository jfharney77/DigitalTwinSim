import type { Scenario, SymptomRow } from "../types";

export function ScenarioPicker({
  scenarios,
  scenario,
  onPick,
}: {
  scenarios: Scenario[];
  scenario: string;
  onPick: (id: string) => void;
}) {
  if (scenarios.length === 0) return null;
  return (
    <section className="an-panel">
      <h2>Scenario</h2>
      <div className="btnrow scenario-chips" role="group" aria-label="Scenario">
        {scenarios.map((s) => (
          <button
            key={s.id}
            className={s.id === scenario ? "primary" : ""}
            aria-pressed={s.id === scenario}
            onClick={() => onPick(s.id)}
          >
            {s.name}
          </button>
        ))}
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        {scenarios.find((s) => s.id === scenario)?.summary}
      </div>
    </section>
  );
}

// What an owner could notice, on three steps of the same load.
export function SymptomTable({ rows }: { rows: SymptomRow[] }) {
  if (rows.length === 0) return null;
  const v = (n: number, unit: string) => (unit ? `${n} ${unit}` : `${n}`);
  return (
    <div className="symptoms">
      <h2>What you would notice</h2>
      <table className="fit-table">
        <thead>
          <tr>
            <th>At peak load</th>
            <th>Clean</th>
            <th>Half lost</th>
            <th>Fans sped up</th>
            <th>What it tells you</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id} data-symptom={r.id}>
              <td>{r.label}</td>
              <td>{v(r.clean, r.unit)}</td>
              <td>{v(r.clogged, r.unit)}</td>
              <td>{v(r.recovered, r.unit)}</td>
              <td>{r.note}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="mini">
        The share of flow a dirty filter takes away is an estimate, taken to
        be the same at every fan speed. Real loss depends on each fan's
        pressure curve, which Dell does not publish. The twin has no graphics
        card temperature, so it reports the floor air and does not turn it
        into degrees.
      </div>
    </div>
  );
}

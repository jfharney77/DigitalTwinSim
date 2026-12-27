// TI-067: the dark-port decision table, and the two builds' sequences for the
// chosen cause. Data is backend/app/diagnosis.py; nothing is computed here.
import type { DiagnosisResponse } from "../types";

export function DiagnosisPanel({
  diagnosis,
  cause,
  stepIndex,
}: {
  diagnosis: DiagnosisResponse;
  cause: string;
  stepIndex: number;
}) {
  const chosen = diagnosis.causes.find((c) => c.id === cause);
  return (
    <section className="diagnosis-panel">
      <h3>{diagnosis.title}</h3>
      <p>{diagnosis.summary}</p>
      <table className="diagnosis-table">
        <thead>
          <tr>
            <th>Ports down together</th>
            <th>Candidates</th>
            <th>First action</th>
            <th>Field repair</th>
          </tr>
        </thead>
        <tbody>
          {diagnosis.table.map((r) => (
            <tr key={r.portsDown} className={r.portsDown === 1 ? "diagnosis-here" : undefined}>
              <td>{r.portsDown}</td>
              <td>{r.candidates.join(", ")}</td>
              <td>{r.firstAction}</td>
              <td>{r.fieldRepair}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {chosen && (
        <div className="diagnosis-sequences">
          {[
            { title: "This switch", steps: chosen.steps, current: stepIndex - 1 },
            { title: "Pluggable build", steps: chosen.pluggableSteps, current: -1 },
          ].map((col) => (
            <div key={col.title}>
              <h4>
                {col.title}: {col.steps.length} actions
              </h4>
              <ul>
                {col.steps.map((s, i) => (
                  <li key={s} className={i === col.current ? "diagnosis-now" : undefined}>
                    {s}
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      )}
      {diagnosis.notes.map((n) => (
        <p key={n} className="diagnosis-note">
          {n}
        </p>
      ))}
    </section>
  );
}

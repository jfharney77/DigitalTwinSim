import type { ScenarioInfo } from "../types";
import { count } from "../controllerGlyphs";

// Which ending plays on the trace page. The counts beside each button come
// from that scenario's own run (GET /api/scenarios).
export function ScenarioPanel({
  scenarios,
  current,
  onPick,
}: {
  scenarios: ScenarioInfo[];
  current: string | null;
  onPick: (id: string | null) => void;
}) {
  if (scenarios.length === 0) return null;
  return (
    <div className="an-panel scenario-panel">
      <h2>When it goes wrong</h2>
      <div className="btnrow">
        <button
          className={current === null ? "primary" : ""}
          aria-pressed={current === null}
          onClick={() => onPick(null)}
        >
          Server restarts normally
        </button>
        {scenarios.map((s) => (
          <button
            key={s.id}
            className={current === s.id ? "primary" : ""}
            aria-pressed={current === s.id}
            onClick={() => onPick(s.id)}
          >
            {s.title}
          </button>
        ))}
      </div>
      <table className="contract-table">
        <thead>
          <tr>
            <th>After a controller that will not start</th>
            <th>On drives</th>
            <th>Lost</th>
          </tr>
        </thead>
        <tbody>
          {scenarios.map((s) => (
            <tr key={s.id}>
              <td>
                {s.title}
                <span className="contract-terms">{s.summary}</span>
              </td>
              <td>{count(s.writesOnDrives)}</td>
              <td>{s.acknowledgedWritesLost > 0 ? count(s.acknowledgedWritesLost) : "none"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

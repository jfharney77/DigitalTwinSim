import type { ScenarioInfo } from "../types";

// Which trace plays on the fabric page: the correct build, or a failure.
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
          Both fabrics zoned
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
      {scenarios.map((s) => (
        <p className="mini" key={s.id}>
          {s.summary}
        </p>
      ))}
    </div>
  );
}

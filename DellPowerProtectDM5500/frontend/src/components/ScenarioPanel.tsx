import type { ScenarioInfo } from "../types";

// Which order plays on the trace page: cache SSD first, or hard drives first.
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
      <h2>Order of work</h2>
      <div className="btnrow">
        <button
          className={current === null ? "primary" : ""}
          aria-pressed={current === null}
          onClick={() => onPick(null)}
        >
          The cache SSD goes in first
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
          {s.title}: {s.summary}
        </p>
      ))}
      <p className="mini">
        Both orders use the same parts and end in the same place.
      </p>
    </div>
  );
}

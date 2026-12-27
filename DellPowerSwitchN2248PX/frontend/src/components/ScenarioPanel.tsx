import type { ScenarioInfo } from "../types";

// Which run plays on the trace page: the default, or another run.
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
      <h2>Other runs</h2>
      <div className="btnrow">
        <button
          className={current === null ? "primary" : ""}
          aria-pressed={current === null}
          onClick={() => onPick(null)}
        >
          Reserve by class, move to 240 V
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
        Each run replays the same closet. The feeds and Dell's budgets are
        the same in all of them; what changes is how a port's share is
        reserved, or whether the circuit is ever moved.
      </p>
    </div>
  );
}

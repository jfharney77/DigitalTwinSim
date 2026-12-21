import type { ScenarioInfo } from "../types";

// Which build plays on the trace page: the default pair, or another build.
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
      <h2>Other builds</h2>
      <div className="btnrow">
        <button
          className={current === null ? "primary" : ""}
          aria-pressed={current === null}
          onClick={() => onPick(null)}
        >
          Pair link on two 100 GbE ports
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
        Each build reruns the same story. Where the pair link goes is a
        design choice, not Dell guidance.
      </p>
    </div>
  );
}

import type { ScenarioInfo } from "../types";

// Which trace the power-on page plays (GET /api/scenarios).
export function ScenarioPicker({
  scenarios,
  value,
  onChange,
}: {
  scenarios: ScenarioInfo[];
  value: string;
  onChange: (id: string) => void;
}) {
  if (scenarios.length === 0) return null;
  const current = scenarios.find((s) => s.id === value);
  return (
    <div className="scenario-picker">
      <div className="btnrow" role="group" aria-label="What to play">
        {scenarios.map((s) => (
          <button
            key={s.id}
            className={s.id === value ? "active" : ""}
            aria-pressed={s.id === value}
            onClick={() => onChange(s.id)}
          >
            {s.name}
          </button>
        ))}
      </div>
      {current && <p className="mini">{current.summary}</p>}
    </div>
  );
}

import type { Population, PopulationId } from "../types";

// Two buttons, one per card population. The names and counts are the
// backend's (anatomy.populations); nothing here knows what a population is.
export function PopulationSwitch({
  populations,
  value,
  onChange,
}: {
  populations: Population[];
  value: PopulationId;
  onChange: (id: PopulationId) => void;
}) {
  return (
    <div className="pop-switch" role="group" aria-label="Card population">
      {populations.map((p) => (
        <button
          key={p.id}
          className={p.id === value ? "active" : ""}
          aria-pressed={p.id === value}
          onClick={() => onChange(p.id)}
        >
          {p.name}
        </button>
      ))}
    </div>
  );
}

import type { ScenarioInfo } from "../types";

// Whether the repair asks what is on the disk. The stories and their text come
// from /api/scenarios; the plain repair is the default and does not model it.

export function DrivePicker({
  scenarios,
  scenario,
  onSelect,
}: {
  scenarios: ScenarioInfo[];
  scenario: string | null;
  onSelect: (id: string | null) => void;
}) {
  if (scenarios.length === 0) return null;
  const rows = [
    {
      id: null,
      title: "Encryption not modelled",
      summary: "The plain repair: nothing asks for a key.",
    },
    ...scenarios,
  ];
  return (
    <section className="an-panel build-picker drive-picker">
      <h2>If the drive is encrypted</h2>
      {rows.map((s) => (
        <button
          key={s.id ?? "plain"}
          className={`build-row${scenario === s.id ? " active" : ""}`}
          aria-pressed={scenario === s.id}
          onClick={() => onSelect(s.id)}
        >
          <span>{s.title}</span>
          <span>{s.summary}</span>
        </button>
      ))}
    </section>
  );
}

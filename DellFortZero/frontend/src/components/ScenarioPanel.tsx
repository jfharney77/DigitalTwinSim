import type { ScenarioInfo } from "../types";

// Which trace plays on the trace page, and for the outage which ending.
export function ScenarioPanel({
  scenarios,
  current,
  bypass,
  onPick,
}: {
  scenarios: ScenarioInfo[];
  current: string | null;
  bypass: boolean;
  onPick: (scenario: string | null, bypass: boolean) => void;
}) {
  if (scenarios.length === 0) return null;
  const info = scenarios.find((s) => s.id === current) ?? null;
  return (
    <section className="an-panel scenario-panel">
      <h2>What if</h2>
      <div className="btnrow">
        <button aria-pressed={current === null} onClick={() => onPick(null, false)}>
          One request
        </button>
        {scenarios.map((s) => (
          <button
            key={s.id}
            aria-pressed={current === s.id}
            onClick={() => onPick(s.id, bypass)}
          >
            {s.title}
          </button>
        ))}
      </div>
      {info && (
        <>
          <h2>Ending</h2>
          <div className="btnrow">
            <button aria-pressed={!bypass} onClick={() => onPick(info.id, false)}>
              Wait for recovery
            </button>
            <button aria-pressed={bypass} onClick={() => onPick(info.id, true)}>
              Enable a bypass rule
            </button>
          </div>
          {info.sources.map((s) => (
            <p className="mini" key={s.url}>
              <a href={s.url} target="_blank" rel="noreferrer">
                {s.label}
              </a>
            </p>
          ))}
        </>
      )}
    </section>
  );
}

import type { BuildChoice, ScenarioInfo } from "../types";

// Under a failure trace: the one build decision it turns on, with each
// outcome as the backend computed it, and what the scenario rests on.
export function FailurePanel({
  scenario,
  builds,
  onScenario,
}: {
  scenario: ScenarioInfo;
  builds: BuildChoice[];
  onScenario: (id: string) => void;
}) {
  return (
    <section className="failure-panel">
      <h3>Where does the heartbeat run?</h3>
      <div className="build-choices">
        {builds.map((b) => (
          <button
            key={b.scenarioId}
            className={b.scenarioId === scenario.id ? "build-choice active" : "build-choice"}
            aria-pressed={b.scenarioId === scenario.id}
            onClick={() => onScenario(b.scenarioId)}
          >
            <strong>{b.label}</strong>
            <span>{b.outcome}</span>
            <span>
              primaries {b.leavesClaimingPrimary} · capacity {b.capacityPercent}% · bonds down{" "}
              {b.bondsDown} · tables {b.pairConsistent ? "in step" : "not shared"}
            </span>
          </button>
        ))}
      </div>
      <p className="mini">{scenario.basis}</p>
      <ul className="mini">
        {scenario.sources.map((s) => (
          <li key={s.url}>
            <a href={s.url} target="_blank" rel="noreferrer">
              {s.label}
            </a>
          </li>
        ))}
      </ul>
    </section>
  );
}

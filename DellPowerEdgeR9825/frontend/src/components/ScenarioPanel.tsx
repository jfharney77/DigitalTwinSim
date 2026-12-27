import type { Scenario } from "../types";

export const HEALTHY = "consolidation";
export const PAIR = "one-of-two-fails";

/** The hash is the source of truth for the scenario; the picker rewrites it. */
export function scenarioHash(scenario: string, dimm: string): string {
  if (scenario === HEALTHY) return "";
  return `scenario=${scenario}${scenario === PAIR && dimm === "128" ? "&dimm=128" : ""}`;
}

export function ScenarioPanel({
  scenarios,
  scenario,
  dimm,
}: {
  scenarios: Scenario[];
  scenario: string;
  dimm: string;
}) {
  const go = (s: string, d: string) => {
    window.location.hash = scenarioHash(s, d);
  };
  const chosen = scenarios.find((s) => s.id === scenario);
  return (
    <section className="an-panel">
      <h2>Scenario</h2>
      <select
        aria-label="Scenario"
        value={scenario}
        onChange={(e) => go(e.target.value, dimm)}
        style={{ width: "100%" }}
      >
        {scenarios.map((s) => (
          <option key={s.id} value={s.id}>
            {s.name}
          </option>
        ))}
      </select>
      {scenario === PAIR && (
        <div className="btnrow" role="group" aria-label="DIMM size, 32 per server">
          {["128", "256"].map((d) => (
            <button key={d} className={d === dimm ? "primary" : ""} aria-pressed={d === dimm}
              onClick={() => go(scenario, d)}>
              32 × {d} GB
            </button>
          ))}
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>{chosen?.summary}</div>
    </section>
  );
}

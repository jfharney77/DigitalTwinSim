import type { ScenarioClock, ScenarioInfo, ScenarioResponse } from "../types";

export const HAPPY = "delivery";

export function ScenarioPanel({
  scenarios,
  scenario,
}: {
  scenarios: ScenarioInfo[];
  scenario: string;
}) {
  const chosen = scenarios.find((s) => s.id === scenario);
  return (
    <section className="an-panel">
      <h2>Scenario</h2>
      <select
        aria-label="Scenario"
        value={scenario}
        // The hash is the source of truth; the picker rewrites it.
        onChange={(e) => {
          const id = e.target.value;
          window.location.hash = id === HAPPY ? "" : `scenario=${id}`;
        }}
        style={{ width: "100%" }}
      >
        {scenarios.map((s) => (
          <option key={s.id} value={s.id}>
            {s.name}
          </option>
        ))}
      </select>
      <div className="mini" style={{ marginTop: 8 }}>{chosen?.summary}</div>
    </section>
  );
}

// Site hours until the held rack is live, with the factory record and without.
export function ScenarioClocks({ run }: { run: ScenarioResponse }) {
  const longest = Math.max(...run.clocks.map((c: ScenarioClock) => c.siteHours));
  const pct = (h: number) => `${(100 * h) / longest}%`;
  return (
    <section className="scenario-clocks" aria-label="Two clocks for the held rack">
      <h3>When the held rack goes live</h3>
      <p>Failed link: {run.failedLinkLabel}.</p>
      {run.clocks.map((c) => (
        <div key={c.id} className="scenario-clock" data-clock={c.id}>
          <div className="stat">
            <span>{c.label}</span>
            <span>
              {c.siteHours} h, {c.hoursOverClaim} h over
            </span>
          </div>
          <div className="scenario-bar">
            <i style={{ width: pct(c.siteHours) }} />
          </div>
        </div>
      ))}
      <div className="stat">
        <span>Dell's claim, delivery to live</span>
        <span>{run.claimHours} h</span>
      </div>
      <div className="scenario-bar claim">
        <i style={{ width: pct(run.claimHours) }} />
      </div>
      <p className="mini">{run.clockNote}</p>
    </section>
  );
}

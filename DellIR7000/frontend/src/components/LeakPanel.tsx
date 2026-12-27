import type { LeakOrder, Scenario, ThermalState } from "../types";

// The scale of the plate bar, in °C. The trip mark is the twin's assumed
// running temperature plus its assumed margin (backend/app/scenarios.py).
const LOW = 30;
const HIGH = 90;
const TRIP = 80;

const pct = (c: number) =>
  `${Math.max(0, Math.min(100, ((c - LOW) / (HIGH - LOW)) * 100))}%`;

export function ScenarioPicker({
  scenarios,
  scenario,
  order,
  onPick,
}: {
  scenarios: Scenario[];
  scenario: string;
  order: LeakOrder;
  onPick: (scenario: string, order: LeakOrder) => void;
}) {
  if (scenarios.length === 0) return null;
  const current = scenarios.find((s) => s.id === scenario);
  return (
    <section className="an-panel">
      <h2>Scenario</h2>
      <div className="btnrow">
        {scenarios.map((s) => (
          <button
            key={s.id}
            className={s.id === scenario ? "primary" : ""}
            aria-pressed={s.id === scenario}
            onClick={() => onPick(s.id, order)}
          >
            {s.name}
          </button>
        ))}
      </div>
      {current && (
        <div className="mini" style={{ marginTop: 8 }}>
          {current.summary}
        </div>
      )}
      {scenario !== "healthy" && (
        <div className="btnrow leak-order" role="group" aria-label="Order of response">
          {(["power-first", "valve-first"] as LeakOrder[]).map((o) => (
            <button
              key={o}
              className={o === order ? "primary" : ""}
              aria-pressed={o === order}
              onClick={() => onPick(scenario, o)}
            >
              {o === "power-first" ? "Cut power first" : "Close valves first"}
            </button>
          ))}
        </div>
      )}
    </section>
  );
}

export function PlateBar({ state }: { state: ThermalState }) {
  if (state.bayPlateC === undefined) return null;
  const hot = state.bayPlateC >= TRIP;
  return (
    <div className="plate-bar">
      <div className="plate-bar-head">
        <span>Bay 3 plate temperature</span>
        <strong>{state.bayPlateC} °C</strong>
      </div>
      <div
        className="plate-track"
        role="meter"
        aria-label="Bay 3 plate temperature"
        aria-valuemin={LOW}
        aria-valuemax={HIGH}
        aria-valuenow={state.bayPlateC}
      >
        <div
          className={hot ? "plate-fill hot" : "plate-fill"}
          style={{ width: pct(state.bayPlateC) }}
        />
        <div className="plate-trip" style={{ left: pct(TRIP) }} />
      </div>
      <div className="mini">
        Trip at {TRIP} °C (assumed). Coolant lost: {state.coolantLostL} L.
        {state.tripSeconds != null &&
          ` Time from valves closing to trip: ${state.tripSeconds} s.`}
      </div>
    </div>
  );
}

import { watts } from "../cart";
import type { ClassroomState, DaySummary, Scenario } from "../types";

export function ScenarioPicker({
  scenarios,
  scenario,
  onPick,
}: {
  scenarios: Scenario[];
  scenario: string;
  onPick: (id: string) => void;
}) {
  if (scenarios.length === 0) return null;
  return (
    <section className="an-panel">
      <h2>Scenario</h2>
      <div className="btnrow scenario-chips" role="group" aria-label="Scenario">
        {scenarios.map((s) => (
          <button
            key={s.id}
            className={s.id === scenario ? "primary" : ""}
            aria-pressed={s.id === scenario}
            onClick={() => onPick(s.id)}
          >
            {s.name}
          </button>
        ))}
      </div>
      <div className="mini scenario-summary" style={{ marginTop: 8 }}>
        {scenarios.find((s) => s.id === scenario)?.summary}
      </div>
    </section>
  );
}

// 8.25 -> "8 h 15 min"
export function clock(hours: number): string {
  const minutes = Math.round(hours * 60);
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  return m === 0 ? `${h} h` : `${h} h ${m} min`;
}

export function cartVerdict(state: ClassroomState): string {
  if (!state.plugged) return "The laptops are in class and the cart is empty.";
  if (state.phase === "full") return "Every pack is full. The cart draws nothing.";
  if (state.overBreaker) return "Over the breaker's rating.";
  if (state.overLimit)
    return "Over the 80% figure, under the breaker's rating. Boost power is running.";
  return "Inside the 80% figure.";
}

export function ClassroomCounters({
  state,
  summary,
  stepIndex,
  stepCount,
}: {
  state: ClassroomState | null;
  summary: DaySummary | null;
  stepIndex: number;
  stepCount: number;
}) {
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat">
        <span>time since the first lesson</span>
        <span>{state ? clock(state.tH) : "—"}</span>
      </div>
      <div className="stat">
        <span>one pack</span>
        <span className="hero pack-pct">{state ? `${state.packPct.toFixed(1)}%` : "—"}</span>
      </div>
      {state && (
        <div className="mini runtime-sum">
          {state.packWh.toFixed(1)} Wh of {state.usableWh.toFixed(1)} Wh at the end of this
          step.{" "}
          {state.plugged
            ? `Charging at ${state.unitPackW.toFixed(1)} W into the pack.`
            : `Drawing ${state.systemWatts.toFixed(1)} W (estimate); ${state.drawnWh.toFixed(
                1,
              )} Wh used so far.`}
        </div>
      )}
      <div className="stat">
        <span>cart at the wall</span>
        <span className={state?.overLimit ? "hero cart-w cart-over" : "hero cart-w"}>
          {state ? `${watts(state.cartPeakW)} W` : "—"}
        </span>
      </div>
      {state && (
        <div className="mini runtime-sum cart-line">
          {state.plugged && state.phase !== "full"
            ? `${state.unitsCharging} charging, ${state.unitsFull} full. Highest minute ${watts(
                state.cartPeakW,
              )} W, ${state.cartPeakAmps.toFixed(1)} A; step average ${watts(
                state.cartWallW,
              )} W. `
            : ""}
          {cartVerdict(state)} Limit {watts(state.cartLimitW)} W, breaker{" "}
          {watts(state.breakerW)} W.
        </div>
      )}
      {summary && (
        <>
          <div className="stat">
            <span>left at the end of the day</span>
            <span>
              {summary.leftWh.toFixed(1)} Wh, {summary.leftPct.toFixed(1)}%
            </span>
          </div>
          <div className="stat">
            <span>cart peak</span>
            <span>
              {watts(summary.cartPeakW)} W, {summary.cartPeakAmps.toFixed(1)} A
            </span>
          </div>
          <div className="stat">
            <span>over the 80% figure</span>
            <span>{summary.minutesOverLimit} min</span>
          </div>
          <div className="stat">
            <span>plugged in to all full</span>
            <span>{summary.minutesToFull} min</span>
          </div>
          <div className="stat">
            <span>from the wall / into the packs</span>
            <span>
              {watts(summary.wallWh)} / {watts(summary.storedWh)} Wh
            </span>
          </div>
          <div className="mini">
            Times are in 15-minute steps. Every watt here rests on estimates; the cart page
            lists them.
          </div>
        </>
      )}
    </div>
  );
}

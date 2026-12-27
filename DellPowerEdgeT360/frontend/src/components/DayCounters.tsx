import type { CategoryLimit, TowerState } from "../types";

export function DayCounters({
  state,
  stepIndex,
  stepCount,
  categories,
}: {
  state: TowerState | null;
  stepIndex: number;
  stepCount: number;
  categories: CategoryLimit[];
}) {
  const sound =
    state && state.operatingBels !== null
      ? `${state.idleBels!.toFixed(1)} / ${state.operatingBels.toFixed(1)} B`
      : "not running";
  return (
    <>
      <div className="an-panel">
        <h2>Telemetry</h2>
        <div className="stat">
          <span>step</span>
          <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
        </div>
        <div className="stat">
          <span>rooms ruled out</span>
          <span className="hero">{state ? state.roomsRuledOut : 0}</span>
        </div>
        <div className="stat">
          <span>build</span>
          <span>{state ? state.buildName : "—"}</span>
        </div>
        <div className="stat">
          <span>sound power, idle / operating</span>
          <span>{sound}</span>
        </div>
        <div className="stat">
          <span>sound at the bystander</span>
          <span>
            {state && state.operatingDba !== null
              ? `${state.operatingDba} dB(A)`
              : "not published"}
          </span>
        </div>
        <div className="stat">
          <span>supplies</span>
          <span>{state ? `${state.supplyCount} × ${state.supply}` : "—"}</span>
        </div>
        <div className="stat">
          <span>supply's maximum input</span>
          <span>
            {state && state.wallVolts > 0
              ? `${state.supplyMaxAmps} A of ${state.socketLimitAmps} A`
              : "unplugged"}
          </span>
        </div>
        <div className="stat">
          <span>graphics card</span>
          <span>
            {state && state.cardWatts > 0
              ? `${state.cardWatts} W${state.powerCapped ? ", capped" : ""}, own fan`
              : "none"}
          </span>
        </div>
        <div className="stat">
          <span>Dell tables read</span>
          <span>{state ? state.tables.join(", ") : "—"}</span>
        </div>
        <div className="mini" style={{ marginTop: 8 }}>
          Every figure is Dell&apos;s or arithmetic on Dell&apos;s. The amperes
          are the supply&apos;s published maximum, not a measured draw; the 12 A
          limit is 80% of a 15 A breaker, North American practice.
        </div>
      </div>
      <div className="an-panel">
        <h2>Rooms</h2>
        <div className="room-ladder">
          {categories.map((c) => {
            const cat = state?.acousticCategory ?? 0;
            const ruled = cat > 0 && c.category < cat;
            const current = c.category === cat;
            return (
              <div
                key={c.category}
                className={`room-rung${ruled ? " ruled-out" : ""}${current ? " current" : ""}`}
                title={c.meaning}
              >
                <span>
                  {c.category}. {c.name}
                </span>
                <span>{ruled ? "ruled out" : current ? "this build" : "allowed"}</span>
              </div>
            );
          })}
        </div>
        <div className="mini" style={{ marginTop: 8 }}>
          {state && state.acousticCategory > 0
            ? "A build may stand in its own category's room and any noisier one."
            : "Nothing is running, so no room is ruled out."}
        </div>
      </div>
    </>
  );
}

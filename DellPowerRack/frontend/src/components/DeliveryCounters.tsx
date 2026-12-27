import type { AnyState, DeliveryState } from "../types";

const PHASE_LABEL: Record<AnyState["phase"], string> = {
  order: "ordered",
  integrate: "factory integration",
  burnin: "factory end-to-end test",
  ship: "in transit",
  position: "positioning on site",
  power: "landing power",
  coolant: "joining facility water",
  uplinks: "plugging in uplinks",
  verify: "rechecking each rack",
  online: "online",
  "verify-fails": "one recheck fails",
  "two-online": "two racks online",
  reseat: "reseating a cable",
  reverify: "rechecking the held rack",
};

const LOCATION_LABEL: Record<DeliveryState["location"], string> = {
  factory: "Dell factory",
  transit: "in transit",
  site: "customer site",
};

export function DeliveryCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: AnyState | null;
  stepIndex: number;
  stepCount: number;
}) {
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <div className="stat">
        <span>phase</span>
        <span>{state ? PHASE_LABEL[state.phase] : "—"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat">
        <span>where the racks are</span>
        <span>{state ? LOCATION_LABEL[state.location] : "—"}</span>
      </div>
      <div className="stat">
        <span>connections made at the factory</span>
        <span>{state ? state.connectionsMadeAtFactory : 0}</span>
      </div>
      <div className="stat">
        <span>connections made on site</span>
        <span>{state ? state.connectionsMadeOnSite : 0}</span>
      </div>
      <div className="stat hero-zero">
        <span>in-rack connections made on site</span>
        <span>{state ? state.inRackConnectionsMadeOnSite : 0}</span>
      </div>
      {state?.remadeConnections && (
        <div className="stat">
          <span>connections remade on site</span>
          <span>{state.remadeConnections.length}</span>
        </div>
      )}
      <div className="stat">
        <span>site landings remaining</span>
        <span>{state ? state.siteConnectionsRemaining : "—"}</span>
      </div>
      <div className="stat">
        <span>racks passed factory test</span>
        <span>{state ? `${state.racksValidated} / 3` : "0 / 3"}</span>
      </div>
      <div className="stat">
        <span>racks online</span>
        <span>{state ? `${state.racksOnline} / 3` : "0 / 3"}</span>
      </div>
      <div className="stat">
        <span>switching online</span>
        <span>{state ? `${state.switchingTbps.toFixed(1)} Tb/s` : "0.0 Tb/s"}</span>
      </div>
      <div className="stat">
        <span>hours since delivery</span>
        <span>{state ? `${state.siteHours.toFixed(1)} h` : "0.0 h"}</span>
      </div>
      <div className="stat">
        <span>hours since order (illustrative)</span>
        <span>{state ? `${state.elapsedHours.toFixed(1)} h` : "0.0 h"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        In-rack connections made on site is counted from the engine's
        connection ledger{state?.remadeConnections
          ? ". One remade link ends the zero; it is counted again as work on site, not as a new connection"
          : " and is zero on every step"}. The 70 and 8 are this
        drawing's counts; Dell has not published cable counts. Six and a
        half hours from delivery to live workloads is Dell's claim, and
        the split between site steps is illustrative, as is every factory
        duration. The three racks had different availability dates in
        2026, so delivering all three together is a scenario.
      </div>
    </div>
  );
}

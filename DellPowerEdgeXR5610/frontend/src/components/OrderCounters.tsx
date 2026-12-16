import type { OrderPhase, OrderState } from "../types";

const PHASE_LABEL: Record<OrderPhase, string> = {
  order: "the order form",
  rack: "racked",
  "power-on": "powered",
  warm: "the cabinet warming",
  filter: "the bezel filter",
  "psu-failed": "a supply has failed",
  cooled: "the cabinet cooled",
  replaced: "the pair restored",
};

// Every number here is a field of the trace step (backend/app/engine.py and
// rules.py); nothing is computed in the frontend.
export function OrderCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: OrderState | null;
  stepIndex: number;
  stepCount: number;
}) {
  const other = state?.chassis === "front" ? "rear" : "front";
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <div className="stat">
        <span>phase</span>
        <span>{state ? PHASE_LABEL[state.phase] : "none"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "0 / 0"}</span>
      </div>
      <div className="stat">
        <span>chassis</span>
        <span className="xr-chassis">{state?.chassisChosen ? `${state.chassis} accessed` : "not chosen yet"}</span>
      </div>
      <div className="stat">
        <span>cabinet inlet</span>
        <span>{state && state.ambientC > 0 ? `${state.ambientC} °C` : "not racked"}</span>
      </div>
      <div className="stat">
        <span>this chassis&apos;s line</span>
        <span className="xr-ceiling">{state?.chassisChosen ? `${state.ceilingC} °C` : "none yet"}</span>
      </div>
      {state?.ceilingNowC !== undefined && (
        <>
          <div className="stat xr-hero">
            <span>line with the supplies working now</span>
            <span className="xr-ceiling-now">{state.ceilingNowC} °C</span>
          </div>
          <div className="stat">
            <span>server</span>
            <span className="xr-server">{state.serverUp ? "up" : "not powered"}</span>
          </div>
        </>
      )}
      <div className="stat">
        <span>the {other} chassis&apos;s line</span>
        <span>{state?.chassisChosen ? `${state.otherCeilingC} °C` : "none yet"}</span>
      </div>
      <div className="stat">
        <span>orientation cost</span>
        <span className="xr-cost">{state ? `${state.orientationCostC} °C` : "0 °C"}</span>
      </div>
      <div className="stat xr-hero">
        <span>parts running above their line</span>
        <span className="xr-above">{state?.partsRunningAboveTheirLine ?? 0}</span>
      </div>
      {state?.partsAboveTheirLine && state.partsAboveTheirLine.length > 0 && (
        <div className="stat">
          <span>above its line</span>
          <span className="xr-above-part">
            {state.partsAboveTheirLine.map((p) => (p === "psu-single" ? "the supply configuration (one supply)" : p)).join(", ")}
          </span>
        </div>
      )}
      <div className="stat">
        <span>the same build in the {other} chassis</span>
        <span className="xr-other-above">{state?.otherChassisPartsAboveTheirLine ?? 0}</span>
      </div>
      <div className="stat">
        <span>at their line</span>
        <span>{state && state.partsAtTheirLine.length > 0 ? state.partsAtTheirLine.join(", ") : "none"}</span>
      </div>
      <div className="stat">
        <span>feed</span>
        <span>{state?.feed ? `${state.feed}, ${state.psusOnline} ${state.psusOnline === 1 ? "supply" : "supplies"}` : "off"}</span>
      </div>
      <div className="stat">
        <span>filter change due</span>
        <span>{state?.filterChangeDue ? "yes (bezel sensor)" : "no"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Every line is a lookup in Dell&apos;s XR5610 thermal restriction
        tables, read through a summary of the manual&apos;s web page. The 25
        °C cabinet and the warming steps are illustrative
        {state?.ceilingNowC !== undefined ? ", as is the 52 °C at which the supply fails" : ""}.
      </div>
    </div>
  );
}

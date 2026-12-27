import type { Arithmetic, BringUpPhase, RackState } from "../types";

const PHASE_LABEL: Record<BringUpPhase, string> = {
  off: "off — dry and dark",
  seat: "switches seated",
  fill: "flooding, venting nitrogen",
  verify: "flow verified",
  power: "busbar live",
  nos: "network OS booting",
  linktrain: "links training",
  traffic: "line rate",
  steady: "steady",
  flowlost: "pumps stopped",
  heating: "standing coolant warming",
  warning: "ASIC temperature warning",
  shutdown: "shut down",
  restore: "flow restored, power off",
  reverify: "flow verified again",
  repower: "busbar live again",
  relink: "links trained again",
};

const n = (x: number) => x.toLocaleString("en-US");

function fmtElapsed(s: number): string {
  if (s < 3600) return `t+${Math.round(s / 60)} min`;
  return `t+${Math.round(s / 360) / 10} h`;
}

export function BringUpCounters({
  state,
  arithmetic,
  stepIndex,
  stepCount,
}: {
  state: RackState | null;
  arithmetic: Arithmetic | null;
  stepIndex: number;
  stepCount: number;
}) {
  const a = arithmetic;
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
        <span>switches flooded</span>
        <span>{state ? `${state.switchesFlooded} / ${a?.switchesPerRack ?? 8}` : "—"}</span>
      </div>
      <div className="stat">
        <span>coolant flow</span>
        <span>{state ? `${state.flowLpm.toFixed(1)} l/min` : "—"}</span>
      </div>
      <div className="stat">
        <span>switch power</span>
        <span>{state ? `${n(state.itWatts)} W` : "—"}</span>
      </div>
      <div className="stat">
        <span>heat to liquid</span>
        <span>{state ? `${n(state.liquidWatts)} W` : "—"}</span>
      </div>
      <div className="stat">
        <span>heat to air</span>
        <span>
          <strong>{state ? `${n(state.airWatts)} W` : "—"}</strong>
        </span>
      </div>
      <div className="stat">
        <span>fans in the switches</span>
        <span>
          <strong>{state ? state.fansInRack : "—"}</strong>
        </span>
      </div>
      <div className="stat">
        <span>coolant rise</span>
        <span>
          {state ? (state.secondsSinceFlowLost != null ? "no flow" : `${state.coolantRiseC.toFixed(1)} °C`) : "—"}
        </span>
      </div>
      {state?.coolantTempC != null && (
        <div className="stat">
          <span>plate and coolant</span>
          <span>{state.coolantTempC.toFixed(1)} °C</span>
        </div>
      )}
      {state?.secondsSinceFlowLost != null && (
        <div className="stat">
          <span>since the pumps stopped</span>
          <span>{state.secondsSinceFlowLost.toFixed(1)} s</span>
        </div>
      )}
      <div className="stat">
        <span>links up</span>
        <span>{state ? `${n(state.linksUp)} / 1,024` : "—"}</span>
      </div>
      <div className="stat">
        <span>switching in service</span>
        <span>{state ? `${state.switchingTbps.toFixed(1)} Tb/s` : "—"}</span>
      </div>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? fmtElapsed(state.elapsedSeconds) : "t+0 min"}</span>
      </div>
      {a && (
        <table className="cmp-table">
          <thead>
            <tr>
              <th>eight switches</th>
              <th>SN6600-LD</th>
              <th>SN6600 air</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>fan units</td>
              <td className="cmp-ours">{a.fanUnitsPerSwitch * a.switchesPerRack}</td>
              <td>{a.airSiblingFanUnits * a.switchesPerRack}</td>
            </tr>
            <tr>
              <td>rack units</td>
              <td className="cmp-ours">{a.rackUnitsPerSwitch * a.switchesPerRack}U</td>
              <td>{a.airSiblingRackUnits * a.switchesPerRack}U</td>
            </tr>
            <tr>
              <td>typical power</td>
              <td className="cmp-ours">
                {n(a.switchTypicalWatts * a.switchesPerRack)} W
              </td>
              <td>{n(a.airSiblingTypicalWatts * a.switchesPerRack)} W</td>
            </tr>
            <tr>
              <td>heat leaves in</td>
              <td className="cmp-ours">liquid</td>
              <td>room air</td>
            </tr>
          </tbody>
        </table>
      )}
      {a && (
        <div className="mini formula">
          Rack flow = {a.switchesPerRack} × {a.switchFlowLpm} ={" "}
          {a.rackFlowLpm} l/min. Capacity = {a.switchesPerRack} ×{" "}
          {a.switchTbps} = {a.rackTbps} Tb/s. Coolant rise = watts ÷ (mass
          flow × heat capacity).
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Heat is routed by where each part sits on the map: a part with the
        cold plate under it gives its heat to liquid, anything else would
        give it to air, and nothing in this switch is off the plate. The fan
        count is eight times NVIDIA's listed figure, which is none.
        Per-switch power, flow and capacity are NVIDIA's; the split of watts
        between optics, ASIC and board, the coolant properties and the
        timings are illustrative. Warmth radiating from the chassis skin is
        not modelled.
      </div>
    </div>
  );
}

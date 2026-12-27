import type { Explain, SimState } from "../types";

// The instruments column: live readouts with margin bars, plus
// explain-mode cards that show the governing equation with live values
// substituted.

function substituted(id: string, s: SimState): string {
  switch (id) {
    case "approach":
      // The equation applies with the valve wide open; throttled, the
      // approach is whatever holds the setpoint, and the card says which.
      return s.facValveSaturated
        ? `valve wide open: ε = ${s.hxEffectiveness.toFixed(3)}, NTU = ${s.hxNtu.toFixed(2)}, UA = ${s.uaKwPerK.toFixed(1)} kW/K → supply heading for ${s.secSupplySteadyC.toFixed(1)} °C = ${s.facSupplyC.toFixed(1)} °C + ${(s.secSupplySteadyC - s.facSupplyC).toFixed(1)} K · now ${s.secSupplyC.toFixed(1)} °C`
        : `valve throttled to ${s.facValvePct.toFixed(0)}% to hold ${s.secSupplySteadyC.toFixed(1)} °C: approach ${s.approachC.toFixed(1)} K is a choice, not a limit (ε = ${s.hxEffectiveness.toFixed(3)}, UA = ${s.uaKwPerK.toFixed(1)} kW/K)`;
    case "loop-dt":
      return `ΔT = ${(s.secReturnC - s.secSupplyC).toFixed(1)} K at ${s.secFlowLpm.toFixed(0)} L/min carrying ${s.itLoadKw.toFixed(0)} kW · ${s.heatRemovedKw.toFixed(0)} kW crossing to facility water, ${s.storageKw.toFixed(0)} kW into the coolant`;
    case "pump-flow":
      return `${s.secFlowLpm.toFixed(0)} L/min from ${s.pumpsAlive} pump(s) at ${s.pumpSpeedPct.toFixed(0)}% → ${s.pumpPowerKw.toFixed(1)} kW`;
    case "chip-temp":
      return `settled: ${s.chipSteadyC.toFixed(1)} °C = ${s.secSupplyC.toFixed(1)} °C supply + ${((s.secReturnC - s.secSupplyC) / 2).toFixed(1)} K half rise + ${(s.chipSteadyC - s.secSupplyC - (s.secReturnC - s.secSupplyC) / 2).toFixed(1)} K cold plate (R_th ${s.rChipKPerKw.toFixed(3)} K/kW) · now ${s.chipTempC.toFixed(1)} °C, about 15 s behind`;
    case "strainer":
      return `strainer ${s.strainerDpKpa?.toFixed(1)} kPa at ${s.secFlowLpm.toFixed(0)} L/min · head ${s.pumpHeadKpa?.toFixed(1)} kPa · pumps at ${s.pumpSpeedPct.toFixed(0)}%`;
    case "dew-floor":
      return `margin = ${s.dewMarginC.toFixed(1)} K ${dewFloorBinding(s) ? "(floor holding)" : ""}`;
    default:
      return "";
  }
}

/** The dew floor is what holds the supply when the margin sits at its
 *  2 K minimum (dew_margin_c in the backend's constants table). */
function dewFloorBinding(s: SimState): boolean {
  return s.dewMarginC <= 2.05;
}

/** Seconds as m:ss, for the two countdowns. */
export function clock(seconds: number): string {
  const s = Math.max(0, Math.round(seconds));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

function MarginBar({ value, limit, label }: { value: number; limit: number; label: string }) {
  const pct = Math.max(0, Math.min(100, (value / limit) * 100));
  const hot = value > limit - 3;
  return (
    <div className="margin-bar" title={`${label}: ${value.toFixed(1)} °C of ${limit} °C`}>
      <div
        className="margin-fill"
        style={{
          width: `${pct}%`,
          background: hot ? "#c8281e" : pct > 80 ? "#e8c33d" : "#2596be",
        }}
      />
    </div>
  );
}

export function Instruments({
  state,
  explains,
  explainOn,
  policy,
  level,
}: {
  state: SimState | null;
  explains: Explain[];
  explainOn: boolean;
  policy: "coordinated" | "uncoordinated";
  level: number;
}) {
  const s = state;
  const plain = level <= 2;
  // With the controller's policy off there is no cap to report; showing
  // 100% would read as "the controller is fine".
  const capOff = policy === "uncoordinated";
  const ex = (id: string) => explains.find((e) => e.id === id);

  const Info = ({ id }: { id: string }) => {
    const e = ex(id);
    if (!explainOn || !e || !s) return null;
    return (
      <div className="mini explain-card">
        <div className="explain-eq">{e.equation}</div>
        <div className="explain-live">{substituted(id, s)}</div>
        <div>{e.explanation}</div>
        <div className="explain-chain">{e.inputs.join(" → ")}</div>
      </div>
    );
  };

  return (
    <div className="an-panel">
      <h2>Instruments</h2>
      {s?.capping && (
        <div className="mini rule-warning">
          ▼ {plain ? "Rack controller slowing every bank" : "IRC shedding"} — caps at {s.capPct.toFixed(0)}%
        </div>
      )}
      {s && s.trips > 0 && (
        <div className="mini rule-error">
          ■ {s.trips} tray bank{s.trips > 1 ? "s" : ""} tripped{plain ? " (shut themselves off)" : ""}
        </div>
      )}
      {s && !s.facilityCooling && (
        <div className="outage-readouts">
          <div className="mini rule-error">
            ■ {plain ? "Chillers stopped: nothing is making cold water" : "Chillers stopped"}
            {s.pumpsAlive === 0 ? " · coolant pumps dark" : ""}
            {!s.facilityPumpsOn ? " · facility pumps dark" : ""}
          </div>
          <div className="stat">
            <span>{plain ? "building water still circulating (the unit is rated to 40 °C)" : "circulating facility water (rated inlet 40 °C)"}</span>
            <span>{s.facilityWaterC == null ? "none" : `${s.facilityWaterC.toFixed(1)} °C`}</span>
          </div>
          <div className="stat">
            <span>{plain ? "time left before that water is too warm for the unit" : "rated range left (water to 40 °C)"}</span>
            <span className="rated-left">{s.ratedLeftS == null ? "—" : s.ratedLeftS <= 0 ? "passed" : clock(s.ratedLeftS)}</span>
          </div>
          <div className="stat">
            <span>{plain ? "time left before the chips reach 85 °C at this power" : "silicon budget left (to 85 °C at this heat)"}</span>
            <span className="ride-left">{s.rideThroughS == null ? "—" : s.rideThroughS <= 0 ? "spent" : clock(s.rideThroughS)}</span>
          </div>
          <div className="stat">
            <span>{plain ? "heat the water and coolant can still take" : "heat budget left"}</span>
            <span>{s.heatBudgetKj == null ? "—" : `${(s.heatBudgetKj / 1000).toFixed(1)} MJ`}</span>
          </div>
          <div className="stat">
            <span>{plain ? "work done since the stop (seconds at full speed)" : "work since the stop (full-load s; estimated clock law)"}</span>
            <span>{s.workFullS == null ? "—" : s.workFullS.toFixed(0)}</span>
          </div>
        </div>
      )}
      <div className="stat"><span>heat moved</span><span>{s ? `${s.heatRemovedKw.toFixed(0)} kW` : "—"}</span></div>
      <div className="stat"><span>{plain ? "energy delivered so far (heat moved, added up)" : "energy delivered"}</span><span>{s ? `${s.deliveredKwh.toFixed(1)} kWh` : "—"}</span></div>
      <div className="stat"><span>{plain ? "heat exchanger load (HX, of its 220 kW rating)" : "HX load (of 220 kW class)"}</span><span>{s ? `${s.hxLoadPct.toFixed(0)}%` : "—"}</span></div>
      <Info id="loop-dt" />
      <div className="stat"><span>facility supply → return (across the exchanger)</span><span>{s ? `${s.facSupplyC.toFixed(1)} → ${s.facReturnC.toFixed(1)} °C` : "—"}</span></div>
      <div className="stat"><span>{plain ? "facility water flow" : "facility flow"}</span><span>{s ? `${s.facFlowLpm.toFixed(0)} L/min` : "—"}</span></div>
      <div className="stat">
        <span>{plain ? "facility valve (how far open; fully open means no room left)" : "facility valve (of design flow)"}</span>
        <span className="fac-valve">{s ? `${s.facValvePct.toFixed(0)}%${s.facValveSaturated ? " · wide open" : ""}${s.facFlowCapPct < 100 ? ` · branch limit ${s.facFlowCapPct.toFixed(0)}%` : ""}` : "—"}</span>
      </div>
      <div className="stat"><span>coolant supply → return</span><span>{s ? `${s.secSupplyC.toFixed(1)} → ${s.secReturnC.toFixed(1)} °C` : "—"}</span></div>
      <div className="stat"><span>{plain ? "approach (coolant leaving the exchanger minus building water arriving)" : "approach (cold-end gap)"}</span><span>{s ? `${s.approachC.toFixed(1)} K` : "—"}</span></div>
      <div className="stat"><span>{plain ? "how much of the possible heat the exchanger moves" : "HX effectiveness ε · UA"}</span><span>{s ? `${s.hxEffectiveness.toFixed(2)} · ${s.uaKwPerK.toFixed(1)} kW/K${s.foulingPct > 0 ? ` · fouled +${s.foulingPct.toFixed(0)}%` : ""}` : "—"}</span></div>
      <div className="mini">
        {plain
          ? "With the valve fully open the gap is about 3 degrees at full load. A bigger gap with the valve part open is the box holding the rack's liquid at the temperature it was asked for."
          : "About 3 K at rated load with the valve wide open (an estimate inside the 2–5 K real units are rated at). Throttled, the approach is set by the supply setpoint."}
      </div>
      <Info id="approach" />
      <div className="stat"><span>coolant flow</span><span>{s ? `${s.secFlowLpm.toFixed(0)} L/min` : "—"}</span></div>
      <div className="stat">
        <span>pumps</span>
        <span>{s ? `${s.pumpSpeedPct.toFixed(0)}% · ${s.pumpsAlive} alive · ${s.pumpPowerKw.toFixed(1)} kW` : "—"}</span>
      </div>
      <Info id="pump-flow" />
      {s?.strainerDpKpa != null && (
        <div className="pressure-readouts">
          <div className="stat"><span>{plain ? "push needed to get through the strainer (assumed gauge)" : "strainer Δp (assumed gauge)"}</span><span className="strainer-dp">{s.strainerDpKpa.toFixed(1)} kPa</span></div>
          <div className="stat"><span>{plain ? "push through the rest of the cooling box" : "exchanger and piping Δp"}</span><span>{s.hxDpKpa?.toFixed(1)} kPa</span></div>
          <div className="stat"><span>{plain ? "push the pumps make round the whole loop" : "pump head"}</span><span>{s.pumpHeadKpa?.toFixed(1)} kPa</span></div>
          <Info id="strainer" />
        </div>
      )}
      <div className="stat"><span>hottest silicon</span><span>{s ? `${s.chipTempC.toFixed(1)} °C` : "—"}</span></div>
      {/* 87 °C: chip_trip_c in backend/app/constants.py (an estimate). */}
      {s && <MarginBar value={s.chipTempC} limit={87} label="trip margin" />}
      <Info id="chip-temp" />
      <div className="stat"><span>{plain ? "speed limit set by the rack controller (IRC) — 100% = no slowdown" : "IRC cap (Integrated Rack Controller; 100% = no slowdown)"}</span><span>{!s ? "—" : capOff ? "off" : `${s.capPct.toFixed(0)}%`}</span></div>
      <div className="stat"><span>{plain ? "banks of computers online" : "banks online"}</span><span>{s ? `${s.groupsOnline}/${s.groupsPresent}` : "—"}</span></div>
      <div className="stat">
        <span>{plain ? "dew-point margin (how far the coolant is above the temperature where pipes sweat)" : "dew-point margin"}</span>
        <span>{s ? `${s.dewMarginC.toFixed(1)} K${dewFloorBinding(s) ? " · floor" : ""}` : "—"}</span>
      </div>
      <Info id="dew-floor" />
      <div className="mini" style={{ marginTop: 6 }}>
        A simplified model: the C7000's 220 kW class is sourced from
        Dell's announcement; nearly every other constant is an estimate
        and labeled so in the backend's constants table. The point is
        the chain — facility water + approach + loop rise + cold plate
        = silicon.
      </div>
    </div>
  );
}

import type { PowerOnPhase, PowerOnState } from "../types";

const PHASE_LABEL: Record<PowerOnPhase, string> = {
  off: "off — dry and dark",
  fill: "loop filling",
  verify: "verifying every branch",
  power: "shelves energizing",
  wave: "releasing sleds in waves",
  post: "firmware and memory training",
  boot: "operating systems booting",
  fabric: "network cards linking",
  load: "ramping to full load",
  steady: "steady full load",
};

function fmtWatts(w: number): string {
  return w >= 10_000 ? `${Math.round(w / 100) / 10} kW` : `${w} W`;
}

function fmtInt(n: number): string {
  return n.toLocaleString("en-US");
}

export function PowerOnCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: PowerOnState | null;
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
        <span>cores online</span>
        <span>{state ? fmtInt(state.coresOnline) : "0"}</span>
      </div>
      <div className="stat">
        <span>cores the rack can pay for</span>
        <span>{state ? fmtInt(state.coresSupported) : "0"}</span>
      </div>
      <div className="stat">
        <span>sockets powered</span>
        <span>{state ? `${state.socketsPowered} / 144` : "0 / 144"}</span>
      </div>
      <div className="stat">
        <span>IT load</span>
        <span>{state ? fmtWatts(state.itWatts) : "0 W"}</span>
      </div>
      <div className="stat">
        <span>shelf capacity (N+1)</span>
        <span>{state ? fmtWatts(state.shelfCapacityWatts) : "0 W"}</span>
      </div>
      <div className="stat">
        <span>shelf headroom</span>
        <span>{state ? fmtWatts(state.shelfHeadroomWatts) : "0 W"}</span>
      </div>
      <div className="stat">
        <span>heat into cold plates</span>
        <span>{state ? fmtWatts(state.liquidWatts) : "0 W"}</span>
      </div>
      <div className="stat">
        <span>heat left in air</span>
        <span>{state ? fmtWatts(state.airWatts) : "0 W"}</span>
      </div>
      <div className="stat">
        <span>coolant flow</span>
        <span>{state ? `${state.flowLpm} L/min` : "0 L/min"}</span>
      </div>
      <div className="stat">
        <span>coolant rise</span>
        <span>{state ? `${state.coolantRiseC.toFixed(1)} °C` : "0.0 °C"}</span>
      </div>
      <div className="stat">
        <span>cluster fabric</span>
        <span>{state?.fabricUp ? "up" : "down"}</span>
      </div>
      <div className="stat">
        <span>elapsed (typical)</span>
        <span>{state ? `t+${state.elapsedSeconds}s` : "t+0s"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Cores online never exceeds the cores the rack can pay for, the load
        never exceeds the shelf capacity, and heat into the cold plates plus
        heat left in air equals the IT load on every step, exactly. The 72
        nodes per rack are the previous model's published figure, carried
        over; Dell has not published this one's. Watts, flow and temperature
        rise are illustrative.
      </div>
    </div>
  );
}

import type { Arithmetic, FabricPhase, FabricState } from "../types";

const PHASE_LABEL: Record<FabricPhase, string> = {
  off: "off — racked and cabled",
  power: "power and cooling up",
  nos: "SONiC booting",
  breakout: "breakout — radix set",
  linktrain: "links training",
  fabric: "fabric built",
  scale: "fabric growing",
  steady: "steady",
};

const n = (x: number) => x.toLocaleString("en-US");

function fmtElapsed(s: number): string {
  if (s < 3600) return `t+${s}s`;
  if (s < 86_400) return `t+${Math.round(s / 360) / 10}h`;
  return `t+${Math.round(s / 86_400)} days`;
}

export function FabricCounters({
  state,
  arithmetic,
  stepIndex,
  stepCount,
}: {
  state: FabricState | null;
  arithmetic: Arithmetic | null;
  stepIndex: number;
  stepCount: number;
}) {
  const built = !!state && state.tiers > 0;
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
        <span>ports per switch (radix)</span>
        <span>{state ? n(state.breakoutPorts) : "0"}</span>
      </div>
      <div className="stat">
        <span>endpoints reachable</span>
        <span>{state ? n(state.endpointsReachable) : "0"}</span>
      </div>
      <table className="cmp-table">
        <thead>
          <tr>
            <th>ports per switch</th>
            <th>Z9964F · 512</th>
            <th>51.2T · 256</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>tiers</td>
            <td className="cmp-ours">{built ? state!.tiers : "—"}</td>
            <td>{built ? state!.cfTiers : "—"}</td>
          </tr>
          <tr>
            <td>max switch hops</td>
            <td className="cmp-ours">{built ? state!.maxHops : "—"}</td>
            <td>{built ? state!.cfMaxHops : "—"}</td>
          </tr>
          <tr>
            <td>switches</td>
            <td className="cmp-ours">{built ? n(state!.switchesUsed) : "—"}</td>
            <td>{built ? n(state!.cfSwitches) : "—"}</td>
          </tr>
          <tr>
            <td>link ends (optics)</td>
            <td className="cmp-ours">{built ? n(state!.opticsUsed) : "—"}</td>
            <td>{built ? n(state!.cfOptics) : "—"}</td>
          </tr>
          <tr>
            <td>switch max power</td>
            <td className="cmp-ours">{built ? `${n(state!.fabricMaxKw)} kW` : "—"}</td>
            <td>{built ? `${n(state!.cfFabricMaxKw)} kW` : "—"}</td>
          </tr>
        </tbody>
      </table>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? fmtElapsed(state.elapsedSeconds) : "t+0s"}</span>
      </div>
      {arithmetic && (
        <div className="mini formula">
          Two-tier ceiling = radix² ÷ 2: {n(arithmetic.radix)}² ÷ 2 ={" "}
          {n(arithmetic.twoTierCeiling)}, against {n(arithmetic.cfRadix)}² ÷ 2 ={" "}
          {n(arithmetic.cfTwoTierCeiling)} for a 51.2 Tb/s chip at{" "}
          {arithmetic.linkGbps} Gb/s per port.
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Every fabric number is computed from the endpoint count, not typed
        in: switches = (2 × tiers − 1) × endpoints ÷ radix, links = tiers ×
        endpoints, hops = 2 × tiers − 1. Link ends count one transceiver per
        200 Gb/s link end. Power sums Dell's listed maximum per switch
        ({arithmetic ? n(arithmetic.switchMaxWatts) : "4,987"} W against{" "}
        {arithmetic ? n(arithmetic.cfSwitchMaxWatts) : "2,848"} W), a
        nameplate ceiling rather than a measured draw. Timings are
        illustrative.
      </div>
    </div>
  );
}

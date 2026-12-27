import type { DockPhase, DockState, HostContract, PdMode } from "../types";

const PHASE_LABEL: Record<DockPhase, string> = {
  idle: "dock idle, no host",
  attach: "cable attach",
  vsafe: "5 V default",
  contract: "power contract",
  link: "link training",
  tunnels: "tunnels opening",
  displays: "displays lighting",
  network: "Ethernet up",
  steady: "steady",
};

const MODE_LABEL: Record<PdMode, string> = {
  none: "no power offered yet",
  "default-5v": "USB-C default (no contract)",
  spr: "Standard Power Range",
  epr: "Extended Power Range",
  "dell-extended": "Dell's step beyond the standard",
};

function w(n: number): string {
  return `${Number.isInteger(n) ? n : n.toFixed(n < 10 ? 2 : 1)} W`;
}

function g(n: number): string {
  return `${Number.isInteger(n) ? n : n.toFixed(1)}`;
}

function contractShape(volts: number | null, amps: number | null, mode: PdMode): string {
  if (mode === "none") return "—";
  if (volts === null || amps === null) return "volts and amps not published";
  return `${volts} V × ${amps} A`;
}

export function PlugCounters({
  state,
  stepIndex,
  stepCount,
  adapterRatingWatts,
  contracts,
}: {
  state: DockState | null;
  stepIndex: number;
  stepCount: number;
  adapterRatingWatts: number;
  contracts: HostContract[];
}) {
  return (
    <>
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
          <span>cables to host</span>
          <span className="hero">{state ? state.cablesToHost : 0}</span>
        </div>
        <div className="stat">
          <span>power handshake</span>
          <span>{state ? MODE_LABEL[state.pdMode] : "—"}</span>
        </div>
        <div className="stat">
          <span>contract (a ceiling)</span>
          <span className="hero">{state ? w(state.contractWatts) : "0 W"}</span>
        </div>
        <div className="stat">
          <span>contract terms</span>
          <span>
            {state
              ? contractShape(state.contractVolts, state.contractAmps, state.pdMode)
              : "—"}
          </span>
        </div>
        <div className="stat">
          <span>laptop is drawing</span>
          <span>{state ? w(state.hostWatts) : "0 W"}</span>
        </div>
        <div className="stat">
          <span>downstream ports</span>
          <span>{state ? w(state.downstreamWatts) : "0 W"}</span>
        </div>
        <div className="stat">
          <span>dock itself (its only heat)</span>
          <span>{state ? w(state.dockWatts) : "0 W"}</span>
        </div>
        <div className="stat">
          <span>adapter supplies</span>
          <span>
            {state ? `${w(state.adapterWatts)} of ${adapterRatingWatts}` : "—"}
          </span>
        </div>
        {state && (
          <div className="mini ledger-sum">
            Power: {w(state.hostWatts)} laptop + {w(state.downstreamWatts)} ports +{" "}
            {w(state.dockWatts)} dock = {w(state.adapterWatts)} from the adapter
          </div>
        )}
        {state?.dpLanes !== undefined && (
          <>
            <div className="stat">
              <span>DisplayPort lanes</span>
              <span className="hero">{state.dpLanes}</span>
            </div>
            <div className="stat">
              <span>screens reserve</span>
              <span>
                {state.dpLanes > 0
                  ? `${(state.streamGbps ?? 0).toFixed(2)} of ${(state.streamBudgetGbps ?? 0).toFixed(2)} Gb/s`
                  : "—"}
              </span>
            </div>
            <div className="stat">
              <span>USB and Ethernet</span>
              <span>{g(state.usbGbps + state.ethernetGbps)} of 10 Gb/s</span>
            </div>
          </>
        )}
        {state?.dpLanes === undefined && (
          <>
        <div className="stat">
          <span>link (to dock / to laptop)</span>
          <span>
            {state && state.linkDownGbps > 0
              ? `${g(state.linkDownGbps)} / ${g(state.linkUpGbps)} Gb/s${
                  state.bandwidthBoost ? " · Bandwidth Boost" : ""
                }`
              : "not trained"}
          </span>
        </div>
        <div className="stat">
          <span>tunnelled to dock</span>
          <span>
            {state && state.linkDownGbps > 0
              ? `${g(state.tunnelledGbps)} of ${g(state.linkDownGbps)} Gb/s`
              : "—"}
          </span>
        </div>
        <div className="stat">
          <span>returning to laptop</span>
          <span>
            {state && state.linkUpGbps > 0
              ? `${g(state.upstreamGbps)} of ${g(state.linkUpGbps)} Gb/s`
              : "—"}
          </span>
        </div>
        {state && state.linkDownGbps > 0 && (
          <div className="mini ledger-sum">
            Bandwidth: {g(state.displayGbps)} display + {g(state.usbGbps)} USB +{" "}
            {g(state.pcieGbps)} PCIe + {g(state.ethernetGbps)} Ethernet ={" "}
            {g(state.tunnelledGbps)} Gb/s
          </div>
        )}
          </>
        )}
        <div className="stat">
          <span>displays lit</span>
          <span>{state ? `${state.displaysLit} / 4` : "0 / 4"}</span>
        </div>
        <div className="stat">
          <span>Ethernet</span>
          <span>
            {state && state.ethernetMbps > 0
              ? `${state.ethernetMbps / 1000} GbE`
              : "down"}
          </span>
        </div>
        <div className="mini" style={{ marginTop: 8 }}>
          Cables to host reaches one at the attach and never becomes two.
          The contract is what the handshake agreed and is a ceiling; the
          laptop draws what it needs beneath it. The ladder's voltages and
          the 5 A limit are the USB standard's,{" "}
          {state?.dpLanes === undefined
            ? "the 240 W and 300 W figures"
            : "the 100 W and 96 W figures"}{" "}
          and the {adapterRatingWatts} W adapter are Dell's, and the watts
          drawn and data rates are illustrative.
        </div>
      </div>
      {contracts.length > 0 && (
        <div className="an-panel">
          <h2>Same dock, other laptops</h2>
          <table className="contract-table">
            <thead>
              <tr>
                <th>Laptop</th>
                <th>Contract</th>
                <th>Short of {contracts[0].demandWatts} W by</th>
              </tr>
            </thead>
            <tbody>
              {contracts.map((c) => (
                <tr key={c.host} title={c.basis}>
                  <td>{c.label}</td>
                  <td>
                    {c.contractWatts} W
                    <span className="contract-terms">
                      {contractShape(c.contractVolts, c.contractAmps, c.pdMode)}
                    </span>
                  </td>
                  <td>{c.shortfallWatts > 0 ? `${c.shortfallWatts} W` : "nothing"}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="mini" style={{ marginTop: 8 }}>
            {state?.dpLanes === undefined
              ? "The same demand on every row. A laptop whose contract is smaller than its demand covers the gap from its own battery or by slowing down. The 300 W and 240 W rows are Dell's figures; the lower rows are the USB Power Delivery ladder."
              : "The same demand on both rows. Both figures are Dell's for the 130 W adapter."}
          </div>
        </div>
      )}
    </>
  );
}

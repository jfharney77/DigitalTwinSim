import type { ClockRow, LinkState, SettingRow } from "../types";

// The hero counter is how many of three things (60 Hz, 10-bit colour, a USB 3
// hub) the desk goes without on the cabling in use. Every number is computed
// by the backend (engine.py, link.py); nothing is worked out here.

const SETTING: Record<string, string> = {
  none: "not in use",
  high_data_speed: "High Data Speed",
  high_resolution: "High Resolution",
};

const HOST: Record<string, string> = {
  none: "none",
  dp14: "DisplayPort 1.4",
  dp12: "DisplayPort 1.2",
};

export function bitsText(bits: number): string {
  if (!bits) return "no picture";
  return bits === 10 ? "8 + 2 dithered" : `${bits}`;
}

function pct(share: number): string {
  return `${(100 * share).toFixed(1)}%`;
}

function network(gbps: number, estimate: boolean): string {
  return estimate ? `about ${gbps} Gb/s (estimate)` : `${gbps} Gb/s`;
}

export function LinkCounters({
  state,
  stepIndex,
  stepCount,
  settings,
  clocks,
  usb2Estimate,
  usb2Signalling,
}: {
  state: LinkState | null;
  stepIndex: number;
  stepCount: number;
  settings: SettingRow[];
  clocks: ClockRow[];
  usb2Estimate: number;
  usb2Signalling: number;
}) {
  const picture = !!state && state.refreshHz > 0;
  const hosts = [...new Set(settings.map((r) => r.hostLabel))];
  return (
    <>
      <div className="an-panel">
        <h2>Telemetry</h2>
        <div className="stat">
          <span>step</span>
          <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
        </div>
        <div className="stat">
          <span>given up, of three</span>
          <span className="hero trade-offs">{picture ? state.cableTradeOffs : "—"}</span>
        </div>
        <div className="stat">
          <span>which</span>
          <span className="given-up">
            {!picture ? "no picture yet" : state.givenUp.length ? state.givenUp.join(", ") : "nothing"}
          </span>
        </div>
        <div className="stat">
          <span>refresh rate</span>
          <span className="hero">{picture ? `${state.refreshHz} Hz` : "—"}</span>
        </div>
        <div className="stat">
          <span>bits per colour (Dell's guide)</span>
          <span className="hero">{state ? bitsText(state.colourBits) : "—"}</span>
        </div>
        <div className="stat">
          <span>network port, usable</span>
          <span className="hero">
            {state && state.usbMode !== "none"
              ? network(state.ethernetUsableGbps, state.ethernetIsEstimate)
              : "—"}
          </span>
        </div>
        <div className="stat">
          <span>laptop's port</span>
          <span>{state ? HOST[state.host] : "—"}</span>
        </div>
        <div className="stat">
          <span>cables</span>
          <span>{state ? state.cables : "—"}</span>
        </div>
        <div className="stat">
          <span>USB-C Prioritization</span>
          <span>{state ? SETTING[state.prioritization] : "—"}</span>
        </div>
        <div className="stat">
          <span>picture lanes</span>
          <span>
            {state && state.dpLanes
              ? `${state.dpLanes} x ${state.laneRate}, ${state.dpGbps} Gb/s`
              : "none"}
          </span>
        </div>
        <div className="stat">
          <span>picture sent</span>
          <span>
            {picture ? `${state.gbpsDelivered.toFixed(2)} Gb/s, ${pct(state.dpLaneShare)} of the lanes` : "—"}
          </span>
        </div>
        <div className="stat">
          <span>asked for</span>
          <span>
            {state && state.requestedRefreshHz
              ? `${state.requestedRefreshHz} Hz, ${state.requestedBits} bits: ${pct(state.shareNeeded)}`
              : "nothing yet"}
          </span>
        </div>
        <div className="stat">
          <span>hub</span>
          <span>
            {!state || state.usbMode === "none"
              ? "no path"
              : state.usbMode === "usb3"
                ? "USB 3.2"
                : "USB 2.0"}
          </span>
        </div>
        <div className="stat">
          <span>charge to the laptop (Dell)</span>
          <span>
            {!state || state.cabling === "none"
              ? "—"
              : state.laptopChargeWatts
                ? `up to ${state.laptopChargeWatts} W`
                : "none listed on these ports"}
          </span>
        </div>
        <div className="stat">
          <span>monitor's own draw</span>
          <span>{state ? `${state.wallWatts} W` : "—"}</span>
        </div>
      </div>
      <div className="an-panel">
        <h2>Both settings on one cable</h2>
        {hosts.map((host) => (
          <table className="contract-table settings-table" key={host}>
            <thead>
              <tr>
                <th>{host}</th>
                <th>Picture</th>
                <th>Network port</th>
              </tr>
            </thead>
            <tbody>
              {settings
                .filter((r) => r.hostLabel === host)
                .map((r) => (
                  <tr key={r.id}>
                    <td>
                      {r.settingLabel}
                      <span className="contract-terms">
                        {r.dpLanes} lanes, {r.dpGbps} Gb/s
                      </span>
                    </td>
                    <td>
                      {r.guideRefreshHz} Hz, {r.guideBits} bits
                      <span className="contract-terms">{pct(r.shareListed)} of the lanes</span>
                    </td>
                    <td>
                      {network(r.ethernetGbps, r.ethernetIsEstimate)}
                      <span className="contract-terms">hub on {r.guideUsb}</span>
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
        ))}
        <div className="mini" style={{ marginTop: 8 }}>
          The picture and the hub's USB speed are the rows of Dell's user's
          guide. The lanes, their capacity and the shares are this twin's
          arithmetic. USB 2.0 signals at {usb2Signalling} Gb/s; the {usb2Estimate}{" "}
          Gb/s usable is this twin's estimate, shared by everything on the hub.
        </div>
      </div>
      <div className="an-panel">
        <h2>Would 10-bit colour fit?</h2>
        <table className="contract-table">
          <thead>
            <tr>
              <th>60 Hz, 10 bits</th>
              <th>Two lanes</th>
              <th>Four lanes</th>
            </tr>
          </thead>
          <tbody>
            {hosts.map((host) => {
              const rows = settings.filter((r) => r.hostLabel === host);
              const two = rows.find((r) => r.dpLanes === 2);
              const four = rows.find((r) => r.dpLanes === 4);
              return (
                <tr key={host}>
                  <td>{host}</td>
                  <td>
                    {two ? pct(two.share10) : "—"}
                    <span className="contract-terms">{two?.fits10 ? "fits" : "does not fit"}</span>
                  </td>
                  <td>
                    {four ? pct(four.share10) : "—"}
                    <span className="contract-terms">{four?.fits10 ? "fits" : "does not fit"}</span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
        <div className="mini" style={{ marginTop: 8 }}>
          Arithmetic only: pixel clock times 30 bits against the lanes. Dell's
          guide lists 8 bits over USB-C in every row, and 8 bits plus 2
          dithered over DisplayPort or HDMI. Dell mentions no compression.
        </div>
        <table className="contract-table" style={{ marginTop: 10 }}>
          <thead>
            <tr>
              <th>Pixel clock at 60 Hz</th>
              <th>8 bits</th>
              <th>10 bits</th>
            </tr>
          </thead>
          <tbody>
            {clocks.map((c) => (
              <tr key={c.id}>
                <td>{c.label}</td>
                <td>
                  {c.gbps8.toFixed(2)} Gb/s
                  <span className="contract-terms">{pct(c.share8TwoLanes)} of two HBR3 lanes</span>
                </td>
                <td>
                  {c.gbps10.toFixed(2)} Gb/s
                  <span className="contract-terms">{pct(c.share10TwoLanes)} of two HBR3 lanes</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="mini" style={{ marginTop: 8 }}>
          The twin uses the guide's clock. The estimate is the one this twin
          was specified with; the answer is the same under both.
        </div>
      </div>
    </>
  );
}

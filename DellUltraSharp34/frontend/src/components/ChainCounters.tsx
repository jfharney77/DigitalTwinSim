import type { ChainState, GuideRow, ModelPick, PowerLedger, StreamRow } from "../types";

// The hero counter is the number of cables on the laptop, which exists to be
// 1. The cost is what the pictures leave of the cable for the hub. Which
// chains work is Dell's user's guide; every Gb/s is the backend's arithmetic
// (backend/app/chain.py).

const gb = (n: number) => `${n.toFixed(2)} Gb/s`;

export function ChainCounters({
  state,
  stepIndex,
  stepCount,
  guide,
  streams,
  model,
  power,
}: {
  state: ChainState | null;
  stepIndex: number;
  stepCount: number;
  guide: GuideRow[];
  streams: StreamRow[];
  model: ModelPick | null;
  power: PowerLedger | null;
}) {
  const rate = (hz: number, which: "a" | "b") =>
    !state
      ? "—"
      : hz > 0
        ? `${hz} Hz, ${state.bitsPerColour} bits`
        : which === "b" && state.secondarySupported === "no"
          ? "not supported"
          : which === "b"
            ? "not connected"
            : "standby";
  return (
    <>
      <div className="an-panel">
        <h2>Telemetry</h2>
        <div className="stat">
          <span>step</span>
          <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
        </div>
        <div className="stat">
          <span>cables on the laptop</span>
          <span className="hero">{state ? state.cablesToLaptop : "—"}</span>
        </div>
        <div className="stat">
          <span>left for the hub, at most</span>
          <span className="hero">{state ? gb(state.leftForDataGbps) : "—"}</span>
        </div>
        <div className="stat">
          <span>laptop's port</span>
          <span>{!state ? "—" : state.host === "thunderbolt" ? "Thunderbolt 4" : "USB-C, no Thunderbolt"}</span>
        </div>
        <div className="stat">
          <span>displays the laptop sees</span>
          <span>{state ? state.displaysSeen : "—"}</span>
        </div>
        <div className="stat">
          <span>first monitor</span>
          <span>{state ? rate(state.panelAHz, "a") : "—"}</span>
        </div>
        <div className="stat">
          <span>second monitor</span>
          <span>{state ? rate(state.panelBHz, "b") : "—"}</span>
        </div>
        <div className="stat">
          <span>the two pictures</span>
          <span>{state ? gb(state.streamsGbps) : "—"}</span>
        </div>
        <div className="stat">
          <span>reserved for them</span>
          <span>{state ? `${state.reservedGbps.toFixed(2)} of ${gb(state.linkGbps)}` : "—"}</span>
        </div>
        <div className="stat">
          <span>hub asks / gets</span>
          <span>
            {state ? `${state.hubAskedGbps.toFixed(2)} / ${gb(state.hubDeliveredGbps)}` : "—"}
          </span>
        </div>
        <div className="stat">
          <span>network / USB copy</span>
          <span>
            {state ? `${state.ethernetGbps.toFixed(2)} / ${gb(state.usbCopyGbps)}` : "—"}
          </span>
        </div>
        <div className="stat">
          <span>to the laptop</span>
          <span>{state ? `${state.powerDeliveryW} W` : "—"}</span>
        </div>
        <div className="stat">
          <span>first monitor from the wall, at least</span>
          <span>{state ? `${state.wallAtLeastW} W` : "—"}</span>
        </div>
        <div className="mini" style={{ marginTop: 8 }}>
          The USB drive, its 10 Gb/s and the rule that the network is served
          before the copy are this twin's example. Dell publishes none of the
          Gb/s figures here.
        </div>
      </div>
      <div className="an-panel">
        <h2>What Dell's guide lists for the chain</h2>
        <table className="contract-table">
          <thead>
            <tr>
              <th>Laptop and second cable</th>
              <th>First</th>
              <th>Second</th>
            </tr>
          </thead>
          <tbody>
            {guide.map((g) => (
              <tr key={g.id}>
                <td>
                  {g.hostLabel}
                  <span className="contract-terms">{g.secondCable} between the monitors</span>
                </td>
                <td>{g.primary.replace("3440 x 1440 at ", "")}</td>
                <td>
                  {g.secondary.replace("3440 x 1440 at ", "")}
                  <span className="contract-terms">
                    two connections: {g.tunnelAgrees ? "agrees" : "disagrees"}; one split link:{" "}
                    {g.mstAgrees ? "agrees" : "disagrees"}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {model && (
          <div className="mini" style={{ marginTop: 8 }}>
            The twin draws {model.chosen === "tunnel" ? "one DisplayPort connection per monitor" : "one split link"}:
            it reproduces {model.tunnelRowsAgree} of {model.rows} rows, and one link split between
            the monitors reproduces {model.mstRowsAgree}. {model.reason} Dell's guide adds that 120 Hz
            on both needs the Thunderbolt Daisy Chain setting on Optimized.
          </div>
        )}
      </div>
      <div className="an-panel">
        <h2>What two pictures reserve</h2>
        <table className="contract-table">
          <thead>
            <tr>
              <th>Picture</th>
              <th>One needs / reserves</th>
              <th>Two, of 40</th>
            </tr>
          </thead>
          <tbody>
            {streams.map((r) => (
              <tr key={r.id}>
                <td>
                  {r.label}
                  <span className="contract-terms">
                    {r.guideSays || "Not a row of Dell's guide for this monitor"}
                  </span>
                </td>
                <td>
                  {r.streamGbps.toFixed(2)} / {r.reservedGbps.toFixed(2)}
                  <span className="contract-terms">{r.connection}</span>
                </td>
                <td>
                  {r.twoReservedGbps.toFixed(2)}
                  <span className="contract-terms">{r.twoFit ? "fits" : "does not fit"}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="mini" style={{ marginTop: 8 }}>
          A picture's rate is the pixel clock in Dell's user's guide times
          three samples times the bits per colour. What a connection reserves
          is its DisplayPort link's payload, as the Linux Thunderbolt driver
          computes it.
        </div>
      </div>
      {power && (
        <div className="an-panel">
          <h2>The first monitor's watts</h2>
          <div className="stat">
            <span>panel and electronics, on mode</span>
            <span>{power.monitorW} W</span>
          </div>
          <div className="stat">
            <span>to the laptop, up to</span>
            <span>{power.laptopW} W</span>
          </div>
          <div className="stat">
            <span>downstream Thunderbolt port</span>
            <span>{power.thunderboltDownW} W</span>
          </div>
          <div className="stat">
            <span>two USB-C ports</span>
            <span>{power.usbCDownW} W</span>
          </div>
          <div className="stat">
            <span>these together</span>
            <span>{power.listedW} W</span>
          </div>
          <div className="stat">
            <span>Dell's maximum</span>
            <span>{power.maxW} W</span>
          </div>
          <div className="mini" style={{ marginTop: 8 }}>
            The remaining {power.unlistedW} W covers the five USB-A ports,
            full brightness and conversion losses, which Dell does not list
            one by one. The second monitor has its own mains supply.
          </div>
        </div>
      )}
    </>
  );
}

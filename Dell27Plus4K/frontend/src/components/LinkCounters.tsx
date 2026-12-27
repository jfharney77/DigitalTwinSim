import type { ReactNode } from "react";
import type { FrlRow, LinkState, ModeRow } from "../types";

// The two hero counters are what actually arrives: refresh rate and bits per
// colour. The tables are computed by the backend (linkfit.py).

function mark(fits: boolean): string {
  return fits ? "fits" : "does not fit";
}

export function LinkCounters({
  state,
  stepIndex,
  stepCount,
  dp14Gbps,
  modes,
  timings,
  frlRates,
  maxClock,
  afterModes,
}: {
  state: LinkState | null;
  stepIndex: number;
  stepCount: number;
  dp14Gbps: number;
  modes: ModeRow[];
  timings: ModeRow[];
  frlRates: FrlRow[];
  maxClock: number;
  /** Drawn under the mode table. */
  afterModes?: ReactNode;
}) {
  const bits = !state || !state.refreshHzDelivered
    ? "no picture"
    : state.depthEstablished
      ? `${state.colourDepthBitsDelivered}`
      : "not established";
  return (
    <>
      <div className="an-panel">
        <h2>Telemetry</h2>
        <div className="stat">
          <span>step</span>
          <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
        </div>
        <div className="stat">
          <span>refresh rate delivered</span>
          <span className="hero">{state ? `${state.refreshHzDelivered} Hz` : "—"}</span>
        </div>
        <div className="stat">
          <span>bits per colour delivered</span>
          <span className="hero">{bits}</span>
        </div>
        <div className="stat">
          <span>asked for</span>
          <span>
            {state && state.requestedRefreshHz
              ? `${state.requestedRefreshHz} Hz, ${state.requestedBits} bits`
              : "nothing yet"}
          </span>
        </div>
        <div className="stat">
          <span>stream</span>
          <span>{state && state.gbpsNeeded ? `${state.gbpsNeeded.toFixed(2)} Gb/s` : "—"}</span>
        </div>
        <div className="stat">
          <span>link payload</span>
          <span>
            {state && state.linkGbps
              ? `${state.linkGbps} Gb/s`
              : state?.input === "hdmi"
                ? "not published"
                : "no link"}
          </span>
        </div>
        <div className="stat">
          <span>share of the link</span>
          <span>{state && state.shareOfLink ? `${(100 * state.shareOfLink).toFixed(1)}%` : "—"}</span>
        </div>
        <div className="stat">
          <span>wall draw</span>
          <span>{state ? `${state.wallWatts} W` : "—"}</span>
        </div>
      </div>
      <div className="an-panel">
        <h2>Modes on DisplayPort 1.4</h2>
        <table className="contract-table">
          <thead>
            <tr>
              <th>Mode</th>
              <th>Visible pixels only</th>
              <th>With blanking</th>
            </tr>
          </thead>
          <tbody>
            {modes.map((m) => (
              <tr key={m.id}>
                <td>
                  {m.label}
                  {m.id === "120-10-422" && (
                    <a className="contract-terms chroma-link" href="#chroma">
                      what it costs
                    </a>
                  )}
                </td>
                <td>{m.activeGbps.toFixed(2)}</td>
                <td>
                  {m.gbps.toFixed(2)}
                  <span className="contract-terms">
                    {(100 * m.shareOfDp14).toFixed(1)}%, {mark(m.fits)}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="mini" style={{ marginTop: 8 }}>
          Gb/s against {dp14Gbps}. The blanking is an estimate (reduced
          blanking), not a timing Dell publishes.
        </div>
      </div>
      {afterModes}
      <div className="an-panel">
        <h2>If the 120 Hz timing differs</h2>
        <table className="contract-table">
          <tbody>
            {timings.map((m) => (
              <tr key={m.id}>
                <td>{m.label}</td>
                <td>
                  {m.gbps.toFixed(2)} Gb/s
                  <span className="contract-terms">{mark(m.fits)}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="mini" style={{ marginTop: 8 }}>
          8 bits at 120 Hz fits only up to a {maxClock} MHz pixel clock.
        </div>
      </div>
      <div className="an-panel">
        <h2>HDMI 2.1 at 120 Hz</h2>
        <table className="contract-table">
          <thead>
            <tr>
              <th>Link rate</th>
              <th>8 bits</th>
              <th>10 bits</th>
            </tr>
          </thead>
          <tbody>
            {frlRates.map((r) => (
              <tr key={r.label}>
                <td>
                  {r.label}
                  <span className="contract-terms">{r.payloadGbps} Gb/s</span>
                </td>
                <td>{mark(r.fits8)}</td>
                <td>{mark(r.fits10)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="mini" style={{ marginTop: 8 }}>
          Dell does not say which rate this monitor uses. Pixel clock times
          bits overstates what HDMI's fixed-rate link needs, so read the close
          rows as open.
        </div>
      </div>
    </>
  );
}

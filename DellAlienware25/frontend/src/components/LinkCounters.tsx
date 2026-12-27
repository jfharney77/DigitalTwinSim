import type { Limits, LinkState, ModeRow } from "../types";
import { fmtPct } from "../scan";

// The two hero counters are the refresh rate the port lets through and how
// fast that rate draws the picture. Every timing figure is computed by the
// backend (twinkit/displaytiming.py) and is an estimate.

export function LinkCounters({
  state,
  stepIndex,
  stepCount,
  modes,
  limits,
}: {
  state: LinkState | null;
  stepIndex: number;
  stepCount: number;
  modes: ModeRow[];
  limits: Limits | null;
}) {
  const on = !!state && state.refreshHzDelivered > 0;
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
          <span>top half of the screen drawn in</span>
          <span className="hero">{on ? `${state.midScreenMs.toFixed(3)} ms` : "no picture"}</span>
        </div>
        <div className="stat">
          <span>asked for</span>
          <span>
            {state && state.requestedRefreshHz
              ? `${state.requestedRefreshHz} Hz, ${state.requestedBits} bits, ${state.requestedClockMhz.toFixed(2)} MHz`
              : "nothing yet"}
          </span>
        </div>
        <div className="stat">
          <span>port ceiling</span>
          <span>{state && state.portCeilingMhz ? `${state.portCeilingMhz} MHz` : "no cable"}</span>
        </div>
        <div className="stat">
          <span>share of the port</span>
          <span>
            {on
              ? `${fmtPct(state.linkUsePct)}%`
              : state && state.requestedUsePct
                ? `${fmtPct(state.requestedUsePct)}%, refused`
                : "—"}
          </span>
        </div>
        <div className="stat">
          <span>lines in a frame</span>
          <span>{on ? `${state.vTotal} (${state.vBlankLines} blank, ${state.vBlankMs.toFixed(3)} ms)` : "—"}</span>
        </div>
        <div className="stat">
          <span>line time</span>
          <span>{on ? `${state.lineTimeUs.toFixed(3)} µs` : "—"}</span>
        </div>
        <div className="stat">
          <span>timing</span>
          <span>{on ? `${state.timingBasis} (estimate)` : "—"}</span>
        </div>
        <div className="stat">
          <span>wall draw</span>
          <span>{state ? `${state.wallWatts} W` : "—"}</span>
        </div>
      </div>
      <div className="an-panel">
        <h2>Modes and what they cost the port</h2>
        <table className="contract-table">
          <thead>
            <tr>
              <th>Mode</th>
              <th>Pixel clock</th>
              <th>Top half</th>
            </tr>
          </thead>
          <tbody>
            {modes.map((m) => (
              <tr key={m.id}>
                <td>
                  {m.label}
                  <span className="contract-terms">
                    {m.vTotal} lines, {m.vBlankLines} blank
                  </span>
                </td>
                <td>
                  {m.pixelClockMhz.toFixed(2)} MHz
                  <span className="contract-terms">
                    {fmtPct(m.linkUsePct)}%, {m.fits ? "fits" : "does not fit"}
                  </span>
                </td>
                <td>{m.fits ? `${m.midScreenMs.toFixed(3)} ms` : "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="mini" style={{ marginTop: 8 }}>
          Estimates from the reduced-blanking rule and each port's ceiling.
          Dell publishes the two refresh rates; its timing tables were not
          read.
        </div>
      </div>
      {limits && (
        <div className="an-panel">
          <h2>Where each port runs out</h2>
          <div className="stat">
            <span>HDMI, standard blank</span>
            <span>{limits.hdmiMaxHzReducedBlanking} Hz</span>
          </div>
          <div className="stat">
            <span>HDMI at 255 Hz, longest blank</span>
            <span>
              {limits.hdmi255MaxBlankLines} lines, {limits.hdmi255MaxBlankMs.toFixed(3)} ms
            </span>
          </div>
          <div className="stat">
            <span>DisplayPort 1.4, 8 bits</span>
            <span>{limits.dpMaxHz8bit} Hz</span>
          </div>
          <div className="stat">
            <span>DisplayPort 1.4, 10 bits</span>
            <span>{limits.dpMaxHz10bit} Hz</span>
          </div>
          <div className="stat">
            <span>255 Hz against 240 Hz, to mid-screen</span>
            <span>{limits.hdmi255SavesMs.toFixed(3)} ms sooner</span>
          </div>
          <div className="stat">
            <span>320 Hz against 240 Hz, to mid-screen</span>
            <span>{limits.dp320SavesMs.toFixed(3)} ms sooner</span>
          </div>
          <div className="mini" style={{ marginTop: 8 }}>
            For this panel's 1920 x 1080, by the twin's arithmetic. The scan
            line on the map is slowed a thousand times.
          </div>
        </div>
      )}
    </>
  );
}

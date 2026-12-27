import { hostedHref } from "@twinsim/twin-ui";
import type { LedgerResponse } from "../types";
import { changeText, rateLabel } from "../ledgerQuery";

// The click with a monitor's scanout and a mouse's report rate in place of
// the trace's two constants (DCI-339, DCI-347). Every number is from the
// backend (GET /api/ledger); the trace above is not changed by either choice.

const ms = (n: number) => `${n.toFixed(3)} ms`;

export function MonitorPanel({ ledger }: { ledger: LedgerResponse }) {
  const m = ledger.monitor;
  return (
    <section className="monitor-panel" aria-label="The same click on another monitor or mouse">
      <h3>The same click on another monitor or mouse</h3>
      <p>{ledger.summary}</p>
      <div className="monitor-pair">
        <div className="stat">
          <span>144 Hz to 320 Hz monitor (estimate)</span>
          <span className="monitor-spread">{ledger.monitorSpreadMs.toFixed(1)} ms</span>
        </div>
        <div className="stat">
          <span>Reflex on (the twin's model)</span>
          <span className="monitor-reflex">{ledger.savedMs.toFixed(1)} ms</span>
        </div>
      </div>
      <div className="stat">
        <span>click to photons, Reflex on, with these choices</span>
        <span className="monitor-total">
          {ms(ledger.endToEndMs)} ({changeText(ledger.changeMs)})
        </span>
      </div>
      <div className="stat">
        <span>Reflex off</span>
        <span>{ms(ledger.cfEndToEndMs)}</span>
      </div>
      <div className="stat">
        <span>scanout to mid-screen</span>
        <span>
          {ms(m.scanoutMs)}
          {m.vTotal > 0 && ` (${m.vTotal} lines a frame, ${m.lineTimeUs.toFixed(3)} µs a line)`}
        </span>
      </div>
      <div className="stat">
        <span>mouse, {rateLabel(ledger.mouseRateHz)}</span>
        <span>
          {ledger.pollWaitMs} ms average wait, {ledger.peripheralMs} ms with the mouse's own 1 ms
        </span>
      </div>
      <p>{ledger.scanNote}</p>
      <div className="ceiling-scroll">
        <table className="contract-table">
          <thead>
            <tr>
              <th>Monitor</th>
              <th>Lines a frame</th>
              <th>Line time</th>
              <th>To mid-screen</th>
              <th>Click to photons, on and off</th>
              <th>Against the trace's 2 ms</th>
            </tr>
          </thead>
          <tbody>
            {ledger.monitors.map((r) => (
              <tr key={r.id} data-monitor={r.id} className={r.id === m.id ? "monitor-row-chosen" : undefined}>
                <td>
                  {r.label}
                  <span className="contract-terms">{r.basis}</span>
                </td>
                <td>{r.vTotal > 0 ? r.vTotal.toLocaleString("en-US") : "—"}</td>
                <td>{r.vTotal > 0 ? `${r.lineTimeUs.toFixed(2)} µs` : "—"}</td>
                <td>{ms(r.scanoutMs)}</td>
                <td>
                  {r.endToEndMs.toFixed(2)} and {r.cfEndToEndMs.toFixed(2)} ms
                </td>
                <td>{changeText(r.changeMs)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mini">{ledger.modelNote}</p>
      <p className="mini">
        {ledger.mouseNote}{" "}
        <a href={hostedHref("DellAlienware25", 5331, "#phase=dp_320")}>
          Where the AW2525HM's timings come from
        </a>
        {" · "}
        <a href={hostedHref("DellAlienwareProMouse", 5330, "")}>What a mouse's report rate costs</a>
      </p>
    </section>
  );
}

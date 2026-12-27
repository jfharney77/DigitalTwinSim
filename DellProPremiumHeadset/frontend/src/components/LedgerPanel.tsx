import type { Figure, Ledger } from "../types";

const BASIS_LABEL: Record<Figure["basis"], string> = {
  dell: "Dell",
  derived: "Dell's figures divided",
  assumed: "the twin's estimate",
};

const ma = (x: number) => `${x.toFixed(2)} mA`;

// The ledger beside the trace: Dell's four run times as currents, what each
// feature costs, the fast charge, three working days, the WL527 beside it,
// and every figure with whose it is.
export function LedgerPanel({
  ledger,
  figures,
  figuresNote,
}: {
  ledger: Ledger | null;
  figures: Figure[];
  figuresNote: string;
}) {
  if (!ledger) return null;
  return (
    <section className="an-card line-panel">
      <h2>Four run times, four currents</h2>
      <div className="line-scroll">
        <table className="host-table modes-table">
          <thead>
            <tr>
              <th>Dell's figure</th>
              <th>Hours</th>
              <th>Average current</th>
              <th>If the hours are rounded</th>
            </tr>
          </thead>
          <tbody>
            {ledger.modes.map((m) => (
              <tr key={m.id}>
                <td>
                  {m.label}
                  <span className="host-terms">Dell: {m.dellText}</span>
                </td>
                <td>{m.hours} h</td>
                <td>
                  {ma(m.currentMa)}
                  <span className="host-terms">
                    {ledger.capacityMah} mAh / {m.hours} h
                  </span>
                </td>
                <td>
                  {m.currentLowMa.toFixed(2)} to {m.currentHighMa.toFixed(2)} mA
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h2 className="line-second">What each feature costs</h2>
      <table className="host-table costs-table">
        <thead>
          <tr>
            <th>Feature</th>
            <th>Cost</th>
            <th>If the hours are rounded</th>
          </tr>
        </thead>
        <tbody>
          {ledger.costs.map((c) => (
            <tr key={c.id}>
              <td>
                {c.label}
                <span className="host-terms">
                  {c.sum}
                  {c.note ? `. ${c.note}` : ""}
                </span>
              </td>
              <td>{c.ma.toFixed(1)} mA</td>
              <td>
                {c.lowMa !== null && c.highMa !== null
                  ? `${c.lowMa.toFixed(1)} to ${c.highMa.toFixed(1)} mA`
                  : ""}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">{ledger.costsNote}</p>

      <h2 className="line-second">Fifteen minutes on the dock</h2>
      <table className="host-table quick-table">
        <thead>
          <tr>
            <th>Dell's 12 hours, read as</th>
            <th>Charge</th>
            <th>Charging current</th>
            <th>Into the cell at {ledger.quickCharge[0]?.volts} V (estimate)</th>
          </tr>
        </thead>
        <tbody>
          {ledger.quickCharge.map((q) => (
            <tr key={q.id} className={q.dells ? "host-heard" : undefined}>
              <td>
                {q.label}
                <span className="host-terms">{q.note}</span>
              </td>
              <td>
                {q.mah.toFixed(1)} mAh
                <span className="host-terms">{q.shareOfPackPct.toFixed(0)} % of the pack</span>
              </td>
              <td>{q.chargeMa.toFixed(0)} mA</td>
              <td>
                {q.cellW.toFixed(2)} W
                <span className="host-terms">{q.efficiencyPct.toFixed(0)} % of Dell's 2.50 W</span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">{ledger.quickChargeNote}</p>

      <h2 className="line-second">A working day, three ways (estimates)</h2>
      <table className="host-table days-table">
        <thead>
          <tr>
            <th>Hours of calls in an 8 h day</th>
            <th>Charge used</th>
            <th>Days per charge</th>
            <th>15 minutes on the dock returns</th>
          </tr>
        </thead>
        <tbody>
          {ledger.days.map((d) => (
            <tr key={d.callsH}>
              <td>{d.callsH}</td>
              <td>
                {d.mah.toFixed(1)} mAh
                <span className="host-terms">
                  {d.callsMah.toFixed(1)} calls + {d.listenMah.toFixed(1)} listening
                </span>
              </td>
              <td>{d.daysPerCharge?.toFixed(1)}</td>
              <td>{d.quickChargeShareOfDayPct?.toFixed(0)} % of the day</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">{ledger.daysNote}</p>

      <h2 className="line-second">Beside the WL527</h2>
      <div className="line-scroll">
        <table className="host-table line-table">
          <thead>
            <tr>
              <th>Headset</th>
              <th>Pack</th>
              {ledger.line[0]?.modes.map((m) => (
                <th key={m.id}>{m.label}</th>
              ))}
              <th>Microphones</th>
            </tr>
          </thead>
          <tbody>
            {ledger.line.map((row) => (
              <tr key={row.id} className={row.id === "wl7024" ? "host-heard" : undefined}>
                <td>
                  {row.model}
                  <span className="host-terms">
                    {row.price} ·{" "}
                    <a href={row.sourceUrl} target="_blank" rel="noreferrer">
                      {row.source}
                    </a>
                    , read {row.readOn}
                  </span>
                </td>
                <td>{row.capacityMah} mAh</td>
                {row.modes.map((m) => (
                  <td key={m.id}>
                    {m.hours} h
                    <span className="host-terms">{m.currentMa.toFixed(1)} mA</span>
                  </td>
                ))}
                <td>{row.microphones}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mini">{ledger.lineNote}</p>

      <h2 className="line-second">Whose numbers these are</h2>
      <table className="host-table figures-table">
        <thead>
          <tr>
            <th>Figure</th>
            <th>Value</th>
            <th>Whose</th>
          </tr>
        </thead>
        <tbody>
          {figures.map((f) => (
            <tr key={f.id} className={`basis-${f.basis}`}>
              <td>
                {f.label}
                {f.note && <span className="host-terms">{f.note}</span>}
              </td>
              <td>{f.value}</td>
              <td>{BASIS_LABEL[f.basis]}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">{figuresNote}</p>

      <h2 className="line-second">The twin's estimates</h2>
      <table className="host-table estimates-table">
        <thead>
          <tr>
            <th>Assumed</th>
            <th>Why</th>
          </tr>
        </thead>
        <tbody>
          {ledger.estimates
            .filter((e) => e.unit !== "flag")
            .map((e) => (
              <tr key={e.id}>
                <td>
                  {e.value} {e.unit}
                </td>
                <td>{e.why}</td>
              </tr>
            ))}
          {ledger.estimates
            .filter((e) => e.unit === "flag")
            .map((e) => (
              <tr key={e.id}>
                <td>flat rate</td>
                <td>{e.why}</td>
              </tr>
            ))}
        </tbody>
      </table>
    </section>
  );
}

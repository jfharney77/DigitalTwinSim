import { useEffect, useState } from "react";
import { fetchClaims } from "../api";
import { useLevel } from "../level";
import {
  distinct,
  formatBought,
  formatCounts,
  formatDrain,
  formatHours,
  formatMs,
  formatRate,
  pickMotion,
} from "../clickGeometry";
import type { ClaimsResponse, ConstantRow } from "../types";

const ORIGIN_LABEL: Record<ConstantRow["origin"], string> = {
  dell: "Dell",
  definition: "Definition",
  estimate: "Twin's estimate",
  twin: "Another twin",
};

// Dell's sentences, the line through its two run times, the capacity bound
// and the report-width table. Every number comes from GET /api/claims;
// nothing is computed here.
export function ClaimsPage() {
  const [claims, setClaims] = useState<ClaimsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    fetchClaims()
      .then(setClaims)
      .catch((e) => setError(String(e)));
  }, [level]);

  const jump = (id: string) =>
    document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" });

  const dpis = claims ? distinct(claims.motion.map((m) => m.dpi)) : [];
  const speeds = claims ? distinct(claims.motion.map((m) => m.speedIps)) : [];

  return (
    <>
      <div className="an-hero">
        <h2>{claims?.title ?? ""}</h2>
        <p>{claims?.intro ?? ""}</p>
      </div>

      <div className="stage">
        {error && <div className="mini an-error">{error}</div>}
        {claims && (
          <>
            <section id="claim-facts" className="an-card cat-section claims-facts">
              <h3 className="cat-name">What Dell's page says</h3>
              <div className="km-scroll">
                <table className="km-table km-table-wide">
                  <tbody>
                    {claims.facts.map((f) => (
                      <tr key={f.id}>
                        <td>{f.label}</td>
                        <td>{f.text}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <h4 className="claims-sub">What the page does not say</h4>
              <ul className="claims-list">
                {claims.notStated.map((s) => (
                  <li key={s}>{s}</li>
                ))}
              </ul>
            </section>

            <section id="claim-line" className="an-card cat-section claims-line">
              <h3 className="cat-name">Two run times make a line</h3>
              <p className="cat-details">{claims.lineNote}</p>
              <div className="km-scroll">
                <table className="km-table km-table-wide">
                  <thead>
                    <tr>
                      <th>Report rate</th>
                      <th>Interval (worst wait)</th>
                      <th>Average wait</th>
                      <th>Drain against 1 kHz</th>
                      <th>Run time</th>
                      <th>Whose figure</th>
                      <th>Wait saved per hour given up</th>
                    </tr>
                  </thead>
                  <tbody>
                    {claims.rates.map((r) => (
                      <tr key={r.rateHz} className={r.runtimeSource === "dell" ? "km-dell-row" : undefined}>
                        <td>
                          {formatRate(r.rateHz)}
                          {r.link === "wired" ? " wired" : ""}
                          {r.onDellsPage ? "" : " (not on Dell's page)"}
                        </td>
                        <td>{formatMs(r.intervalMs)}</td>
                        <td>{formatMs(r.waitMs)}</td>
                        <td>{formatDrain(r.drainRelative)}</td>
                        <td>{formatHours(r.runtimeH, r.runtimeSource === "estimate")}</td>
                        <td>
                          {r.runtimeSource === "dell"
                            ? "Dell"
                            : r.wirelessOffered
                              ? "Estimate from Dell's two figures"
                              : "Estimate; wireless not offered"}
                        </td>
                        <td>{formatBought(r.msBoughtPerHourOfBattery)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="mini">
                Reports are {(claims.figures.reportShare * 100).toFixed(1)}% of the drain at 1 kHz
                and the fixed part is {(claims.figures.fixedShare * 100).toFixed(1)}%, from the ratio{" "}
                {claims.figures.runtimeRatio.toFixed(2)} alone.
              </div>
              <h4 className="claims-sub">The response time Dell quotes is the interval</h4>
              <p className="cat-details">{claims.responseNote}</p>
              <h4 className="claims-sub">8 kHz on the cable only</h4>
              <p className="cat-details">{claims.wiredNote}</p>
            </section>

            <section id="claim-capacity" className="an-card cat-section claims-capacity">
              <h3 className="cat-name">The battery, bounded</h3>
              <p className="cat-details">{claims.capacityNote}</p>
              <div className="km-scroll">
                <table className="km-table km-table-wide">
                  <thead>
                    <tr>
                      <th>Reading of Dell's 1.50 W</th>
                      <th>Five minutes put in</th>
                      <th>Draw at 1 kHz</th>
                      <th>Capacity</th>
                      <th>Fixed draw</th>
                      <th>Energy per report</th>
                    </tr>
                  </thead>
                  <tbody>
                    {claims.capacity.map((c) => (
                      <tr key={c.id}>
                        <td>{c.label}</td>
                        <td>{c.chargeWh.toFixed(3)} Wh</td>
                        <td>{c.draw1khzMw.toFixed(1)} mW</td>
                        <td>
                          {c.capacityWh.toFixed(1)} Wh ({Math.round(c.capacityMah)} mAh at the assumed cell
                          voltage)
                        </td>
                        <td>{c.fixedMw.toFixed(1)} mW</td>
                        <td>{c.perReportUj.toFixed(0)} µJ</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="mini">
                Neither row is Dell's figure. The first is a ceiling; the second is the twin's estimate.
              </div>
            </section>

            <section id="claim-width" className="an-card cat-section claims-width">
              <h3 className="cat-name">Counts in one report</h3>
              <p className="cat-details">{claims.widthNote}</p>
              <div className="km-scroll">
                <table className="km-table km-table-wide">
                  <thead>
                    <tr>
                      <th>Slowest rate that fits, if the report is 16 bits</th>
                      {speeds.map((v) => (
                        <th key={v}>{v} in/s</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {dpis.map((d) => (
                      <tr key={d}>
                        <td>{d.toLocaleString("en-US")} DPI</td>
                        {speeds.map((v) => {
                          const cell = pickMotion(claims.motion, d, v);
                          return (
                            <td key={v}>
                              {cell ? `${formatCounts(Math.ceil(cell.minRateHz))} Hz` : "—"}
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="mini">
                The last row and column are Dell's ceilings; the other values are round numbers
                chosen by the twin. A 16-bit report holds {formatCounts(claims.figures.reportFieldMax)} counts.
              </div>
            </section>

            <section id="claim-reflex" className="an-card cat-section claims-reflex">
              <h3 className="cat-name">How much of the click's delay this is</h3>
              <p className="cat-details">{claims.reflexNote}</p>
            </section>

            <section id="claim-constants" className="an-card cat-section claims-constants">
              <h3 className="cat-name">Every number the model uses</h3>
              <div className="km-scroll">
                <table className="km-table km-table-wide">
                  <thead>
                    <tr>
                      <th>Quantity</th>
                      <th>Value</th>
                      <th>Whose</th>
                      <th>Why this value</th>
                    </tr>
                  </thead>
                  <tbody>
                    {claims.constants.map((c) => (
                      <tr key={c.id} className={c.origin === "dell" ? "km-dell-row" : undefined}>
                        <td>{c.label}</td>
                        <td>{c.value}</td>
                        <td>{ORIGIN_LABEL[c.origin]}</td>
                        <td>{c.reason}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          </>
        )}
      </div>

      <aside className="controls">
        <section className="an-panel">
          <h2>On this page</h2>
          <nav className="cat-index">
            <button onClick={() => jump("claim-facts")}>What Dell's page says</button>
            <button onClick={() => jump("claim-line")}>Two run times make a line</button>
            <button onClick={() => jump("claim-capacity")}>The battery, bounded</button>
            <button onClick={() => jump("claim-width")}>Counts in one report</button>
            <button onClick={() => jump("claim-reflex")}>Share of the click's delay</button>
            <button onClick={() => jump("claim-constants")}>Every number</button>
          </nav>
        </section>
        {claims && (
          <section className="an-panel">
            <h2>Source</h2>
            <p className="an-desc">
              Dell's figures were read on {claims.readOn} from the{" "}
              <a href={claims.sourceUrl} target="_blank" rel="noreferrer">
                {claims.sourceLabel}
              </a>
              . The user's guide was not read. Dell states no battery capacity,
              report format or test conditions on that page, so everything
              beyond its own sentences is arithmetic or the twin's estimate.
            </p>
          </section>
        )}
      </aside>
    </>
  );
}

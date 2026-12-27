import { useEffect, useState } from "react";
import { fetchClaims } from "../api";
import { useLevel } from "../level";
import { formatJoules, formatSeconds } from "../cellGeometry";
import type { ClaimsResponse, ConstantRow } from "../types";

const ORIGIN_LABEL: Record<ConstantRow["origin"], string> = {
  dell: "Dell",
  definition: "Definition",
  estimate: "Twin's estimate",
};

// Dell's two claims, the constants each implies, and the mouse's two figures.
// Every number comes from GET /api/claims; nothing is computed here.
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
            <section id="claim-runtime" className="an-card cat-section claims-runtime">
              <h3 className="cat-name">Three months on a charge</h3>
              <p className="cat-blurb">
                Dell: "{claims.runtime.dellText}."
              </p>
              <p className="cat-details">{claims.runtime.explanation}</p>
              <table className="km-table km-table-wide">
                <tbody>
                  <tr>
                    <td>Run time (Dell)</td>
                    <td>{claims.runtime.days} days</td>
                  </tr>
                  <tr>
                    <td>Keyboard's average draw (twin's estimate)</td>
                    <td>{claims.runtime.loadUw.toFixed(1)} µW</td>
                  </tr>
                  <tr>
                    <td>Capacitance that gives exactly {claims.runtime.days} days (estimate)</td>
                    <td className="claims-capacitance">{Math.round(claims.runtime.capacitanceF)} F</td>
                  </tr>
                  <tr>
                    <td>Usable energy, full to cut-off (estimate)</td>
                    <td>
                      {formatJoules(claims.runtime.usableJ)} ({claims.runtime.usableWh.toFixed(3)} Wh)
                    </td>
                  </tr>
                  <tr>
                    <td>The same cell with no leakage (estimate)</td>
                    <td>{Math.round(claims.runtime.noLeakDays)} days</td>
                  </tr>
                  <tr>
                    <td>What the leak costs (estimate)</td>
                    <td>
                      {Math.round(claims.runtime.leakCostDays)} days,{" "}
                      {(claims.runtime.leakShare * 100).toFixed(0)}% of the no-leak run
                    </td>
                  </tr>
                </tbody>
              </table>
            </section>

            <section id="claim-turbo" className="an-card cat-section claims-turbo">
              <h3 className="cat-name">Five seconds for a day</h3>
              <p className="cat-blurb">
                Dell: "{claims.turbo.dellText}."
              </p>
              <p className="cat-details">{claims.turbo.explanation}</p>
              <div className="km-scroll">
                <table className="km-table km-table-wide">
                  <thead>
                    <tr>
                      <th>Charger, {claims.turbo.seconds} s from the cut-off</th>
                      <th>Joules added</th>
                      <th>Days at {claims.turbo.dayJ.toFixed(1)} J a day</th>
                      <th>Covers a day</th>
                      <th>Empty to cut-off</th>
                      <th>Cut-off to full</th>
                    </tr>
                  </thead>
                  <tbody>
                    {claims.turbo.rows.map((row) => (
                      <tr key={row.id} className={row.dellsFigure ? "km-dell-row" : undefined}>
                        <td>{row.label}</td>
                        <td>{formatJoules(row.addedJ)}</td>
                        <td>{row.daysAtAverage.toFixed(2)}</td>
                        <td>{row.meetsClaim ? "Yes" : "No"}</td>
                        <td>{formatSeconds(row.emptyToCutoffS)}</td>
                        <td>{formatSeconds(row.cutoffToFullS)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="mini">
                Joules, days and times are the twin's estimates for a{" "}
                {Math.round(claims.runtime.capacitanceF)} F cell. A day is the run's average,{" "}
                {claims.turbo.dayJ.toFixed(1)} J, leakage included. One average day in{" "}
                {claims.turbo.seconds} s needs {claims.turbo.oneDayCellA.toFixed(1)} A into the cell.
                Times ignore the slower finish near full.
              </div>
              <p className="cat-details">{claims.turbo.readingsNote}</p>
              <p className="cat-details">{claims.turbo.exceptionNote}</p>
              <table className="km-table km-table-wide claims-exception">
                <tbody>
                  <tr>
                    <td>
                      {claims.turbo.seconds} s on the trace's charger from {claims.turbo.emptyV.toFixed(2)} V
                      (estimate)
                    </td>
                    <td>{formatJoules(claims.turbo.emptyUsableAddedJ)} usable</td>
                  </tr>
                  <tr>
                    <td>Charge needed before the first usable joule (estimate)</td>
                    <td>{formatSeconds(claims.turbo.emptySecondsToCutoff)}</td>
                  </tr>
                </tbody>
              </table>
            </section>

            <section id="claim-mouse" className="an-card cat-section claims-mouse">
              <h3 className="cat-name">The mouse: two figures on one page</h3>
              <p className="cat-details">{claims.mouse.explanation}</p>
              <div className="km-scroll">
                <table className="km-table km-table-wide">
                  <thead>
                    <tr>
                      <th>Dell's page says</th>
                      <th>Where</th>
                      <th>Days</th>
                      <th>Draw allowed on the keyboard's cell</th>
                      <th>Cell needed at {Math.round(claims.mouse.loadLowUw)} µW</th>
                      <th>Cell needed at {Math.round(claims.mouse.loadHighUw)} µW</th>
                    </tr>
                  </thead>
                  <tbody>
                    {claims.mouse.rows.map((row) => (
                      <tr key={row.id}>
                        <td>"{row.dellText}"</td>
                        <td>{row.where}</td>
                        <td>{row.days}</td>
                        <td>{Math.round(row.loadAtKeyboardCellUw)} µW</td>
                        <td>{Math.round(row.capacitanceLowF)} F</td>
                        <td>{Math.round(row.capacitanceHighF)} F</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="mini">
                The first three columns are Dell's. The last three are the twin's estimates.
              </div>
              <p className="cat-details">{claims.mouse.chargingNote}</p>
            </section>

            <section id="claim-shape" className="an-card cat-section claims-shape">
              <h3 className="cat-name">Why the cut-off wastes little and costs time</h3>
              <p className="cat-details">{claims.shape.explanation}</p>
              <table className="km-table km-table-wide">
                <tbody>
                  <tr>
                    <td>Share of a full cell's energy below the cut-off (estimate)</td>
                    <td>{(claims.shape.belowCutoffEnergyShare * 100).toFixed(0)}%</td>
                  </tr>
                  <tr>
                    <td>Share of a constant-current charge spent below the cut-off (estimate)</td>
                    <td>{(claims.shape.belowCutoffTimeShare * 100).toFixed(0)}%</td>
                  </tr>
                  <tr>
                    <td>Voltage at which half the usable energy is gone (estimate)</td>
                    <td>{claims.shape.halfEnergyV.toFixed(2)} V</td>
                  </tr>
                  <tr>
                    <td>
                      What-if: a hybrid cell, {claims.shape.hybridVMax.toFixed(1)} V to{" "}
                      {claims.shape.hybridVCut.toFixed(1)} V, for the same 90 days (estimate)
                    </td>
                    <td>
                      {Math.round(claims.shape.hybridCapacitanceF)} F,{" "}
                      {(claims.shape.hybridBelowCutoffEnergyShare * 100).toFixed(0)}% below the cut-off
                    </td>
                  </tr>
                </tbody>
              </table>
              <p className="cat-details">{claims.shape.hybridNote}</p>
            </section>

            <section id="claim-constants" className="an-card cat-section claims-constants">
              <h3 className="cat-name">Every number the model uses</h3>
              <div className="km-scroll">
                <table className="km-table km-table-wide">
                  <thead>
                    <tr>
                      <th>Figure</th>
                      <th>Value</th>
                      <th>Whose</th>
                      <th>Where it comes from</th>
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
            <button onClick={() => jump("claim-runtime")}>Three months on a charge</button>
            <button onClick={() => jump("claim-turbo")}>Five seconds for a day</button>
            <button onClick={() => jump("claim-mouse")}>The mouse's two figures</button>
            <button onClick={() => jump("claim-shape")}>The cut-off</button>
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
              . Dell publishes no capacitance, voltage, leakage or power draw
              there, so every other figure is the twin's estimate.
            </p>
          </section>
        )}
      </aside>
    </>
  );
}

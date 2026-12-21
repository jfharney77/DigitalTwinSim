import { useEffect, useState } from "react";
import { fetchClaims } from "../api";
import { useLevel } from "../level";
import { formatMinutes, formatMonths, formatPct, formatUa } from "../life";
import type { ClaimsResponse, ConstantRow } from "../types";

const ORIGIN_LABEL: Record<ConstantRow["origin"], string> = {
  dell: "Dell",
  definition: "Definition",
  estimate: "Twin's estimate",
};

function change(share: number): string {
  if (share === 0) return "the reference";
  return `${share > 0 ? "+" : "−"}${Math.abs(share * 100).toFixed(1)}%`;
}

// Dell's one claim, the current it implies for each device, and the two
// tables. Every number comes from GET /api/claims; nothing is computed here.
export function ClaimsPage() {
  const [claims, setClaims] = useState<ClaimsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    fetchClaims()
      .then(setClaims)
      .catch((e) => setError(String(e)));
  }, [level]);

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
            <section id="claim-implied" className="an-card cat-section claims-implied">
              <h3 className="cat-name">One claim, two currents</h3>
              <p className="cat-blurb">Dell: "{claims.dellText}."</p>
              <p className="cat-blurb">Dell's footnote: "{claims.dellFootnote}"</p>
              <p className="cat-details">{claims.impliedNote}</p>
              <div className="km-scroll">
                <table className="km-table km-table-wide">
                  <thead>
                    <tr>
                      <th>Device</th>
                      <th>Cells</th>
                      <th>Average 36 months allows (estimate)</th>
                      <th>The default desk draws (estimate)</th>
                      <th>The default desk lasts (estimate)</th>
                    </tr>
                  </thead>
                  <tbody>
                    {claims.implied.map((r) => (
                      <tr key={r.id}>
                        <td>{r.device}</td>
                        <td>{r.cells}</td>
                        <td>{formatUa(r.impliedUa)}</td>
                        <td>{formatUa(r.defaultUa)}</td>
                        <td>{formatMonths(r.defaultMonths)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>

            <section id="claim-keyboard" className="an-card cat-section claims-keyboard">
              <h3 className="cat-name">The keyboard: hours awake</h3>
              <p className="cat-details">{claims.keyboardNote}</p>
              <div className="km-scroll">
                <table className="km-table km-table-wide">
                  <thead>
                    <tr>
                      <th>Desk</th>
                      <th>Months on two AAA (estimate)</th>
                      <th>Against the default</th>
                      <th>Dell's 36 months</th>
                    </tr>
                  </thead>
                  <tbody>
                    {claims.keyboard.map((r) => (
                      <tr key={r.id}>
                        <td>{r.label}</td>
                        <td>{formatMonths(r.months)}</td>
                        <td>{change(r.change)}</td>
                        <td>{r.meetsClaim ? "met" : "not met"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="mini">
                Keystrokes are {formatPct(claims.keystrokeShare * 100)} of the default week's
                charge, and one hour awake costs what{" "}
                {claims.keystrokesPerAwakeHour.toLocaleString("en-US")} keystrokes do. The keyboard
                meets 36 months up to {claims.kbAwakeHForClaim.toFixed(1)} hours awake on each of
                five days. All on the twin's estimates.
              </div>
            </section>

            <section id="claim-mouse" className="an-card cat-section claims-mouse">
              <h3 className="cat-name">The mouse: time moving</h3>
              <p className="cat-details">{claims.mouseNote}</p>
              <div className="km-scroll">
                <table className="km-table km-table-wide">
                  <thead>
                    <tr>
                      <th>Movement on a working day</th>
                      <th>Months on one AA (estimate)</th>
                      <th>AA cells a year (estimate)</th>
                      <th>Dell's 36 months</th>
                    </tr>
                  </thead>
                  <tbody>
                    {claims.mouse.map((r) => (
                      <tr key={r.id}>
                        <td>{r.label}</td>
                        <td>{formatMonths(r.months)}</td>
                        <td>{r.cellsPerYear.toFixed(2)}</td>
                        <td>{r.meetsClaim ? "met" : "not met"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="mini">
                The mouse meets 36 months below{" "}
                {formatMinutes(claims.mouseMoveHForClaim * 60)} of movement a working day, on the
                twin's estimates.
              </div>
            </section>

            <section id="claim-left-out" className="an-card cat-section claims-left-out">
              <h3 className="cat-name">What this page leaves out</h3>
              <p className="cat-details">{claims.notModelled}</p>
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
                      <th>Why</th>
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
              <div className="mini">
                Source for the rows marked Dell:{" "}
                <a href={claims.sourceUrl} target="_blank" rel="noreferrer">
                  {claims.sourceLabel}
                </a>
                , read {claims.readOn}.
              </div>
            </section>
          </>
        )}
      </div>
    </>
  );
}

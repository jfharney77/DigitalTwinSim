import { METHOD_LABEL, againstCheapest, closedForm, how, metLine, withFraction, withMethod, withNotice } from "../curtail";
import type { CurtailReport, SimEvent } from "../types";

// DCI-295: one utility request met three ways. Every row is an engine run on
// the same build; the request and the GPU constants are estimates.

const FRACTIONS = [0.1, 0.2, 0.3, 0.4, 0.6, 0.8];
const NOTICES = [0, 30];

export function CurtailPanel({
  report,
  events,
  onEvents,
}: {
  report: CurtailReport;
  events: SimEvent[];
  onEvents: (events: SimEvent[]) => void;
}) {
  return (
    <div className="an-panel curtail-panel">
      <h2>The utility's request, met three ways</h2>
      <div className="mini curtail-met">{metLine(report)}</div>
      <div className="curtail-controls">
        <label className="mini">
          Shed
          <select
            className="curtail-fraction"
            value={report.requestedFraction}
            onChange={(e) => onEvents(withFraction(events, +e.target.value))}
          >
            {[...new Set([...FRACTIONS, report.requestedFraction])].sort((a, b) => a - b).map((f) => (
              <option key={f} value={f}>{`${Math.round(100 * f)}% of facility power`}</option>
            ))}
          </select>
        </label>
        <label className="mini">
          Notice
          <select
            className="curtail-notice"
            value={report.noticeMin}
            onChange={(e) => onEvents(withNotice(events, +e.target.value))}
          >
            {[...new Set([...NOTICES, report.noticeMin])].sort((a, b) => a - b).map((n) => (
              <option key={n} value={n}>{n === 0 ? "none" : `${n} minutes`}</option>
            ))}
          </select>
        </label>
      </div>
      <table className="mini curtail-table">
        <thead>
          <tr>
            <th>Method</th>
            <th>Met</th>
            <th>Hours of output lost</th>
            <th>How</th>
            <th />
          </tr>
        </thead>
        <tbody>
          {report.rows.map((r) => (
            <tr key={r.method} className={r.played ? "curtail-played" : ""} data-method={r.method}>
              <td>{METHOD_LABEL[r.method]}</td>
              <td>{r.met ? "yes" : "no"}</td>
              <td>
                {r.lostFactoryHours.toFixed(2)}
                {againstCheapest(report, r) && <span className="curtail-ratio">{` (${againstCheapest(report, r)})`}</span>}
              </td>
              <td>{how(r)}</td>
              <td>
                {r.played ? (
                  "on screen"
                ) : (
                  <button className="curtail-play" onClick={() => onEvents(withMethod(events, r.method))}>
                    Play
                  </button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="mini">{closedForm(report)}</div>
      <div className="mini">
        The request is a share of the whole site's power (it drew {report.baselineMw.toFixed(3)} MW
        the hour before), so the GPU cut is a little deeper than the request:{" "}
        {(100 * report.rows[0].gpuCutFraction).toFixed(1)}% by the clock here.
      </div>
      <div className="mini">{report.about}</div>
    </div>
  );
}

import { useMemo, useState } from "react";
import type { DetectState, RestorePanelData } from "../types";

// Which copy to restore, as a probability (DCI-153). Every number is served
// by the backend (restore.py); the sliders only pick a row of the served
// grid. P(dirty) bars appear once the trace has a posterior.

function pct(p: number): string {
  if (p >= 0.9995) return "certain";
  if (p < 0.01) return `${(p * 100).toFixed(2)}%`;
  return `${(p * 100).toFixed(0)}%`;
}

export function RestorePanel({
  data,
  state,
}: {
  data: RestorePanelData;
  state: DetectState | null;
}) {
  const rs = useMemo(
    () => [...new Set(data.advice.map((a) => a.rCost))].sort((a, b) => a - b),
    [data],
  );
  const priors = data.pDirtyByPrior.map((p) => p.earlyPrior);
  const [ri, setRi] = useState(Math.max(0, rs.indexOf(data.defaultR)));
  const [early, setEarly] = useState(data.defaultEarlyPrior);
  const r = rs[ri];
  const row = data.advice.find((a) => a.rCost === r && a.earlyPrior === early);
  const pd =
    data.pDirtyByPrior.find((p) => p.earlyPrior === early)?.pDirty ??
    data.pDirty;
  const showCounts = !!state?.flaggedFiles;
  const showPosterior = !!state?.pDirty;

  return (
    <section className="restore-panel" aria-label="Restore point">
      <h3>Which copy to restore</h3>
      {!showCounts && (
        <p className="mini">
          The counts appear once content inspection has scored the copies.
        </p>
      )}
      {showCounts && (
        <div className="rp-grid" role="table">
          <div className="rp-row rp-head" role="row">
            <span role="columnheader">snapshot</span>
            <span role="columnheader">flagged</span>
            <span role="columnheader">P(dirty)</span>
            <span role="columnheader">age at restore</span>
          </div>
          {data.snapshots.map((s, i) => {
            const advised = showPosterior && row?.snapshot === s;
            const naive = data.naiveSnapshot === s;
            return (
              <div
                key={s}
                role="row"
                className={
                  "rp-row" +
                  (advised ? " rp-advised" : "") +
                  (naive ? " rp-naive" : "")
                }
              >
                <span role="cell">
                  {s}
                  {advised ? " · advised" : ""}
                  {naive ? " · threshold pick" : ""}
                </span>
                <span role="cell">
                  {data.flaggedFiles[i].toLocaleString()}
                  {data.flaggedFiles[i] >= data.threshold ? " ▲" : ""}
                </span>
                <span role="cell" className="rp-bar-cell">
                  {showPosterior ? (
                    <>
                      <span className="rp-bar">
                        <span
                          className="rp-bar-fill"
                          style={{ width: `${Math.max(1, pd[i] * 100)}%` }}
                        />
                      </span>
                      <span className="rp-p">{pct(pd[i])}</span>
                    </>
                  ) : (
                    "—"
                  )}
                </span>
                <span role="cell">{data.agesAtRestoreHours[i]} h</span>
              </div>
            );
          })}
        </div>
      )}
      {showCounts && (
        <p className="mini">
          A clean copy averages {data.cleanMean.toFixed(0)} flagged files; ▲
          marks a count at or over the threshold of {data.threshold}.
        </p>
      )}
      {showPosterior && row && (
        <>
          <label className="rp-control">
            <span>
              cost of restoring the attack, R: {r.toLocaleString()} h of work
            </span>
            <input
              type="range"
              min={0}
              max={rs.length - 1}
              step={1}
              value={ri}
              onChange={(e) => setRi(Number(e.target.value))}
              aria-label="cost of restoring the attack, hours of work"
            />
          </label>
          <label className="rp-control">
            <span>prior on an early onset, per copy</span>
            <select
              value={early}
              onChange={(e) => setEarly(Number(e.target.value))}
            >
              {priors.map((p) => (
                <option key={p} value={p}>
                  {p}
                </option>
              ))}
            </select>
          </label>
          <p className="mini">
            Advised: snapshot {row.snapshot}, expected cost{" "}
            {row.expectedCostHours.toFixed(0)} h (lost work plus R times
            P(dirty)). The threshold rule would restore snapshot{" "}
            {data.naiveSnapshot}, dirty with probability{" "}
            {pct(pd[data.naiveSnapshot - 1])}.
            {data.breakEvenR !== null &&
              ` At the default prior, snapshot 3 beats snapshot 4 once R exceeds about ${data.breakEvenR.toFixed(0)} h.`}{" "}
            R below {data.rFloorHours} h is refused: the rule would then
            prefer a copy it believes dirty. Requiring the damage to only
            grow (the monotone version) puts snapshot 3 at{" "}
            {pct(data.pDirtyMonotone[2])}.
          </p>
        </>
      )}
      <p className="mini">{data.note}</p>
    </section>
  );
}

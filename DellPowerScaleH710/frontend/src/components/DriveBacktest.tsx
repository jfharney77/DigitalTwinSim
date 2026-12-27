import { useEffect, useState } from "react";
import { fetchDriveBacktest } from "../api";
import { pct1 } from "../driveHealth";
import type { BacktestResponse } from "../types";

// DCI-268's backtest: one quarter of Backblaze's daily SMART data set beside
// the model's assumptions. Every number comes from
// GET /api/drive-health/backtest; the served model above is unchanged.

const fmt = (x: number) => x.toLocaleString("en-US", { maximumSignificantDigits: 3 });

export function DriveBacktest() {
  const [b, setB] = useState<BacktestResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let stale = false;
    fetchDriveBacktest()
      .then((r) => !stale && setB(r))
      .catch((e) => !stale && setError(String(e)));
    return () => {
      stale = true;
    };
  }, []);

  if (error) return <p className="mini an-error">{error}</p>;
  if (!b) return null;
  return (
    <div className="health-backtest" data-quarter={b.quarter}>
      <h3>Checked against Backblaze's data</h3>
      <p className="mini">
        {b.quarter}, {b.firstDay} to {b.lastDay}: {b.drives.toLocaleString("en-US")} drives of{" "}
        {b.sizeTb[0]} to {b.sizeTb[1]} TB, {b.driveDays.toLocaleString("en-US")} drive-days and{" "}
        {b.failures.toLocaleString("en-US")} failures in Backblaze's published daily SMART data
        (downloaded {b.downloaded}). Backblaze's drives, not Dell's: a check on the model's shape,
        not a figure for this chassis.
      </p>
      <div className="bet-scroll">
        <table className="sweep-out bet-out health-backtest-table">
          <thead>
            <tr>
              <th scope="col">Input or rate</th>
              <th scope="col">The model assumes</th>
              <th scope="col">The quarter shows</th>
            </tr>
          </thead>
          <tbody>
            {b.rows.map((r) => (
              <tr key={r.id} data-row={r.id}>
                <th scope="row">
                  {r.label}
                  {r.note && <div className="mini">{r.note}</div>}
                </th>
                <td>
                  {fmt(r.assumed)} {r.unit}
                  <div className="mini">{r.assumedBasis}</div>
                </td>
                <td>
                  {fmt(r.measured)} {r.unit}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mini">
        As a warning, over {b.horizonDays} days: {pct1(b.precision.growing)} of drive-days spent
        growing and {pct1(b.precision.flagged)} of those spent flagged but static were followed by a
        failure. Of the failures, {pct1(b.recall.growing)} had grown and {pct1(b.recall.either)} had
        been flagged in the {b.horizonDays} days before. Half failed within {b.leadDays.median} days
        of the first growing day seen in the quarter (a quarter of them within {b.leadDays.p25}).
      </p>
      <p className="mini">
        Refitted on the quarter, a flag means {pct1(b.failIfFlagged)} odds of failing within the
        year and a clean drive {pct1(b.failIfClean)}. Retiring on growth beats waiting once an
        unplanned rebuild costs more than {b.crossovers.growthBeatsWaiting} of a drive (served:{" "}
        {b.servedCrossovers.growthBeatsWaiting}); retiring on any flag beats waiting past{" "}
        {b.crossovers.anyFlagBeatsWaiting} (served: {b.servedCrossovers.anyFlagBeatsWaiting}) and
        beats retiring on growth past {b.crossovers.anyFlagBeatsGrowth} (served:{" "}
        {b.servedCrossovers.anyFlagBeatsGrowth}).
      </p>
      <ul className="mini health-findings">
        {b.findings.map((f, i) => (
          <li key={i}>{f}</li>
        ))}
      </ul>
      <p className="mini">
        Source: Backblaze Drive Stats, {b.source}, file {b.dataFile}. Cite Backblaze as the source;
        the data is free and not for sale.
      </p>
    </div>
  );
}

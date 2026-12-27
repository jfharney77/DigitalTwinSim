import {
  BUCKETS,
  bucketTb,
  describeDay,
  ledgerTotal,
  px,
  py,
  stackAreas,
  zoomRange,
} from "../cleanLedger";
import type { Bucket, Frame } from "../cleanLedger";
import type { CleanDay, CleanSummary } from "../types";

// Where the stored terabytes are (DCI-294): the four buckets stacked on the
// appliance's own scale, then the total on a cut axis against the engine's
// daily clean, where a weekly sawtooth is the whole picture.

const COLOR: Record<Bucket, string> = {
  live: "#c98f2c",
  reclaimable: "#8a97a8",
  held: "#2596be",
  orphaned: "#e0564a",
};
const LABEL: Record<Bucket, string> = {
  live: "live",
  reclaimable: "deleted, waiting for the clean",
  held: "held by a lock",
  orphaned: "lock ended, never deleted",
};

export function CleanLedgerChart({
  ledger,
  cursor,
  usableTb,
  retentionDays,
  summary,
}: {
  ledger: CleanDay[];
  cursor: number;
  usableTb: number;
  retentionDays: number;
  summary: CleanSummary;
}) {
  if (ledger.length < 2) return null;
  const W = 560;
  const H = 150;
  const ZH = 110;
  const PAD = 4;
  const days = ledger[ledger.length - 1].day || 1;
  const cur = ledger[Math.min(cursor, ledger.length - 1)];
  const alertTb = (summary.spaceAlertPct / 100) * usableTb;
  const peak = Math.max(...ledger.map(ledgerTotal));
  // The appliance's scale when the run gets anywhere near it; the data's own
  // otherwise, and the caption says which.
  const nearFull = peak >= 0.5 * usableTb;
  const full: Frame = {
    w: W, h: H, pad: PAD, days, yMin: 0,
    yMax: (nearFull ? Math.max(usableTb, peak) : peak) * 1.06,
  };
  const areas = stackAreas(ledger, full);
  const [zLo, zHi] = zoomRange(ledger, retentionDays + 1);
  const zoom: Frame = { w: W, h: ZH, pad: PAD, days, yMin: zLo, yMax: zHi };
  const line = (get: (r: CleanDay) => number) =>
    ledger
      .map((r, i) => `${i === 0 ? "M" : "L"}${px(zoom, r.day).toFixed(1)},${py(zoom, get(r)).toFixed(1)}`)
      .join(" ");
  const shown = BUCKETS.filter((b) => b === "live" || ledger.some((r) => bucketTb(r, b) > 0));
  const alertDay = summary.spaceAlertDay;
  const mono = "ui-monospace, monospace";

  return (
    <div className="strip-chart clean-ledger">
      <div className="mini strip-title">
        <span>stored on the appliance, by what holds it (TB)</span>
        <span>{ledgerTotal(cur).toFixed(2)} TB on day {cur.day}</span>
      </div>
      <div className="mini clean-key">
        {shown.map((b) => (
          <span key={b} className="tw-swatch" style={{ ["--tw-swatch" as string]: COLOR[b] }}>
            {bucketTb(cur, b).toFixed(2)} {LABEL[b]}
          </span>
        ))}
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} style={{ width: "100%" }} role="img"
        className="clean-stack" aria-label={describeDay(cur)}>
        <rect x={0} y={0} width={W} height={H} fill="#0d1420" stroke="#1f2935" strokeWidth={0.5} />
        {BUCKETS.map((b) =>
          areas[b] ? <path key={b} className={`clean-area clean-${b}`} d={areas[b]} fill={COLOR[b]} fillOpacity={0.85} /> : null,
        )}
        {nearFull && (
          <>
            <line x1={PAD} x2={W - PAD} y1={py(full, usableTb)} y2={py(full, usableTb)}
              stroke="#c8281e" strokeWidth={0.8} strokeDasharray="4 3" />
            <text x={PAD + 3} y={py(full, usableTb) + 11} fontSize={9} fill="#ff6b5e" fontFamily={mono}>
              usable {usableTb.toFixed(0)} TB
            </text>
            <line className="clean-alert-line" x1={PAD} x2={W - PAD} y1={py(full, alertTb)} y2={py(full, alertTb)}
              stroke="#e6b450" strokeWidth={0.8} strokeDasharray="2 3" />
            <text x={PAD + 3} y={py(full, alertTb) + 11} fontSize={9} fill="#e6b450" fontFamily={mono}>
              space alert {summary.spaceAlertPct.toFixed(0)}%
              {alertDay >= 0 ? `, reached day ${alertDay}` : ""}
            </text>
          </>
        )}
        <line x1={px(full, cur.day)} x2={px(full, cur.day)} y1={PAD} y2={H - PAD}
          stroke="#e8ecf1" strokeWidth={0.6} strokeOpacity={0.5} />
      </svg>
      <div className="mini">
        {nearFull
          ? `The axis runs to the appliance's ${usableTb.toFixed(0)} TB.`
          : `The axis stops at this run's fullest day, ${peak.toFixed(2)} TB of the appliance's ${usableTb.toFixed(0)} TB.`}
      </div>

      <div className="mini strip-title" style={{ marginTop: 8 }}>
        <span>the total on a cut axis, {zLo.toFixed(2)} to {zHi.toFixed(2)} TB</span>
        <span>
          <span className="tw-swatch" style={{ ["--tw-swatch" as string]: "#c98f2c" }}>
            {ledgerTotal(cur).toFixed(2)} this schedule
          </span>
          {" · "}
          <span className="tw-swatch" style={{ ["--tw-swatch" as string]: "#8a97a8" }}>
            {cur.dailyCleanTb.toFixed(2)} daily clean, no lock
          </span>
        </span>
      </div>
      <svg viewBox={`0 0 ${W} ${ZH}`} style={{ width: "100%" }} className="clean-zoom" aria-hidden="true">
        <rect x={0} y={0} width={W} height={ZH} fill="#0d1420" stroke="#1f2935" strokeWidth={0.5} />
        <path d={line((r) => r.dailyCleanTb)} fill="none" stroke="#8a97a8" strokeWidth={1} strokeDasharray="5 3" />
        <path d={line(ledgerTotal)} fill="none" stroke="#c98f2c" strokeWidth={1.4} />
        <line x1={px(zoom, cur.day)} x2={px(zoom, cur.day)} y1={PAD} y2={ZH - PAD}
          stroke="#e8ecf1" strokeWidth={0.6} strokeOpacity={0.5} />
      </svg>
      <div className="mini">
        The axis does not start at zero: it spans the totals from day {retentionDays + 1} on,
        and earlier days below it sit on the bottom edge. The dashed line is the same estate
        on the engine's default: a clean every day and no lock.
      </div>

      <div className="clean-readouts">
        <div className="stat next-clean">
          <span>next clean</span>
          <span>{cur.cleanRan ? "ran today" : `in ${cur.nextCleanInDays} ${cur.nextCleanInDays === 1 ? "day" : "days"}`}</span>
        </div>
        <div className="stat">
          <span>freed by today's clean</span>
          <span>{cur.reclaimedTb.toFixed(2)} TB</span>
        </div>
        <div className="stat catalog-vs-appliance">
          <span>backups: catalog / appliance</span>
          <span>{cur.catalogGenerations} / {cur.applianceGenerations}</span>
        </div>
        <div className="stat">
          <span>expired each day (steady)</span>
          <span>{summary.expiredPerDayTb.toFixed(4)} TB</span>
        </div>
        <div className="stat">
          <span>fullest day, this run</span>
          <span>{summary.peakPhysicalTb.toFixed(2)} TB, day {summary.peakDay}</span>
        </div>
        <div className="stat">
          <span>closed form: steady + (interval − 1) days</span>
          <span>{summary.closedFormSawtoothPeakTb.toFixed(2)} TB</span>
        </div>
        {summary.closedFormLockOverhangTb > 0 && (
          <div className="stat">
            <span>closed form: lock past retention holds</span>
            <span>{summary.closedFormLockOverhangTb.toFixed(2)} TB</span>
          </div>
        )}
        {summary.closedFormAlertDay !== null && (
          <div className="stat">
            <span>closed form: {summary.spaceAlertPct.toFixed(0)}% alert if nobody re-sends</span>
            <span>day {summary.closedFormAlertDay.toFixed(0)}</span>
          </div>
        )}
      </div>
    </div>
  );
}

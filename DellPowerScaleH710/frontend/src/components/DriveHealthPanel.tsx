import { useEffect, useState } from "react";
import { fetchDriveHealth } from "../api";
import { GRID, GRID_H, GRID_W, STATE_NAME, cellAt, cheapestSentence, daySummary, oneIn, pct1 } from "../driveHealth";
import type { DriveDay, DriveHealthResponse } from "../types";
import { DriveBacktest } from "./DriveBacktest";

// Which of the sixty drives to retire before they fail (DCI-268). Every
// number comes from GET /api/drive-health; this file only draws and words it.

// Listed in static.json too, so the hosted build has each.
const AFRS = ["1.36", "1.55", "1.57"];

const DECISION: Record<string, string> = {
  watch: "Watch",
  retire: "Retire",
  smartfailing: "SmartFail running",
};

function Grid({ day, lot, lotNode }: { day: DriveDay; lot: string; lotNode: number }) {
  const lotY = GRID.top + (lotNode - 1) * (GRID.cell + GRID.gap);
  return (
    <svg
      className="bet-chart health-grid"
      viewBox={`0 0 ${GRID_W} ${GRID_H}`}
      role="img"
      aria-label={daySummary(day.day, day.states, day.alarm, lot)}
    >
      <text x={GRID.left} y={14}>Bay 1</text>
      <text x={GRID.left + 14 * (GRID.cell + GRID.gap) + GRID.cell} y={14} textAnchor="end">
        Bay 15
      </text>
      {[1, 2, 3, 4].map((n) => (
        <text key={n} x={0} y={GRID.top + (n - 1) * (GRID.cell + GRID.gap) + GRID.cell / 2 + 5}>
          Node {n}
        </text>
      ))}
      <text
        className={day.alarm ? "bet-strong" : ""}
        x={GRID.left + GRID.bays * (GRID.cell + GRID.gap) + 6}
        y={lotY + GRID.cell / 2 + 5}
      >
        {day.alarm ? `${lot}: alarmed` : `${lot}: one lot`}
      </text>
      {day.states.split("").map((c, i) => {
        const at = cellAt(i);
        return (
          <g key={i} className={`health-cell health-${c}`}>
            <title>{`Node ${at.node}, bay ${at.bay}: ${STATE_NAME[c]}`}</title>
            <rect x={at.x} y={at.y} width={GRID.cell} height={GRID.cell} rx={2} />
            {c !== "H" && (
              <text x={at.x + GRID.cell / 2} y={at.y + GRID.cell / 2 + 5} textAnchor="middle">
                {c}
              </text>
            )}
          </g>
        );
      })}
    </svg>
  );
}

export function DriveHealthPanel({ level }: { level: number }) {
  const [afr, setAfr] = useState("1.57");
  const [u, setU] = useState<number | null>(null);
  const [dayIndex, setDayIndex] = useState(12);
  const [h, setH] = useState<DriveHealthResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let stale = false;
    fetchDriveHealth(afr)
      .then((r) => {
        if (stale) return;
        setH(r);
        setError(null);
      })
      .catch((e) => !stale && setError(String(e)));
    return () => {
      stale = true;
    };
  }, [afr]);

  const cost = u ?? h?.unplannedCostDefault ?? 1;
  const run = h?.runs.find((r) => r.unplannedCost === cost) ?? h?.runs[0];
  const day = run?.days[Math.min(dayIndex, (run?.days.length ?? 1) - 1)];
  const best = h?.policies.find((p) => p.id === run?.cheapest);
  const anchor = (id: string) => h?.anchors.find((a) => a.id === id)?.value ?? 0;

  return (
    <section className="sweep drive-health" aria-label="Which drives to retire before they fail">
      <h3>Which drives to retire before they fail</h3>
      <p className="mini">
        {level <= 2
          ? "A hard disk keeps counts of its own trouble, such as sectors it had to give up on. Dell's OneFS software can retire a disk on request, a step called SmartFail: it copies that disk's share of the data onto the others while the disk still reads, then drops it. Done before the disk dies, the work is planned. Left until it dies, the cluster has to rebuild the data in a hurry from what is left. So which disks are worth retiring early? That depends on one thing you set below: how much an unplanned rebuild costs you, counted in disks."
          : "OneFS can SmartFail a drive: quarantine it, reprotect its data across the pool while it still reads, then remove it. Doing that ahead of a failure trades an unplanned FlexProtect for a planned one. The model below has three drive states (clean, flagged, flag growing), rates fitted to two fractions Backblaze published, and one input that decides the policy: what an unplanned rebuild costs, in drives."}
      </p>
      <p className="mini">
        What OneFS does without being asked: Dell's SmartFail article says it "only automatically
        smartfails devices as a last resort", that a drive or node can be smartfailed by hand, and
        that Dell recommends consulting its support first. The policy on this page is the twin's,
        not OneFS's.
      </p>
      <div className="sweep-buttons" role="group" aria-label="Fleet failure rate">
        <span className="mini">Fleet failure rate</span>
        {AFRS.map((id) => {
          const opt = h?.afrOptions.find((o) => o.id === id);
          return (
            <button
              key={id}
              type="button"
              aria-pressed={id === afr}
              className={id === afr ? "active" : ""}
              onClick={() => setAfr(id)}
            >
              {id}%{opt ? `, ${opt.label}` : ""}
            </button>
          );
        })}
      </div>
      {error && <div className="mini an-error">{error}</div>}
      {h && run && day && best && (
        <>
          <p className="mini health-flag">
            <strong>
              A flag raises a drive's chance of failing within the year from {pct1(h.failIfClean)} to{" "}
              {pct1(h.failIfFlagged)}.
            </strong>{" "}
            Backblaze found one of five SMART counters ({h.attributes.join(", ")}) above zero on 76.7%
            of its failed drives and 4.2% of its working ones. The rest is Bayes' rule at the fleet
            rate chosen above. Over its remaining life a flagged drive fails{" "}
            {pct1(h.failBeforeEndOfLife.flagged)} of the time, and one whose flag is growing{" "}
            {pct1(h.failBeforeEndOfLife.growing)}, on this model's estimates.
          </p>
          <div className="sweep-buttons" role="group" aria-label="Cost of an unplanned rebuild, in drives">
            <span className="mini">An unplanned rebuild costs</span>
            {h.runs.map((r) => (
              <button
                key={r.unplannedCost}
                type="button"
                aria-pressed={r.unplannedCost === cost}
                className={r.unplannedCost === cost ? "active" : ""}
                onClick={() => setU(r.unplannedCost)}
              >
                {r.unplannedCost}
              </button>
            ))}
            <span className="mini">drives</span>
          </div>
          <div className="bet-scroll">
            <table className="sweep-out bet-out health-policies">
              <thead>
                <tr>
                  <th scope="col">Policy</th>
                  <th scope="col">Unplanned failures a year</th>
                  <th scope="col">Retirements a year</th>
                  <th scope="col">Retired needlessly</th>
                  <th scope="col">Cost, drives a year</th>
                </tr>
              </thead>
              <tbody>
                {h.policies.map((p) => (
                  <tr key={p.id}>
                    <th scope="row">{p.name}</th>
                    <td>{p.unplanned.toFixed(2)}</td>
                    <td>{p.retirements.toFixed(2)}</td>
                    <td>{p.needless.toFixed(2)}</td>
                    <td className={p.id === run.cheapest ? "sweep-disk" : ""}>
                      {run.costs[p.id].toFixed(2)}
                      {p.id === run.cheapest ? ", cheapest" : ""}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mini health-verdict">
            {cheapestSentence(cost, best.name, run.costs[best.id], run.costs.wait)} Retiring on growth
            beats waiting once a rebuild costs more than {h.crossovers.growthBeatsWaiting.toFixed(2)}{" "}
            drives, and retiring on any flag beats retiring on growth above{" "}
            {h.crossovers.anyFlagBeatsGrowth.toFixed(2)}. Per chassis of {h.drives} drives; a planned
            SmartFail is costed at {anchor("planned")} of a drive and a needless retirement at{" "}
            {anchor("wasted")}.
          </p>

          <h3>Thirty days in one chassis</h3>
          <p className="mini">
            An invented month. Two drives start with a flag that is not growing. On day 12 a drive in
            node 3 starts counting pending sectors, and on day 20 a second drive from the same
            manufacturing lot starts reallocating. Move the day to see what the daily check decides.
          </p>
          <div className="health-day">
            <label htmlFor="health-day">Day {day.day}</label>
            <input
              id="health-day"
              type="range"
              min={0}
              max={run.days.length - 1}
              value={day.day}
              onChange={(e) => setDayIndex(Number(e.target.value))}
            />
            <div className="sweep-buttons" role="group" aria-label="Jump to a day">
              {[0, 12, 13, 20, 21, 30].map((d) => (
                <button
                  key={d}
                  type="button"
                  aria-pressed={d === day.day}
                  className={d === day.day ? "active" : ""}
                  onClick={() => setDayIndex(d)}
                >
                  {d}
                </button>
              ))}
            </div>
          </div>
          <div className="bet-scroll">
            <Grid day={day} lot={h.suspectBatch} lotNode={h.suspectNode} />
          </div>
          <p className="mini">
            F is a flagged drive, G one whose flag grew in the last seven days, S a SmartFail in
            progress and R a bay with a new drive. Empty squares are clean drives.{" "}
            {day.alarm
              ? `The lot in node ${h.suspectNode} is alarmed: ${day.batchEvents} of its drives started growing inside thirty days, and more than ${h.batchBound} is past what chance allows at three times the expected rate.`
              : `No lot is alarmed. A lot of fifteen is alarmed when more than ${h.batchBound} of its drives start growing or fail inside thirty days.`}
          </p>
          {day.decisions.length > 0 && (
            <div className="bet-scroll">
              <table className="sweep-out bet-out health-decisions">
                <thead>
                  <tr>
                    <th scope="col">Drive</th>
                    <th scope="col">State</th>
                    <th scope="col">Fails before end of life</th>
                    <th scope="col">Decision</th>
                    <th scope="col">Why</th>
                  </tr>
                </thead>
                <tbody>
                  {day.decisions.map((d) => (
                    <tr key={d.drive}>
                      <th scope="row">
                        Node {d.node}, bay {d.bay}
                      </th>
                      <td>{STATE_NAME[d.state]}</td>
                      <td>{pct1(d.failProbability)}</td>
                      <td>{DECISION[d.decision]}</td>
                      <td className="fan-basis">{d.reason}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <p className="mini health-jobs">
            {run.smartfails.length > 0
              ? `SmartFails this month, one at a time and never two in a row on one node: ${run.smartfails.join("; ")}.`
              : "No SmartFail is scheduled this month."}
          </p>

          <h3>Durability is not the reason</h3>
          <p className="mini">
            {level <= 2
              ? "It is natural to think flagged disks are replaced to avoid losing data. On this model that is not what the replacement buys. This pool survives any two disks failing at once. Data is lost only if two more fail while the first one's data is still being rebuilt, and the table shows how rare that is. Early replacement buys calm and steady speed, not safety. The exception is a bad manufacturing lot, where the disks fail together."
              : "+2d:1n survives two drive failures, so loss takes two more inside one rebuild window. For independent drives at the fleet rate that is rare enough that early retirement buys rebuild impact and urgency, not durability. A shared bad lot is the exception, which is why the alarm is on the lot and not on a single drive's flag."}
          </p>
          <div className="bet-scroll">
            <table className="sweep-out bet-out health-exposure">
              <thead>
                <tr>
                  <th scope="col">Rebuild window</th>
                  <th scope="col">Two more fail, per failure</th>
                  <th scope="col">Per year, waiting</th>
                  <th scope="col">Per year, retiring on any flag</th>
                  <th scope="col">Lot of 15 failing {h.batchFactors[0]} times faster</th>
                  <th scope="col">All 60 one lot, {h.batchFactors[0]} times faster</th>
                </tr>
              </thead>
              <tbody>
                {h.exposure.map((e) => (
                  <tr key={e.windowHours}>
                    <th scope="row">
                      {e.windowHours} h{e.largestDrive ? ", a 24 TB drive at 200 MB/s" : ""}
                    </th>
                    <td>{oneIn(e.perFailure)}</td>
                    <td>{oneIn(e.perYearWaiting)}</td>
                    <td>{oneIn(e.perYearAnyFlag)}</td>
                    <td>{oneIn(e.lotOfFifteen[0])}</td>
                    <td>{oneIn(e.wholeChassis[0])}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mini">
            Every triple failure is counted as a loss, which overstates it. Dell's SmartFail article
            names +2d:1n as the default protection.
          </p>
          <p className="mini">
            These are estimates. Backblaze's two fractions are from 2016 and its own fleet, and Dell
            publishes no failure or SMART figures for these drives. How flagged drives split into
            static and growing, how much faster a growing drive fails, the five-year service life and
            all three costs are this twin's assumptions, and the served model is not fitted to
            drive data. The check below sets them against one quarter of Backblaze's daily data.
          </p>
          <details className="fan-inputs">
            <summary>The {h.anchors.length} inputs</summary>
            <div className="bet-scroll">
              <table className="sweep-out bet-out">
                <thead>
                  <tr>
                    <th scope="col">Input</th>
                    <th scope="col">Value</th>
                    <th scope="col">Basis</th>
                  </tr>
                </thead>
                <tbody>
                  {h.anchors.map((a) => (
                    <tr key={a.id}>
                      <th scope="row">{a.label}</th>
                      <td>
                        {a.value.toLocaleString("en-US", { maximumFractionDigits: 2 })} {a.unit}
                      </td>
                      <td className="fan-basis">
                        {a.sourced ? "Read from: " : ""}
                        {a.basis}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
          <DriveBacktest />
        </>
      )}
    </section>
  );
}

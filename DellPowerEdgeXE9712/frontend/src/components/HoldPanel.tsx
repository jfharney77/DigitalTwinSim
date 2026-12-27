// DCI-374: hold the rack or run the survivors, for the coolant-fault
// scenario's repair. Every number is the backend's (app/hold.py); this picks
// a row of its grid and draws the two bars. The trace and the rack map are
// untouched.

import { useEffect, useState } from "react";
import { fetchHold } from "../api";
import { useLevel } from "../level";
import { bars, breakevenMinutes, jobSizes, pickRow, restartTimes, verdictText } from "../holdLedger";
import type { HoldResponse } from "../holdLedger";

const gh = (v: number) => `${v.toFixed(1)} GPU-h`;
const pct = (share: number) => `${(share * 100).toFixed(2)}%`;

export function HoldPanel() {
  const level = useLevel();
  const [data, setData] = useState<HoldResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [restart, setRestart] = useState<number | null>(null);
  const [job, setJob] = useState<number | null>(null);
  const [wholeDomain, setWholeDomain] = useState(false);

  useEffect(() => {
    let stale = false;
    fetchHold()
      .then((d) => !stale && setData(d))
      .catch((e) => !stale && setError(String(e)));
    return () => {
      stale = true;
    };
  }, [level]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;

  const times = restartTimes(data.grid);
  const r = restart ?? data.restartMinutes;
  const g = job ?? data.jobGpus;
  const row = wholeDomain ? null : pickRow(data.grid, g, r);
  const b = bars(data, row);
  const even = breakevenMinutes(data, g);

  return (
    <section className="an-card hold-panel" aria-labelledby="hold-title">
      <h3 id="hold-title">Hold the rack, or run the survivors</h3>
      <p>{data.intro}</p>
      <div className="hold-inputs">
        <label className="field">
          Moving the job back to {data.gpus}: {r} min (assumed)
          <input
            className="hold-restart"
            type="range"
            min={times[0]}
            max={times[times.length - 1]}
            step={times[1] - times[0]}
            value={r}
            disabled={wholeDomain}
            onChange={(e) => setRestart(Number(e.target.value))}
            aria-valuetext={`${r} minutes`}
          />
        </label>
        <label className="field">
          The survivors' job uses (assumed)
          <select
            className="hold-job"
            value={g}
            disabled={wholeDomain}
            onChange={(e) => setJob(Number(e.target.value))}
          >
            {jobSizes(data.grid).map((n) => (
              <option key={n} value={n}>
                {n} of the {data.survivorGpus} GPUs still up
              </option>
            ))}
          </select>
        </label>
        <label className="hold-switch">
          <input
            type="checkbox"
            checked={wholeDomain}
            onChange={(e) => setWholeDomain(e.target.checked)}
          />
          The job needs all {data.gpus} GPUs
        </label>
      </div>

      <p className="hold-verdict" role="status">
        {verdictText(data, row, wholeDomain)}
      </p>

      <div
        className="hold-bars"
        role="img"
        aria-label={
          `Idle GPU-hours over a ${data.waitMinutes}-minute repair wait. Hold: ${gh(data.holdGpuHours)}. ` +
          (row
            ? `Run the survivors: ${gh(row.survivorsGpuHours)}, of which ${gh(row.waitingGpuHours)} is the ${data.gpus - row.jobGpus} unused GPUs waiting and ${gh(row.movingGpuHours)} is the whole rack while the job moves back.`
            : "Run the survivors: not an option for this job.")
        }
      >
        <div className="hold-row">
          <span className="hold-name">Hold all {data.gpus}</span>
          <span className="hold-track">
            <span className="hold-bar hold-bar-hold" style={{ width: pct(b.hold) }} />
          </span>
          <span className="hold-value">{gh(data.holdGpuHours)}</span>
        </div>
        <div className="hold-row">
          <span className="hold-name">Run the survivors</span>
          <span className="hold-track">
            {row && (
              <>
                <span className="hold-bar hold-bar-waiting" style={{ width: pct(b.waiting) }} />
                <span className="hold-bar hold-bar-moving" style={{ width: pct(b.moving) }} />
              </>
            )}
            <span className="hold-even" style={{ left: pct(b.hold) }} />
          </span>
          <span className="hold-value">{row ? gh(row.survivorsGpuHours) : "no such option"}</span>
        </div>
      </div>
      {row ? (
        <p className="hold-note">
          Hold: {data.gpus} GPUs × {data.waitMinutes} min. Run the survivors:{" "}
          {data.gpus - row.jobGpus} unused GPUs × {data.waitMinutes} min ({gh(row.waitingGpuHours)},
          darker), then {data.gpus} GPUs × {r} min while the job moves back (
          {gh(row.movingGpuHours)}, lighter). The line is where holding ends: the two are equal
          when moving back takes {even.toFixed(1)} minutes, which is {row.jobGpus}/{data.gpus} of
          the wait.
        </p>
      ) : (
        <p className="hold-note hold-whole">{data.wholeDomainReason}</p>
      )}

      {data.assumptions.map((text) => (
        <p key={text} className="hold-note">
          {text}
        </p>
      ))}
      <p className="hold-note">
        {data.sources.map((s) => (
          <a key={s.url} href={s.url} target="_blank" rel="noreferrer">
            {s.label}
          </a>
        ))}
      </p>
    </section>
  );
}

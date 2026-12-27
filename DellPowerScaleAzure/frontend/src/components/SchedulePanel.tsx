import { useEffect, useState } from "react";
import { fetchSchedule } from "../api";
import type { ScheduleResponse } from "../types";

// DCI-189: how current the Azure copy is at each SyncIQ schedule. Every number
// is the backend's /api/schedule answer; the panel only asks and highlights.

const minutes = (m: number) =>
  m >= 120 ? `${m.toLocaleString("en-US")} min (${(m / 60).toFixed(1)} h)` : `${m} min`;

export function SchedulePanel({ level }: { level: number }) {
  const [data, setData] = useState<ScheduleResponse | null>(null);
  const [chosen, setChosen] = useState(1440);
  const [fixed, setFixed] = useState(5);
  const [share, setShare] = useState(80);
  const [showBurst, setShowBurst] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    fetchSchedule(fixed, share / 100)
      .then((d) => {
        if (!live) return;
        setData(d);
        setError(null);
      })
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [fixed, share, level]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;
  const chip = data.chips.find((c) => c.intervalMinutes === chosen);
  const burst = data.bursts.find((b) => b.intervalMinutes === chosen);
  return (
    <section className="sq-panel">
      <h3>How current is the Azure copy?</h3>
      <div className="btnrow" role="group" aria-label="SyncIQ schedule">
        {data.chips.map((c) => (
          <button
            key={c.intervalMinutes}
            aria-pressed={c.intervalMinutes === chosen}
            className={c.intervalMinutes === chosen ? "primary" : undefined}
            onClick={() => setChosen(c.intervalMinutes)}
          >
            {c.label}
          </button>
        ))}
        <label className="sq-toggle">
          <input type="checkbox" checked={showBurst} onChange={(e) => setShowBurst(e.target.checked)} />{" "}
          add a {data.bursts[0]?.burstTb ?? 1} TB burst
        </label>
      </div>
      {chip ? (
        <p className="sq-lead">
          {`At worst, ${minutes(chip.worstLossMinutes)} of work is lost: the interval plus a ${chip.jobMinutes} min job.`}
        </p>
      ) : (
        <p className="sq-lead">A job on this schedule cannot finish before the next one is due.</p>
      )}
      {showBurst && burst && (
        <p className="sq-lead sq-burst">
          {`With ${burst.burstTb} TB dropped just after a snapshot: the job that carries it runs ${burst.jobMinutes} min` +
            (burst.overruns
              ? `, past the interval, and ${burst.startsMissed} scheduled start is missed. `
              : ", inside the interval. ") +
            `The worst loss becomes ${minutes(burst.worstLossMinutes)}. The link needs ${burst.drainMinutes} min of spare time to work the burst off.`}
        </p>
      )}
      <table className="sq-table">
        <thead>
          <tr>
            <th>Schedule</th>
            <th>Job time</th>
            <th>Worst-case loss</th>
          </tr>
        </thead>
        <tbody>
          {data.rows.map((r) => (
            <tr key={r.intervalMinutes} className={r.intervalMinutes === chosen ? "sq-own" : undefined}>
              <td>{r.label}</td>
              <td>{r.jobMinutes} min</td>
              <td>{minutes(r.worstLossMinutes)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="sq-inputs">
        <label>
          Fixed time per job (estimate){" "}
          <input type="range" min={0} max={30} step={1} value={fixed} onChange={(e) => setFixed(Number(e.target.value))} />{" "}
          {fixed} min
        </label>
        <label>
          Change inside {data.businessHours} business hours (estimate){" "}
          <input type="range" min={45} max={100} step={5} value={share} onChange={(e) => setShare(Number(e.target.value))} />{" "}
          {share}%
        </label>
      </div>
      <p className="mini">
        {`Shortest schedule that keeps up: ${data.minIntervalMinutes} min. The link is ${(data.peakUtilisation * 100).toFixed(1)}% busy at peak.`}
      </p>
      <p className="mini">{data.note}</p>
      <p className="mini">
        <a href={data.sourceUrl} target="_blank" rel="noreferrer">
          {data.source}
        </a>
      </p>
    </section>
  );
}

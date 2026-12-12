import { useEffect, useState } from "react";
import { fetchCapacity } from "../api";
import { useLevel } from "../level";
import type { CapacityResponse } from "../types";

// DCI-165: the queue as a function of the workgroup's load. Every number is
// read from GET /api/capacity; the controls only pick which row to show.

const s = (v: number) => `${v < 10 ? v.toFixed(1) : Math.round(v)} s`;

export function CapacityPanel() {
  const level = useLevel();
  const [data, setData] = useState<CapacityResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [people, setPeople] = useState<number | null>(null);
  const [rate, setRate] = useState<number | null>(null);
  const [batched, setBatched] = useState(false);
  const [c, setC] = useState<number | null>(null);

  useEffect(() => {
    fetchCapacity()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;

  const who = people ?? data.defaultColleagues;
  const each = rate ?? data.defaultRate;
  const penalty = c ?? data.cValues[0];
  const batch = batched ? data.batchSize : 1;
  const cValue = batched ? penalty : 0;
  const row = data.rows.find((r) => r.tasksPerHour === who * each);
  const mode = row?.modes.find((m) => m.batch === batch && m.c === cValue);
  const limit = data.limits.find(
    (l) => l.tasksPerPersonHour === each && l.batch === batch && l.c === cValue,
  );
  if (!row || !mode || !limit) return null;

  const task = Math.round(data.serviceSeconds);
  const lead = `${who} colleagues at ${each} ${each === 1 ? "task" : "tasks"} an hour each`;
  let line: string;
  if (!mode.keepsUp || mode.meanWaitS === null || mode.meanResponseS === null) {
    line = `${lead} send work faster than the box finishes it, so the queue grows all day.`;
  } else if (!batched) {
    line = `${lead} wait about ${s(mode.meanWaitS)} on average before a task that takes ${task} s.`;
  } else {
    line = `${lead} wait about ${s(mode.meanWaitS)} on average for a place on the model. From asking to answer a task takes about ${s(mode.meanResponseS)}, against ${task} s with the model to itself.`;
  }

  return (
    <section className="an-panel capacity-panel">
      <h2>{data.title}</h2>
      <p className="mini">{data.intro}</p>
      <label className="field">
        Colleagues
        <select
          aria-label="Colleagues"
          value={who}
          onChange={(e) => setPeople(Number(e.target.value))}
        >
          {data.colleagueChoices.map((v) => (
            <option key={v} value={v}>
              {v}
            </option>
          ))}
        </select>
      </label>
      <label className="field">
        Tasks per person per hour
        <select
          aria-label="Tasks per person per hour"
          value={each}
          onChange={(e) => setRate(Number(e.target.value))}
        >
          {data.rateChoices.map((v) => (
            <option key={v} value={v}>
              {v}
            </option>
          ))}
        </select>
      </label>
      <label className="capacity-check">
        <input
          type="checkbox"
          checked={batched}
          onChange={(e) => setBatched(e.target.checked)}
        />
        Decode up to {data.batchSize} tasks together
      </label>
      {batched && (
        <label className="field">
          Slowdown per extra task (estimate)
          <select
            aria-label="Sharing penalty"
            value={penalty}
            onChange={(e) => setC(Number(e.target.value))}
          >
            {data.cValues.map((v) => (
              <option key={v} value={v}>
                {Math.round(v * 100)}%
              </option>
            ))}
          </select>
        </label>
      )}
      <p className="capacity-line" role="status">
        {line}
      </p>
      <div className="stat">
        <span>tasks arriving an hour</span>
        <span>{row.tasksPerHour}</span>
      </div>
      <div className="stat">
        <span>work offered, one at a time</span>
        <span>{Math.round(row.utilisation * 100)}% of capacity</span>
      </div>
      <div className="stat">
        <span>average time, asking to answer</span>
        <span>{mode.meanResponseS === null ? "no limit" : s(mode.meanResponseS)}</span>
      </div>
      {mode.p90ResponseS !== null && (
        <div className="stat">
          <span>nine in ten finish within</span>
          <span>{s(mode.p90ResponseS)}</span>
        </div>
      )}
      <div className="stat">
        <span>largest team at this rate</span>
        <span className="capacity-limit">{limit.colleagues}</span>
      </div>
      <p className="mini">
        The trace is one task that found {data.traceTasksAhead} ahead and waited{" "}
        {data.traceWaitSeconds} s. {data.notes}
      </p>
    </section>
  );
}

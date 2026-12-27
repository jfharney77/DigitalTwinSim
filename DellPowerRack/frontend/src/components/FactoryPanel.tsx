import { useEffect, useState } from "react";
import { fetchFactory } from "../api";
import { useLevel } from "../level";
import type { Factory, FactoryRow } from "../types";
import "./FactoryPanel.css";

// Lead time when the factory is busy (DCI-215). Every number comes from
// POST /api/factory (app/factory.py); it reads nothing from the trace cursor.

const hours = (h: number | null) =>
  h === null ? "no limit" : `${Math.round(h).toLocaleString("en-US")} h`;

function segments(data: Factory) {
  const s = data.selected;
  const stage = (id: string) => data.stages.find((x) => x.id === id)!;
  return [
    { id: "wait-integration", label: "Wait for integration", h: s.integrationWaitHours ?? 0 },
    { id: "integration", label: stage("integration").label, h: stage("integration").hours },
    { id: "wait-test", label: "Wait for the test", h: s.testWaitHours ?? 0 },
    // With retests a rack holds the bay longer than one test.
    { id: "test", label: stage("test").label, h: data.meanTestHours },
    { id: "transit", label: stage("transit").label, h: stage("transit").hours },
    { id: "site", label: stage("site").label, h: stage("site").hours },
  ];
}

function Row({ r }: { r: FactoryRow }) {
  return (
    <tr data-rate={r.ratePerWeek}>
      <td>{r.ratePerWeek}</td>
      <td>{r.testBusyPercent}%</td>
      <td>{hours(r.stationWaitHours)}</td>
      <td>{hours(r.integrationWaitHours)}</td>
      <td>{hours(r.testWaitHours)}</td>
      <td>{hours(r.leadTimeHours)}</td>
    </tr>
  );
}

export function FactoryPanel() {
  const [rate, setRate] = useState(2);
  const [bays, setBays] = useState(1);
  const [retest, setRetest] = useState(10);
  const [arrivals, setArrivals] = useState<"random" | "scheduled">("random");
  const [data, setData] = useState<Factory | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    let live = true;
    const t = window.setTimeout(() => {
      fetchFactory({ ratePerWeek: rate, testBays: bays, retestPct: retest, arrivals, level })
        .then((d) => {
          if (live) {
            setData(d);
            setError(null);
          }
        })
        .catch((e) => live && setError(String(e)));
    }, 150);
    return () => {
      live = false;
      window.clearTimeout(t);
    };
  }, [rate, bays, retest, arrivals, level]);

  const s = data?.selected;
  const parts = data && s?.leadTimeHours != null ? segments(data) : null;
  const total = parts ? parts.reduce((a, p) => a + p.h, 0) : 0;

  return (
    <section className="factory-panel" aria-labelledby="factory-title">
      <h3 id="factory-title">Where do the weeks go when the factory is busy?</h3>
      {data && <p className="factory-lede">{data.lineNote}</p>}
      <div className="factory-controls">
        <label>
          Orders a week: {rate}
          <input type="range" min={0.5} max={4} step={0.1} value={rate}
            onChange={(e) => setRate(Number(e.target.value))} />
        </label>
        <label>
          Test bays
          <select value={bays} onChange={(e) => setBays(Number(e.target.value))}>
            {[1, 2, 3].map((n) => (
              <option key={n} value={n}>
                {n}
              </option>
            ))}
          </select>
        </label>
        <label>
          Racks that fail and are retested: {retest}%
          <input type="range" min={0} max={30} step={5} value={retest}
            onChange={(e) => setRetest(Number(e.target.value))} />
        </label>
        <label>
          Orders arrive
          <select value={arrivals}
            onChange={(e) => setArrivals(e.target.value as "random" | "scheduled")}>
            <option value="random">at random</option>
            <option value="scheduled">on a schedule</option>
          </select>
        </label>
      </div>
      {error && <div className="mini an-error">{error}</div>}
      {data && s && (
        <>
          <p className="factory-result">
            Order to production:{" "}
            <strong>
              {s.leadTimeHours === null
                ? "the queue grows without limit"
                : `${hours(s.leadTimeHours)} (${(s.leadTimeHours / 24).toFixed(1)} days)`}
            </strong>
            . Integration bay busy {s.integrationBusyPercent}%, test bays{" "}
            {s.testBusyPercent}%. One line can take at most {data.maxRacksPerWeek} racks
            a week through {data.testBays} test bay{data.testBays === 1 ? "" : "s"}.
            {s.method === "simulated" && " The test wait is from a seeded simulation."}
            {s.method === "approximate" && " The test wait is a close approximation."}
          </p>
          {parts && (
            <>
              <div className="factory-bar" role="img"
                aria-label={parts.map((p) => `${p.label} ${Math.round(p.h)} hours`).join(", ")}>
                {parts.map((p) => (
                  <span key={p.id} className={`factory-seg factory-${p.id}`}
                    style={{ width: `${(100 * p.h) / total}%` }}
                    title={`${p.label}: ${hours(p.h)}`} />
                ))}
              </div>
              <div className="factory-key">
                {parts.map((p) => (
                  <span key={p.id}>
                    <i className={`factory-${p.id}`} />
                    {p.label} {p.h === 6.5 ? "6.5 h" : hours(p.h)}
                  </span>
                ))}
              </div>
            </>
          )}
          <table className="factory-table">
            <thead>
              <tr>
                <th>Orders a week</th>
                <th>Test bays busy</th>
                <th>Test alone, random arrivals</th>
                <th>Line: wait for integration</th>
                <th>Line: wait for test</th>
                <th>Order to production</th>
              </tr>
            </thead>
            <tbody>
              {data.table.map((r) => (
                <Row key={r.ratePerWeek} r={r} />
              ))}
            </tbody>
          </table>
          <p className="mini">
            {data.stationNote} {data.labelsNote}
          </p>
        </>
      )}
    </section>
  );
}

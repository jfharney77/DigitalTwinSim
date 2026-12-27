import { useEffect, useState } from "react";
import { fetchBuffer } from "../api";
import { useLevel } from "../level";
import type { BufferPlan, BufferResponse } from "../types";

// One burst into one port of one switch. Every number is the backend's
// (GET /api/buffer); this component only picks which mix to show.

// Burst lengths offered. static.json lists the same ones, so the hosted
// build has an answer for each (pinned by a backend test).
const BURSTS_MS = [0.1, 0.6, 1, 2, 3.5, 5];

interface Choice {
  receiver: BufferPlan["receiver"];
  servers: number;
  uplinks: number;
}

const DEFAULT: Choice = { receiver: "server", servers: 11, uplinks: 0 };

// Ports left to send once the receiving port is taken.
const MOST = {
  server: { servers: 11, uplinks: 3 },
  uplink: { servers: 12, uplinks: 2 },
};

const upTo = (n: number) => Array.from({ length: n + 1 }, (_, i) => i);

const fill = (p: BufferPlan) =>
  p.fillTimeMs === null ? "never fills" : `${p.fillTimeMs.toFixed(2)} ms`;

export function BufferPlanner() {
  const [choice, setChoice] = useState<Choice>(DEFAULT);
  const [burstMs, setBurstMs] = useState(0.6);
  const [data, setData] = useState<BufferResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    let stale = false;
    fetchBuffer(burstMs)
      .then((d) => {
        if (stale) return;
        setData(d);
        setError(null);
      })
      .catch((e) => !stale && setError(String(e)));
    return () => {
      stale = true;
    };
  }, [burstMs, level]);

  const plan = data?.plans.find(
    (p) =>
      p.receiver === choice.receiver &&
      p.servers === choice.servers &&
      p.uplinks === choice.uplinks,
  );
  return (
    <section className="an-card buffer-planner">
      <h2>Buffer planner: one burst into one port</h2>
      <div className="buffer-fields">
        <label className="field">
          Receiving port
          <select
            className="buffer-receiver"
            value={choice.receiver}
            onChange={(e) => {
              const receiver = e.target.value as Choice["receiver"];
              setChoice({
                ...choice,
                receiver,
                servers: Math.min(choice.servers, MOST[receiver].servers),
                uplinks: Math.min(choice.uplinks, MOST[receiver].uplinks),
              });
            }}
          >
            <option value="server">One server, 25 Gb/s</option>
            <option value="uplink">One uplink, 100 Gb/s</option>
          </select>
        </label>
        <label className="field">
          Servers sending at 25 Gb/s
          <select
            className="buffer-servers"
            value={choice.servers}
            onChange={(e) => setChoice({ ...choice, servers: Number(e.target.value) })}
          >
            {upTo(MOST[choice.receiver].servers).map((n) => (
              <option key={n} value={n}>
                {n}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          Uplinks sending at 100 Gb/s
          <select
            className="buffer-uplinks"
            value={choice.uplinks}
            onChange={(e) => setChoice({ ...choice, uplinks: Number(e.target.value) })}
          >
            {upTo(MOST[choice.receiver].uplinks).map((n) => (
              <option key={n} value={n}>
                {n}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          Burst length
          <select
            className="buffer-burst"
            value={burstMs}
            onChange={(e) => setBurstMs(Number(e.target.value))}
          >
            {BURSTS_MS.map((ms) => (
              <option key={ms} value={ms}>
                {ms} ms
              </option>
            ))}
          </select>
        </label>
      </div>
      {error && <div className="mini an-error">{error}</div>}
      {data && plan && (
        <>
          <dl className="buffer-results">
            <div>
              <dt>In / out</dt>
              <dd>
                {plan.ingressGbps} / {plan.egressGbps} Gb/s
              </dd>
            </div>
            <div>
              <dt>Fill time, at most</dt>
              <dd className="buffer-fill">{fill(plan)}</dd>
            </div>
            <div>
              <dt>Parked, of {data.bufferMb} MB</dt>
              <dd className="buffer-parked">{plan.parkedMb} MB</dd>
            </div>
            <div>
              <dt>Dropped, at least</dt>
              <dd className="buffer-dropped">{plan.droppedMb} MB</dd>
            </div>
          </dl>
          <p className="uc-para buffer-verdict">{data.verdicts[plan.outcome]}</p>
          <div className="buffer-scroll">
            <table>
              <thead>
                <tr>
                  <th>Into one 25 Gb/s server</th>
                  <th>Fill time</th>
                  <th>Parked in {data.burstMs} ms</th>
                  <th>Dropped</th>
                </tr>
              </thead>
              <tbody>
                {data.examples.map(({ label, plan: p }) => (
                  <tr key={label}>
                    <td>
                      <button
                        onClick={() =>
                          setChoice({ receiver: "server", servers: p.servers, uplinks: p.uplinks })
                        }
                      >
                        {label}
                      </button>
                    </td>
                    <td>{fill(p)}</td>
                    <td>{p.parkedMb} MB</td>
                    <td>{p.droppedMb} MB</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <ul className="buffer-notes">
            {data.notes.map((n) => (
              <li key={n}>{n}</li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

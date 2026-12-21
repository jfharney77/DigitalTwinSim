import { useEffect, useState } from "react";
import { fetchHeldLine } from "../api";
import { percent, pickRow, pollingLine, readout, resetLine, seconds } from "../heldline";
import { useLevel } from "../level";
import type { HeldLineResponse } from "../types";

// DCI-349: what keeps the line the request arrives on held. Shown on the
// request step: a short read-out with its two choices beside the counters, and
// the table, the model's limits and the sources under the map. The model and
// every number are backend/app/heldline.py's.

export interface HeldLineChoice {
  data: HeldLineResponse | null;
  error: string | null;
  keepalive: number | null;
  firewall: string | null;
  setKeepalive: (s: number) => void;
  setFirewall: (id: string) => void;
}

export function useHeldLine(wanted: boolean): HeldLineChoice {
  const level = useLevel();
  const [data, setData] = useState<HeldLineResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [keepalive, setKeepalive] = useState<number | null>(null);
  const [firewall, setFirewall] = useState<string | null>(null);
  // Fetched the first time the request step is on screen, and again when the
  // reading level changes (the notes are leveled prose).
  const fetchIt = wanted || data !== null;
  useEffect(() => {
    if (!fetchIt) return;
    fetchHeldLine()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level, fetchIt]);
  return { data, error, keepalive, firewall, setKeepalive, setFirewall };
}

function chosen(c: HeldLineChoice) {
  const data = c.data!;
  const row =
    pickRow(data, c.keepalive ?? data.chosen.keepaliveS, c.firewall ?? data.chosen.firewall) ??
    data.chosen;
  return { row, fw: data.firewalls.find((x) => x.id === row.firewall) };
}

// Beside the counters.
export function HeldLineReadout({ choice }: { choice: HeldLineChoice }) {
  if (choice.error) return <div className="mini an-error">{choice.error}</div>;
  const data = choice.data;
  if (!data) return null;
  const { row, fw } = chosen(choice);
  const reset = resetLine(row, fw?.resets ?? false);
  return (
    <section className="an-panel heldline">
      <h2>The line this request arrived on</h2>
      <p className="heldline-readout">{readout(row)}</p>
      {reset && <p className="mini heldline-reset">{reset}</p>}
      <div className="field">
        Gateway keep-alive (estimate)
        <div className="btnrow heldline-keepalive">
          {data.keepalives.map((s) => (
            <button
              key={s}
              className={s === row.keepaliveS ? "active" : ""}
              aria-pressed={s === row.keepaliveS}
              onClick={() => choice.setKeepalive(s)}
            >
              {`${s} s`}
            </button>
          ))}
        </div>
      </div>
      <label className="field">
        Firewall or NAT in the path
        <select
          className="heldline-firewall"
          value={row.firewall}
          onChange={(e) => choice.setFirewall(e.target.value)}
        >
          {data.firewalls.map((x) => (
            <option key={x.id} value={x.id}>
              {`${x.name}: ${x.idleS.toLocaleString("en-US")} s${x.confirmed ? "" : " (not re-read)"}`}
            </option>
          ))}
        </select>
      </label>
      <p className="mini heldline-443">{data.perConnection}</p>
    </section>
  );
}

// Under the map.
export function HeldLineTable({ choice }: { choice: HeldLineChoice }) {
  const data = choice.data;
  if (!data) return null;
  const { row, fw } = chosen(choice);
  return (
    <div className="approval-table heldline-table">
      <h3>What keeps the line held</h3>
      <div className="approval-scroll">
        <table>
          <thead>
            <tr>
              <th>Keep-alive</th>
              <th>Firewall or NAT</th>
              <th>Forgets after</th>
              <th>Requests that wait</th>
              <th>Mean wait</th>
              <th>Worst wait</th>
              <th>Worst wait if it resets</th>
            </tr>
          </thead>
          <tbody>
            {data.rows.map((r) => {
              const f = data.firewalls.find((x) => x.id === r.firewall);
              const here = r.keepaliveS === row.keepaliveS && r.firewall === row.firewall;
              return (
                <tr key={`${r.keepaliveS}-${r.firewall}`} aria-current={here ? "true" : undefined}>
                  <td>{`${r.keepaliveS} s`}</td>
                  <td>{f?.name ?? r.firewall}</td>
                  <td>{`${r.idleS.toLocaleString("en-US")} s`}</td>
                  <td>{r.held ? "none: held" : percent(r.silent.deadShare)}</td>
                  <td>{r.held ? "0 s" : seconds(r.silent.meanWaitS)}</td>
                  <td>{r.held ? "0 s" : seconds(r.silent.worstWaitS)}</td>
                  <td>{r.held ? "0 s" : seconds(r.reset.worstWaitS)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <p className="mini">
        Every row is an estimate: the gateway gives up {data.detectS} s after an
        unanswered keep-alive and reconnects in {data.reconnectS} s, and Dell
        publishes neither, nor the keep-alive itself. {pollingLine(data)}
      </p>
      {fw && <p className="mini">{`${fw.name}: ${fw.source}.`}</p>}
      {data.notes.map((n) => (
        <p className="mini" key={n}>
          {n}
        </p>
      ))}
      <div className="an-sources">
        {data.sources.map((s) => (
          <a key={s.url} href={s.url} target="_blank" rel="noreferrer">
            {s.label}
          </a>
        ))}
      </div>
    </div>
  );
}

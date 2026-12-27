import { useEffect, useState } from "react";
import { hostedHref } from "@twinsim/twin-ui";
import { fetchSources } from "../api";
import { useLevel } from "../level";
import type { SourcesResponse, SourceStep } from "../types";

// Steps on which the computer is running, so what is left for the ports is
// worth saying.
const RUNNING = new Set(["boot", "idle", "burst", "sustained", "loaded"]);

function watts(n: number): string {
  return `${Number(n.toFixed(1))} W`;
}

function Cell({ row }: { row: SourceStep }) {
  if (row.systemWatts === 0) return <td className="src-cell">unplugged</td>;
  const over = row.overWatts > 0;
  return (
    <td className={`src-cell ${over ? "src-over" : "src-fits"}`}>
      <span className="src-main">
        {over
          ? `asks ${watts(row.overWatts)} more than the source offers`
          : `fits, ${watts(row.headroomWatts)} left`}
      </span>
      {RUNNING.has(row.phase) && (
        <span className="src-ports">
          {row.portsAllowedWatts < 0
            ? "nothing left for the ports"
            : `${watts(row.portsAllowedWatts)} for the ports in all`}
        </span>
      )}
    </td>
  );
}

export function SourceGrid({ cursor }: { cursor: number }) {
  const level = useLevel();
  const [data, setData] = useState<SourcesResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    fetchSources()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;
  const rows = data.sources[0]?.steps ?? [];

  return (
    <section className="src" aria-labelledby="src-title">
      <h2 id="src-title">{data.title}</h2>
      <p>{data.intro}</p>
      <div className="src-scroll">
        <table>
          <thead>
            <tr>
              <th scope="col">Step of the day</th>
              {data.sources.map((c) => (
                <th scope="col" key={c.sourceWatts}>
                  {c.sourceWatts} W
                  <span className="src-note">USB-C source of this rating</span>
                  <span className="src-note">{c.acceptanceNote}</span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r, i) => (
              <tr key={r.step} className={i === cursor ? "src-now" : ""}>
                <th scope="row">
                  {r.label}
                  <span className="src-note">draws {watts(r.systemWatts)}</span>
                </th>
                {data.sources.map((c) => (
                  <Cell key={c.sourceWatts} row={c.steps[i]} />
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="src-caveat">{data.caveat}</p>
      <ul className="src-examples">
        {data.examples.map((m) => (
          <li key={m.directory}>
            <a href={hostedHref(m.directory, m.devPort)}>{m.name}</a>: a USB-C
            port of {m.basis}
          </li>
        ))}
      </ul>
    </section>
  );
}

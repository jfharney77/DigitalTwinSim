import { useEffect, useState } from "react";
import { STORM_DEFAULT, STORM_HOSTS, fetchRscn } from "../api";
import { useLevel } from "../level";
import { drainWords, logShare } from "../loginGlyphs";
import type { RscnModel } from "../types";
import "./RscnPanel.css";

// DCI-324: what each zoning style costs the director's control plane on a full
// chassis, from GET /api/rscn. Bars are on a log scale, because one zone sends
// about a hundred times the notices of the others.

function Bar({ value, max, kind }: { value: number; max: number; kind?: string }) {
  return (
    <span className="rscn-track" aria-hidden="true">
      <span
        className={kind ? `rscn-bar ${kind}` : "rscn-bar"}
        style={{ width: `${(100 * logShare(value, max)).toFixed(1)}%` }}
      />
    </span>
  );
}

export function RscnPanel() {
  const level = useLevel();
  const [hosts, setHosts] = useState(STORM_DEFAULT);
  const [data, setData] = useState<RscnModel | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    fetchRscn(hosts)
      .then((d) => live && (setData(d), setError(null)))
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [hosts, level]);

  const maxRscn = Math.max(1, ...(data?.rows ?? []).map((r) => r.rscnBoot));
  const maxEntries = Math.max(1, ...(data?.rows ?? []).map((r) => r.entriesBoot));

  return (
    <section className="rscn-panel" aria-labelledby="rscn-title" data-hosts={data?.hosts}>
      <h3 id="rscn-title">A full chassis logs in: what each zoning style sends</h3>
      {error && <div className="mini an-error">{error}</div>}
      {data && (
        <>
          <p className="rscn-lead" aria-live="polite">
            {data.lead}
          </p>
          <label className="rscn-size">
            Hosts
            <input
              type="range"
              min={0}
              max={STORM_HOSTS.length - 1}
              step={1}
              value={STORM_HOSTS.indexOf(hosts)}
              aria-valuetext={`${hosts} hosts`}
              onChange={(e) => setHosts(STORM_HOSTS[Number(e.target.value)])}
            />
            <span>
              {data.hosts} hosts and {data.arrayPorts} array ports, {data.targetsPerHost} array
              ports per host: {data.ports} of the chassis's {data.chassisPorts} ports
            </span>
          </label>
          <table className="rscn-table">
            <caption>
              Every port logs in, array ports first, then hosts one at a time. Bars are on a log
              scale.
            </caption>
            <thead>
              <tr>
                <th scope="col">style</th>
                <th scope="col">zones</th>
                <th scope="col">notices sent</th>
                <th scope="col">directory entries returned</th>
                <th scope="col">one host link bounce</th>
                <th scope="col">busiest array port bounce</th>
                <th scope="col">
                  queries drain in, at an estimated {data.nsQueriesPerSec.toLocaleString("en-US")} a second
                </th>
              </tr>
            </thead>
            <tbody>
              {data.rows.map((r) => (
                <tr key={r.style} data-style={r.style}>
                  <th scope="row">{r.name}</th>
                  <td>{r.zones.toLocaleString("en-US")}</td>
                  <td className="rscn-num">
                    <Bar value={r.rscnBoot} max={maxRscn} />
                    {r.rscnBoot.toLocaleString("en-US")}
                  </td>
                  <td className="rscn-num">
                    <Bar value={r.entriesBoot} max={maxEntries} kind="rscn-entries" />
                    {r.entriesBoot.toLocaleString("en-US")}
                  </td>
                  <td>{r.rscnPerBounce.toLocaleString("en-US")} notices</td>
                  <td>{r.rscnPerArrayBounce.toLocaleString("en-US")} notices</td>
                  <td>{drainWords(r.drainSeconds)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {data.notes.map((n) => (
            <p key={n} className="mini">
              {n}
            </p>
          ))}
        </>
      )}
    </section>
  );
}

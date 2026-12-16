import { useEffect, useState } from "react";
import { fetchZoning } from "../api";
import { useLevel } from "../level";
import type { ZoningPlanResponse } from "../types";
import "./ZoningPanel.css";

// TI-056: what each zoning style permits and whom a port flap disturbs, from
// GET /api/zoning. Picking a port rings the notified ports on the map above.
// #zoning/<style>/<port> opens the planner with that choice.

const STYLES: [string, string][] = [
  ["today", "This trace's three zones"],
  ["one-zone", "One zone for everything"],
  ["single-initiator", "One host per zone, with every array port"],
  ["single-initiator-single-target", "One host and one array port per zone"],
  ["peer", "One peer zone per array port"],
];

export interface Flap {
  port: string;
  notified: string[];
}

const short = (port: string) => port.replace(/^(host|stor)-/, "");

function fromHash(): { style: string; port: string } | null {
  const m = window.location.hash.match(/^#zoning(?:\/([a-z-]+))?(?:\/([a-z0-9-]+))?$/);
  return m ? { style: m[1] ?? "today", port: m[2] ?? "" } : null;
}

export function ZoningPanel({ onFlap }: { onFlap: (flap: Flap | null) => void }) {
  const level = useLevel();
  const [style, setStyle] = useState(() => fromHash()?.style ?? "today");
  const [port, setPort] = useState(() => fromHash()?.port ?? "");
  const [large, setLarge] = useState(false);
  const [data, setData] = useState<ZoningPlanResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const onHash = () => {
      const next = fromHash();
      if (next) {
        setStyle(next.style);
        setPort(next.port);
      }
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  useEffect(() => {
    let live = true;
    fetchZoning(style, large)
      .then((d) => live && (setData(d), setError(null)))
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [style, large, level]);

  const notified = port ? data?.recipients[port] : undefined;

  useEffect(() => {
    onFlap(notified ? { port, notified } : null);
    return () => onFlap(null);
  }, [notified, port, onFlap]);

  // The trace's zones exist at the trace's size only.
  const chooseSize = (big: boolean) => {
    setLarge(big);
    if (big && style === "today") setStyle("one-zone");
  };
  const chooseStyle = (next: string) => {
    setStyle(next);
    if (next === "today") setLarge(false);
  };

  return (
    <section className="zoning-panel" aria-labelledby="zoning-title">
      <h3 id="zoning-title">Zoning planner: who may talk, and who hears a flap</h3>
      <div className="zoning-controls">
        <label>
          Zoning style
          <select value={style} onChange={(e) => chooseStyle(e.target.value)}>
            {STYLES.map(([id, name]) => (
              <option key={id} value={id}>
                {name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Flap this port
          <select value={port} onChange={(e) => setPort(e.target.value)}>
            <option value="">none</option>
            {Object.keys(data?.recipients ?? {}).map((p) => (
              <option key={p} value={p}>
                {short(p)}
              </option>
            ))}
          </select>
        </label>
        <div role="radiogroup" aria-label="Fabric size" className="zoning-sizes">
          <label>
            <input type="radio" name="zoning-size" checked={!large} onChange={() => chooseSize(false)} />
            3 hosts, 2 array ports (this trace)
          </label>
          <label>
            <input type="radio" name="zoning-size" checked={large} onChange={() => chooseSize(true)} />
            64 hosts, 4 array ports (an example)
          </label>
        </div>
      </div>
      {error && <div className="mini an-error">{error}</div>}
      {data && (
        <>
          <div className="zoning-totals">
            <div>
              <span>Zones</span>
              <strong>{data.zoneCount.toLocaleString()}</strong>
            </div>
            <div>
              <span>Allowed pairs</span>
              <strong>{data.pairs.total.toLocaleString()}</strong>
            </div>
            <div>
              <span>Host to host</span>
              <strong>{data.pairs.hostHost.toLocaleString()}</strong>
            </div>
            <div>
              <span>Array port to array port</span>
              <strong>{data.pairs.targetTarget.toLocaleString()}</strong>
            </div>
          </div>
          <p className="zoning-flap" aria-live="polite">
            {notified
              ? `A flap on ${short(port)} notifies ${notified.length} ${
                  notified.length === 1 ? "port" : "ports"
                }${
                  notified.length
                    ? `: ${notified.slice(0, 8).map(short).join(", ")}${
                        notified.length > 8 ? ` and ${notified.length - 8} more` : ""
                      }`
                    : ""
                }. The map above rings the ones it draws (h1 to h3, s1 and s2).`
              : "Pick a port to flap and the map above rings every port that is notified."}
          </p>
          <p className="zoning-desc">{data.explanation}</p>
          <p className="zoning-desc">
            The trace's probe, h3 to s1, would be {data.probeAllowed ? "permitted" : "refused"} here.
          </p>
          <table className="zoning-table">
            <caption>
              Every style at {data.hosts} hosts and {data.targets} array ports
            </caption>
            <thead>
              <tr>
                <th scope="col">style</th>
                <th scope="col">zones</th>
                <th scope="col">allowed pairs</th>
                <th scope="col">host to host</th>
                <th scope="col">{short(data.comparison[0].hostPort)} flap notifies</th>
                <th scope="col">{short(data.comparison[0].targetPort)} flap notifies</th>
              </tr>
            </thead>
            <tbody>
              {data.comparison.map((r) => (
                <tr key={r.style} className={r.style === data.style ? "current" : undefined}>
                  <th scope="row">{r.name}</th>
                  <td>{r.zoneCount.toLocaleString()}</td>
                  <td>{r.allowedPairs.toLocaleString()}</td>
                  <td>{r.hostHostPairs.toLocaleString()}</td>
                  <td>{r.hostFlapRecipients}</td>
                  <td>{r.targetFlapRecipients}</td>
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

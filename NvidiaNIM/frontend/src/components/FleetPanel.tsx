import { useEffect, useState } from "react";
import { fetchFleet } from "../api";
import { useLevel } from "../level";
import type { FleetResponse } from "../types";

function n(value: number): string {
  return value.toLocaleString("en-US", { maximumFractionDigits: 0 });
}

// The download step, for a fleet (DCI-264). Every number is read from
// GET /api/fleet; the slider picks a row the response already holds.
export function FleetPanel() {
  const level = useLevel();
  const [link, setLink] = useState<number | null>(null);
  const [hosts, setHosts] = useState<number | null>(null);
  const [fleet, setFleet] = useState<FleetResponse | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let stale = false;
    fetchFleet(link)
      .then((f) => {
        if (stale) return;
        setFleet(f);
        setFailed(false);
      })
      .catch(() => {
        if (!stale) setFailed(true);
      });
    return () => {
      stale = true;
    };
  }, [link, level]);

  if (!fleet) {
    return failed ? (
      <section className="an-panel fleet-panel">
        <p className="an-desc">The fleet estimate could not be loaded.</p>
      </section>
    ) : null;
  }
  const chosen = hosts ?? fleet.selected.hosts;
  const row = fleet.sweep.find((r) => r.hosts === chosen) ?? fleet.selected;
  return (
    <section className="an-panel fleet-panel" aria-labelledby="fleet-title">
      <h2 id="fleet-title">Many hosts at once</h2>
      <p className="an-desc">{fleet.explanation}</p>
      <div className="btnrow" role="group" aria-label="Host link speed">
        {fleet.hostLinkChoices.map((g, i) => (
          <button
            key={g}
            aria-pressed={g === fleet.hostLinkGbps}
            onClick={() => setLink(i === 0 ? null : g)}
          >
            {g} Gb/s
          </button>
        ))}
      </div>
      <p className="an-desc">
        Each host has a {fleet.hostLinkGbps} Gb/s link. The site uplink is{" "}
        {fleet.uplinkGbps} Gb/s and the cache serves {fleet.cacheGbps} Gb/s.
      </p>
      <label className="field">
        Hosts starting together: {row.hosts}
        <input
          type="range"
          min={1}
          max={fleet.sweep.length}
          value={row.hosts}
          onChange={(e) => setHosts(Number(e.target.value))}
        />
      </label>
      <div className="stat">
        <span>last host ready, direct</span>
        <span>{n(row.direct.readyS)} s</span>
      </div>
      <div className="stat">
        <span>last host ready, shared cache</span>
        <span>{n(row.sharedCache.readyS)} s</span>
      </div>
      <div className="stat">
        <span>sent by the registry, direct</span>
        <span>{n(row.direct.registryGb)} GB</span>
      </div>
      <div className="stat">
        <span>sent by the registry, shared cache</span>
        <span>{n(row.sharedCache.registryGb)} GB</span>
      </div>
      <p className="an-desc fleet-crossover">
        {fleet.crossoverHosts === null
          ? "The shared cache is not faster at any fleet size."
          : `The shared cache is faster from ${fleet.crossoverHosts} hosts.`}
      </p>
      <table className="fleet-table">
        <caption>Time until the last host is ready</caption>
        <thead>
          <tr>
            <th scope="col">Hosts</th>
            <th scope="col">Direct</th>
            <th scope="col">Shared cache</th>
          </tr>
        </thead>
        <tbody>
          {fleet.rows.map((r) => (
            <tr key={r.hosts}>
              <th scope="row">{r.hosts}</th>
              <td>{n(r.direct.readyS)} s</td>
              <td>{n(r.sharedCache.readyS)} s</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="an-desc">
        Each time includes {fleet.fixedS} s before the download and {fleet.loadS} s to load.
      </p>
      <p className="an-desc">{fleet.caution}</p>
      <p className="an-desc">{fleet.basis}</p>
    </section>
  );
}

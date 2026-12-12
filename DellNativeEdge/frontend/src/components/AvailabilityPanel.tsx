import { useEffect, useState } from "react";
import { fetchAvailability } from "../api";
import { useLevel } from "../level";
import type { Availability, AvailabilityCase } from "../types";
import "./AvailabilityPanel.css";

// Site and fleet availability (DCI-210). Every number comes from
// POST /api/availability (app/availability.py); it reads nothing from the
// onboarding trace.

const WITNESS = [99, 99.5, 99.9, 99.95, 99.99, 99.999];

// Log scale from 1 to 10,000 site-hours a year.
const width = (hours: number) =>
  `${Math.max(0, Math.min(100, (Math.log10(Math.max(hours, 1e-9)) / 4) * 100))}%`;

const fmt = (h: number) =>
  h >= 100 ? Math.round(h).toLocaleString("en-US") : h.toFixed(1);

function Bar({ c, sub }: { c: AvailabilityCase; sub?: boolean }) {
  return (
    <div className={sub ? "av-row av-sub" : "av-row"} data-case={c.id}>
      <span className="av-label">{c.label}</span>
      <span className="av-track">
        <span className="av-bar" style={{ width: width(c.siteHours) }} />
      </span>
      <span className="av-value">{fmt(c.siteHours)} site-h</span>
    </div>
  );
}

export function AvailabilityPanel() {
  const [mtbf, setMtbf] = useState(100_000);
  const [repair, setRepair] = useState(72);
  const [witness, setWitness] = useState(2); // index into WITNESS: 99.9 %
  const [data, setData] = useState<Availability | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    let live = true;
    const t = window.setTimeout(() => {
      fetchAvailability({
        mtbfHours: mtbf,
        repairHours: repair,
        witnessAvailability: Number((WITNESS[witness] / 100).toFixed(6)),
        witnessOutageHours: 4,
        sites: 400,
        level,
      })
        .then((d) => {
          if (live) {
            setData(d);
            setError(null);
          }
        })
        .catch((e) => live && setError(String(e)));
    }, 120);
    return () => {
      live = false;
      window.clearTimeout(t);
    };
  }, [mtbf, repair, witness, level]);

  return (
    <section className="av-panel" aria-labelledby="av-title">
      <h3 id="av-title">What if a server fails at a site nobody visits?</h3>
      {data && <p className="av-lede">{data.useCaseNote}</p>}
      <div className="av-controls">
        <label>
          Mean time between failures of a node: {mtbf.toLocaleString("en-US")} h (estimate)
          <input type="range" min={25_000} max={400_000} step={25_000} value={mtbf}
            onChange={(e) => setMtbf(Number(e.target.value))} />
        </label>
        <label>
          Time to repair: {repair} h (estimate)
          <input type="range" min={4} max={168} step={4} value={repair}
            onChange={(e) => setRepair(Number(e.target.value))} />
        </label>
        <label>
          Witness reachable: {WITNESS[witness]}% (estimate)
          <input type="range" min={0} max={WITNESS.length - 1} step={1} value={witness}
            onChange={(e) => setWitness(Number(e.target.value))} />
        </label>
      </div>
      {error && <div className="mini an-error">{error}</div>}
      {data && (
        <>
          <p className="av-caption">
            Downtime a year across {data.sites} sites, in site-hours. Each step
            along the bar is ten times more.
          </p>
          <div className="av-bars">
            {data.cases.map((c) => (
              <Bar key={c.id} c={c} />
            ))}
            {data.causes.map((c) => (
              <Bar key={c.id} c={c} sub />
            ))}
          </div>
          <p className="mini">{data.quorumRule}</p>
          <table className="av-table">
            <thead>
              <tr>
                <th>With two nodes and a witness</th>
                <th>Node MTBF</th>
                <th>Repair</th>
                <th>Witness reachable</th>
                <th>Site-hours a year</th>
              </tr>
            </thead>
            <tbody>
              {data.levers.map((l) => (
                <tr key={l.id} data-lever={l.id}>
                  <td>{l.label}</td>
                  <td>{l.mtbfHours.toLocaleString("en-US")} h</td>
                  <td>{l.repairHours} h</td>
                  <td>{Number((100 * l.witnessAvailability).toFixed(5))}%</td>
                  <td>{fmt(l.siteHours)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mini">
            About {Math.round(data.repairVisitsPerYear)} repair visits a year, and{" "}
            {fmt(data.exposedSiteHours)} site-hours a year running on one node.{" "}
            {data.visitsNote}
          </p>
          <p className="mini av-sources">
            Sources:{" "}
            {data.sources.map((s) => (
              <a key={s.url} href={s.url} target="_blank" rel="noreferrer">
                {s.label}
              </a>
            ))}
          </p>
        </>
      )}
    </section>
  );
}

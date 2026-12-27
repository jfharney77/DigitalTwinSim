import { useEffect, useState } from "react";
import { fetchWan } from "../api";
import { useLevel } from "../level";
import type { WanProvision } from "../types";
import "./AvailabilityPanel.css";
import "./WanPanel.css";

// The provision step over a slow or failing WAN (DCI-265). Every number comes
// from POST /api/wan (app/wan.py); the onboarding trace is not changed by it.

function duration(min: number): string {
  if (min < 59.95) return `${min.toFixed(1)} min`;
  const whole = Math.round(min);
  if (whole < 48 * 60) return `${Math.floor(whole / 60)} h ${whole % 60} min`;
  const days = min / 1440;
  return days > 365 ? "over a year" : `${days.toFixed(1)} days`;
}

const speed = (mbps: number) =>
  mbps >= 1000
    ? `${Number((mbps / 1000).toFixed(1))} Gb/s`
    : `${Math.round(mbps)} Mb/s`;

export function WanPanel() {
  const [image, setImage] = useState(6);
  const [up, setUp] = useState(190);
  const [down, setDown] = useState(10);
  const [data, setData] = useState<WanProvision | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    let live = true;
    const t = window.setTimeout(() => {
      fetchWan({ imageGb: image, upMin: up, downMin: down, level })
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
  }, [image, up, down, level]);

  const given = (id: string) => data?.inputs.find((i) => i.id === id)?.value;

  return (
    <section className="av-panel" aria-labelledby="wan-title">
      <h3 id="wan-title">
        How long does provisioning take on a slow or failing link?
      </h3>
      {data && (
        <p className="av-lede">
          The trace gives provisioning {data.traceProvisionS} s. With{" "}
          {given("endpoints")} devices pulling {data.totalGb} GB in all, that
          needs a link of about {speed(data.impliedLinkMbps)} with no outages.{" "}
          {data.lesson}
        </p>
      )}
      <div className="av-controls">
        <label>
          Download for each device: {image} GB (illustrative)
          <input type="range" min={1} max={30} step={1} value={image}
            onChange={(e) => setImage(Number(e.target.value))} />
        </label>
        <label>
          Mean time between outages: {up} min (illustrative)
          <input type="range" min={40} max={1440} step={10} value={up}
            onChange={(e) => setUp(Number(e.target.value))} />
        </label>
        <label>
          Mean length of an outage: {down} min (illustrative)
          <input type="range" min={0} max={120} step={5} value={down}
            onChange={(e) => setDown(Number(e.target.value))} />
        </label>
      </div>
      {error && <div className="mini an-error">{error}</div>}
      {data && (
        <>
          <table className="av-table wan-table">
            <thead>
              <tr>
                <th scope="col">Site link</th>
                <th scope="col">No outages</th>
                <th scope="col">Download resumes</th>
                <th scope="col">Download starts over</th>
              </tr>
            </thead>
            <tbody>
              {data.rows.map((r) => (
                <tr key={r.linkMbps} data-link={r.linkMbps}>
                  <td>{speed(r.linkMbps)}</td>
                  <td>{duration(r.cleanMin)}</td>
                  <td>{duration(r.resumeMin)}</td>
                  <td>{duration(r.restartMin)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mini">
            Average times for all {given("endpoints")} devices together. The
            link is up {(100 * data.linkUpFraction).toFixed(0)}% of the time,
            each reconnect costs {given("reconnectS")} s, and verifying and
            installing takes {given("installS")} s. All of these inputs are
            illustrative; none is a Dell figure.
          </p>
        </>
      )}
    </section>
  );
}

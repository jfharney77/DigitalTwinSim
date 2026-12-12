import { useEffect, useState } from "react";
import { fetchStaleness } from "../api";
import { useLevel } from "../level";
import type { Staleness, StalenessRow } from "../types";
import "./StalenessPanel.css";

// How stale the console's view is between inventories (DCI-214). Every number
// comes from POST /api/staleness (app/staleness.py); it reads nothing from the
// trace cursor.

// The interval track is logarithmic from 1 to 720 hours.
const at = (hours: number) =>
  `${Math.max(0, Math.min(100, (Math.log(hours) / Math.log(720)) * 100))}%`;

const pct = (p: number) => (p < 0.001 ? "under 0.1%" : `${(100 * p).toFixed(1)}%`);

function Row({ r, label }: { r: StalenessRow; label: string }) {
  return (
    <tr data-hours={r.hours}>
      <td>{label}</td>
      <td>{r.misreported.toFixed(2)}</td>
      <td>{pct(r.rightTogether)}</td>
      <td>{pct(r.rightSpread)}</td>
      <td>{Number(r.meanHoursToSee.toFixed(1))} h</td>
    </tr>
  );
}

export function StalenessPanel() {
  const [n, setN] = useState(500);
  const [days, setDays] = useState(90);
  const [minutes, setMinutes] = useState(4);
  const [w, setW] = useState(0.05);
  const [hours, setHours] = useState(24);
  const [data, setData] = useState<Staleness | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    let live = true;
    const t = window.setTimeout(() => {
      fetchStaleness({ n, daysBetweenChanges: days, c: minutes, w, hours, level })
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
  }, [n, days, minutes, w, hours, level]);

  return (
    <section className="stale-panel" aria-labelledby="stale-title">
      <h3 id="stale-title">How often must the console take inventory?</h3>
      {data && <p className="stale-lede">{data.scheduleNote}</p>}
      <div className="stale-controls">
        <label>
          Inventory every {hours} h
          <input type="range" min={1} max={720} step={1} value={hours}
            onChange={(e) => setHours(Number(e.target.value))} />
        </label>
        <label>
          Servers: {n}
          <input type="range" min={50} max={8000} step={50} value={n}
            onChange={(e) => setN(Number(e.target.value))} />
        </label>
        <label>
          One change per server every {days} days (estimate)
          <input type="range" min={10} max={360} step={10} value={days}
            onChange={(e) => setDays(Number(e.target.value))} />
        </label>
        <label>
          Console minutes per server per inventory: {minutes} (estimate)
          <input type="range" min={1} max={20} step={1} value={minutes}
            onChange={(e) => setMinutes(Number(e.target.value))} />
        </label>
        <label>
          Cost of a wrong server-hour, in console-hours (estimate)
          <select value={w} onChange={(e) => setW(Number(e.target.value))}>
            {[0.01, 0.05, 0.2].map((x) => (
              <option key={x} value={x}>
                {x}
              </option>
            ))}
          </select>
        </label>
      </div>
      {error && <div className="mini an-error">{error}</div>}
      {data && (
        <>
          <div className="stale-track" role="img"
            aria-label={`Chosen interval ${hours} hours; best interval ${Math.round(data.bestHours)} hours`}>
            <span className="stale-mark stale-chosen" style={{ left: at(hours) }} />
            <span className="stale-mark stale-best" style={{ left: at(data.bestHours) }} />
          </div>
          <p className="stale-result">
            Chosen: every {hours} h. Best by the square-root rule:{" "}
            <strong>every {Math.round(data.bestHours)} h</strong>
            {" "}(
            {data.bestByWeight
              .map((b) => `${Math.round(b.hours)} h at cost ${b.weight}`)
              .join(", ")}
            ). Four times as many changes halve it.
          </p>
          <table className="stale-table">
            <thead>
              <tr>
                <th>Inventory every</th>
                <th>Shown compliant while drifted, of {data.servers}</th>
                <th>Whole view right, all at once</th>
                <th>Whole view right, spread out</th>
                <th>Mean time to see a change</th>
              </tr>
            </thead>
            <tbody>
              <Row r={data.selected} label={`${data.selected.hours} h (chosen)`} />
              {data.table.map((r) => (
                <Row key={r.hours} r={r} label={`${r.hours} h`} />
              ))}
            </tbody>
          </table>
          <p className="mini">{data.assumptionNote}</p>
        </>
      )}
    </section>
  );
}

import { useEffect, useMemo, useState } from "react";
import { fetchTelemetry } from "../api";
import { useLevel } from "../level";
import { barWidth, budget, fig, percent, seconds } from "../telemetry";
import type { BudgetInputs } from "../telemetry";
import type { TelemetryResponse } from "../types";

// DCI-284: what a telemetry reporting interval costs. The backend serves the
// inputs, Dell's minimum intervals and the prose; the two sliders are worked
// here by ../telemetry.ts, which a fixture pins to the backend's model.

function Steps(props: {
  label: string;
  text: string;
  values: number[];
  index: number;
  onChange: (i: number) => void;
}) {
  return (
    <label className="pc-slider tm-slider">
      <span>
        {props.label}: {props.text}
      </span>
      <input
        type="range"
        min={0}
        max={props.values.length - 1}
        step={1}
        value={props.index}
        aria-valuetext={props.text}
        onChange={(e) => props.onChange(Number(e.target.value))}
      />
    </label>
  );
}

export function TelemetryPanel() {
  const [data, setData] = useState<TelemetryResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [intervalIx, setIntervalIx] = useState<number | null>(null);
  const [fleetIx, setFleetIx] = useState<number | null>(null);
  const level = useLevel();

  useEffect(() => {
    let stale = false;
    fetchTelemetry()
      .then((d) => {
        if (stale) return;
        setData(d);
        setError(null);
      })
      .catch((e) => {
        if (!stale) setError(String(e));
      });
    return () => {
      stale = true;
    };
  }, [level]);

  const inputs = useMemo(
    () =>
      data
        ? (Object.fromEntries(data.inputs.map((i) => [i.id, i.value])) as unknown as BudgetInputs)
        : null,
    [data],
  );

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data || !inputs) return null;

  const floorS = data.floors.find((f) => f.id === "floor-later")!.seconds;
  const earlierS = data.floors.find((f) => f.id === "floor-earlier")!.seconds;
  const iIx = intervalIx ?? data.intervals.indexOf(data.request.interval);
  const fIx = fleetIx ?? data.fleets.indexOf(data.request.fleet);
  const interval = data.intervals[iIx];
  const fleet = data.fleets[fIx];
  const b = budget(inputs, floorS, interval, fleet);
  const verdict = data.verdicts.find((v) => v.id === b.verdictId)?.text ?? "";
  const servers = `${fleet.toLocaleString("en-US")} servers`;
  const broken = b.limits.filter((l) => l.binds);
  const headline = !b.settable
    ? `${interval} s is not an interval iDRAC takes`
    : broken.length > 0
      ? `${interval} s from ${servers} does not fit`
      : `${interval} s from ${servers} fits`;
  const intervalText = !b.settable
    ? `${interval} s, below Dell's ${floorS} s minimum`
    : `${interval} s`;

  return (
    <section id="telemetry" className="an-card tm-panel">
      <h3 className="cat-name">Telemetry budget</h3>
      <p className="cat-blurb">{data.intro}</p>

      <div className="tm-inputs">
        <Steps
          label="Reporting interval"
          text={intervalText}
          values={data.intervals}
          index={iIx}
          onChange={setIntervalIx}
        />
        <Steps
          label="Servers streaming to one collector"
          text={fleet.toLocaleString("en-US")}
          values={data.fleets}
          index={fIx}
          onChange={setFleetIx}
        />
      </div>

      <p className="pc-verdict tm-verdict">
        <strong className={b.settable && broken.length === 0 ? "tm-head" : "tm-head tm-bad"}>
          {headline}.
        </strong>{" "}
        {verdict}
      </p>

      <div className="tm-bars">
        {b.limits.map((l) => (
          <div className="pc-bar-row tm-bar-row" key={l.id} data-limit={l.id}>
            <span>{l.name}</span>
            <span className="pc-bar-track">
              <span
                className={l.binds ? "pc-bar pc-bar-over" : "pc-bar"}
                style={{ width: `${barWidth(l.share)}%` }}
              />
            </span>
            <span className={l.binds ? "pc-num tm-bad" : "pc-num"}>
              {l.id === "idrac-minimum"
                ? `${fig(l.used)} s minimum, ${fig(l.capacity)} s asked`
                : `${fig(l.used)} of ${fig(l.capacity)} ${l.unit}, ${percent(l.share)}`}
            </span>
          </div>
        ))}
      </div>
      <p className="mini">
        A full bar is a broken limit. The limits are listed in the order they break as the
        interval shortens:{" "}
        {b.limits
          .map((l) => `${l.name}, below ${seconds(l.breaksAtS)}`)
          .join("; ")}
        . Dell's later paper allows {floorS} s at the shortest and its earlier one {earlierS} s.
      </p>

      <table className="pc-table tm-table">
        <caption className="mini">
          {servers} at each interval. Every figure but the two minimums is worked from the
          estimates below.
        </caption>
        <thead>
          <tr>
            <th scope="col">Interval</th>
            <th scope="col">One server</th>
            <th scope="col">48 servers, share of 1 GbE</th>
            <th scope="col">JSON to parse a day</th>
            <th scope="col">Cores</th>
            <th scope="col">Stored a day</th>
          </tr>
        </thead>
        <tbody>
          {data.intervals.map((s, i) => {
            const r = budget(inputs, floorS, s, fleet);
            return (
              <tr key={s} className={i === iIx ? "tm-row-current" : undefined}>
                <th scope="row">
                  {s} s{r.settable ? "" : " (not allowed)"}
                </th>
                <td>{fig(r.perServerMbps)} Mb/s</td>
                <td>{percent(r.uplinkShare)}</td>
                <td>{fig(r.jsonTbPerDay)} TB</td>
                <td>{fig(r.collectorCores)}</td>
                <td>{fig(r.storedGbPerDay)} GB</td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <p className="mini">
        The wire carries about {Math.round(b.wireToStored)} bytes for each byte kept.
      </p>

      <p className="pc-verdict">{data.pollNote}</p>
      <p className="pc-verdict">
        {data.dailyNote}{" "}
        <a href="#scenario=predictive-failure">See the wear scenario</a>.
      </p>

      <h4 className="tm-sub">What the figures rest on</h4>
      <table className="pc-table tm-table tm-inputs-table">
        <thead>
          <tr>
            <th scope="col">Input</th>
            <th scope="col">Value</th>
            <th scope="col">Basis</th>
            <th scope="col">Note</th>
          </tr>
        </thead>
        <tbody>
          {data.inputs.map((i) => (
            <tr key={i.id}>
              <th scope="row">{i.label}</th>
              <td>
                {i.value.toLocaleString("en-US")} {i.unit}
              </td>
              <td>{i.basis}</td>
              <td>{i.note}</td>
            </tr>
          ))}
          {data.floors.map((f) => (
            <tr key={f.id}>
              <th scope="row">{f.what}</th>
              <td>{f.seconds} s</td>
              <td>read from Dell</td>
              <td>
                <a href={f.source.url} target="_blank" rel="noreferrer">
                  {f.source.label}
                </a>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">
        {data.license}. {data.basis}
      </p>
      <ul className="mini pc-sources">
        {data.sources.map((x) => (
          <li key={x.url}>
            <a href={x.url} target="_blank" rel="noreferrer">
              {x.label}
            </a>
          </li>
        ))}
      </ul>
    </section>
  );
}

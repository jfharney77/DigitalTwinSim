import { useEffect, useState } from "react";
import { hostedHref } from "@twinsim/twin-ui";
import { fetchPowerCap } from "../api";
import { useLevel } from "../level";
import type { PowerCapInputs, PowerCapResponse } from "../types";

// TI-050: a power cap is a request with a floor. Every number drawn here comes
// from the backend's pure model; this page only holds the four inputs.

const DEFAULTS: PowerCapInputs = {
  cap: 300,
  load: 100,
  servers: 20,
  circuitW: 6600,
};

const PRESETS = [250, 300, 350, 400, 500, 650];

const watts = (w: number) => `${w.toLocaleString("en-US")} W`;

const W = 640;
const H = 260;
const PAD = { left: 52, right: 12, top: 12, bottom: 30 };

function Timeline({ data }: { data: PowerCapResponse }) {
  const { timeline, server, request } = data;
  const top = Math.max(server.uncappedW, request.cap, server.floorW) * 1.12;
  const last = timeline[timeline.length - 1].second;
  const x = (s: number) =>
    PAD.left + (s / last) * (W - PAD.left - PAD.right);
  const y = (w: number) => H - PAD.bottom - (w / top) * (H - PAD.top - PAD.bottom);
  const line = timeline.map((p) => `${x(p.second)},${y(p.watts)}`).join(" ");
  const refs = [
    { id: "cap", w: request.cap, text: `cap ${watts(request.cap)}` },
    { id: "floor", w: server.floorW, text: `floor ${watts(server.floorW)}` },
  ];
  // Keep the two labels apart when the lines nearly coincide.
  const capAbove = request.cap >= server.floorW;
  return (
    <svg
      className="pc-timeline"
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label={`Server power over ${last} seconds: ${timeline
        .map((p) => `${p.watts}`)
        .join(", ")} watts. Cap ${request.cap} watts, floor ${server.floorW} watts.`}
    >
      {[0, Math.round(top / 2 / 100) * 100].map((w) => (
        <text key={w} className="pc-axis" x={PAD.left - 6} y={y(w) + 4} textAnchor="end">
          {w} W
        </text>
      ))}
      {[0, 2, 4, 6, 8, 10].map((s) => (
        <text key={s} className="pc-axis" x={x(s)} y={H - 10} textAnchor="middle">
          {s} s
        </text>
      ))}
      {refs.map((r) => {
        const above = r.id === "cap" ? capAbove : !capAbove;
        return (
          <g key={r.id}>
            <line className={`pc-ref pc-ref-${r.id}`} x1={PAD.left} x2={W - PAD.right} y1={y(r.w)} y2={y(r.w)} />
            <text className="pc-axis" x={W - PAD.right} y={y(r.w) + (above ? -5 : 14)} textAnchor="end">
              {r.text}
            </text>
          </g>
        );
      })}
      <polyline className="pc-draw" points={line} />
    </svg>
  );
}

function RackBars({ data }: { data: PowerCapResponse }) {
  const r = data.rack;
  const rows = [
    { id: "budget", label: "Budget: servers x cap", w: r.budgetW, bad: !r.budgetFitsCircuit },
    { id: "draw", label: "Settled draw: sum of servers", w: r.deliveredW, bad: !r.drawFitsCircuit },
    { id: "floor", label: "Servers x floor", w: r.floorSumW, bad: r.floorSumW > r.circuitW },
    { id: "peak", label: "Before the cap acts", w: r.uncappedW, bad: !r.peakFitsCircuit },
  ];
  const top = Math.max(r.circuitW, ...rows.map((x) => x.w));
  return (
    <div className="pc-rack">
      {rows.map((row) => (
        <div className="pc-bar-row" key={row.id}>
          <span>{row.label}</span>
          <span className="pc-bar-track">
            <span
              className={row.bad ? "pc-bar pc-bar-over" : "pc-bar"}
              style={{ width: `${(100 * row.w) / top}%` }}
            />
            <span className="pc-circuit" style={{ left: `${(100 * r.circuitW) / top}%` }} />
          </span>
          <span className={row.bad ? "pc-num stat-bad" : "pc-num"}>
            {watts(row.w)}
            {row.bad ? " over" : ""}
          </span>
        </div>
      ))}
      <p className="mini">
        The upright mark is the circuit, {watts(r.circuitW)}. By the caps,{" "}
        {r.serversByCap} servers fit on it; by what they really draw, {r.serversByDraw}.
      </p>
    </div>
  );
}

function Slider(props: {
  label: string;
  unit: string;
  value: number;
  min: number;
  max: number;
  step: number;
  onChange: (v: number) => void;
}) {
  return (
    <label className="pc-slider">
      <span>
        {props.label}: {props.value.toLocaleString("en-US")}
        {props.unit}
      </span>
      <input
        type="range"
        min={props.min}
        max={props.max}
        step={props.step}
        value={props.value}
        onChange={(e) => props.onChange(Number(e.target.value))}
      />
    </label>
  );
}

export function PowerCapPage() {
  const [inputs, setInputs] = useState<PowerCapInputs>(DEFAULTS);
  const [data, setData] = useState<PowerCapResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    let stale = false;
    fetchPowerCap(inputs)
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
  }, [inputs, level]);

  const set = (key: keyof PowerCapInputs) => (v: number) =>
    setInputs((i) => ({ ...i, [key]: v }));
  const s = data?.server;

  return (
    <>
      <div className="an-hero">
        <h2>A cap is a request with a floor</h2>
        <p>{data?.intro}</p>
      </div>
      <div className="stage">
        <div className="an-card">
          {error && <div className="mini an-error">{error}</div>}
          {data && s && (
            <>
              <h3 className="pc-head">One server</h3>
              <p className="pc-verdict">
                <strong className={s.capMet ? "pc-met" : "pc-met stat-bad"}>
                  {s.capMet ? "Cap met" : "Cap not met"}: {watts(s.deliveredW)} drawn against a{" "}
                  {watts(data.request.cap)} cap.
                </strong>{" "}
                {data.verdict}
              </p>
              <Timeline data={data} />
              <p className="mini">{data.timelineNote}</p>
              <h3 className="pc-head">What a cap can take</h3>
              <table className="pc-table">
                <thead>
                  <tr>
                    <th scope="col">Part</th>
                    <th scope="col">Watts now</th>
                    <th scope="col">Can a cap take them?</th>
                  </tr>
                </thead>
                <tbody>
                  {s.parts.map((p) => (
                    <tr key={p.id}>
                      <th scope="row">{p.name}</th>
                      <td>{watts(p.watts)}</td>
                      <td>{p.cappable ? "yes" : "no"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <h3 className="pc-head">The rack</h3>
              <p className="pc-verdict">{data.rackVerdict}</p>
              <RackBars data={data} />
              <p className="pc-verdict">{data.breakerNote}</p>
              <p className="mini">
                Breakers and phase balance are modelled in{" "}
                <a href={hostedHref("PhysicsRackPower", 5217)}>rack power</a>, not here.
              </p>
            </>
          )}
        </div>
      </div>
      <aside className="controls">
        <section className="an-panel">
          <h2>Inputs</h2>
          <Slider label="Cap per server" unit=" W" value={inputs.cap} min={150} max={700} step={10} onChange={set("cap")} />
          <div className="pc-presets">
            {PRESETS.map((p) => (
              <button key={p} type="button" aria-pressed={inputs.cap === p} onClick={() => set("cap")(p)}>
                {p} W
              </button>
            ))}
          </div>
          <Slider label="Processor load" unit="%" value={inputs.load} min={0} max={100} step={5} onChange={set("load")} />
          <Slider label="Servers" unit="" value={inputs.servers} min={1} max={40} step={1} onChange={set("servers")} />
          <Slider label="Circuit, usable" unit=" W" value={inputs.circuitW} min={2000} max={20000} step={100} onChange={set("circuitW")} />
        </section>
        {data && s && (
          <section className="an-panel">
            <h2>Result</h2>
            <div className="stat">
              <span>wanted, uncapped</span>
              <span>{watts(s.uncappedW)}</span>
            </div>
            <div className="stat">
              <span>floor at this load</span>
              <span>{watts(s.floorW)}</span>
            </div>
            <div className="stat tw-hero">
              <span>drawn</span>
              <span>{watts(s.deliveredW)}</span>
            </div>
            <div className="stat">
              <span>performance</span>
              <span>{s.performancePct}%</span>
            </div>
            <p className="mini">{data.license}.</p>
            <p className="mini">{data.basis}</p>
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
        )}
      </aside>
    </>
  );
}

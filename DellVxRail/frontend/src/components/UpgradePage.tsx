import { useEffect, useMemo, useState } from "react";
import { hostedHref } from "@twinsim/twin-ui";
import { fetchUpgrade } from "../api";
import { useLevel } from "../level";
import {
  bars,
  clusterUpgrade,
  duration,
  hostTurn,
  minutes,
  percent,
  ticks,
  verdictId,
} from "../upgrade";
import type { Choice, Cluster, Turn, UpgradeInputs } from "../upgrade";
import type { UpgradeResponse } from "../types";

// DCI-285: where a rolling upgrade's hours go. The backend serves the inputs,
// the tables and the prose; the sliders are worked here by ../upgrade.ts, which
// a fixture pins to the backend's model.

const W = 720;
const GUTTER = 62;
const PLOT = W - GUTTER - 10;
const ROW = 24;
const GAP = 8;
const TOP = 6;

function Chart({ turn, cluster }: { turn: Turn; cluster: Cluster }) {
  const total = cluster.totalS!;
  const drawn = bars(turn, cluster, PLOT);
  const height = TOP + cluster.hosts * (ROW + GAP) + 22;
  const axisY = TOP + cluster.hosts * (ROW + GAP);
  const summary = turn.stages.map((s) => `${s.name} ${duration(s.seconds)}`).join(", ");
  return (
    <svg
      className="up-chart"
      viewBox={`0 0 ${W} ${height}`}
      role="img"
      aria-label={`${cluster.hosts} hosts upgraded one after another over ${minutes(total)}. Each host's turn: ${summary}.`}
    >
      {Array.from({ length: cluster.hosts }, (_, h) => (
        <text key={h} className="up-axis" x={GUTTER - 8} y={TOP + h * (ROW + GAP) + ROW / 2 + 4} textAnchor="end">
          Host {h + 1}
        </text>
      ))}
      {drawn.map((b) => (
        <rect
          key={`${b.host}-${b.stage}`}
          className={`up-seg up-seg-${b.stage}`}
          x={GUTTER + b.x}
          y={TOP + (b.host - 1) * (ROW + GAP)}
          width={Math.max(b.width, 0.75)}
          height={ROW}
        >
          <title>{`Host ${b.host}: ${b.name}, ${duration(b.seconds)}`}</title>
        </rect>
      ))}
      {ticks(total).map((m) => {
        const x = GUTTER + ((m * 60) / total) * PLOT;
        return (
          <g key={m}>
            <line className="up-tick" x1={x} x2={x} y1={axisY - 2} y2={axisY + 4} />
            <text className="up-axis" x={x} y={axisY + 17} textAnchor="middle">
              {m} min
            </text>
          </g>
        );
      })}
    </svg>
  );
}

function Steps<T extends number>(props: {
  label: string;
  text: string;
  values: T[];
  value: T;
  onChange: (v: T) => void;
}) {
  const index = Math.max(0, props.values.indexOf(props.value));
  return (
    <label className="up-slider">
      <span>
        {props.label}: {props.text}
      </span>
      <input
        type="range"
        min={0}
        max={props.values.length - 1}
        step={1}
        value={index}
        aria-valuetext={props.text}
        onChange={(e) => props.onChange(props.values[Number(e.target.value)])}
      />
    </label>
  );
}

function Question({ q }: { q: UpgradeResponse["question"] }) {
  const [picked, setPicked] = useState<number | null>(null);
  return (
    <div className="up-question">
      <h3 className="up-head">{q.prompt}</h3>
      <div className="up-choices">
        {q.choices.map((c, i) => (
          <button key={c} type="button" aria-pressed={picked === i} onClick={() => setPicked(i)}>
            {c}
          </button>
        ))}
      </div>
      {picked !== null && (
        <p className="up-answer">
          <strong>{picked === q.answer ? "Right." : "Not quite."}</strong> {q.explanation}{" "}
          <span className="mini">
            {minutes(q.fromS)} on 25 GbE, {minutes(q.toS)} on 100 GbE, with the default inputs.
          </span>
        </p>
      )}
    </div>
  );
}

export function UpgradePage() {
  const [data, setData] = useState<UpgradeResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [choice, setChoice] = useState<Choice | null>(null);
  const level = useLevel();

  useEffect(() => {
    let stale = false;
    fetchUpgrade()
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
        ? (Object.fromEntries(data.inputs.map((i) => [i.id, i.value])) as unknown as UpgradeInputs)
        : null,
    [data],
  );

  const c = choice ?? data?.request ?? null;
  const set = <K extends keyof Choice>(key: K) => (v: Choice[K]) =>
    setChoice({ ...(c as Choice), [key]: v });

  const turn = inputs && c ? hostTurn(inputs, c) : null;
  const cluster = inputs && c && turn ? clusterUpgrade(inputs, c.hosts, turn) : null;
  const verdict =
    data && turn && cluster
      ? data.verdicts.find((v) => v.id === verdictId(turn, cluster))?.text
      : null;

  return (
    <>
      <div className="an-hero">
        <h2>Where a rolling upgrade's hours go</h2>
        <p>{data?.intro}</p>
      </div>
      <div className="stage">
        <div className="an-card up-card">
          {error && <div className="mini an-error">{error}</div>}
          {data && c && turn && cluster && (
            <>
              <p className="up-verdict">
                <strong className={turn.converges ? "up-total" : "up-total up-bad"}>
                  {turn.totalS !== null && cluster.totalS !== null
                    ? `${minutes(cluster.totalS)} for ${cluster.hosts} hosts, ${minutes(turn.totalS)} a host.`
                    : `No finish time: the copy never converges (dirty rate ${c.dirty} GB/s, link ${turn.rateGbS} GB/s).`}
                </strong>{" "}
                {verdict}
              </p>
              {turn.totalS !== null && (
                <>
                  <Chart turn={turn} cluster={cluster} />
                  <table className="up-table up-stages">
                    <thead>
                      <tr>
                        <th scope="col">Stage of one host's turn</th>
                        <th scope="col">Time</th>
                        <th scope="col">Share</th>
                        <th scope="col">Set by</th>
                      </tr>
                    </thead>
                    <tbody>
                      {turn.stages.map((s) => (
                        <tr key={s.id} data-stage={s.id}>
                          <th scope="row">
                            <span className={`up-swatch up-seg-${s.id}`} aria-hidden="true" />
                            {s.name}
                          </th>
                          <td>{duration(s.seconds)}</td>
                          <td>{percent(s.share)}</td>
                          <td>
                            {s.id === "evacuate"
                              ? `${turn.usedGb} GB in use, ${turn.movedGb} GB sent at ${turn.rateGbS} GB/s`
                              : s.id === "resync"
                                ? `${turn.missedGb} GB written while away`
                                : s.id === "reboot"
                                  ? "the server, not the network"
                                  : "estimate"}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  <p className="mini">
                    The vMotion network is used in the first stage only: {percent(cluster.networkShare!)} of
                    the window. The reboot is {percent(cluster.rebootShare!)}. While a host is out, the
                    others' memory is {percent(cluster.restMemoryShare)} full.
                  </p>
                </>
              )}
              <p className="up-note">{data.floorNote}</p>

              <Question q={data.question} />

              <h3 className="up-head">Link speed and host memory, default inputs</h3>
              <table className="up-table up-rows">
                <thead>
                  <tr>
                    <th scope="col">vMotion link</th>
                    <th scope="col">Memory in use</th>
                    <th scope="col">Dirty rate over link rate</th>
                    <th scope="col">Evacuate</th>
                    <th scope="col">One host</th>
                    <th scope="col">Four hosts</th>
                    <th scope="col">Reboot share</th>
                  </tr>
                </thead>
                <tbody>
                  {data.rows.map((r) => (
                    <tr key={`${r.link}-${r.ram}`}>
                      <th scope="row">{r.link} GbE</th>
                      <td>{r.usedGb} GB</td>
                      <td>{r.rho.toFixed(2)}</td>
                      <td>{minutes(r.evacuateS)}</td>
                      <td>{minutes(r.perHostS)}</td>
                      <td>{minutes(r.clusterS)}</td>
                      <td>{percent(r.rebootShare)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="up-note">{data.precopyNote}</p>

              <h3 className="up-head">What the figures rest on</h3>
              <table className="up-table up-inputs">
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
                        {i.value}
                        {i.unit === "%" ? "" : " "}
                        {i.unit}
                      </td>
                      <td>{i.basis}</td>
                      <td>{i.note}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="mini">
                Memory training is one part of the reboot. The{" "}
                <a href={hostedHref("DellPowerEdgeR770", 5227)}>PowerEdge R770 twin</a> works out how
                long it takes for the DIMMs fitted.
              </p>
            </>
          )}
        </div>
      </div>
      <aside className="controls">
        {data && c && turn && (
          <>
            <section className="an-panel">
              <h2>Inputs</h2>
              <Steps
                label="vMotion link"
                text={`${c.link} GbE`}
                values={data.links}
                value={c.link}
                onChange={set("link")}
              />
              <Steps
                label="Memory in a host"
                text={`${c.ram.toLocaleString("en-US")} GB, ${turn.usedGb} GB in use`}
                values={data.rams}
                value={c.ram}
                onChange={set("ram")}
              />
              <Steps
                label="Guests rewrite"
                text={`${c.dirty} GB/s`}
                values={data.dirtyRates}
                value={c.dirty}
                onChange={set("dirty")}
              />
              <Steps
                label="Update and reboot"
                text={`${c.reboot} min`}
                values={data.reboots}
                value={c.reboot}
                onChange={set("reboot")}
              />
              <div className="up-presets">
                <button type="button" onClick={() => setChoice(data.request)}>
                  Defaults
                </button>
                <button
                  type="button"
                  onClick={() => setChoice({ ...data.request, link: 10, dirty: 1.0 })}
                >
                  10 GbE, 1.0 GB/s dirtied
                </button>
              </div>
            </section>
            <section className="an-panel">
              <h2>Result</h2>
              <div className="stat">
                <span>link carries</span>
                <span>{turn.rateGbS} GB/s</span>
              </div>
              <div className={turn.converges ? "stat" : "stat stat-failed"}>
                <span>dirty rate over link rate</span>
                <span>{turn.rho.toFixed(2)}</span>
              </div>
              <div className="stat stat-hero">
                <span>one host</span>
                <span>{turn.totalS !== null ? minutes(turn.totalS) : "never finishes"}</span>
              </div>
              <div className={turn.insideRepairTimer ? "stat" : "stat stat-failed"}>
                <span>host away</span>
                <span>
                  {minutes(turn.awayS)} of {data.repairTimerS / 60} allowed
                </span>
              </div>
              <p className="mini">{data.basis}</p>
              <ul className="mini up-sources">
                {data.sources.map((x) => (
                  <li key={x.url}>
                    <a href={x.url} target="_blank" rel="noreferrer">
                      {x.label}
                    </a>
                  </li>
                ))}
              </ul>
            </section>
          </>
        )}
      </aside>
    </>
  );
}

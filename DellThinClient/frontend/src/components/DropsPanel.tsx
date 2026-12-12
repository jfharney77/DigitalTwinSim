import { useEffect, useRef, useState } from "react";
import { fetchDrops } from "../api";
import { useLevel } from "../level";
import type { DropBand, DropBroker, DropTimer, DropsResponse } from "../types";

// DCI-184: the trace plays one 40 s drop. This puts it on a ruler with the
// broker's three timers. Every share comes from GET /api/drops; the sliders
// step through the stops the backend computed.

const BANDS: DropBand[] = ["hold", "auto", "signin", "lost"];
const W = 640;
const H = 170;
const LEFT = 8;
const RIGHT = 8;
const BASE_Y = 130;
const MAX_LOG = 4; // 1 s to 10,000 s
const TICKS: [number, string][] = [
  [1, "1 s"],
  [10, "10 s"],
  [60, "1 min"],
  [600, "10 min"],
  [3600, "1 h"],
  [10000, "2.8 h"],
];

const x = (s: number) =>
  LEFT + (Math.min(MAX_LOG, Math.max(0, Math.log10(s))) / MAX_LOG) * (W - LEFT - RIGHT);

const secs = (v: number | null) =>
  v === null ? "never" : v >= 600 ? `${Math.round(v / 60).toLocaleString("en-US")} min` : `${v} s`;

const pct = (share: number) => {
  const p = share * 100;
  if (p === 0) return "0 %";
  return p < 0.01 ? `${p.toFixed(3)} %` : `${p.toFixed(2)} %`;
};

const STATUS: Record<DropTimer["status"], string> = {
  read: "read",
  "to-confirm": "to confirm",
  estimate: "estimate",
};

export function DropsPanel() {
  const level = useLevel();
  const ref = useRef<HTMLElement>(null);
  const [data, setData] = useState<DropsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [brokerId, setBrokerId] = useState("worked");
  const [hold, setHold] = useState<number | null>(null);
  const [median, setMedian] = useState<number | null>(null);

  useEffect(() => {
    fetchDrops()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);

  // /#drops opens at this panel.
  useEffect(() => {
    if (!data) return;
    const go = () => {
      if (window.location.hash === "#drops") ref.current?.scrollIntoView();
    };
    go();
    window.addEventListener("hashchange", go);
    return () => window.removeEventListener("hashchange", go);
  }, [data]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;
  const broker: DropBroker = data.brokers.find((b) => b.id === brokerId) ?? data.brokers[0];
  const holdS = hold ?? broker.hold.valueS ?? data.holdStopsS[0];
  const medianS = median ?? data.defaultMedianS;
  const c = data.cases.find(
    (k) => k.broker === broker.id && k.holdS === holdS && k.medianS === medianS,
  );
  const density = data.densities.find((d) => d.medianS === medianS);
  if (!c || !density) return null;

  const autoS = broker.autoReconnect.valueS ?? 0;
  const lostFrom = broker.logoff.valueS === null ? null : holdS + broker.logoff.valueS;
  const holdTimer: DropTimer =
    holdS === broker.hold.valueS ? broker.hold : { valueS: holdS, status: "estimate", source: "Set by you", url: null };
  const bands: { id: DropBand; from: number; to: number; unsure: boolean }[] = [
    { id: "hold", from: 1, to: holdS, unsure: holdTimer.status === "to-confirm" },
    { id: "auto", from: holdS, to: holdS + autoS, unsure: broker.autoReconnect.status === "to-confirm" },
    { id: "signin", from: holdS + autoS, to: lostFrom ?? 10000, unsure: broker.logoff.status === "to-confirm" },
  ];
  if (lostFrom !== null)
    bands.push({ id: "lost", from: lostFrom, to: 10000, unsure: broker.logoff.status === "to-confirm" });
  const share: Record<DropBand, number> = {
    hold: c.holdShare,
    auto: c.autoShare,
    signin: c.signinShare,
    lost: c.lostShare,
  };
  const peak = Math.max(...density.points.map((p) => p.d));
  const curve = density.points
    .map((p, i) => `${i ? "L" : "M"}${x(p.s).toFixed(1)},${(BASE_Y - (p.d / peak) * 92).toFixed(1)}`)
    .join(" ");
  const inBand = bands.find((b) => data.traceOutageS <= b.to) ?? bands[bands.length - 1];
  const stopIndex = data.holdStopsS.indexOf(holdS);

  return (
    <section className="drops-panel" ref={ref} aria-labelledby="drops-title">
      <h3 id="drops-title">How long was the link down?</h3>
      <p>{data.condition}</p>
      <div className="drops-controls">
        <label className="field">
          Broker
          <select
            value={broker.id}
            onChange={(e) => {
              setBrokerId(e.target.value);
              setHold(null);
            }}
          >
            {data.brokers.map((b) => (
              <option key={b.id} value={b.id}>
                {b.name}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          Hold timer: {secs(holdS)}
          <input
            type="range"
            aria-label="Hold timer"
            min={0}
            max={data.holdStopsS.length - 1}
            value={stopIndex}
            onChange={(e) => setHold(data.holdStopsS[Number(e.target.value)])}
          />
        </label>
        <label className="field">
          Median outage (illustration): {secs(medianS)}
          <input
            type="range"
            aria-label="Median outage"
            min={0}
            max={data.medianStopsS.length - 1}
            value={data.medianStopsS.indexOf(medianS)}
            onChange={(e) => setMedian(data.medianStopsS[Number(e.target.value)])}
          />
        </label>
      </div>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`Outage length on a log scale. The recorded ${data.traceOutageS} second drop falls in the band "${broker.bandLabels[inBand.id]}".`}
      >
        <defs>
          <pattern id="drops-hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <line x1="0" y1="0" x2="0" y2="6" className="drops-hatch-line" />
          </pattern>
        </defs>
        {bands.map((b) => (
          <g key={b.id}>
            <rect
              className={`drops-band drops-${b.id}`}
              x={x(b.from)}
              y={30}
              width={Math.max(0, x(b.to) - x(b.from))}
              height={BASE_Y - 30}
            >
              <title>{`${broker.bandLabels[b.id]}: ${pct(share[b.id])} of drops`}</title>
            </rect>
            {b.unsure && (
              <rect
                x={x(b.from)}
                y={30}
                width={Math.max(0, x(b.to) - x(b.from))}
                height={BASE_Y - 30}
                fill="url(#drops-hatch)"
                pointerEvents="none"
              />
            )}
          </g>
        ))}
        <path className="drops-density" d={curve} />
        <line className="drops-mark" x1={x(data.traceOutageS)} x2={x(data.traceOutageS)} y1={20} y2={BASE_Y} />
        <text className="drops-text" x={x(data.traceOutageS) + 5} y={20}>
          {`the recorded drop, ${data.traceOutageS} s`}
        </text>
        {TICKS.map(([s, label]) => (
          <text
            key={s}
            className="drops-tick"
            x={x(s)}
            y={BASE_Y + 16}
            textAnchor={s === 1 ? "start" : s === 10000 ? "end" : "middle"}
          >
            {label}
          </text>
        ))}
        <text className="drops-tick" x={W / 2} y={H - 6} textAnchor="middle">
          outage length; the curve shows how often each length happens
        </text>
      </svg>
      <table className="drops-table">
        <thead>
          <tr>
            <th>What happens</th>
            <th>Outage</th>
            <th>Share of drops</th>
          </tr>
        </thead>
        <tbody>
          {BANDS.filter((id) => bands.some((b) => b.id === id)).map((id) => {
            const b = bands.find((k) => k.id === id)!;
            const open = b.to === 10000 && (id === "lost" || lostFrom === null);
            return (
              <tr key={id}>
                <td>
                  <i className={`drops-swatch drops-${id}`} />
                  {broker.bandLabels[id]}
                </td>
                <td>
                  {id === "hold" ? `up to ${secs(b.to)}` : open ? `over ${secs(b.from)}` : `${secs(b.from)} to ${secs(b.to)}`}
                </td>
                <td>{pct(share[id])}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <p>
        {lostFrom === null
          ? "No logoff is configured in this policy, so no outage length loses the unsaved keystrokes."
          : `Unsaved keystrokes are lost only past ${secs(lostFrom)}: the hold, then the logoff timer.`}{" "}
        Mean outage {c.meanOutageS.toFixed(1)} s; mean pause {c.meanPauseS.toFixed(1)} s, counting {data.reconnectS} s
        for an automatic reconnect and {data.signinS} s to sign in by hand (estimates).
      </p>
      <p className="mini">{broker.note}</p>
      <p className="mini">{data.illustration}</p>
      <ul className="drops-sources">
        {(
          [
            ["Hold", holdTimer],
            ["Automatic reconnect", broker.autoReconnect],
            ["Logoff of a disconnected session", broker.logoff],
          ] as const
        ).map(([name, t]) => (
          <li key={name}>
            {name}: {secs(t.valueS)} ({STATUS[t.status]}).{" "}
            {t.url ? (
              <a href={t.url} target="_blank" rel="noreferrer">
                {t.source}
              </a>
            ) : (
              t.source
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}

import { useEffect, useRef, useState } from "react";
import { fetchReach } from "../api";
import { useLevel } from "../level";
import type { PoolRow, ReachResponse } from "../types";

// The map: km along one fibre route, left to right.
const W = 720;
const H = 260;
const PAD = 30;
const LINE_Y = 150;

const BINDS = { ports: "ports", cores: "cores", both: "ports and cores" };

// TI-036. The delay arithmetic is the backend's (app/reach.py): the response
// carries the reach for every choice. This page only compares distances with
// it and looks the sled count up.
export function ReachPage() {
  const [data, setData] = useState<ReachResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [budgetId, setBudgetId] = useState<string | null>(null);
  const [aggregated, setAggregated] = useState(false);
  const [extraHops, setExtraHops] = useState(0);
  const [perHop, setPerHop] = useState<number | null>(null);
  const [hub, setHub] = useState<number | null>(null);
  const dragging = useRef(false);
  const svg = useRef<SVGSVGElement>(null);
  const level = useLevel();

  useEffect(() => {
    fetchReach()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);

  if (!data) {
    return (
      <div className="stage">
        <div className="mini an-error">{error}</div>
      </div>
    );
  }

  const budget =
    data.budgets.find((b) => b.id === (budgetId ?? data.defaultBudget)) ??
    data.budgets[0];
  const usPerHop = perHop ?? data.usPerHop;
  const hubKm = hub ?? data.hubKm;
  // An aggregation switch is itself one switch on the path.
  const hops = Math.min(extraHops + (aggregated ? 1 : 0), data.maxHops);
  const reachKm =
    data.reach.find(
      (c) =>
        c.budgetId === budget.id && c.hops === hops && c.usPerHop === usPerHop,
    )?.maxKm ?? 0;

  const masts = data.masts.map((m) => {
    const km = Math.abs(m.km - hubKm);
    return { ...m, fromHub: km, served: km <= reachKm + 1e-9 };
  });
  const served = masts.filter((m) => m.served);
  const out = masts.filter((m) => !m.served);
  const rows: PoolRow[] = aggregated ? data.aggregated : data.direct;
  const sleds = served.length ? rows[served.length - 1].sleds : 0;

  const scale = (W - 2 * PAD) / data.lineKm;
  const x = (km: number) => PAD + km * scale;

  const moveTo = (clientX: number) => {
    const m = svg.current?.getScreenCTM();
    if (!m) return;
    const km = ((clientX - m.e) / m.a - PAD) / scale;
    setHub(Math.round(Math.min(data.lineKm, Math.max(0, km)) * 2) / 2);
  };

  return (
    <>
      <div className="stage">
        <div className="an-hero">
          <h2>{data.title}</h2>
          <p>{data.intro}</p>
        </div>
        {error && <div className="mini an-error">{error}</div>}
        <div className="an-card">
          <svg
            ref={svg}
            className="reach-map"
            viewBox={`0 0 ${W} ${H}`}
            role="img"
            aria-label={`Hub at ${hubKm} km. Reach ${reachKm.toFixed(1)} km of fibre. ${served.length} of ${masts.length} masts in reach.`}
            onPointerDown={(e) => {
              dragging.current = true;
              e.currentTarget.setPointerCapture(e.pointerId);
              moveTo(e.clientX);
            }}
            onPointerMove={(e) => dragging.current && moveTo(e.clientX)}
            onPointerUp={() => (dragging.current = false)}
            onPointerCancel={() => (dragging.current = false)}
          >
            <clipPath id="reach-clip">
              <rect x={0} y={0} width={W} height={H} />
            </clipPath>
            <circle
              className="reach-circle"
              clipPath="url(#reach-clip)"
              cx={x(hubKm)}
              cy={LINE_Y}
              r={reachKm * scale}
            />
            <line
              className="reach-route"
              x1={x(0)}
              x2={x(data.lineKm)}
              y1={LINE_Y}
              y2={LINE_Y}
            />
            {[0, 10, 20, 30, 40, 50, 60].map((km) => (
              <text key={km} className="reach-tick" x={x(km)} y={H - 10}>
                {km} km
              </text>
            ))}
            {masts.map((m) => (
              <g
                key={m.name}
                className={m.served ? "reach-mast served" : "reach-mast"}
              >
                <path
                  d={`M ${x(m.km) - 9} ${LINE_Y} L ${x(m.km)} ${LINE_Y - 38} L ${x(m.km) + 9} ${LINE_Y} Z`}
                />
                <text x={x(m.km)} y={LINE_Y - 46}>
                  Mast {m.name}
                </text>
                <text x={x(m.km)} y={LINE_Y + 18}>
                  {m.fromHub.toFixed(1)} km
                </text>
                <text x={x(m.km)} y={LINE_Y + 32}>
                  {m.served ? "in reach" : "out of reach"}
                </text>
              </g>
            ))}
            <g className="reach-hub">
              <rect x={x(hubKm) - 20} y={LINE_Y + 42} width={40} height={22} rx={4} />
              <line x1={x(hubKm)} x2={x(hubKm)} y1={LINE_Y} y2={LINE_Y + 42} />
              <text x={x(hubKm)} y={LINE_Y + 57}>
                hub
              </text>
            </g>
          </svg>
          <label className="field">
            Hub position: {hubKm} km along the route
            <input
              type="range"
              min={0}
              max={data.lineKm}
              step={0.5}
              value={hubKm}
              onChange={(e) => setHub(Number(e.target.value))}
            />
          </label>
          <p className="mini">{data.caveat}</p>
        </div>

        <div className="an-card reach-pool">
          <h3>Sleds at the hub, by number of masts in reach</h3>
          <table>
            <thead>
              <tr>
                <th>Masts</th>
                <th>Ports, direct</th>
                <th>Sleds, direct</th>
                <th>Ports, with switch</th>
                <th>Sleds, with switch</th>
                <th>Cores</th>
              </tr>
            </thead>
            <tbody>
              {data.direct.map((r, i) => (
                <tr
                  key={r.sites}
                  className={r.sites === served.length ? "current" : ""}
                >
                  <td>{r.sites}</td>
                  <td>{r.portsNeeded}</td>
                  <td>{r.sleds}</td>
                  <td>{data.aggregated[i].portsNeeded}</td>
                  <td>{data.aggregated[i].sleds}</td>
                  <td>{r.coresNeeded}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mini">{data.poolingNote}</p>
          <p className="mini">
            {data.sources.map((s) => (
              <span key={s.url}>
                <a href={s.url} target="_blank" rel="noreferrer">
                  {s.label}
                </a>
                <br />
              </span>
            ))}
          </p>
        </div>
      </div>

      <aside className="controls">
        <section className="an-panel">
          <h2>At this hub</h2>
          <div className="stat">
            <span>Longest fibre route</span>
            <span className="reach-km">{reachKm.toFixed(1)} km</span>
          </div>
          <div className="stat">
            <span>Masts in reach</span>
            <span>
              {served.length} of {masts.length}
            </span>
          </div>
          <div className="stat">
            <span>Sleds at the hub</span>
            <span className="reach-sleds">{sleds}</span>
          </div>
          <div className="stat">
            <span>Count set by</span>
            <span>{served.length ? BINDS[rows[served.length - 1].setBy] : "nothing to serve"}</span>
          </div>
          <p className="mini reach-out">
            {out.length
              ? `Cannot be served from here: ${out.map((m) => `mast ${m.name}`).join(", ")}. More sleds would not change that.`
              : "Every mast is in reach."}
          </p>
        </section>

        <section className="an-panel">
          <h2>Delay budget, one way</h2>
          <div className="btnrow">
            {data.budgets.map((b) => (
              <button
                key={b.id}
                className={b.id === budget.id ? "active primary" : ""}
                aria-pressed={b.id === budget.id}
                onClick={() => setBudgetId(b.id)}
              >
                {b.name} · {b.budgetUs} us
              </button>
            ))}
          </div>
          <p className="mini">eCPRI: {budget.use}.</p>
        </section>

        <section className="an-panel">
          <h2>Wiring</h2>
          <div className="btnrow">
            {[false, true].map((v) => (
              <button
                key={String(v)}
                className={v === aggregated ? "active primary" : ""}
                aria-pressed={v === aggregated}
                onClick={() => setAggregated(v)}
              >
                {v ? "Aggregation switch at each mast" : "Direct fibre"}
              </button>
            ))}
          </div>
          <label className="field">
            Other switches on the path
            <select
              value={Math.min(extraHops, data.maxHops - (aggregated ? 1 : 0))}
              onChange={(e) => setExtraHops(Number(e.target.value))}
            >
              {Array.from(
                { length: data.maxHops + (aggregated ? 0 : 1) },
                (_, i) => (
                  <option key={i} value={i}>
                    {i}
                  </option>
                ),
              )}
            </select>
          </label>
          <label className="field">
            Delay per switch (estimate)
            <select
              value={usPerHop}
              onChange={(e) => setPerHop(Number(e.target.value))}
            >
              {data.hopChoices.map((c) => (
                <option key={c} value={c}>
                  {c} us
                </option>
              ))}
            </select>
          </label>
          <p className="mini">
            Fibre: {data.usPerKm} us per km. Switches counted: {hops}.
          </p>
        </section>
      </aside>
    </>
  );
}

import { useEffect, useState } from "react";
import { DEFAULT_ALPHA, DEFAULT_LEAD_DAYS, fetchCapacity } from "../api";
import { useLevel } from "../level";
import { CHART, bandPaths, linePath, scales, yTicks, xTicks } from "../capacityChart";
import type { CapacityResponse, CapacitySeriesId } from "../types";

// Days to full, with the uncertainty left in (DCI-183). Every number is the
// backend's; this page draws it. Deep links: #capacity, #capacity/growth-step.

const SERIES: { id: CapacitySeriesId; label: string }[] = [
  { id: "capacity-forecast", label: "Steady growth" },
  { id: "growth-step", label: "A new workload" },
];
const LEADS = [30, 45, 60, 90];
const LEAD_MIN = 7;
const LEAD_MAX = 180;

function seriesFromHash(): CapacitySeriesId {
  return window.location.hash.split("/")[1] === "growth-step"
    ? "growth-step"
    : "capacity-forecast";
}

const percent = (v: number) => `${(v * 100).toFixed(1)}%`;
const days = (v: number | null) =>
  v === null ? "more than ten years" : `${Math.round(v)} days`;

export function CapacityPage() {
  const [series, setSeries] = useState<CapacitySeriesId>(seriesFromHash);
  const [leadDays, setLeadDays] = useState(DEFAULT_LEAD_DAYS);
  const [alpha, setAlpha] = useState(DEFAULT_ALPHA);
  const [data, setData] = useState<CapacityResponse | null>(null);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();
  // What the inputs show while being edited. The forecast follows when the
  // reader lets go, because each change simulates the arrays again.
  const [leadText, setLeadText] = useState(String(DEFAULT_LEAD_DAYS));
  const [alphaPct, setAlphaPct] = useState(DEFAULT_ALPHA * 100);
  const commitLead = (value: number) => {
    const v = Number.isFinite(value)
      ? Math.min(LEAD_MAX, Math.max(LEAD_MIN, Math.round(value)))
      : leadDays;
    setLeadText(String(v));
    setLeadDays(v);
  };
  const commitAlpha = () => setAlpha(alphaPct / 100);

  useEffect(() => {
    const onHash = () => {
      if (window.location.hash.startsWith("#capacity")) setSeries(seriesFromHash());
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  useEffect(() => {
    let stale = false;
    setBusy(true);
    fetchCapacity(series, leadDays, alpha)
      .then((r) => {
        if (stale) return;
        setData(r);
        setError(null);
        setBusy(false);
      })
      .catch((e) => {
        if (stale) return;
        setError(String(e));
        setBusy(false);
      });
    return () => {
      stale = true;
    };
  }, [series, leadDays, alpha, level]);

  const pick = (id: CapacitySeriesId) => {
    window.location.hash = id === "capacity-forecast" ? "capacity" : `capacity/${id}`;
    setSeries(id);
  };

  return (
    <>
      <div className="an-hero">
        <h2>When to order more capacity</h2>
        {data && <p>{data.intro}</p>}
      </div>
      <div className="stage">
        {error && <div className="mini an-error">{error}</div>}
        <nav className="uc-tabs">
          {SERIES.map((s) => (
            <button
              key={s.id}
              className={s.id === series ? "active" : ""}
              onClick={() => pick(s.id)}
            >
              {s.label}
            </button>
          ))}
        </nav>
        {data && (
          <>
            <div className="an-card cf-card" aria-busy={busy}>
              <p className="cf-headline">{headline(data)}</p>
              <FanChart data={data} />
            </div>
            <div className="an-card uc-build cf-rules">
              <h3>The same arrays, four ordering rules</h3>
              <p className="mini">
                {data.paths} simulated arrays, {data.leadDays}-day lead time. An
                array runs out when it fills before the order arrives. Spare is
                the time from arrival to full, and negative means late.
              </p>
              <table>
                <thead>
                  <tr>
                    <th>Rule</th>
                    <th>Ran out</th>
                    <th>Median spare</th>
                    <th>This array ordered</th>
                  </tr>
                </thead>
                <tbody>
                  {data.rules.map((r) => (
                    <tr key={r.id} data-rule={r.id}>
                      <td className="uc-part">{r.label}</td>
                      <td>{percent(r.runOut)}</td>
                      <td>{Math.round(r.medianSpareDays)} days</td>
                      <td>{r.orderDay === null ? "never" : `day ${r.orderDay}`}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="mini">{data.alphaNote}</p>
              <p className="mini">{data.cusumNote}</p>
            </div>
            <div className="an-card uc-build cf-oneday">
              <h3>What not knowing the slope does to one day's risk</h3>
              <p className="mini">
                Chance of filling within {data.leadDays} days, when the measured
                growth is {data.mu} TB a day. A shorter history means a less
                certain slope.
              </p>
              <table>
                <thead>
                  <tr>
                    <th>Headroom</th>
                    <th>Days to full</th>
                    <th>Slope known</th>
                    <th>365 days</th>
                    <th>90 days</th>
                    <th>30 days</th>
                  </tr>
                </thead>
                <tbody>
                  {data.oneDay.map((r) => (
                    <tr key={r.headroomTb}>
                      <td className="uc-part">{r.headroomTb} TB</td>
                      <td>{Math.round(r.plainDays)}</td>
                      <td>{percent(r.known)}</td>
                      <td>{percent(r.n365)}</td>
                      <td>{percent(r.n90)}</td>
                      <td>{percent(r.n30)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </div>

      <aside className="controls">
        <section className="an-panel">
          <h2>Lead time</h2>
          <div className="btnrow">
            {LEADS.map((v) => (
              <button
                key={v}
                className={v === leadDays ? "cf-on" : ""}
                aria-pressed={v === leadDays}
                onClick={() => commitLead(v)}
              >
                {v} days
              </button>
            ))}
          </div>
          <label className="field">
            Or any number of days, {LEAD_MIN} to {LEAD_MAX}
            <input
              type="number"
              min={LEAD_MIN}
              max={LEAD_MAX}
              value={leadText}
              onChange={(e) => setLeadText(e.target.value)}
              onBlur={() => commitLead(Number.parseFloat(leadText))}
              onKeyDown={(e) => {
                if (e.key === "Enter") commitLead(Number.parseFloat(leadText));
              }}
            />
          </label>
        </section>
        <section className="an-panel">
          <h2>Order at this risk (alpha)</h2>
          <label className="field">
            <span className="cf-alpha">{alphaPct}%</span>
            <input
              type="range"
              min={1}
              max={50}
              step={1}
              value={alphaPct}
              aria-label="Order at this risk, percent"
              onChange={(e) => setAlphaPct(Number(e.target.value))}
              onPointerUp={commitAlpha}
              onKeyUp={commitAlpha}
              onBlur={commitAlpha}
            />
          </label>
          <p className="mini" role="status">
            {busy ? "Simulating the arrays again" : ""}
          </p>
        </section>
        {data && (
          <section className="an-panel cf-numbers">
            <h2>On day {data.forecast.day}</h2>
            <Stat label="Headroom" value={`${data.forecast.headroomTb} TB`} />
            <Stat label="Growth estimate" value={`${data.forecast.muHat.toFixed(2)} TB/day`} />
            <Stat label="Daily spread" value={`${data.forecast.sigmaHat.toFixed(2)} TB`} />
            <Stat label="Days of history used" value={`${data.forecast.windowDays}`} />
            <Stat label="Days to full, early case" value={days(data.forecast.daysToFullP10)} />
            <Stat label="Days to full, middle" value={days(data.forecast.daysToFullMedian)} />
            <Stat label="Days to full, late case" value={days(data.forecast.daysToFullP90)} />
            <Stat
              label={`Full within ${data.leadDays} days`}
              value={percent(data.forecast.pFullWithinLead)}
            />
            <p className="mini">
              Early and late are the 10th and 90th percentiles. This is{" "}
              {data.orderDay === null
                ? "the last day; the array filled without an order"
                : "the day the order goes out"}
              .
            </p>
          </section>
        )}
        {data && (
          <section className="an-panel">
            <h2>Illustrative inputs</h2>
            <Stat label="Capacity C (illustrative)" value={`${data.capacityTb} TB`} />
            <Stat
              label="Growth μ (illustrative)"
              value={
                data.muAfter === null
                  ? `${data.mu} TB/day`
                  : `${data.mu}, then ${data.muAfter} TB/day`
              }
            />
            <Stat label="Spread σ (illustrative)" value={`${data.sigma} TB`} />
            <Stat label="Lead time L (illustrative)" value={`${data.leadDays} days`} />
            <p className="mini">{data.honesty}</p>
          </section>
        )}
      </aside>
    </>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="stat">
      <span>{label}</span>
      <span>{value}</span>
    </div>
  );
}

function headline(data: CapacityResponse): string {
  if (data.orderDay === null) return `This array fills on day ${data.fillDay} with no order placed.`;
  const spare = data.fillDay - data.orderDay - data.leadDays;
  const outcome =
    spare >= 0
      ? `arrives ${spare} days before the array fills`
      : `arrives ${-spare} days after the array is full`;
  return `This array: order on day ${data.orderDay}, and it ${outcome} (day ${data.fillDay}).`;
}

function FanChart({ data }: { data: CapacityResponse }) {
  const s = scales(data);
  const marks = [
    { id: "order", day: data.orderDay, label: "Order, with the change detector" },
    {
      id: "plain",
      day: data.rules.find((r) => r.id === "plain")?.orderDay ?? null,
      label: "Order, plain days to full",
    },
    { id: "alarm", day: data.alarmDay, label: "Change detector alarm" },
    { id: "step", day: data.stepDay, label: "Growth steps up" },
  ].filter((m): m is { id: string; day: number; label: string } => m.day !== null);
  const truth = linePath(
    data.days.map((d) => ({ day: d.day, value: data.fillDay - d.day })),
    s,
  );
  const summary =
    `Predicted days to full for each day up to day ${data.fillDay}. ` +
    marks.map((m) => `${m.label}: day ${m.day}.`).join(" ");
  return (
    <figure className="cf-figure">
      <figcaption>
        Predicted days to full (up), by the day the forecast is made (across).
        The band runs from the early case to the late case.
      </figcaption>
      <div className="cf-plot">
        <div className="cf-yaxis" aria-hidden="true">
          {yTicks(s).map((t) => (
            <span key={t.value} style={{ top: `${t.pct}%` }}>
              {t.value}
            </span>
          ))}
        </div>
        <svg
          className="cf-chart"
          viewBox={`0 0 ${CHART.width} ${CHART.height}`}
          role="img"
          aria-label={summary}
        >
          {yTicks(s).map((t) => (
            <line key={t.value} className="cf-grid" x1={0} x2={CHART.width} y1={s.y(t.value)} y2={s.y(t.value)} />
          ))}
          {bandPaths(data.days, s).map((d, i) => (
            <path key={i} className="cf-band" d={d} />
          ))}
          <line className="cf-lead" x1={0} x2={CHART.width} y1={s.y(data.leadDays)} y2={s.y(data.leadDays)} />
          <path className="cf-truth" d={truth} />
          <path
            className="cf-median"
            d={linePath(data.days.map((d) => ({ day: d.day, value: d.p50 })), s)}
          />
          {marks.map((m) => (
            <line
              key={m.id}
              className={`cf-mark cf-${m.id}`}
              x1={s.x(m.day)}
              x2={s.x(m.day)}
              y1={0}
              y2={CHART.height}
            />
          ))}
        </svg>
      </div>
      <div className="cf-xaxis" aria-hidden="true">
        {xTicks(data).map((t) => (
          <span key={t.value} style={{ left: `${t.pct}%` }}>
            {t.value}
          </span>
        ))}
      </div>
      <ul className="cf-legend">
        <Key cls="cf-median" label="Middle forecast" />
        <Key cls="cf-band" label="Early case to late case" />
        <Key cls="cf-truth" label="What happened" />
        <Key cls="cf-lead" label={`Lead time, ${data.leadDays} days`} />
        {marks.map((m) => (
          <Key key={m.id} cls={`cf-mark cf-${m.id}`} label={`${m.label} on day ${m.day}`} />
        ))}
      </ul>
    </figure>
  );
}

function Key({ cls, label }: { cls: string; label: string }) {
  return (
    <li>
      <svg viewBox="0 0 28 8" aria-hidden="true">
        {cls === "cf-band" ? (
          <rect className={cls} x={0} y={0} width={28} height={8} />
        ) : (
          <line className={cls} x1={0} y1={4} x2={28} y2={4} />
        )}
      </svg>
      {label}
    </li>
  );
}

import type {
  BringUpState,
  HealthSnapshot,
  PartHealth,
  PartPrognosis,
  Prognosis,
} from "../types";

/**
 * The predictive-failure scenario's sensor charts. Two parts (a fan and a
 * power supply), each drawn twice: with the trend line, and the same days
 * with nobody fitting one. Every number here is read from the trace or from
 * the `prognosis` object the backend sends beside it; this file holds layout
 * only.
 */

const W = 340;
const H = 190;
const M = { l: 48, r: 10, t: 14, b: 28 };
const PW = W - M.l - M.r;
const PH = H - M.t - M.b;

type PartKey = "fan" | "psu";
type Branch = "health" | "counterfactual";

function fmt(v: number | undefined, facts: PartPrognosis): string {
  if (v === undefined) return "no reading";
  return `${v.toLocaleString(undefined, {
    minimumFractionDigits: facts.decimals,
    maximumFractionDigits: facts.decimals,
  })} ${facts.unit}`;
}

const STATUS_WORD: Record<PartHealth["status"], string> = {
  healthy: "healthy",
  alert: "alert raised",
  scheduled: "swap scheduled",
  replaced: "replaced",
  failed: "failed",
  off: "host off",
};

/** One state per day: the last step of each day carries that day's readings. */
function byDay(trace: BringUpState[]): BringUpState[] {
  const out: BringUpState[] = [];
  for (const s of trace) {
    if (s.day === undefined) continue;
    out[s.day] = s;
  }
  return out;
}

function SensorChart({
  part,
  branch,
  facts,
  prognosis,
  days,
  state,
}: {
  part: PartKey;
  branch: Branch;
  facts: PartPrognosis;
  prognosis: Prognosis;
  days: BringUpState[];
  state: BringUpState;
}) {
  const today = state.day ?? 0;
  const span = facts.healthyValue - facts.limitValue;
  const lo = facts.limitValue - 0.18 * span;
  const hi = facts.healthyValue + 0.14 * span;
  const x = (day: number) => M.l + (Math.min(day, prognosis.days) / prognosis.days) * PW;
  const y = (v: number) =>
    M.t + (1 - (Math.min(Math.max(v, lo), hi) - lo) / (hi - lo)) * PH;
  const snap = (s: BringUpState): HealthSnapshot | undefined => s[branch];
  const now = snap(state)?.[part];
  const withTrend = branch === "health";

  const points = days
    .filter((s) => (s.day ?? 0) <= today)
    .map((s) => ({ day: s.day ?? 0, h: snap(s)?.[part] }));

  const trend = withTrend ? now?.trend : undefined;
  const trendPath = trend
    ? trend.map(([d, v], i) => `${i ? "L" : "M"}${x(d).toFixed(1)},${y(v).toFixed(1)}`).join(" ")
    : "";
  const projected = withTrend ? now?.projectedLimitDay : undefined;
  const crossingShown = projected !== undefined && projected <= prognosis.days;

  const marks: { day: number; label: string; kind: string }[] = [];
  if (withTrend) {
    if (facts.alertDay !== undefined && today >= facts.alertDay)
      marks.push({ day: facts.alertDay, label: "alert", kind: "alert" });
    if (facts.swapDay !== undefined && today >= facts.swapDay)
      marks.push({ day: facts.swapDay, label: "swap", kind: "swap" });
  } else {
    if (
      facts.counterfactualFailureDay !== undefined &&
      today >= facts.counterfactualFailureDay
    )
      marks.push({ day: facts.counterfactualFailureDay, label: "fails", kind: "fail" });
  }

  const hostOff = snap(state)?.hostPowered === false;
  const summary = [
    `${facts.label}, ${withTrend ? "with the trend line" : "with no trend line"}.`,
    `Day ${today}: ${fmt(now?.reading, facts)}, ${now ? STATUS_WORD[now.status] : "no data"}.`,
    `Healthy value ${fmt(facts.healthyValue, facts)}, limit ${fmt(facts.limitValue, facts)}.`,
    projected !== undefined
      ? `The fitted line reaches the limit on day ${projected.toFixed(1)}, ${now?.daysToLimit?.toFixed(1)} days from now.`
      : withTrend
        ? "No trend line is fitted today."
        : "",
    ...marks.map((m) =>
      m.kind === "alert"
        ? `Alert raised on day ${m.day}.`
        : m.kind === "swap"
          ? `Part replaced on day ${m.day}.`
          : `Part failed on day ${m.day}.`,
    ),
    hostOff ? "The host has lost power." : "",
  ]
    .filter(Boolean)
    .join(" ");

  const yTicks = [facts.limitValue, facts.healthyValue];
  const xTicks = [0, 10, 20, 30, 40, 50, 60].filter((d) => d <= prognosis.days);

  return (
    <figure className={`pf-chart pf-${branch}`} data-part={part} data-branch={branch}>
      <figcaption>
        <span className="pf-chart-title">
          {withTrend ? "With the trend line" : "No trend line"}
        </span>
        <span className={`pf-chart-reading${now?.status === "failed" || hostOff ? " pf-bad" : ""}`}>
          {hostOff
            ? "host off"
            : now?.status === "failed"
              ? "failed"
              : fmt(now?.reading, facts)}
        </span>
      </figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={summary}>
        <rect className="pf-plot" x={M.l} y={M.t} width={PW} height={PH} />
        {xTicks.map((d) => (
          <g key={d}>
            <line className="pf-grid" x1={x(d)} x2={x(d)} y1={M.t} y2={M.t + PH} />
            <text className="pf-tick" x={x(d)} y={H - 12} textAnchor="middle">
              {d}
            </text>
          </g>
        ))}
        <text className="pf-tick" x={M.l + PW} y={H - 1} textAnchor="end">
          day
        </text>
        {yTicks.map((v) => (
          <text key={v} className="pf-tick" x={M.l - 5} y={y(v) + 3} textAnchor="end">
            {v.toLocaleString(undefined, {
              minimumFractionDigits: facts.decimals,
              maximumFractionDigits: facts.decimals,
            })}
          </text>
        ))}
        <line className="pf-healthy" x1={M.l} x2={M.l + PW} y1={y(facts.healthyValue)} y2={y(facts.healthyValue)} />
        {facts.warningValue !== undefined && (
          <line className="pf-warning" x1={M.l} x2={M.l + PW} y1={y(facts.warningValue)} y2={y(facts.warningValue)} />
        )}
        <line className="pf-limit" x1={M.l} x2={M.l + PW} y1={y(facts.limitValue)} y2={y(facts.limitValue)} />
        <text className="pf-limit-label" x={M.l + 4} y={y(facts.limitValue) + 11}>
          limit
        </text>
        {marks.map((m) => (
          <g key={m.kind} className={`pf-mark pf-mark-${m.kind}`}>
            <line x1={x(m.day)} x2={x(m.day)} y1={M.t} y2={M.t + PH} />
            <text x={x(m.day) - 3} y={M.t + 10} textAnchor="end">
              {m.label} {m.day}
            </text>
          </g>
        ))}
        {trendPath && <path className="pf-trend" d={trendPath} />}
        {crossingShown && projected !== undefined && (
          <g className="pf-crossing">
            <line x1={x(projected)} x2={x(projected)} y1={y(facts.limitValue)} y2={M.t + PH} />
            <circle cx={x(projected)} cy={y(facts.limitValue)} r={3.2} />
          </g>
        )}
        {points.map(({ day, h }) =>
          h?.reading === undefined ? null : h.status === "failed" ? (
            <path
              key={day}
              className="pf-dead"
              d={`M${x(day) - 2.5},${M.t + PH - 6} l5,5 m0,-5 l-5,5`}
            />
          ) : (
            <circle
              key={day}
              className={day === today ? "pf-dot pf-dot-now" : "pf-dot"}
              cx={x(day)}
              cy={y(h.reading)}
              r={day === today ? 3 : 1.8}
            />
          ),
        )}
        <line className="pf-cursor" x1={x(today)} x2={x(today)} y1={M.t} y2={M.t + PH} />
      </svg>
      <p className="mini pf-chart-note">
        {withTrend
          ? projected !== undefined
            ? `Line through the last ${prognosis.windowDays} days reaches the limit on day ${projected.toFixed(1)} (${now?.daysToLimit?.toFixed(1)} days away).`
            : now?.status === "replaced"
              ? "New part. Its readings sit in the noise, so there is no line to fit."
              : "Readings are inside the noise band. No line is fitted."
          : hostOff
            ? "The host lost power. Nothing is read."
            : now?.status === "failed"
              ? `The part stopped on day ${facts.counterfactualFailureDay}. Nobody was warned.`
              : "Same wear, same noise. Nobody fits a line."}
      </p>
    </figure>
  );
}

function PartRow({
  part,
  facts,
  prognosis,
  days,
  state,
}: {
  part: PartKey;
  facts: PartPrognosis;
  prognosis: Prognosis;
  days: BringUpState[];
  state: BringUpState;
}) {
  return (
    <section className="pf-part" aria-label={facts.label}>
      <h3>{facts.label}</h3>
      <div className="pf-pair">
        <SensorChart part={part} branch="health" facts={facts} prognosis={prognosis} days={days} state={state} />
        <SensorChart part={part} branch="counterfactual" facts={facts} prognosis={prognosis} days={days} state={state} />
      </div>
    </section>
  );
}

function cell(h: PartHealth | undefined, facts: PartPrognosis): string {
  if (!h) return "";
  if (h.status === "failed") return "failed";
  if (h.reading === undefined) return "host off";
  return h.reading.toLocaleString(undefined, {
    minimumFractionDigits: facts.decimals,
    maximumFractionDigits: facts.decimals,
  });
}

export function PrognosisPanel({
  trace,
  state,
  prognosis,
}: {
  trace: BringUpState[];
  state: BringUpState | null;
  prognosis: Prognosis | null;
}) {
  if (!state || !prognosis || state.health === undefined) return null;
  const days = byDay(trace);
  const today = state.day ?? 0;
  return (
    <div className="tw-viz pf-panel">
      <h2>Sensor readings and the fitted trend</h2>
      <p className="mini pf-basis">{prognosis.basis}</p>
      <ul className="pf-legend" aria-label="Chart key">
        <li><span className="pf-key pf-key-dot" aria-hidden="true" />daily reading</li>
        <li><span className="pf-key pf-key-trend" aria-hidden="true" />fitted trend, extended to the limit</li>
        <li><span className="pf-key pf-key-limit" aria-hidden="true" />limit</li>
        <li><span className="pf-key pf-key-warning" aria-hidden="true" />warning threshold or healthy value</li>
      </ul>
      <PartRow part="fan" facts={prognosis.fan} prognosis={prognosis} days={days} state={state} />
      <PartRow part="psu" facts={prognosis.psu} prognosis={prognosis} days={days} state={state} />
      <details className="pf-table">
        <summary>Readings as a table, day 0 to day {today}</summary>
        <div className="pf-table-scroll" tabIndex={0} role="region" aria-label="Daily readings table">
          <table>
            <thead>
              <tr>
                <th scope="col">Day</th>
                <th scope="col">Fan rpm, with trend</th>
                <th scope="col">Fan line reaches limit on day</th>
                <th scope="col">Fan rpm, no trend</th>
                <th scope="col">Supply %, with trend</th>
                <th scope="col">Supply line reaches limit on day</th>
                <th scope="col">Supply %, no trend</th>
                <th scope="col">Host, no trend</th>
              </tr>
            </thead>
            <tbody>
              {days
                .filter((s) => (s.day ?? 0) <= today)
                .map((s) => (
                  <tr key={s.day}>
                    <th scope="row">{s.day}</th>
                    <td>{cell(s.health?.fan, prognosis.fan)}</td>
                    <td>{s.health?.fan.projectedLimitDay?.toFixed(1) ?? "none"}</td>
                    <td>{cell(s.counterfactual?.fan, prognosis.fan)}</td>
                    <td>{cell(s.health?.psu, prognosis.psu)}</td>
                    <td>{s.health?.psu.projectedLimitDay?.toFixed(1) ?? "none"}</td>
                    <td>{cell(s.counterfactual?.psu, prognosis.psu)}</td>
                    <td>{s.counterfactual?.hostPowered ? "on" : "off"}</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      </details>
    </div>
  );
}

const PHASE_LABEL: Record<string, string> = {
  baseline: "watching, nothing to act on",
  "fan-alert": "fan alert",
  "fan-window": "fan service window",
  "psu-watch": "watching the power supply",
  "psu-alert": "power supply alert",
  "psu-window": "power supply service window",
  renewed: "both parts renewed",
};

function lead(facts: PartPrognosis, today: number): string {
  if (facts.alertDay === undefined || today < facts.alertDay) return "no alert yet";
  return `${facts.leadDays} days (alert day ${facts.alertDay}, failure day ${facts.counterfactualFailureDay})`;
}

export function PrognosisCounters({
  state,
  prognosis,
  stepIndex,
  stepCount,
}: {
  state: BringUpState;
  prognosis: Prognosis | null;
  stepIndex: number;
  stepCount: number;
}) {
  const h = state.health;
  const c = state.counterfactual;
  if (!h || !c) return null;
  const today = state.day ?? 0;
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <div className="stat">
        <span>phase</span>
        <span>{PHASE_LABEL[state.phase] ?? state.phase}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepIndex + 1} / {stepCount}</span>
      </div>
      <div className="stat">
        <span>day</span>
        <span>{today} of {(prognosis?.days ?? 60) - 1}</span>
      </div>
      {prognosis && (
        <>
          <div className="stat tw-hero">
            <span>days of warning, fan</span>
            <span>{lead(prognosis.fan, today)}</span>
          </div>
          <div className="stat tw-hero">
            <span>days of warning, power supply</span>
            <span>{lead(prognosis.psu, today)}</span>
          </div>
        </>
      )}
      <div className="stat">
        <span>host power</span>
        <span>{h.hostPowered ? "on, workload running" : "off"}</span>
      </div>
      <div className="stat">
        <span>host power, no trend line</span>
        <span className={c.hostPowered ? "" : "stat-bad"}>
          {c.hostPowered ? "on" : "off, supply tripped"}
        </span>
      </div>
      <div className="stat">
        <span>fan</span>
        <span>{STATUS_WORD[h.fan.status]}</span>
      </div>
      <div className="stat">
        <span>fan, no trend line</span>
        <span className={c.fan.status === "failed" ? "stat-bad" : ""}>
          {STATUS_WORD[c.fan.status]}
        </span>
      </div>
      <div className="stat">
        <span>power supply</span>
        <span>{STATUS_WORD[h.psu.status]}</span>
      </div>
      <div className="stat">
        <span>power supply, no trend line</span>
        <span className={c.psu.status === "failed" ? "stat-bad" : ""}>
          {STATUS_WORD[c.psu.status]}
        </span>
      </div>
      <div className="stat">
        <span>supply ripple</span>
        <span>{h.psuRippleMillivolts ?? "none"} mV</span>
      </div>
      <div className="stat">
        <span>supply internal temperature</span>
        <span>{h.psuInternalCelsius ?? "none"} °C</span>
      </div>
      <div className="stat">
        <span>fans turning, duty</span>
        <span>{h.aliveFans} at {h.fanDutyPercent}%</span>
      </div>
      <div className="stat">
        <span>fans turning, duty, no trend line</span>
        <span>{c.aliveFans} at {c.fanDutyPercent}%</span>
      </div>
      <div className="stat">
        <span>fan power</span>
        <span>{h.fanPowerWatts} W</span>
      </div>
      <div className="stat">
        <span>fan power, no trend line</span>
        <span>{c.fanPowerWatts} W</span>
      </div>
      <div className="stat">
        <span>exhaust air</span>
        <span>{h.exhaustCelsius} °C</span>
      </div>
      <div className="stat">
        <span>host load, DC</span>
        <span>{h.hostDcWatts} W</span>
      </div>
      <div className="stat">
        <span>BMC domain draw</span>
        <span>{state.powerWatts} W</span>
      </div>
      {state.logEntry && <div className="mini log-entry">{state.logEntry}</div>}
      <div className="mini" style={{ marginTop: 8 }}>
        The host stays powered on throughout. The wear curves, thresholds,
        noise, load and day numbers are a model built for this lesson, not a
        measurement of your box, and the trend detector is not a documented
        iDRAC feature.
      </div>
    </div>
  );
}

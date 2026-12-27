import type { LinkForecastResponse } from "../types";
import {
  CHART_H,
  CHART_W,
  allGreen,
  berLabel,
  daysLabel,
  dbLabel,
  firstWatch,
  marginPoints,
  rateLabel,
  xDay,
  yMargin,
} from "../forecast";

// The gray link, seen coming (DCI-033): the twenty days before the trace, as
// a drain forecast reads them. Served beside the trace, so no step moves.

function MarginChart({ data }: { data: LinkForecastResponse }) {
  const days = data.days;
  const last = days.length ? days[days.length - 1].day : 0;
  const watch = firstWatch(days);
  const lines = [
    { db: data.watchDb, label: "watch" },
    { db: data.drainDb, label: "drain" },
    { db: data.grayDb, label: "gray" },
  ];
  return (
    <svg
      className="forecast-chart"
      viewBox={`-2 -6 ${CHART_W + 40} ${CHART_H + 22}`}
      role="img"
      aria-label={`The link's estimated margin over ${last} days, falling from ${dbLabel(
        days[0]?.marginDb ?? 0,
      )} to ${dbLabel(days[days.length - 1]?.marginDb ?? 0)}. Dashed lines mark the watch line at ${dbLabel(
        data.watchDb,
      )}, the drain line at ${dbLabel(data.drainDb)} and the trace's gray margin at ${dbLabel(
        data.grayDb,
      )}.${watch ? ` The forecast says watch from day ${watch.day}.` : ""}`}
    >
      {lines.map((l) => (
        <g key={l.label}>
          <line
            x1={0}
            y1={yMargin(l.db)}
            x2={CHART_W}
            y2={yMargin(l.db)}
            stroke="var(--dell-border)"
            strokeDasharray="4 3"
          />
          <text x={CHART_W + 4} y={yMargin(l.db) + 3} fontSize={10} fill="var(--dell-text)">
            {l.label}
          </text>
        </g>
      ))}
      {watch && (
        <line
          className="forecast-watch-mark"
          x1={xDay(watch.day, last)}
          y1={0}
          x2={xDay(watch.day, last)}
          y2={CHART_H}
          stroke="var(--dell-blue)"
          strokeWidth={1.5}
        />
      )}
      <polyline points={marginPoints(days)} fill="none" stroke="var(--dell-text)" strokeWidth={2} />
      <line x1={0} y1={CHART_H} x2={CHART_W} y2={CHART_H} stroke="var(--dell-border)" />
      {[0, Math.round(last / 2), last].map((d) => (
        <text
          key={d}
          x={xDay(d, last)}
          y={CHART_H + 13}
          textAnchor={d === 0 ? "start" : d === last ? "end" : "middle"}
          fontSize={10}
          fill="var(--dell-text)"
        >
          day {d}
        </text>
      ))}
    </svg>
  );
}

export function ForecastPanel({ data }: { data: LinkForecastResponse }) {
  const days = data.days;
  const end = days[days.length - 1];
  const watch = firstWatch(days);
  if (!end) return null;
  return (
    <section className="an-panel forecast-panel">
      <h2>Margin forecast</h2>
      <p className="an-desc">{data.intro}</p>
      <div className="stat">
        <span>margin on the day the story starts</span>
        <span className="forecast-margin">{dbLabel(end.marginDb)}</span>
      </div>
      <div className="stat">
        <span>trend over the last {data.fitDays} days</span>
        <span>{dbLabel(end.slopeDbPerDay)} a day</span>
      </div>
      <div className="stat">
        <span>days left to the drain line</span>
        <span className="forecast-drain">{daysLabel(end.daysToDrain)}</span>
      </div>
      <div className="stat">
        <span>days left to the gray margin</span>
        <span>{daysLabel(end.daysToGray)}</span>
      </div>
      <div className="stat">
        <span>forecast says watch from</span>
        <span className="forecast-first-watch">
          {watch ? `day ${watch.day}, at ${dbLabel(watch.marginDb)}` : "not in this window"}
        </span>
      </div>
      <div className="stat">
        <span>symbols corrected on the port</span>
        <span>
          {rateLabel(days[0].correctedPerSec)} to {rateLabel(end.correctedPerSec)}
        </span>
      </div>
      <div className="stat">
        <span>lost codewords and resent frames</span>
        <span className="forecast-green">{allGreen(days) ? "zero on every day" : "some"}</span>
      </div>
      <MarginChart data={data} />
      <p className="mini">
        Estimated margin by day. The upright line is the first day the forecast says watch.
      </p>

      <h3 className="forecast-lanes-title">Lane classes on an 800 Gb/s port</h3>
      <ul className="forecast-lanes">
        {data.laneClasses.map((r) => (
          <li key={r.id} className={r.inUse ? "forecast-lane-in-use" : undefined}>
            <span className="forecast-lane-label">
              {r.label}
              {r.inUse ? " (in use)" : ""}
            </span>
            <span className="mini">
              {r.lanes} lanes at {r.symbolRateGbd} GBd, threshold BER {berLabel(r.thresholdBer)},{" "}
              {rateLabel(r.correctedPerSec)} corrected at {dbLabel(data.startMarginDb)}. {r.note}
            </span>
          </li>
        ))}
      </ul>
      <p className="mini forecast-note">{data.note}</p>
      <ul className="mini forecast-sources">
        {data.sources.map((s) => (
          <li key={s.url}>
            <a href={s.url} target="_blank" rel="noreferrer">
              {s.label}
            </a>
          </li>
        ))}
      </ul>
    </section>
  );
}

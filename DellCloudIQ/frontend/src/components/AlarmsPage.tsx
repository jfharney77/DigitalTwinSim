import { useEffect, useState } from "react";
import { DEFAULT_ALARMS, fetchAlarms } from "../api";
import { useLevel } from "../level";
import { ALARM_CHART, alarmScales, alarmTicks, envelopePath, seriesPath } from "../alarmChart";
import type { AlarmRequest, AlarmResponse } from "../types";

// What a plain threshold would flag over a fleet (TI-049). Every number is the
// backend's; this page draws it. Deep links: #alarms, #alarms/daily-cycle.

const CYCLES = [
  { value: 0, label: "None" },
  { value: 1.5, label: "1.5 sigma swing" },
  { value: 3, label: "3 sigma swing" },
];

function fromHash(): AlarmRequest {
  return window.location.hash.split("/")[1] === "daily-cycle"
    ? { ...DEFAULT_ALARMS, cycle: 3 }
    : DEFAULT_ALARMS;
}

export function count(v: number): string {
  if (v >= 100) return Math.round(v).toLocaleString("en-US");
  if (v >= 10) return v.toFixed(1);
  if (v >= 0.01) return v.toFixed(2);
  const days = 1 / v;
  if (days < 730) return `one every ${Math.round(days)} days`;
  const years = days / 365;
  if (years < 1e6) return `one every ${Math.round(years).toLocaleString("en-US")} years`;
  return "none in a million years";
}

export function wait(minutes: number): string {
  if (minutes < 1) return "under 1 min";
  if (minutes < 120) return `${Math.round(minutes)} min`;
  const hours = minutes / 60;
  if (hours < 48) return `${hours.toFixed(1)} hours`;
  const days = hours / 24;
  if (days < 730) return `${Math.round(days).toLocaleString("en-US")} days`;
  const years = days / 365;
  return years < 100 ? `${Math.round(years)} years` : "over 100 years";
}

const clock = (slot: number) =>
  `${String(Math.floor(slot / 12)).padStart(2, "0")}:${String((slot % 12) * 5).padStart(2, "0")}`;

export function AlarmsPage() {
  const [request, setRequest] = useState<AlarmRequest>(fromHash);
  // What the controls show while being moved; the numbers follow on release.
  const [draft, setDraft] = useState<AlarmRequest>(fromHash);
  const [data, setData] = useState<AlarmResponse | null>(null);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [follows, setFollows] = useState(false);
  const level = useLevel();

  useEffect(() => {
    const onHash = () => {
      if (!window.location.hash.startsWith("#alarms")) return;
      setRequest(fromHash());
      setDraft(fromHash());
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  useEffect(() => {
    let stale = false;
    setBusy(true);
    fetchAlarms(request)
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
  }, [request, level]);

  const set = (key: keyof AlarmRequest, value: number) =>
    setDraft((d) => ({ ...d, [key]: value }));
  const commit = (patch: Partial<AlarmRequest> = {}) => {
    const next = { ...draft, ...patch };
    setDraft(next);
    if ((Object.keys(next) as (keyof AlarmRequest)[]).some((k) => next[k] !== request[k]))
      setRequest(next);
  };

  const slider = (
    key: "sigma" | "persist" | "rho",
    title: string,
    min: number,
    max: number,
    step: number,
    shown: string,
  ) => (
    <section className="an-panel">
      <h2>{title}</h2>
      <label className="field">
        <span className="cf-alpha">{shown}</span>
        <input
          type="range"
          min={min}
          max={max}
          step={step}
          value={draft[key]}
          aria-label={title}
          onChange={(e) => set(key, Number(e.target.value))}
          onPointerUp={() => commit()}
          onKeyUp={() => commit()}
          onBlur={() => commit()}
        />
      </label>
    </section>
  );

  const number = (
    key: "systems" | "metrics" | "shift" | "spike",
    title: string,
    min: number,
    max: number,
    step: number,
  ) => {
    const clamp = () => {
      const v = draft[key];
      const inside = Number.isFinite(v) && v > 0 ? Math.min(max, Math.max(min, v)) : request[key];
      commit({ [key]: step >= 1 ? Math.round(inside) : Math.round(inside * 10) / 10 });
    };
    return (
      <label className="field">
        {title}
        <input
          type="number"
          min={min}
          max={max}
          step={step}
          value={Number.isFinite(draft[key]) ? draft[key] : ""}
          onChange={(e) => set(key, e.target.value === "" ? NaN : Number(e.target.value))}
          onBlur={clamp}
          onKeyDown={(e) => {
            if (e.key === "Enter") clamp();
          }}
        />
      </label>
    );
  };

  return (
    <>
      <div className="an-hero">
        <h2>{data?.heading ?? "What a plain threshold would flag"}</h2>
        {data && <p>{data.intro}</p>}
      </div>
      <div className="stage">
        {error && <div className="mini an-error">{error}</div>}
        {data && (
          <>
            <div className="an-card al-card" aria-busy={busy}>
              <p className="al-headline">
                {data.samplesPerDay.toLocaleString("en-US")} healthy samples a day. At{" "}
                {data.sigma} sigma, {data.persist} in a row, a plain threshold would
                raise{" "}
                {data.flagsPerDay >= 0.01
                  ? `${count(data.flagsPerDay)} flags a day`
                  : `flags at a rate of ${count(data.flagsPerDay)}`}
                .
              </p>
              <p className="mini">
                That is {count(data.alarmsPerDay)}
                {data.alarmsPerDay >= 0.01 ? " alarms a day" : " for alarms"}, counting an
                unbroken run once. {data.countNote}
              </p>
              <Series data={data} follows={follows} onFollows={setFollows} />
            </div>

            <div className="an-card uc-build al-persist">
              <h3>Asking for more samples in a row</h3>
              <table>
                <thead>
                  <tr>
                    <th>In a row</th>
                    <th>Flags a day</th>
                    <th>Delay, {data.shift} sigma shift</th>
                    <th>Delay, {data.spike} sigma jump</th>
                    <th>One-sample {data.spike} sigma spike caught</th>
                  </tr>
                </thead>
                <tbody>
                  {data.persistRows.map((r) => (
                    <tr key={r.persist} className={r.persist === data.persist ? "al-on" : ""}>
                      <td className="uc-part">{r.persist}</td>
                      <td>{count(r.flagsPerDay)}</td>
                      <td>{wait(r.shiftDelayMinutes)}</td>
                      <td>{wait(r.spikeDelayMinutes)}</td>
                      <td>
                        {r.oneSampleSpikeCaught === null
                          ? "not worked for correlated samples"
                          : `${(r.oneSampleSpikeCaught * 100).toFixed(r.oneSampleSpikeCaught < 0.01 ? 3 : 0)}%`}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="mini">{data.persistNote}</p>
              <p className="mini">{data.delayNote}</p>
            </div>

            <div className="an-card uc-build al-sigma">
              <h3>Widening the band</h3>
              <table>
                <thead>
                  <tr>
                    <th>Band, sigma</th>
                    <th>Flags a day</th>
                    <th>Delay, {data.shift} sigma shift</th>
                  </tr>
                </thead>
                <tbody>
                  {data.sigmaRows.map((r) => (
                    <tr key={r.sigma} className={r.sigma === data.sigma ? "al-on" : ""}>
                      <td className="uc-part">{r.sigma}</td>
                      <td>{count(r.flagsPerDay)}</td>
                      <td>{wait(r.shiftDelayMinutes)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="an-card uc-build al-rho">
              <h3>When one sample resembles the next</h3>
              <table>
                <thead>
                  <tr>
                    <th>rho</th>
                    <th>Flags a day, 1 in a row</th>
                    <th>Flags a day, {data.persist} in a row</th>
                  </tr>
                </thead>
                <tbody>
                  {data.rhoRows.map((r) => (
                    <tr key={r.rho} className={r.rho === data.rho ? "al-on" : ""}>
                      <td className="uc-part">{r.rho}</td>
                      <td>{count(r.flagsPerDaySingle)}</td>
                      <td>{count(r.flagsPerDay)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="mini">{data.rhoNote}</p>
            </div>

            <div className="an-card uc-build al-cycle">
              <h3>A load with a daily cycle</h3>
              {data.cycleCase ? (
                <table>
                  <thead>
                    <tr>
                      <th>Baseline</th>
                      <th>Band half width, sigma</th>
                      <th>Flags a day</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td className="uc-part">Flat, width from the noise</td>
                      <td>{data.sigma}</td>
                      <td>{count(data.cycleCase.flatFlagsPerDay)}</td>
                    </tr>
                    <tr>
                      <td className="uc-part">Flat, width fitted to the whole day</td>
                      <td>{data.cycleCase.fittedHalfWidth.toFixed(1)}</td>
                      <td>{count(data.cycleCase.fittedFlatFlagsPerDay)}</td>
                    </tr>
                    <tr>
                      <td className="uc-part">Follows the cycle</td>
                      <td>{data.sigma}</td>
                      <td>{count(data.cycleCase.seasonalFlagsPerDay)}</td>
                    </tr>
                  </tbody>
                </table>
              ) : (
                <p className="mini">Choose a daily swing to compare a flat baseline with one that follows it.</p>
              )}
              <p className="mini">{data.cycleNote}</p>
            </div>

            <div className="an-card al-about">
              <p className="mini">{data.honesty}</p>
              <p className="mini">{data.dellNote}</p>
              <p className="mini">
                <a href={data.source.url} target="_blank" rel="noreferrer">
                  {data.source.label}
                </a>
              </p>
            </div>
          </>
        )}
      </div>

      <aside className="controls">
        <section className="an-panel">
          <h2>Your fleet (estimates)</h2>
          {number("systems", "Systems", 1, 10000, 1)}
          {number("metrics", "Metrics per system", 1, 200, 1)}
          <p className="mini" role="status">
            {busy ? "Working out the rates" : "One sample every five minutes."}
          </p>
        </section>
        {slider("sigma", "Band half width", 1.5, 6, 0.5, `${draft.sigma} sigma`)}
        {slider("persist", "Samples in a row", 1, 12, 1, `${draft.persist}`)}
        {slider("rho", "Correlation, rho (estimate)", 0, 0.95, 0.05, `${draft.rho}`)}
        <section className="an-panel">
          <h2>Daily cycle</h2>
          <div className="btnrow">
            {CYCLES.map((c) => (
              <button
                key={c.value}
                className={c.value === draft.cycle ? "cf-on" : ""}
                aria-pressed={c.value === draft.cycle}
                onClick={() => commit({ cycle: c.value })}
              >
                {c.label}
              </button>
            ))}
          </div>
        </section>
        <section className="an-panel">
          <h2>Changes to catch (estimates)</h2>
          {number("shift", "Lasting shift, sigma", 0.5, 6, 0.5)}
          {number("spike", "Jump or spike, sigma", 1, 10, 0.5)}
        </section>
      </aside>
    </>
  );
}

function Series({
  data,
  follows,
  onFollows,
}: {
  data: AlarmResponse;
  follows: boolean;
  onFollows: (v: boolean) => void;
}) {
  const centre = data.load.map((v) => (follows ? v : 0));
  const marks = follows ? data.seasonalMarks : data.flatMarks;
  const s = alarmScales(
    data.series,
    centre.flatMap((c) => [c + data.sigma, c - data.sigma]),
  );
  const flagged = new Set(marks.flagged);
  const firstAfterShift = marks.flagged.find((i) => i >= data.shiftSlot);
  const shiftText =
    firstAfterShift === undefined
      ? "The shift that starts at 18:00 was not flagged by midnight."
      : `The first flag after the shift at 18:00 is at ${clock(firstAfterShift)}.`;
  const summary =
    `One day of one metric with its band. ${marks.outside.length} samples outside the band, ` +
    `${marks.flagged.length} flagged. ${shiftText}`;
  return (
    <figure className="cf-figure">
      <figcaption>
        One healthy-then-changed day of one metric (made-up data), in sigma, against its band.
        A one-sample spike lands at 08:00 and a lasting shift starts at 18:00.
      </figcaption>
      {data.cycle > 0 && (
        <nav className="uc-tabs">
          <button className={follows ? "" : "active"} onClick={() => onFollows(false)}>
            Flat baseline
          </button>
          <button className={follows ? "active" : ""} onClick={() => onFollows(true)}>
            Baseline that follows the cycle
          </button>
        </nav>
      )}
      <div className="cf-plot">
        <div className="cf-yaxis" aria-hidden="true">
          {alarmTicks(s).map((t) => (
            <span key={t.value} style={{ top: `${t.pct}%` }}>
              {t.value}
            </span>
          ))}
        </div>
        <svg
          className="al-chart"
          viewBox={`0 0 ${ALARM_CHART.width} ${ALARM_CHART.height}`}
          role="img"
          aria-label={summary}
        >
          {alarmTicks(s).map((t) => (
            <line key={t.value} className="cf-grid" x1={0} x2={ALARM_CHART.width} y1={s.y(t.value)} y2={s.y(t.value)} />
          ))}
          <path className="al-band" d={envelopePath(centre, data.sigma, s)} />
          <line className="al-event" x1={s.x(data.shiftSlot)} x2={s.x(data.shiftSlot)} y1={0} y2={ALARM_CHART.height} />
          <line className="al-event" x1={s.x(data.spikeSlot)} x2={s.x(data.spikeSlot)} y1={0} y2={ALARM_CHART.height} />
          <path className="al-series" d={seriesPath(data.series, s)} />
          {marks.outside.map((i) => (
            <circle
              key={i}
              className={flagged.has(i) ? "al-flag" : "al-out"}
              cx={s.x(i)}
              cy={s.y(data.series[i])}
              r={flagged.has(i) ? 5 : 4}
            />
          ))}
        </svg>
      </div>
      <div className="cf-xaxis" aria-hidden="true">
        {[0, 48, 96, 144, 192, 240].map((i) => (
          <span key={i} style={{ left: `${(i / (data.series.length - 1)) * 100}%` }}>
            {clock(i)}
          </span>
        ))}
      </div>
      <ul className="cf-legend">
        <li><svg viewBox="0 0 28 8" aria-hidden="true"><rect className="al-band" x={0} y={0} width={28} height={8} /></svg>Band</li>
        <li><svg viewBox="0 0 28 8" aria-hidden="true"><circle className="al-out" cx={14} cy={4} r={3.5} /></svg>Outside the band</li>
        <li><svg viewBox="0 0 28 8" aria-hidden="true"><circle className="al-flag" cx={14} cy={4} r={4} /></svg>Flagged</li>
        <li><svg viewBox="0 0 28 8" aria-hidden="true"><line className="al-event" x1={0} y1={4} x2={28} y2={4} /></svg>Spike and shift</li>
      </ul>
      <p className="mini al-marks">
        {marks.outside.length} samples outside the band and {marks.flagged.length} flagged in this
        day. {shiftText}
      </p>
    </figure>
  );
}

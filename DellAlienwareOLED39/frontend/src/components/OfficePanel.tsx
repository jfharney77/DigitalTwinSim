import { useEffect, useState } from "react";
import { fetchOffice } from "../api";
import type { OfficeDay, OfficeResponse } from "../types";

// DCI-259: an office day in a light theme and a dark one. Every result is read
// from GET /api/office. The options match frontend/static.json.
const NITS = [120, 200, 300, 400];
const PAGES = [70, 85, 95];

function fmt(n: number, digits = 0): string {
  return n.toLocaleString("en-US", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

/** A small monitor whose text lines cover the picture's text share. */
function MiniMonitor({ day }: { day: OfficeDay }) {
  const light = day.theme === "light";
  const text = day.patches[1].fraction;
  const rows = 6;
  const h = (54 * text) / rows / 0.8;
  return (
    <svg
      className="office-monitor"
      viewBox="0 0 128 60"
      role="img"
      aria-label={`${day.theme} theme: ${day.patches
        .map((p) => `${Math.round(p.fraction * 100)}% ${p.label}`)
        .join(", ")}`}
    >
      <rect width={128} height={60} rx={2} fill="#39424e" />
      <rect x={3} y={3} width={122} height={54} fill={light ? "#ffffff" : "#0b0d10"} />
      {Array.from({ length: rows }, (_, i) => (
        <rect
          key={i}
          x={15.2}
          y={3 + 9 * i + (9 - h) / 2}
          width={97.6}
          height={h}
          fill={light ? "#3a3f46" : "#f2f4f7"}
        />
      ))}
    </svg>
  );
}

function Bar({ label, value, max, text }: { label: string; value: number; max: number; text: string }) {
  return (
    <div className="office-bar">
      <div className="stat">
        <span>{label}</span>
        <span>{text}</span>
      </div>
      <div className="office-track">
        <div style={{ width: `${(100 * value) / max}%` }} />
      </div>
    </div>
  );
}

function Theme({ day, data }: { day: OfficeDay; data: OfficeResponse }) {
  const { light, dark } = data;
  return (
    <div className={`office-theme office-${day.theme}`}>
      <h3>{day.theme === "light" ? "Light theme" : "Dark theme"}</h3>
      <MiniMonitor day={day} />
      <p className="mini">
        {day.patches
          .map((p) => `${Math.round(p.fraction * 100)}% ${p.label} at ${fmt(p.nits, p.nits % 1 ? 1 : 0)} nits`)
          .join(", ")}
      </p>
      <Bar
        label="panel power"
        value={day.panelWatts}
        max={Math.max(light.panelWatts, dark.panelWatts)}
        text={`${fmt(day.panelWatts, 1)} W`}
      />
      <Bar
        label="wear per day"
        value={day.nitHoursPerDay}
        max={Math.max(light.nitHoursPerDay, dark.nitHoursPerDay)}
        text={`${fmt(day.nitHoursPerDay)} nit-h`}
      />
      <div className="stat">
        <span>wear budget lasts</span>
        <span>{fmt(day.yearsToBudget, 1)} y</span>
      </div>
      <div className="stat">
        <span>limiter ceiling</span>
        <span>{fmt(day.limiterCeilingNits)} nits</span>
      </div>
      <div className="stat">
        <span>brightest area gets</span>
        <span>
          {fmt(day.peakNits)} of {fmt(day.askedNits)} nits
        </span>
      </div>
    </div>
  );
}

export function OfficePanel() {
  const [nits, setNits] = useState(200);
  const [page, setPage] = useState(85);
  const [data, setData] = useState<OfficeResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    fetchOffice(nits, page)
      .then((d) => {
        if (!live) return;
        setData(d);
        setError(null);
      })
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [nits, page]);
  if (error) return <div className="mini office-panel">Office day unavailable: {error}</div>;
  if (!data) return null;
  const lim = data.limitedLight;
  return (
    <section className="office-panel">
      <h2>{data.title}</h2>
      <p>
        The session's own limiter and power model, given {data.hoursPerDay} hours of office work,{" "}
        {data.daysPerYear} days a year. The pictures are assumed, and the watts and wear are
        illustrative.
      </p>
      <div className="office-controls">
        <label>
          Page or text brightness{" "}
          <select value={nits} onChange={(e) => setNits(Number(e.target.value))}>
            {NITS.map((n) => (
              <option key={n} value={n}>
                {n} nits
              </option>
            ))}
          </select>
        </label>
        <label>
          Page or background share{" "}
          <select value={page} onChange={(e) => setPage(Number(e.target.value))}>
            {PAGES.map((p) => (
              <option key={p} value={p}>
                {p}%
              </option>
            ))}
          </select>
        </label>
      </div>
      <div className="office-themes">
        <Theme day={data.light} data={data} />
        <Theme day={data.dark} data={data} />
      </div>
      <p className="office-result">
        The dark theme draws {fmt(data.wattsSaved, 1)} W less, about {fmt(data.kwhSavedPerYear)} kWh
        a year. The light theme spends the wear budget {fmt(data.wearRatio, 1)} times as fast, or{" "}
        {fmt(data.agingRatio, 1)} times on the aging model, where a pixel ages faster than its
        brightness rises.
      </p>
      <p>
        Asked for {fmt(lim.askedNits)} nits, the light page gets {fmt(lim.peakNits)}: a mostly white
        screen meets the brightness limiter.
      </p>
      <p className="mini">{data.assumptions.join(" ")}</p>
    </section>
  );
}

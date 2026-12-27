import type { EconomizerRequest, EconomizerYear, StationId } from "../types";

// Free-cooling hours (DCI-079): a dry cooler, a chiller trim and a year of
// outdoor temperatures. Off by default, so the first paint's request is the
// one a static build has prebaked.

const STATIONS: { id: StationId; name: string }[] = [
  { id: "london", name: "London" },
  { id: "phoenix", name: "Phoenix" },
  { id: "singapore", name: "Singapore" },
  { id: "stockholm", name: "Stockholm" },
  { id: "synthetic", name: "Synthetic (not a city)" },
];

function StepChart({ year }: { year: EconomizerYear }) {
  const W = 100;
  const H = 40;
  const x = (t: number) => 6 + ((t - 10) / 35) * (W - 8);
  const y = (h: number) => H - 4 - (h / year.hours) * (H - 8);
  let d = "";
  year.curve.forEach((p, i) => {
    d += i === 0
      ? `M ${x(p.tReqC)} ${y(p.chillerOffH)}`
      : ` H ${x(p.tReqC)} V ${y(p.chillerOffH)}`;
  });
  const mark = Math.min(Math.max(year.tReqC, 10), 45);
  return (
    <svg className="year-chart" viewBox={`0 0 ${W} ${H}`} role="img"
         aria-label="Chiller-off hours against the facility supply temperature">
      <line x1={6} y1={H - 4} x2={W - 2} y2={H - 4} stroke="#8494aa" strokeWidth={0.2} />
      <line x1={6} y1={4} x2={6} y2={H - 4} stroke="#8494aa" strokeWidth={0.2} />
      <path d={d} fill="none" stroke="#4aa3df" strokeWidth={0.6} />
      <line x1={x(mark)} y1={4} x2={x(mark)} y2={H - 4} stroke="#e0b04a" strokeWidth={0.4} />
      <text x={6} y={3} fontSize={2.2} fill="currentColor">{year.hours.toFixed(0)} h</text>
      <text x={6} y={H - 0.6} fontSize={2.2} fill="currentColor">10 °C</text>
      <text x={W - 2} y={H - 0.6} fontSize={2.2} fill="currentColor" textAnchor="end">45 °C</text>
      <text x={x(mark) + 0.8} y={8} fontSize={2.2} fill="currentColor">{year.tReqC.toFixed(1)} °C</text>
    </svg>
  );
}

export function YearCard({
  request,
  year,
  level,
  onChange,
}: {
  request: EconomizerRequest | null;
  year: EconomizerYear | null | undefined;
  level: number;
  onChange: (r: EconomizerRequest | null) => void;
}) {
  const req = request;
  return (
    <div className="an-panel year-card">
      <h2>The year outside</h2>
      <label className="field ups-check">
        <input
          type="checkbox"
          checked={req !== null}
          onChange={(e) => onChange(e.target.checked ? { station: "london", mode: "setpoint" } : null)}
        />
        Price the facility water over a year
      </label>
      <span className="mini">
        {level <= 2
          ? "Warm facility water can come from a dry cooler (outdoor air and a fan) instead of a chiller. The warmer the water the rack accepts, the more hours of the year the chiller can stay off."
          : "A dry cooler delivers outdoor dry-bulb plus its approach; a chiller trims the rest. Bins of a year's hourly weather turn the facility supply into chiller-off hours and chiller energy."}
      </span>
      {req && (
        <>
          <label className="field cfg-row">
            <span className="cfg-label">Climate</span>
            <select
              value={req.station}
              onChange={(e) => onChange({ ...req, station: e.target.value as StationId })}
            >
              {STATIONS.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
            </select>
          </label>
          <label className="field cfg-row">
            <span className="cfg-label">Water needed</span>
            <select
              value={req.mode}
              onChange={(e) => onChange({ ...req, mode: e.target.value as EconomizerRequest["mode"] })}
            >
              <option value="setpoint">The facility supply set on this page</option>
              <option value="derived">The warmest that still holds the coolant setpoint</option>
            </select>
          </label>
        </>
      )}
      {req && year && (
        <>
          <StepChart year={year} />
          <div className="year-numbers">
            <div><strong>{year.chillerOffH.toFixed(0)} h</strong><span className="mini"> chiller off</span></div>
            <div><strong>{year.chillerMwh.toFixed(1)} MWh</strong><span className="mini"> chiller energy</span></div>
            <div><strong>{year.dewRiskH.toFixed(0)} h</strong><span className="mini"> water below dew point + 2 K</span></div>
          </div>
          <div className="mini">
            {year.stationName}: facility supply {year.tReqC.toFixed(1)} °C, {year.heatKw.toFixed(0)} kW,
            dry-cooler approach {year.approachK.toFixed(1)} K, facility rise {year.riseK.toFixed(1)} K,
            chiller at {(year.etaC * 100).toFixed(0)}% of Carnot (both estimates).
            {" "}{year.trimH.toFixed(0)} h of trim and {year.fullChillerH.toFixed(0)} h on the chiller alone.
          </div>
          <div className="mini year-source">
            Hours: {year.source}. {year.period}.{" "}
            {year.station !== "synthetic" && (
              <a href="https://open-meteo.com/" target="_blank" rel="noreferrer">
                Weather data by Open-Meteo.com
              </a>
            )}
            {" "}A bin model counts hours; it does not say what happens at 14:00
            (no thermal mass, valve transitions, freeze protection or adiabatic assist).
          </div>
        </>
      )}
    </div>
  );
}

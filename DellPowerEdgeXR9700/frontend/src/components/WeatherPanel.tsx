import { useEffect, useState } from "react";
import { fetchWeather } from "../api";
import type {
  Orientation,
  Paint,
  WeatherChoice,
  WeatherResponse,
  Wind,
} from "../types";

export const DEFAULT_WEATHER: WeatherChoice = {
  paint: "gray",
  orientation: "ew",
  wind: "breeze",
};

const PAINTS: { id: Paint; label: string }[] = [
  { id: "white", label: "white" },
  { id: "gray", label: "mid gray" },
  { id: "dark", label: "dark" },
];
const ORIENTATIONS: { id: Orientation; label: string }[] = [
  { id: "ew", label: "broad faces east and west" },
  { id: "ns", label: "broad faces north and south" },
];
const WINDS: { id: Wind; label: string }[] = [
  { id: "calm", label: "still air" },
  { id: "breeze", label: "1 m/s breeze" },
  { id: "windy", label: "3 m/s wind" },
];

const windLabel = (id: Wind) => WINDS.find((w) => w.id === id)?.label ?? id;
const celsius = (c: number) => `${c.toFixed(1)} °C`;

function Slider<T extends string>({
  name,
  options,
  value,
  onChange,
}: {
  name: string;
  options: { id: T; label: string }[];
  value: T;
  onChange: (v: T) => void;
}) {
  const index = options.findIndex((o) => o.id === value);
  return (
    <label className="weather-slider">
      <span>
        {name}: <strong>{options[index]?.label}</strong>
      </span>
      <input
        type="range"
        min={0}
        max={options.length - 1}
        step={1}
        value={index}
        aria-valuetext={options[index]?.label}
        onChange={(e) => onChange(options[Number(e.target.value)].id)}
      />
    </label>
  );
}

// The processor's temperature over the design day, with the model's limit.
function DayChart({ data }: { data: WeatherResponse }) {
  const W = 520;
  const H = 150;
  const left = 40;
  const temps = data.day.map((d) => d.siliconC);
  const lo = Math.floor((Math.min(...temps) - 3) / 10) * 10;
  const hi = Math.ceil((Math.max(...temps, data.limitC) + 3) / 10) * 10;
  const x = (hour: number) => left + (hour / 24) * (W - left - 18);
  const y = (t: number) => 8 + ((hi - t) / (hi - lo)) * (H - 30);
  const line = data.day.map((d) => `${x(d.solarHour)},${y(d.siliconC)}`).join(" ");
  return (
    <svg
      className="weather-day"
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label={`Processor temperature over the design day, peaking at ${celsius(
        data.state.siliconC,
      )} against a ${data.limitC} °C limit`}
    >
      <line
        x1={left}
        x2={W - 18}
        y1={y(data.limitC)}
        y2={y(data.limitC)}
        stroke="#b3261e"
        strokeDasharray="5 4"
      />
      <text x={left + 4} y={y(data.limitC) - 4} fontSize="11" fill="currentColor">
        {data.limitC} °C limit (modeled)
      </text>
      <polyline points={line} fill="none" stroke="#0672cb" strokeWidth="2.5" />
      {[lo, hi].map((t) => (
        <text key={t} x={left - 6} y={y(t) + 4} fontSize="11" textAnchor="end" fill="currentColor">
          {t}°
        </text>
      ))}
      {[0, 6, 12, 18, 24].map((h) => (
        <text key={h} x={x(h)} y={H - 6} fontSize="11" textAnchor="middle" fill="currentColor">
          {h}:00
        </text>
      ))}
    </svg>
  );
}

export function WeatherPanel({
  choice,
  note,
  onChange,
  onResult,
}: {
  choice: WeatherChoice;
  note: string;
  onChange: (c: WeatherChoice) => void;
  onResult: (r: WeatherResponse) => void;
}) {
  const [data, setData] = useState<WeatherResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let stale = false;
    fetchWeather(choice)
      .then((r) => {
        if (stale) return;
        setData(r);
        setError(null);
        onResult(r);
      })
      .catch((e) => !stale && setError(String(e)));
    return () => {
      stale = true;
    };
  }, [choice, onResult]);

  const over = data !== null && data.state.headroomC < 0;
  return (
    <section className="weather-panel" aria-label="Weather what-if">
      <h2>Paint, orientation and wind on the hot afternoon</h2>
      <p className="mini">{note}</p>
      {error && <div className="mini an-error">{error}</div>}
      <div className="weather-sliders">
        <Slider name="Paint" options={PAINTS} value={choice.paint}
          onChange={(paint) => onChange({ ...choice, paint })} />
        <Slider name="Orientation" options={ORIENTATIONS} value={choice.orientation}
          onChange={(orientation) => onChange({ ...choice, orientation })} />
        <Slider name="Wind" options={WINDS} value={choice.wind}
          onChange={(wind) => onChange({ ...choice, wind })} />
      </div>
      {data && (
        <>
          <p className="weather-result" data-over={over}>
            Processor {celsius(data.state.siliconC)},{" "}
            {over
              ? `${Math.abs(data.state.headroomC).toFixed(1)} °C over the limit`
              : `${data.state.headroomC.toFixed(1)} °C of margin`}
            . The shell absorbs {data.state.sunWatts} W of sunlight. Hottest
            design day within the limit: {celsius(data.hottestDayC)} (Dell
            rates the box to {data.ratedMaxC} °C).
          </p>
          <DayChart data={data} />
          <table className="weather-winds">
            <thead>
              <tr>
                <th>Wind</th>
                <th>In sun</th>
                <th>In shade</th>
                <th>Sun costs</th>
                <th>Hottest day</th>
              </tr>
            </thead>
            <tbody>
              {data.winds.map((w) => (
                <tr key={w.wind} aria-current={w.wind === choice.wind}>
                  <th scope="row">{windLabel(w.wind)}</th>
                  <td>{celsius(w.siliconC)}</td>
                  <td>{celsius(w.shadeSiliconC)}</td>
                  <td>{w.sunCostK.toFixed(1)} K</td>
                  <td>{celsius(w.hottestDayC)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mini">
            In shade, losing a 1 m/s breeze costs {data.calmCostK.toFixed(1)} K.
          </p>
        </>
      )}
    </section>
  );
}

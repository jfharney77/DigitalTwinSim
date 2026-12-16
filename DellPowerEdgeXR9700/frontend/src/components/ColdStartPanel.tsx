import { useEffect, useState } from "react";
import { fetchColdStart } from "../api";
import { useLevel } from "../level";
import type { ColdStartChoice, ColdStartResponse } from "../types";

// The slider positions are the ones static.json snapshots for the hosted build.
const LEAKS = [0, 1, 2, 2.5, 3, 3.35, 4];
const AMBIENTS = [-40, -20];
const HEATERS = [80, 120];

const DEFAULT_COLDSTART: ColdStartChoice = { leak: 0, ambient: -40, heater: 120 };

const duration = (s: number) =>
  `${Math.floor(s / 60).toLocaleString()} min ${s % 60} s`;

function Slider({
  name,
  values,
  value,
  format,
  onChange,
}: {
  name: string;
  values: number[];
  value: number;
  format: (v: number) => string;
  onChange: (v: number) => void;
}) {
  return (
    <label className="weather-slider">
      <span>
        {name}: <strong>{format(value)}</strong>
      </span>
      <input
        type="range"
        min={0}
        max={values.length - 1}
        step={1}
        value={values.indexOf(value)}
        aria-valuetext={format(value)}
        onChange={(e) => onChange(values[Number(e.target.value)])}
      />
    </label>
  );
}

// The warmed mass against time, with the start threshold.
function Curve({ data }: { data: ColdStartResponse }) {
  const W = 520;
  const H = 150;
  const left = 40;
  const end = data.curve[data.curve.length - 1].seconds || 1;
  const lo = data.ambientC - 5;
  const hi = data.thresholdC + 8;
  const x = (s: number) => left + (s / end) * (W - left - 18);
  const y = (t: number) => 8 + ((hi - t) / (hi - lo)) * (H - 30);
  const line = data.curve
    .map((p) => `${x(p.seconds)},${y(p.temperatureC)}`)
    .join(" ");
  const last = data.curve[data.curve.length - 1].temperatureC;
  return (
    <svg
      className="weather-day coldstart-curve"
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label={`Warmed parts climb from ${data.ambientC} °C to ${last.toFixed(1)} °C against a ${data.thresholdC} °C start threshold`}
    >
      <line
        x1={left}
        x2={W - 18}
        y1={y(data.thresholdC)}
        y2={y(data.thresholdC)}
        stroke="#b3261e"
        strokeDasharray="5 4"
      />
      <text x={left + 4} y={y(data.thresholdC) - 4} fontSize="11" fill="currentColor">
        {data.thresholdC} °C start threshold (modeled)
      </text>
      <polyline points={line} fill="none" stroke="#0672cb" strokeWidth="2.5" />
      {[data.ambientC, data.thresholdC].map((t) => (
        <text key={t} x={left - 6} y={y(t) + 4} fontSize="11" textAnchor="end" fill="currentColor">
          {t}°
        </text>
      ))}
      {[0, 0.5, 1].map((f) => (
        <text key={f} x={x(end * f)} y={H - 6} fontSize="11"
          textAnchor={f === 1 ? "end" : "middle"} fill="currentColor">
          {Math.round((end * f) / 60)} min
        </text>
      ))}
    </svg>
  );
}

export function ColdStartPanel({ onChange }: { onChange: () => void }) {
  const [choice, setChoice] = useState<ColdStartChoice>(DEFAULT_COLDSTART);
  const [data, setData] = useState<ColdStartResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    let stale = false;
    fetchColdStart(choice)
      .then((r) => {
        if (stale) return;
        setData(r);
        setError(null);
      })
      .catch((e) => !stale && setError(String(e)));
    return () => {
      stale = true;
    };
  }, [choice, level]);

  const change = (c: ColdStartChoice) => {
    setChoice(c);
    onChange();
  };
  const last = data?.curve[data.curve.length - 1];
  return (
    <section className="weather-panel coldstart-panel" aria-label="Cold start what-if">
      <h2>A leak from the warmed parts to the shell</h2>
      {data && <p className="mini">{data.note}</p>}
      {error && <div className="mini an-error">{error}</div>}
      <div className="weather-sliders">
        <Slider name="Leak" values={LEAKS} value={choice.leak}
          format={(v) => `${v} W/K`}
          onChange={(leak) => change({ ...choice, leak })} />
        <Slider name="Start temperature" values={AMBIENTS} value={choice.ambient}
          format={(v) => `${v} °C`}
          onChange={(ambient) => change({ ...choice, ambient })} />
        <Slider name="Heater" values={HEATERS} value={choice.heater}
          format={(v) => `${v} W`}
          onChange={(heater) => change({ ...choice, heater })} />
      </div>
      {data && last && (
        <>
          <p className="weather-result" data-over={data.verdict === "never"}>
            {data.preheatSeconds === null
              ? `Preheat never ends: the parts level off at ${data.settleC?.toFixed(1)} °C`
              : `Preheat takes ${duration(data.preheatSeconds)}`}
            . With no leak it takes {duration(data.losslessSeconds)}. At{" "}
            {data.limitLeakWPerK?.toFixed(2)} W/K or more it never ends
            (estimates).
          </p>
          <p className="mini">{data.verdictText}</p>
          <Curve data={data} />
          <p className="mini">
            {data.verdict === "never" ? "Late in the run" : "At the threshold"},
            heater and standby put in {data.powerWatts} W: {last.leakWatts.toFixed(1)}{" "}
            W leaks to the shell and {(data.powerWatts - last.leakWatts).toFixed(1)}{" "}
            W is still being stored. Since the start,{" "}
            {(last.storedJoules / 1000).toFixed(1)} kJ stored and{" "}
            {(last.leakedJoules / 1000).toFixed(1)} kJ leaked make the{" "}
            {(last.suppliedJoules / 1000).toFixed(1)} kJ supplied.
          </p>
        </>
      )}
    </section>
  );
}

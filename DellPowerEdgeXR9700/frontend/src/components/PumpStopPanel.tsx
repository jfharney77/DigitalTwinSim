// DCI-240: the loop stops under load. Two branches, each at both ends of the
// assumed coolant heat capacity, always drawn as a pair.
import { useEffect, useState } from "react";
import { fetchPumpStop } from "../api";
import { useLevel } from "../level";
import type { PumpStopPhase, PumpStopResponse, PumpStopRun } from "../types";

const DAYS: { phase: PumpStopPhase; label: string }[] = [
  { phase: "hotday", label: "Hottest afternoon" },
  { phase: "evening", label: "Evening, 30 °C" },
  { phase: "load", label: "Mild day, 20 °C" },
];
const ROWS = [0, 10, 30, 60, 120];

function range([a, b]: [number, number]): string {
  return b < 120
    ? `${Math.round(a)} to ${Math.round(b)} seconds`
    : `${Math.round(a)} seconds to ${(b / 60).toFixed(1)} minutes`;
}

const endName = (r: PumpStopRun) =>
  r.coolantJPerK < 1000 ? "only the plate warms" : "all the coolant warms";

function Curves({ data, runs }: { data: PumpStopResponse; runs: PumpStopRun[] }) {
  const W = 520;
  const H = 170;
  const left = 40;
  const right = 18;
  const end = runs[0].points[runs[0].points.length - 1].seconds;
  const temps = runs.flatMap((r) => r.points.map((p) => p.siliconC));
  const lo = Math.floor(Math.min(...temps) / 10) * 10;
  const hi = data.limitC + 6;
  const x = (s: number) => left + (s / end) * (W - left - right);
  const y = (t: number) => 8 + ((hi - t) / (hi - lo)) * (H - 34);
  return (
    <svg
      className="weather-day pumpstop-curve"
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label={`Processor temperature for ${end} seconds after the pump stops, held at or under ${data.limitC} °C`}
    >
      <line x1={left} x2={W - right} y1={y(data.limitC)} y2={y(data.limitC)}
        stroke="#b3261e" strokeDasharray="5 4" />
      <text x={left + 4} y={y(data.limitC) - 4} fontSize="11" fill="currentColor">
        {data.limitC} °C limit (modeled)
      </text>
      {runs.map((r) => (
        <polyline key={r.coolantJPerK} fill="none" stroke="#0672cb" strokeWidth="2.5"
          strokeDasharray={r.coolantJPerK < 1000 ? undefined : "2 4"}
          points={r.points.map((p) => `${x(p.seconds)},${y(p.siliconC)}`).join(" ")} />
      ))}
      {[lo, data.limitC].map((t) => (
        <text key={t} x={left - 6} y={y(t) + 4} fontSize="11" textAnchor="end" fill="currentColor">
          {t}°
        </text>
      ))}
      {[0, 30, 60, 90, 120].map((s) => (
        <text key={s} x={x(s)} y={H - 6} fontSize="11"
          textAnchor={s === end ? "end" : "middle"} fill="currentColor">
          {s} s
        </text>
      ))}
    </svg>
  );
}

function outcome(r: PumpStopRun): string {
  if (r.limitSeconds === null) return "the limit is not reached in two minutes";
  const hit = `the throttle engages at ${Math.round(r.limitSeconds)} s`;
  return r.offSeconds === null
    ? `${hit} and is still holding at two minutes`
    : `${hit} and the box has to switch off at ${Math.round(r.offSeconds)} s`;
}

export function PumpStopPanel({ onPhase }: { onPhase: (phase: string) => void }) {
  const [phase, setPhase] = useState<PumpStopPhase>("hotday");
  const [shed, setShed] = useState(false);
  const [data, setData] = useState<PumpStopResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    let stale = false;
    fetchPumpStop(phase)
      .then((r) => {
        if (stale) return;
        setData(r);
        setError(null);
      })
      .catch((e) => !stale && setError(String(e)));
    return () => {
      stale = true;
    };
  }, [phase, level]);

  const runs = data?.runs.filter((r) => r.shed === shed) ?? [];
  return (
    <section className="weather-panel pumpstop-panel" aria-label="Pump stop what-if">
      <h2>If the pump stops</h2>
      {data && <p className="mini">{data.note}</p>}
      {error && <div className="mini an-error">{error}</div>}
      <div className="weather-sliders">
        <label className="weather-slider">
          <span>Starting from</span>
          <select
            value={phase}
            onChange={(e) => {
              const p = e.target.value as PumpStopPhase;
              setPhase(p);
              onPhase(p);
            }}
          >
            {DAYS.map((d) => (
              <option key={d.phase} value={d.phase}>{d.label}</option>
            ))}
          </select>
        </label>
        <label className="weather-slider">
          <span>Who acts</span>
          <select value={shed ? "shed" : "throttle"}
            onChange={(e) => setShed(e.target.value === "shed")}>
            <option value="throttle">Only the processor's throttle</option>
            <option value="shed">Controller sheds the sectors at 5 s</option>
          </select>
        </label>
      </div>
      {data && runs.length === 2 && (
        <>
          <p className="weather-result">
            With {data.headroomC.toFixed(1)} K of margin and {data.loadWatts} W
            of load, the processor reaches its limit in{" "}
            {range(data.throttleOnlySeconds)}. Cutting the processor to{" "}
            {data.shedToWatts} W the moment the pump stops would make that{" "}
            {range(data.shedAtOnceSeconds)}, with no sectors left on air
            (estimates from assumed heat capacities).
          </p>
          <p className="mini">{data.verdict}</p>
          <Curves data={data} runs={runs} />
          <p className="mini">
            Solid line, {endName(runs[0])}: {outcome(runs[0])}. Dotted line,{" "}
            {endName(runs[1])}: {outcome(runs[1])}.
          </p>
          <div className="pumpstop-scroll">
            <table className="weather-winds pumpstop-table">
              <thead>
                <tr>
                  <th scope="col">After</th>
                  {runs.map((r) => (
                    <th scope="col" key={r.coolantJPerK}>
                      If {endName(r)} ({r.coolantJPerK.toLocaleString("en-US")} J/K)
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {ROWS.map((s) => (
                  <tr key={s}>
                    <td>{s} s</td>
                    {runs.map((r) => {
                      const p = r.points[s];
                      return (
                        <td key={r.coolantJPerK}>
                          {p.switchedOff
                            ? `${p.siliconC.toFixed(1)} °C, switched off`
                            : `${p.siliconC.toFixed(1)} °C, ${p.processorWatts} W, ${p.sectorsOnAir} sectors`}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </section>
  );
}

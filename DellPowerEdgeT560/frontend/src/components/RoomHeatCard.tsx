import { useEffect, useState } from "react";
import { fetchRoomHeat } from "../api";
import {
  PLOT,
  PLOT_H,
  PLOT_W,
  UA_VALUES,
  ceilingC,
  linePoints,
  whenText,
  xAt,
  yAt,
  yTicks,
} from "../heatPlot";
import { useLevel } from "../level";
import type { HeatResponse } from "../types";

// TI-119: with the air conditioning off the office is the heat sink. The day's
// trace scripts its room temperatures; here they come out of GET /api/room.

// A dark panel in both themes, like the other drawings.
const PANEL = "#0d1420";
const GRID = "#1f2935";
const LABEL = "#c9d4e3";
const LABEL_DIM = "#9fb0c8";
const LIMIT = "#f08a7e"; // Dell's 35 °C
const WARM = "#d6c860"; // 28 °C
const COLOURS: Record<string, string> = {
  "quiet-idle": "#6fd0b4",
  "quiet-work": "#8fb4e8",
  "two-quiet": "#c3a6ee",
  gpu: "#f2a65a",
};

export function RoomHeatCard() {
  const [ua, setUa] = useState(50);
  const [data, setData] = useState<HeatResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    let live = true;
    fetchRoomHeat(ua)
      .then((d) => {
        if (live) {
          setData(d);
          setError(null);
        }
      })
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [ua, level]);

  if (error) return <div className="an-card mini an-error">{error}</div>;
  if (!data) return null;

  const top = ceilingC(data.builds);
  const lastHour = data.hours[data.hours.length - 1];
  const idle = data.builds[0];
  const colour = (id: string) => COLOURS[id] ?? LABEL;
  const limits = [
    { t: data.limitC, c: LIMIT, text: `${data.limitC} °C, Dell's continuous limit` },
    { t: data.warmC, c: WARM, text: `${data.warmC} °C, the day's evening` },
  ];

  return (
    <div className="an-card uc-build room-heat">
      <h3>{data.title}</h3>
      <p className="mini">{data.intro}</p>
      <label className="room-heat-slider">
        <span>
          The room sheds <strong className="room-heat-ua">{ua} W</strong> per degree (UA, an
          estimate)
        </span>
        <input
          type="range"
          min={UA_VALUES[0]}
          max={UA_VALUES[UA_VALUES.length - 1]}
          step={10}
          value={ua}
          onChange={(e) => setUa(Number(e.target.value))}
        />
      </label>
      <svg
        className="room-heat-plot"
        viewBox={`0 0 ${PLOT_W} ${PLOT_H}`}
        role="img"
        aria-label={
          `Room temperature over ${lastHour} hours with the air conditioning off, ` +
          `at ${data.ua} W per degree. ` +
          data.builds.map((b) => `${b.name} settles at ${b.steadyC.toFixed(1)} °C.`).join(" ")
        }
      >
        <rect x={0} y={0} width={PLOT_W} height={PLOT_H} rx={3} fill={PANEL} />
        {yTicks(top).map((t) => (
          <g key={t}>
            <line
              x1={PLOT.left}
              x2={PLOT.right}
              y1={yAt(t, top)}
              y2={yAt(t, top)}
              stroke={GRID}
              strokeWidth={0.3}
            />
            <text x={PLOT.left - 2} y={yAt(t, top) + 1} fill={LABEL_DIM} fontSize={2.8} textAnchor="end">
              {t}°
            </text>
          </g>
        ))}
        {[0, 2, 4, 6, 8, 10, 12].map((h) => (
          <text
            key={h}
            x={xAt(h, lastHour)}
            y={PLOT.bottom + 4.5}
            fill={LABEL_DIM}
            fontSize={2.8}
            textAnchor="middle"
          >
            {h} h
          </text>
        ))}
        {limits.map((l) => (
          <line
            key={l.t}
            className="room-heat-limit"
            x1={PLOT.left}
            x2={PLOT.right}
            y1={yAt(l.t, top)}
            y2={yAt(l.t, top)}
            stroke={l.c}
            strokeWidth={0.45}
            strokeDasharray="2 1.4"
          />
        ))}
        {data.builds.map((b) => (
          <polyline
            key={b.id}
            className="room-heat-line"
            points={linePoints(data.hours, b.tempsC, top)}
            fill="none"
            stroke={colour(b.id)}
            strokeWidth={b.id === data.selected ? 1.1 : 0.7}
          />
        ))}
        {idle.hoursToWarm !== null && idle.hoursToWarm <= lastHour && (
          <circle
            className="room-heat-warm"
            cx={xAt(idle.hoursToWarm, lastHour)}
            cy={yAt(data.warmC, top)}
            r={1.4}
            fill={colour(idle.id)}
          />
        )}
        <text x={PLOT.left} y={PLOT_H - 2} fill={LABEL_DIM} fontSize={2.6}>
          hours since the air conditioning stopped · one-node room · illustrative
        </text>
      </svg>
      <p className="mini room-heat-key">
        {data.builds.map((b) => (
          <span key={b.id}>
            <i style={{ background: colour(b.id) }} />
            {b.name}
          </span>
        ))}
        {/* Named here, not on the plot: a curve would run through the words. */}
        {limits.map((l) => (
          <span key={l.t}>
            <i className="dashed" style={{ borderColor: l.c }} />
            {l.text}
          </span>
        ))}
      </p>
      <table>
        <thead>
          <tr>
            <th>Left running</th>
            <th>Heat into the room</th>
            <th>Settles at</th>
            <th>Passes {data.limitC} °C</th>
            <th>UA needed to stay under it</th>
          </tr>
        </thead>
        <tbody>
          {data.builds.map((b) => (
            <tr key={b.id} data-build={b.id}>
              <td>
                {b.name}
                <div className="mini">{b.basis}</div>
              </td>
              <td>{b.watts} W</td>
              <td className="room-heat-settles">{b.steadyC.toFixed(1)} °C</td>
              <td>{whenText(b.hoursToLimit)}</td>
              <td>{b.requiredUa !== null ? `${Math.round(b.requiredUa)} W/K` : "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini room-heat-scripted">
        {data.tracedUa !== null &&
          `The day's ${data.tracedRoomC} °C is scripted. The idle build's own heat would settle ` +
            `the room there if it shed ${Math.round(data.tracedUa)} W per degree. `}
        At {data.ua} W per degree it settles at {idle.steadyC.toFixed(1)} °C
        {idle.hoursToWarm !== null
          ? `, passing ${data.warmC} °C ${whenText(idle.hoursToWarm)}; from there Dell's ` +
            `warm-room idle sound figure is the one to read.`
          : `, so this server alone would not take the room to ${data.warmC} °C.`}
      </p>
      {data.notes.map((n) => (
        <p className="mini" key={n}>
          {n}
        </p>
      ))}
      <p className="mini">
        The air is {data.airVolumeM3} m³, holding {data.airCapacityKjK} kJ per degree; with
        furniture, taken {data.furnitureMultiplier} times over, {data.capacityKjK} kJ. Sources:{" "}
        {data.sources.map((s) => (
          <a key={s.url} href={s.url} target="_blank" rel="noreferrer">
            {s.label}
          </a>
        ))}
        .
      </p>
    </div>
  );
}

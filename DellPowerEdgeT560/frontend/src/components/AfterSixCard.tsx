import { useEffect, useState } from "react";
import { fetchEvening } from "../api";
import {
  EVENING_FLOOR_C,
  bandArea,
  bandEnds,
  buildingShare,
  clockAt,
  eveningLine,
  eveningTop,
  eveningY,
  headline,
  whenClock,
} from "../afterSix";
import { PLOT, PLOT_H, PLOT_W, UA_VALUES, xAt } from "../heatPlot";
import { useLevel } from "../level";
import type { EveningResponse } from "../types";

// DCI-379: the trace scripts 28 °C two hours after the air conditioning
// stops. This card asks GET /api/evening how much of that the server's own
// watts account for, and where its idle sound leaves Dell's category 1.

// A dark panel in both themes, like the other drawings.
const PANEL = "#0d1420";
const GRID = "#1f2935";
const LABEL = "#c9d4e3";
const LABEL_DIM = "#9fb0c8";
const WARM = "#d6c860"; // the trace's 28 °C
const CROSS = "#f08a7e"; // idle sound leaves category 1
const IDLE = "#6fd0b4";
const WORKING = "#8fb4e8";
const CUSTOM = "#c3a6ee";
const COLOURS: Record<string, string> = { idle: IDLE, working: WORKING, custom: CUSTOM };

const kj = (n: number) => n.toLocaleString("en-US");

export function AfterSixCard() {
  const [ua, setUa] = useState(UA_VALUES[0]);
  const [data, setData] = useState<EveningResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    let live = true;
    fetchEvening(ua)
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

  const top = eveningTop(data.cases.map((c) => c.tempsC));
  const lastHour = data.hours[data.hours.length - 1];
  const share = buildingShare(data);
  const [light, heavy] = bandEnds(data.band);
  const shareX = xAt(share.hours, lastHour);
  const ticks: number[] = [];
  for (let t = 25; t <= top; t += 5) ticks.push(t);
  const crossing = data.crossingC;
  const colour = (id: string) => COLOURS[id] ?? LABEL;

  return (
    <div className="an-card uc-build room-heat after-six">
      <h3>{data.title}</h3>
      <p className="mini">{data.intro}</p>
      <p className="after-six-headline">{headline(data)}</p>
      <label className="room-heat-slider">
        <span>
          The room sheds <strong className="after-six-ua">{ua} W</strong> per degree and stores{" "}
          {kj(data.capacityKjK)} kJ per degree (both estimates)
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
        className="room-heat-plot after-six-plot"
        viewBox={`0 0 ${PLOT_W} ${PLOT_H}`}
        role="img"
        aria-label={
          `Room temperature from ${clockAt(0)} to ${clockAt(lastHour)} with the air conditioning off, ` +
          `at ${data.ua} W per degree. ` +
          data.cases
            .map(
              (c) =>
                `${c.name}: ${c.tempAtTraceC.toFixed(1)} °C at ${clockAt(share.hours)}, ` +
                `settling at ${c.steadyC.toFixed(1)} °C.`,
            )
            .join(" ") +
          ` The trace has ${data.warmC} °C at ${clockAt(share.hours)}.` +
          (crossing !== null
            ? ` Idle sound leaves category 1 at ${crossing.toFixed(1)} °C on the twin's line between Dell's two points.`
            : "")
        }
      >
        <rect x={0} y={0} width={PLOT_W} height={PLOT_H} rx={3} fill={PANEL} />
        {ticks.map((t) => (
          <g key={t}>
            <line
              x1={PLOT.left}
              x2={PLOT.right}
              y1={eveningY(t, top)}
              y2={eveningY(t, top)}
              stroke={GRID}
              strokeWidth={0.3}
            />
            <text x={PLOT.left - 2} y={eveningY(t, top) + 1} fill={LABEL_DIM} fontSize={2.8} textAnchor="end">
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
            textAnchor={h === 12 ? "end" : "middle"}
          >
            {clockAt(h)}
          </text>
        ))}
        <polygon
          className="after-six-band"
          points={bandArea(data.hours, data.band, top)}
          fill={IDLE}
          fillOpacity={0.16}
        />
        {crossing !== null && (
          <line
            className="after-six-crossing"
            x1={PLOT.left}
            x2={PLOT.right}
            y1={eveningY(crossing, top)}
            y2={eveningY(crossing, top)}
            stroke={CROSS}
            strokeWidth={0.45}
            strokeDasharray="2 1.4"
          />
        )}
        <line
          x1={PLOT.left}
          x2={PLOT.right}
          y1={eveningY(data.warmC, top)}
          y2={eveningY(data.warmC, top)}
          stroke={WARM}
          strokeWidth={0.45}
          strokeDasharray="2 1.4"
        />
        {data.cases.map((c) => (
          <polyline
            key={c.id}
            className="after-six-line"
            data-case={c.id}
            points={eveningLine(data.hours, c.tempsC, top)}
            fill="none"
            stroke={colour(c.id)}
            strokeWidth={c.id === "idle" ? 1.1 : 0.8}
          />
        ))}
        {/* The gap at the trace's own hour: from the idle server's curve up
            to the temperature the trace scripts. */}
        {share.gapK > 0 && (
          <g className="after-six-share">
            <line
              x1={shareX}
              x2={shareX}
              y1={eveningY(share.serverC, top)}
              y2={eveningY(share.traceC, top)}
              stroke={WARM}
              strokeWidth={0.7}
            />
            <circle cx={shareX} cy={eveningY(share.serverC, top)} r={1.1} fill={IDLE} />
          </g>
        )}
        <circle
          className="after-six-trace"
          cx={shareX}
          cy={eveningY(share.traceC, top)}
          r={1.4}
          fill={WARM}
        />
        <text x={shareX + 2.5} y={eveningY(share.traceC, top) - 2.2} fill={LABEL} fontSize={2.8}>
          the trace: {data.warmC} °C at {clockAt(share.hours)}
        </text>
        <text x={PLOT.left} y={PLOT_H - 2} fill={LABEL_DIM} fontSize={2.6}>
          clock time, air conditioning off at {clockAt(0)} · one-node room · estimates
        </text>
      </svg>
      <p className="mini room-heat-key">
        {data.cases.map((c) => (
          <span key={c.id}>
            <i style={{ background: colour(c.id) }} />
            {c.name}, {c.watts} W
          </span>
        ))}
        <span>
          <i className="after-six-swatch" style={{ background: IDLE }} />
          Idle, if the room stores {kj(light.capacityKjK)} to {kj(heavy.capacityKjK)} kJ per degree
        </span>
        <span>
          <i style={{ background: WARM }} />
          {share.gapK > 0
            ? `The ${share.gapK.toFixed(1)} K the idle server does not explain`
            : "The trace's temperature"}
        </span>
        <span>
          <i className="dashed" style={{ borderColor: WARM }} />
          {data.warmC} °C, the trace's evening and Dell's warm idle figure ({data.warmBels.toFixed(1)}{" "}
          bels)
        </span>
        {crossing !== null && (
          <span>
            <i className="dashed" style={{ borderColor: CROSS }} />
            {crossing.toFixed(1)} °C, idle sound passes category 1's {data.categoryLimitBels.toFixed(1)}{" "}
            bels (the twin's line between Dell's two points)
          </span>
        )}
      </p>
      <table className="after-six-cases">
        <thead>
          <tr>
            <th>After six</th>
            <th>Heat into the room</th>
            <th>At {clockAt(share.hours)}</th>
            <th>Settles at</th>
            <th>Idle sound leaves category 1{crossing !== null ? ` (${crossing.toFixed(1)} °C)` : ""}</th>
            <th>Reaches {data.warmC} °C</th>
          </tr>
        </thead>
        <tbody>
          {data.cases.map((c) => (
            <tr key={c.id} data-case={c.id}>
              <td>
                {c.name}
                <div className="mini">{c.basis}</div>
              </td>
              <td>{c.watts} W</td>
              <td>{c.tempAtTraceC.toFixed(1)} °C</td>
              <td>{c.steadyC.toFixed(1)} °C</td>
              <td className="after-six-crosses">{whenClock(c.hoursToCrossing)}</td>
              <td>{whenClock(c.hoursToWarm)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <table className="after-six-band-table">
        <thead>
          <tr>
            <th>If the room stores</th>
            <th>Time constant</th>
            <th>Idle: leaves category 1</th>
            <th>Idle: reaches {data.warmC} °C</th>
            <th>Job running: leaves category 1</th>
            <th>Job running: reaches {data.warmC} °C</th>
            <th>
              Building&apos;s share of {data.warmC} °C by {clockAt(share.hours)}
            </th>
          </tr>
        </thead>
        <tbody>
          {data.band.map((b) => (
            <tr key={b.capacityKjK} data-capacity={b.capacityKjK}>
              <td>
                {kj(b.capacityKjK)} kJ per degree
                {b.central && <div className="mini">the curves drawn above</div>}
              </td>
              <td>{b.timeConstantHours.toFixed(1)} h</td>
              <td>{whenClock(b.idleHoursToCrossing)}</td>
              <td>{whenClock(b.idleHoursToWarm)}</td>
              <td>{whenClock(b.workingHoursToCrossing)}</td>
              <td>{whenClock(b.workingHoursToWarm)}</td>
              <td className="after-six-building">
                {b.buildingShareW > 0
                  ? `${Math.round(b.buildingShareW)} W of ${Math.round(b.heatForTraceW)} W`
                  : "none needed"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {data.notes.map((n) => (
        <p className="mini" key={n}>
          {n}
        </p>
      ))}
      <p className="mini">
        The room is the {data.airVolumeM3} m³ office of the cards above; its air alone holds{" "}
        {data.airCapacityKjK} kJ per degree. The chart starts at {EVENING_FLOOR_C} °C. Sources:{" "}
        {data.sources.map((s, i) => (
          <span key={s.url}>
            {i > 0 && "; "}
            <a href={s.url} target="_blank" rel="noreferrer">
              {s.label}
            </a>
          </span>
        ))}
        .
      </p>
    </div>
  );
}

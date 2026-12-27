import { useEffect, useState } from "react";
import { fetchRideThrough } from "../api";
import {
  ON_UPS, axis, duration, gaugeText, linePath, lowerFirst, onUpsName, shownLines, withRoom, yOf,
} from "../rideThrough";
import type { OnUps, RideThroughResponse, RoomSettings, Scenario, SimEvent } from "../types";

// When the cooling stops (DCI-283): the room's air under each choice of
// what is on the UPS, drawn on one axis with the ASHRAE lines, the time to
// each line, the servers' own response and the range the room's estimates
// give. Numbers come from POST /api/ridethrough; this component only draws
// them and edits the room settings on the scenario's environment.

const W = 300;
const H = 120;
const COLOR: Record<OnUps, string> = {
  none: "#c8281e",
  fans: "#7a7a7a",
  "fans-and-pumps": "#2596be",
};
const RESTARTS: (number | null)[] = [180, 300, 600, 900, null];
const LOOPS = [0.1, 0.12, 0.25, 0.5, 1.0];

export function RideThroughPanel({
  scenario,
  level,
  cursor,
  playing,
  onRoom,
  onPlay,
}: {
  scenario: Scenario;
  level: number;
  cursor: number;
  // The simulator is playing the room's air as its inlet.
  playing: boolean;
  onRoom: (room: RoomSettings) => void;
  onPlay: (events: SimEvent[] | null) => void;
}) {
  const [data, setData] = useState<RideThroughResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const plain = level <= 2;

  useEffect(() => {
    let live = true;
    const id = window.setTimeout(() => {
      fetchRideThrough(scenario)
        .then((r) => {
          if (!live) return;
          setData(r);
          setError(null);
        })
        .catch((e) => live && setError(String(e)));
    }, 250);
    return () => {
      live = false;
      clearTimeout(id);
    };
  }, [scenario, level]);

  if (error) return <div className="mini an-error">Room model unavailable: {error}</div>;
  if (!data) return <div className="mini ride-through-panel">Working out the room under each choice…</div>;

  const room = data.settings;
  const [lo, hi] = axis(data.variants, data.supplyC);
  const lines = shownLines(data.lines, hi);
  const n = data.variants[0]?.airC.length ?? 1;
  const xOf = (t: number) => (n > 1 ? (Math.min(t, n - 1) / (n - 1)) * W : 0);
  const cx = xOf(cursor);
  const stopX = xOf(data.stopAtS);
  const backX = data.restartAtS == null ? W : xOf(data.restartAtS);
  const chosen = data.variants.find((v) => v.onUps === room.onUps) ?? data.variants[0];
  const set = (change: Partial<RoomSettings>) => onRoom(withRoom(room, change));
  const restartText = data.restartAtS == null
    ? "does not restart"
    : `back after ${duration(room.restartAfterS)}`;
  const summary =
    `Room air against time for ${data.variants.length} choices of what is on the UPS, ` +
    `${lo} to ${hi} °C. Cooling stops at ${data.stopAtS} s and ${restartText}. ` +
    data.variants
      .map((v) => `${onUpsName(v.onUps, false)}: peak ${v.peakAirC.toFixed(1)} °C`)
      .join("; ") + ".";

  return (
    <div className="mini ride-through-panel">
      <h3>{plain ? "The room when the cooling stops" : "Room ride-through"}</h3>
      <div className="ride-through-row">
        {data.rowServers} servers × {data.serverHeatW.toFixed(0)} W ={" "}
        {(data.rowHeatW / 1000).toFixed(1)} kW into {room.volumeM3} m³ of air
        {plain ? ". The room's sizes are guesses." : " (room figures are estimates)."}
      </div>
      <svg
        className="ride-through-chart"
        viewBox={`0 0 ${W} ${H}`}
        width="100%"
        role="img"
        aria-label={summary}
      >
        <rect
          className="ride-through-outage"
          x={stopX} y={0} width={Math.max(0, backX - stopX)} height={H}
          fill="currentColor" fillOpacity={0.07}
        />
        <rect x={0} y={0} width={W} height={H} fill="none" stroke="currentColor" strokeOpacity={0.2} />
        {lines.map((l) => {
          const y = yOf(l.tempC, lo, hi, H);
          return (
            <g key={l.id} className="ride-through-line" data-line={l.id}>
              <line x1={0} x2={W} y1={y} y2={y} stroke="currentColor" strokeOpacity={0.45} strokeDasharray="3 3" />
              <text x={W - 3} y={y - 2} textAnchor="end" fontSize={9} fill="currentColor">
                {l.tempC.toFixed(0)} °C
              </text>
            </g>
          );
        })}
        {data.variants.map((v) => (
          <path
            key={v.onUps}
            className={`ride-through-air ride-through-${v.onUps}`}
            d={linePath(v.airC, W, H, lo, hi)}
            fill="none"
            stroke={COLOR[v.onUps]}
            strokeWidth={v.onUps === room.onUps ? 2 : 1.2}
          />
        ))}
        <line x1={cx} x2={cx} y1={0} y2={H} stroke="currentColor" strokeOpacity={0.4} />
      </svg>
      <div className="ride-through-axis">
        room air {lo}–{hi} °C · 0 to {n - 1} s · shaded: cooling stopped
      </div>
      <div className="ride-through-gauge" data-on-ups={chosen.onUps}>
        {gaugeText(chosen, data.lines, cursor, data.stopAtS, plain)}
      </div>
      <table className="ride-through-variants">
        <thead>
          <tr>
            <th>{plain ? "on the battery" : "on the UPS"}</th>
            <th>27 °C</th>
            <th>35 °C</th>
            <th>peak</th>
            <th>{plain ? "servers" : "row"}</th>
          </tr>
        </thead>
        <tbody>
          {data.variants.map((v) => {
            const at = (id: string) => v.crossings.find((c) => c.line === id)?.afterS;
            const off = v.server.shutdownAfterS;
            return (
              <tr key={v.onUps} data-on-ups={v.onUps} data-selected={v.onUps === room.onUps}>
                <td>
                  <span className="ride-through-swatch" style={{ background: COLOR[v.onUps] }} />
                  {onUpsName(v.onUps, plain)}
                </td>
                <td>{duration(at("recommended"))}</td>
                <td>{duration(at("a2"))}</td>
                <td className="ride-through-peak">{v.peakAirC.toFixed(1)} °C</td>
                <td>
                  {off != null
                    ? `power off at ${duration(off)}`
                    : v.server.throttleAfterS != null
                      ? `throttle at ${duration(v.server.throttleAfterS)}`
                      : `fans to ${v.server.peakFanRpmPct.toFixed(0)}%`}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <div className="ride-through-controls">
        <label>
          {plain ? "Kept running on the battery" : "On the UPS"}
          <select
            className="ride-through-ups"
            value={room.onUps}
            onChange={(e) => set({ onUps: e.target.value as OnUps })}
          >
            {ON_UPS.map((v) => (
              <option key={v} value={v}>{onUpsName(v, plain)}</option>
            ))}
          </select>
        </label>
        <label>
          {plain ? "Cooling comes back after" : "Restart after"}
          <select
            className="ride-through-restart"
            value={room.restartAfterS ?? "never"}
            onChange={(e) =>
              set({ restartAfterS: e.target.value === "never" ? null : +e.target.value })
            }
          >
            {RESTARTS.map((r) => (
              <option key={r ?? "never"} value={r ?? "never"}>
                {r == null ? "never" : `${r / 60} min`}
              </option>
            ))}
          </select>
        </label>
        <label>
          {plain ? "Cold water in the pipes" : "Loop water"}
          <select
            className="ride-through-loop"
            value={room.loopWaterM3}
            onChange={(e) => set({ loopWaterM3: +e.target.value })}
          >
            {(LOOPS.includes(room.loopWaterM3) ? LOOPS : [...LOOPS, room.loopWaterM3]).map((m) => (
              <option key={m} value={m}>{m} m³</option>
            ))}
          </select>
        </label>
        <label>
          {plain ? "Walls and floor" : "Envelope"}
          <select
            className="ride-through-envelope"
            value={room.envelope}
            onChange={(e) => set({ envelope: e.target.value as RoomSettings["envelope"] })}
          >
            <option value="concrete">150 mm concrete</option>
            <option value="gypsum">plasterboard</option>
            <option value="fixed">never warms (optimistic)</option>
            <option value="none">takes no heat</option>
          </select>
        </label>
      </div>
      <div className="ride-through-range">
        {data.baseS == null
          ? plain
            ? `With this choice and no restart, the air would stay under 35 °C for at least eight hours.`
            : `Unbroken, ${lowerFirst(onUpsName(room.onUps, false))}: 35 °C not reached in 8 h.`
          : plain
            ? `If the cooling never came back, this choice reaches 35 °C in ${duration(data.baseS)}. Halving or doubling any one guess about the room moves that between ${duration(data.shortestS)} and ${data.longestS == null ? "never" : duration(data.longestS)}.`
            : `Unbroken time to 35 °C, ${lowerFirst(onUpsName(room.onUps, false))}: ${duration(data.baseS)}; ${duration(data.shortestS)} to ${data.longestS == null ? "never" : duration(data.longestS)} with any one estimate halved or doubled.`}
      </div>
      <div className="ride-through-min-loop">
        {data.minLoopM3 == null
          ? plain
            ? "With no restart there is no smallest amount of water to name."
            : "No restart set: no minimum loop."
          : plain
            ? `To keep the air under 27 °C through this restart with fans and pumps on the battery, the pipes need at least ${data.minLoopM3.toFixed(2)} m³ of cold water.`
            : `Smallest loop that holds 27 °C through this restart with fans and pumps on the UPS: ${data.minLoopM3.toFixed(2)} m³.`}
      </div>
      <div className="ride-through-play">
        {playing ? (
          <button className="ride-through-stop" onClick={() => onPlay(null)}>
            {plain ? "Hold the server's inlet at the supply again" : "Stop playing the room's air"}
          </button>
        ) : (
          <button
            className="ride-through-start"
            onClick={() =>
              onPlay(data.coupledScenario.events.filter((e) => e.action === "set-inlet"))
            }
          >
            {plain
              ? "Feed this room's air into the server above"
              : "Play the room's air as the inlet"}
          </button>
        )}
      </div>
      <details className="ride-through-estimates">
        <summary>{plain ? "The guesses behind this room" : "Room estimates and sensitivity"}</summary>
        <table>
          <thead>
            <tr><th>one estimate moved</th><th>35 °C at</th><th></th></tr>
          </thead>
          <tbody>
            {data.sensitivity.map((r) => (
              <tr key={r.id} data-estimate={r.id}>
                <td>{r.label}</td>
                <td>{r.low}: {duration(r.lowS)}</td>
                <td>{r.high}: {duration(r.highS)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div>
          Air {data.room.airKjPerK} kJ/K, metal {data.room.metalKjPerK} kJ/K, coil water{" "}
          {data.room.coilKjPerK} kJ/K at {data.room.coilWaterC.toFixed(0)} °C, loop water{" "}
          {data.room.loopKjPerK} kJ/K at {data.room.loopWaterC.toFixed(0)} °C, surfaces{" "}
          {data.room.envelopeWPerK} W/K. All estimates.
        </div>
      </details>
      <div>{data.note}</div>
    </div>
  );
}

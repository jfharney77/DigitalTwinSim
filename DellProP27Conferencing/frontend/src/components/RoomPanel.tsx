import { useEffect, useState } from "react";
import { fetchRoom } from "../api";
import { useLevel } from "../level";
import type { RoomResponse } from "../types";

// The room against the echo canceller's filter (DCI-255). Every number comes
// from GET /api/room; this file only places them on the chart.
const W = 320;
const H = 190;
const LEFT = 34;
const RIGHT = 312;
const TOP = 12;
const BOTTOM = 154;
const SPAN_MS = 1000; // one time axis for every room, so the slopes compare
const FLOOR_DB = 60;

const x = (ms: number) => LEFT + (ms / SPAN_MS) * (RIGHT - LEFT);
const y = (db: number) => TOP + (db / FLOOR_DB) * (BOTTOM - TOP);

export function RoomPanel() {
  const level = useLevel();
  const [data, setData] = useState<RoomResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [roomId, setRoomId] = useState("bare");
  const [tailMs, setTailMs] = useState<number | null>(null);

  useEffect(() => {
    let current = true;
    fetchRoom()
      .then((r) => current && setData(r))
      .catch((e) => current && setError(String(e)));
    return () => {
      current = false;
    };
  }, [level]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;
  const room = data.rooms.find((r) => r.id === roomId) ?? data.rooms[0];
  const tail =
    room.tails.find((t) => t.tailMs === (tailMs ?? data.defaultTailMs)) ??
    room.tails[0];
  const left = tail.residualEchoDb;
  const t60Ms = room.sabineSeconds * 1000;
  const summary =
    left > 0
      ? `The echo is ${tail.decayDb.toFixed(1)} dB down when the filter ends, so ${left.toFixed(1)} dB of the ${data.targetDb} dB target is left to suppression.`
      : `The echo is ${tail.decayDb.toFixed(1)} dB down when the filter ends, past the ${data.targetDb} dB target, so none of the target is left to suppression.`;

  return (
    <section className="an-panel room-panel">
      <h2>The room's echo</h2>
      <p className="mini">{data.intro}</p>
      <div className="btnrow" role="group" aria-label="Room">
        {data.rooms.map((r) => (
          <button
            key={r.id}
            className={r.id === room.id ? "primary" : ""}
            aria-pressed={r.id === room.id}
            onClick={() => setRoomId(r.id)}
          >
            {r.label}
          </button>
        ))}
      </div>
      <div className="btnrow" role="group" aria-label="Filter length">
        {room.tails.map((t) => (
          <button
            key={t.tailMs}
            className={t.tailMs === tail.tailMs ? "primary" : ""}
            aria-pressed={t.tailMs === tail.tailMs}
            onClick={() => setTailMs(t.tailMs)}
          >
            {t.tailMs} ms filter
          </button>
        ))}
      </div>
      <svg
        className="room-chart"
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`${room.label}: the echo falls 60 dB in ${room.sabineSeconds.toFixed(2)} s. ${summary}`}
      >
        <path className="room-axis" d={`M${LEFT} ${TOP}V${BOTTOM}H${RIGHT}`} />
        {[0, 30, 60].map((db) => (
          <text key={db} x={LEFT - 5} y={y(db) + 4} textAnchor="end">
            {db === 0 ? "0" : `−${db}`}
          </text>
        ))}
        {[0, 500, 1000].map((ms) => (
          <text
            key={ms}
            x={x(ms)}
            y={BOTTOM + 14}
            textAnchor={ms === 0 ? "start" : ms === SPAN_MS ? "end" : "middle"}
          >
            {ms}
          </text>
        ))}
        <text x={(LEFT + RIGHT) / 2} y={H - 5} textAnchor="middle">
          ms after the sound stops (level in dB)
        </text>
        <line
          className="room-target"
          x1={LEFT}
          x2={RIGHT}
          y1={y(data.targetDb)}
          y2={y(data.targetDb)}
        />
        <text x={RIGHT} y={y(data.targetDb) - 5} textAnchor="end">
          {data.targetDb} dB target
        </text>
        {left > 0 && (
          <path
            className="room-left"
            d={`M${x(tail.tailMs)} ${y(tail.decayDb)}L${x(room.tailForTargetMs)} ${y(data.targetDb)}H${x(tail.tailMs)}Z`}
          />
        )}
        <line
          className="room-decay"
          x1={x(0)}
          y1={y(0)}
          x2={x(t60Ms)}
          y2={y(FLOOR_DB)}
        />
        <line
          className="room-tail"
          x1={x(tail.tailMs)}
          x2={x(tail.tailMs)}
          y1={TOP}
          y2={BOTTOM}
        />
        <text x={x(tail.tailMs) + 5} y={TOP + 9}>
          filter ends
        </text>
        <text x={RIGHT} y={TOP + 30} textAnchor="end">
          {left > 0 ? "shaded: left to suppression" : "target met by the filter"}
        </text>
      </svg>
      <p className="mini room-summary">{summary}</p>
      <table className="contract-table">
        <thead>
          <tr>
            <th>Room</th>
            <th>60 dB fall</th>
            <th>Filter for {data.targetDb} dB</th>
          </tr>
        </thead>
        <tbody>
          {data.rooms.map((r) => (
            <tr key={r.id}>
              <td>
                {r.label}
                <span className="contract-terms">
                  {r.lengthM} x {r.widthM} x {r.heightM} m, absorption{" "}
                  {r.alpha.toFixed(2)} (estimate)
                </span>
              </td>
              <td>{r.sabineSeconds.toFixed(2)} s</td>
              <td>
                {Math.round(r.tailForTargetMs)} ms
                <span className="contract-terms">
                  {r.tapsForTarget.toLocaleString("en-US")} taps at{" "}
                  {data.sampleRateHz / 1000} kHz
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">{data.caveat}</p>
    </section>
  );
}

import { useEffect, useState } from "react";
import { fetchRooms } from "../api";
import {
  DECAY_MAX_MS,
  PLAN_PAD,
  PX_PER_M,
  countInside,
  dbToY,
  decayLine,
  describePlan,
  fmtDb,
  msToX,
  planSize,
  seatsOnPlan,
  toPx,
} from "../roomPlan";
import type { MeetingState, RoomsResponse } from "../types";

// The room in plan, to scale: the table, the puck, four talkers, a dashed
// ring at Dell's pickup range and a solid ring at the room's critical
// distance (the twin's estimate). Underneath, the room's echo decay with the
// assumed canceller filters marked. All numbers come from GET /api/rooms;
// when the room shown is the one the meeting is in, the puck follows the
// trace.

// Diagram colours, on the same dark panel the block map uses in both themes.
const PANEL = "#0d1420";
const WALL = "#8494aa";
const TABLE = "#1a2636";
const INK = "#c7d2e0";
const DIM = "#8494aa";
const RANGE = "#6fb7c9";

const STRIP_W = 420;
const STRIP_H = 96;

export function RoomView({ level, state }: { level: number; state: MeetingState | null }) {
  const [data, setData] = useState<RoomsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [roomId, setRoomId] = useState<string | null>(null);

  useEffect(() => {
    fetchRooms()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);

  if (error) return <section className="an-card room-panel mini an-error">{error}</section>;
  if (!data) return null;

  const id = roomId ?? data.defaultRoom;
  const room = data.rooms.find((r) => r.id === id) ?? data.rooms[0];
  const follows = state !== null && state.roomId === room.id;
  const puck = follows ? { x: state.puckX, y: state.puckY } : { x: room.puckX, y: room.puckY };
  const seats = seatsOnPlan(room, puck, room.seats, data.pickupRangeM);
  const counts = countInside(seats);
  const size = planSize(room);
  const [tx, ty, tw, th] = room.table;
  const line = decayLine(room.t60S, STRIP_W, STRIP_H);
  const tailX = msToX(data.aecTailMs, STRIP_W);
  const longX = msToX(data.aecTailLongMs, STRIP_W);
  const targetY = dbToY(-data.suppressionTargetDb, STRIP_H);
  const clip = `room-clip-${room.id}`;

  return (
    <section className="an-card room-panel" id="rooms">
      <h2>{data.title}</h2>
      <p className="room-text">{data.intro}</p>
      <div className="btnrow room-picker" role="group" aria-label="Room">
        {data.rooms.map((r) => (
          <button
            key={r.id}
            className={r.id === room.id ? "active" : ""}
            aria-pressed={r.id === room.id}
            onClick={() => setRoomId(r.id)}
          >
            {r.name}
          </button>
        ))}
      </div>

      <div className="room-plan-wrap">
        <svg
          className="room-plan"
          viewBox={`0 0 ${size.width} ${size.height}`}
          style={{ maxWidth: size.width }}
          role="img"
          aria-label={describePlan(room.name, room, seats, data.pickupRangeM)}
        >
          <defs>
            <clipPath id={clip}>
              <rect x={PLAN_PAD} y={PLAN_PAD} width={room.lengthM * PX_PER_M} height={room.widthM * PX_PER_M} />
            </clipPath>
          </defs>
          <rect x={0} y={0} width={size.width} height={size.height} rx={8} fill={PANEL} />
          <rect
            className="room-walls"
            x={PLAN_PAD}
            y={PLAN_PAD}
            width={room.lengthM * PX_PER_M}
            height={room.widthM * PX_PER_M}
            fill="none"
            stroke={WALL}
            strokeWidth={3}
          />
          <rect
            x={toPx(tx)}
            y={toPx(ty)}
            width={tw * PX_PER_M}
            height={th * PX_PER_M}
            rx={10}
            fill={TABLE}
            stroke="#34465e"
          />
          <g clipPath={`url(#${clip})`}>
            <circle
              className="ring-pickup"
              cx={toPx(puck.x)}
              cy={toPx(puck.y)}
              r={data.pickupRangeM * PX_PER_M}
              fill="none"
              stroke={RANGE}
              strokeWidth={1.5}
              strokeDasharray="7 5"
            />
            <circle
              className="ring-critical"
              cx={toPx(puck.x)}
              cy={toPx(puck.y)}
              r={room.criticalDistanceM * PX_PER_M}
              fill="var(--accent)"
              fillOpacity={0.16}
              stroke="var(--accent)"
              strokeWidth={1.5}
            />
          </g>
          <circle className="room-puck" cx={toPx(puck.x)} cy={toPx(puck.y)} r={7} fill={INK} />
          {seats.map((s) => (
            <g key={s.id} className={s.insideCriticalDistance ? "room-seat seat-direct" : "room-seat"}>
              <circle
                cx={s.px}
                cy={s.py}
                r={9}
                fill={s.insideCriticalDistance ? "var(--accent)" : PANEL}
                stroke={s.insideCriticalDistance ? "var(--accent)" : INK}
                strokeWidth={1.5}
              />
              <text x={s.px} y={s.py + 3.5} textAnchor="middle" fontSize={10} fill={s.insideCriticalDistance ? PANEL : INK}>
                {s.label}
              </text>
              <text x={s.labelX} y={s.labelY} textAnchor={s.anchor} fontSize={11} fill={INK}>
                {s.distanceM.toFixed(2)} m · {fmtDb(s.drrDb)}
              </text>
            </g>
          ))}
        </svg>
        <div className="room-key mini">
          <span>
            {room.lengthM} × {room.widthM} m, reverberation time {room.t60S} s (estimate), drawn to scale
          </span>
          <span className="key-pickup">dashed ring: Dell's {data.pickupRangeM} m pickup range</span>
          <span className="key-critical">
            filled ring: critical distance, {room.criticalDistanceM.toFixed(2)} m (the twin's estimate)
          </span>
          <span>beside each seat: distance, and direct sound against the room's echo</span>
        </div>
      </div>

      <div className="room-result">
        <div className="stat">
          <span>seats inside Dell's pickup range</span>
          <span>
            {counts.inRange} of {seats.length}
          </span>
        </div>
        <div className="stat">
          <span>seats inside the critical distance (estimate)</span>
          <span className="hero">
            {counts.insideCritical} of {seats.length}
          </span>
        </div>
        <div className="stat">
          <span>direct against echo at {data.pickupRangeM} m (estimate)</span>
          <span>{fmtDb(room.drrAtPickupRangeDb)}</span>
        </div>
        <div className="stat">
          <span>puck position</span>
          <span>{follows ? "follows the meeting above" : "near one end of the table"}</span>
        </div>
      </div>

      <h2 className="room-second">The room's echo, and what a canceller could reach</h2>
      <svg
        className="room-decay"
        viewBox={`-34 -10 ${STRIP_W + 44} ${STRIP_H + 34}`}
        style={{ maxWidth: STRIP_W + 44 }}
        role="img"
        aria-label={`Echo decay in this room: 60 decibels in ${room.t60S} seconds. With an assumed ${data.aecTailMs} millisecond filter the echo outside it is ${fmtDb(room.residualEchoDb)}; with ${data.aecTailLongMs} milliseconds, ${fmtDb(room.residualEchoLongDb)}.`}
      >
        <rect x={0} y={0} width={STRIP_W} height={STRIP_H} fill={PANEL} />
        <rect className="decay-tail" x={0} y={0} width={tailX} height={STRIP_H} fill="var(--accent)" fillOpacity={0.22} />
        <line x1={longX} x2={longX} y1={0} y2={STRIP_H} stroke={DIM} strokeDasharray="3 3" />
        <line x1={0} x2={STRIP_W} y1={targetY} y2={targetY} stroke={DIM} strokeDasharray="2 4" />
        <line className="decay-line" x1={line.x1} y1={line.y1} x2={line.x2} y2={line.y2} stroke={INK} strokeWidth={2} />
        <circle cx={tailX} cy={dbToY(room.residualEchoDb, STRIP_H)} r={3.5} fill="var(--accent)" />
        <circle cx={longX} cy={dbToY(room.residualEchoLongDb, STRIP_H)} r={3.5} fill={INK} />
        <text className="decay-axis" x={-6} y={4} textAnchor="end" fontSize={10}>0 dB</text>
        <text className="decay-axis" x={-6} y={targetY + 3} textAnchor="end" fontSize={10}>−{data.suppressionTargetDb}</text>
        <text className="decay-axis" x={-6} y={STRIP_H} textAnchor="end" fontSize={10}>−60</text>
        <text className="decay-axis" x={tailX} y={STRIP_H + 14} textAnchor="middle" fontSize={10}>{data.aecTailMs} ms</text>
        <text className="decay-axis" x={longX} y={STRIP_H + 14} textAnchor="middle" fontSize={10}>{data.aecTailLongMs} ms</text>
        <text className="decay-axis" x={STRIP_W} y={STRIP_H + 14} textAnchor="end" fontSize={10}>{DECAY_MAX_MS} ms</text>
      </svg>
      <div className="room-result">
        <div className="stat">
          <span>echo outside a {data.aecTailMs} ms filter (assumed length)</span>
          <span>{fmtDb(room.residualEchoDb)}</span>
        </div>
        <div className="stat">
          <span>echo outside a {data.aecTailLongMs} ms filter (assumed length)</span>
          <span>{fmtDb(room.residualEchoLongDb)}</span>
        </div>
        <div className="stat">
          <span>suppression hold after each interruption (estimate)</span>
          <span>
            {room.suppressionHoldMs.toFixed(0)} ms, or {room.suppressionHoldLongMs.toFixed(0)} ms with the longer filter
          </span>
        </div>
      </div>
      <p className="mini">
        The shaded band is the stretch of echo an assumed {data.aecTailMs} ms filter spans. Dell lists echo
        cancellation and publishes no filter length. The dotted level is the {data.suppressionTargetDb} dB the
        twin assumes the echo must fall before suppression lets go.
      </p>

      <h2 className="room-second">The three rooms side by side</h2>
      <div className="line-scroll">
        <table className="host-table rooms-table">
          <thead>
            <tr>
              <th>Room (estimate)</th>
              <th>T60</th>
              <th>Critical distance</th>
              <th>Direct against echo at {data.pickupRangeM} m</th>
              <th>Echo outside {data.aecTailMs} / {data.aecTailLongMs} ms</th>
              <th>Seats inside range / critical distance</th>
            </tr>
          </thead>
          <tbody>
            {data.rooms.map((r) => (
              <tr key={r.id} className={r.id === room.id ? "host-heard" : undefined}>
                <td>{r.name}</td>
                <td>{r.t60S} s</td>
                <td>
                  {r.criticalDistanceM.toFixed(2)} m
                  <span className="host-terms">handbook shortcut {r.criticalDistanceSabineM.toFixed(2)} m</span>
                </td>
                <td>{fmtDb(r.drrAtPickupRangeDb)}</td>
                <td>
                  {fmtDb(r.residualEchoDb)} / {fmtDb(r.residualEchoLongDb)}
                </td>
                <td>
                  {r.seatsInsidePickupRange} of {r.seats.length} / {r.seatsInsideCriticalDistance} of {r.seats.length}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mini">{data.note}</p>

      <h2 className="room-second">Every assumption behind these figures</h2>
      <table className="host-table estimates-table">
        <thead>
          <tr>
            <th>The twin's estimate</th>
            <th>Value</th>
          </tr>
        </thead>
        <tbody>
          {data.estimates.map((e) => (
            <tr key={e.id}>
              <td>
                {e.label}
                <span className="host-terms">{e.note}</span>
              </td>
              <td>{e.value}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

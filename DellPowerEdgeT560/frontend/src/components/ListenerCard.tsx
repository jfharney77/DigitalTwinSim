import { useEffect, useId, useState } from "react";
import { fetchListener } from "../api";
import {
  DISTANCES,
  PLAN_H,
  PLAN_W,
  ROOMS,
  ROOM_LABEL,
  SCALE,
  TOWER_COUNTS,
  TOWER_SIZE_M,
  comparison,
  distanceLabel,
  planGeom,
  readout,
  signed,
} from "../roomPlan";
import type { ListenerResponse, RoomId } from "../types";

// DCI-120: the office day as heard from a chair. The trace above carries
// Dell's sound power, which belongs to the machine. This card carries it
// through distance and a room to sound pressure at a chair. Every level comes
// from GET /api/listener; the drawing only places it.

// The diagram is a dark panel in both themes, like the tower's (house style).
const PANEL = "#0d1420";
const PANEL_EDGE = "#1f2935";
const WALL = "#7f93b8";
const LABEL = "#c9d4e3";
const LABEL_DIM = "#9fb0c8";
const DIRECT = "#d6c860"; // sound straight from the tower
const HANDED_BACK = "#4fa08a"; // sound the room hands back
const CHAIR = "#f2f5fa";

function Choice<T extends string | number>({
  label,
  values,
  value,
  text,
  onChange,
}: {
  label: string;
  values: readonly T[];
  value: T;
  text: (v: T) => string;
  onChange: (v: T) => void;
}) {
  return (
    <div className="heard-choice" role="group" aria-label={label}>
      <span className="heard-choice-label">{label}</span>
      {values.map((v) => (
        <button
          key={String(v)}
          className={v === value ? "primary" : ""}
          aria-pressed={v === value}
          onClick={() => onChange(v)}
        >
          {text(v)}
        </button>
      ))}
    </div>
  );
}

export function ListenerCard({ stepIndex }: { stepIndex: number }) {
  const [distance, setDistance] = useState<(typeof DISTANCES)[number]>("1");
  const [room, setRoom] = useState<RoomId>("hard");
  const [towers, setTowers] = useState<number>(1);
  const [data, setData] = useState<ListenerResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const glowId = useId();
  const clipId = useId();

  useEffect(() => {
    let live = true;
    fetchListener(distance, room, towers)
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
  }, [distance, room, towers]);

  if (error) return <div className="an-card mini an-error">{error}</div>;
  if (!data) return null;

  const step = data.steps[stepIndex] ?? null;
  const g = planGeom(data.room, data.listener.distanceM);
  const r = readout(step, data.room);
  const rows = comparison(data, step);
  const columns = Array.from(new Set(data.check.map((c) => c.column)));
  const states = Array.from(new Set(data.check.map((c) => c.state)));
  const misfits = data.check.filter((c) => !c.fits).length;
  const tw = TOWER_SIZE_M.w * SCALE;
  const td = TOWER_SIZE_M.d * SCALE;
  const chairLabelLeft = g.chair.x > PLAN_W - 22;

  return (
    <div className="an-card uc-build heard-card">
      <h3>What it sounds like where you sit</h3>
      <p className="mini">
        The figures above are sound power: what the tower radiates in total,
        wherever it stands. What a person hears is sound pressure at their
        chair, and that depends on how far away the chair is and on how much
        of the sound the room hands back. Move the chair or change the room.
        The room is illustrative, and so is how absorbent it is.
      </p>
      <div className="heard-controls">
        <Choice
          label="Chair"
          values={DISTANCES}
          value={distance}
          text={distanceLabel}
          onChange={setDistance}
        />
        <Choice
          label="Room"
          values={ROOMS}
          value={room}
          text={(v) => ROOM_LABEL[v]}
          onChange={setRoom}
        />
        <Choice
          label="Towers"
          values={TOWER_COUNTS}
          value={towers}
          text={(v) => (v === 1 ? "One" : "Two")}
          onChange={setTowers}
        />
      </div>
      <div className="heard-body">
        <svg
          className="room-plan"
          viewBox={`0 0 ${PLAN_W} ${PLAN_H}`}
          role="img"
          aria-label={
            `Floor plan, seen from above: ${towers === 1 ? "a tower" : "two towers"} and a chair ` +
            `${distance} m away, ${data.room.name.toLowerCase()}. ${r.verdict}`
          }
        >
          <defs>
            <radialGradient
              id={glowId}
              gradientUnits="userSpaceOnUse"
              cx={g.tower.x}
              cy={g.tower.y}
              r={3 * SCALE}
            >
              <stop offset="0" stopColor={DIRECT} stopOpacity={0.5} />
              <stop offset="0.25" stopColor={DIRECT} stopOpacity={0.2} />
              <stop offset="1" stopColor={DIRECT} stopOpacity={0} />
            </radialGradient>
            <clipPath id={clipId}>
              {g.room ? (
                <rect x={g.room.x} y={g.room.y} width={g.room.w} height={g.room.h} />
              ) : (
                <rect x={0} y={0} width={PLAN_W} height={PLAN_H} />
              )}
            </clipPath>
          </defs>
          <rect
            x={0}
            y={0}
            width={PLAN_W}
            height={PLAN_H}
            rx={3}
            fill={PANEL}
            stroke={PANEL_EDGE}
            strokeWidth={0.6}
          />
          {g.room && (
            <rect
              className="room-handed-back"
              x={g.room.x}
              y={g.room.y}
              width={g.room.w}
              height={g.room.h}
              fill={HANDED_BACK}
              fillOpacity={step?.reverberantDba != null ? g.roomTint : 0}
            />
          )}
          <g clipPath={`url(#${clipId})`} pointerEvents="none">
            {r.hasFigure && (
              <circle cx={g.tower.x} cy={g.tower.y} r={3 * SCALE} fill={`url(#${glowId})`} />
            )}
            {g.rings.map((ring) => (
              <circle
                key={ring.metres}
                cx={g.tower.x}
                cy={g.tower.y}
                r={ring.r}
                fill="none"
                stroke={LABEL_DIM}
                strokeOpacity={0.3}
                strokeWidth={0.25}
              />
            ))}
            {g.critical && (
              <circle
                className="room-critical"
                cx={g.tower.x}
                cy={g.tower.y}
                r={g.critical.r}
                fill="none"
                stroke={LABEL}
                strokeWidth={0.45}
                strokeDasharray="1.6 1.2"
              />
            )}
          </g>
          {g.room && (
            <rect
              x={g.room.x}
              y={g.room.y}
              width={g.room.w}
              height={g.room.h}
              fill="none"
              stroke={WALL}
              strokeWidth={0.7}
            />
          )}
          {g.rings.map((ring) => (
            <text
              key={ring.metres}
              x={ring.lx}
              y={ring.ly}
              fill={LABEL_DIM}
              fontSize={2.8}
              textAnchor="middle"
              stroke={PANEL}
              strokeWidth={1.2}
              paintOrder="stroke"
            >
              {ring.metres} m
            </text>
          ))}
          <line
            x1={g.tower.x}
            y1={g.tower.y}
            x2={g.chair.x}
            y2={g.chair.y}
            stroke={CHAIR}
            strokeOpacity={0.55}
            strokeWidth={0.3}
          />
          {Array.from({ length: towers }, (_, i) => (
            <rect
              key={i}
              x={g.tower.x - tw / 2}
              y={g.tower.y - td / 2 + (i - (towers - 1) / 2) * (td + 1.5)}
              width={tw}
              height={td}
              fill={DIRECT}
              stroke={PANEL}
              strokeWidth={0.3}
            />
          ))}
          <text
            x={g.tower.x}
            y={g.tower.y + td * (towers === 1 ? 0.5 : 1.1) + 5}
            fill={LABEL}
            fontSize={3}
            textAnchor="middle"
            stroke={PANEL}
            strokeWidth={1.2}
            paintOrder="stroke"
          >
            {towers === 1 ? "tower" : "two towers"}
          </text>
          <circle
            className="room-chair"
            cx={g.chair.x}
            cy={g.chair.y}
            r={2}
            fill={CHAIR}
            stroke={PANEL}
            strokeWidth={0.5}
          />
          <text
            x={chairLabelLeft ? g.chair.x + 2 : g.chair.x}
            y={g.chair.y - 4.5}
            fill={LABEL}
            fontSize={3}
            textAnchor={chairLabelLeft ? "end" : "middle"}
            stroke={PANEL}
            strokeWidth={1.2}
            paintOrder="stroke"
          >
            chair, {distance} m
          </text>
          {g.critical ? (
            <text
              x={g.room ? g.room.x + g.room.w - 2 : PLAN_W - 4}
              y={(g.room ? g.room.y : 4) + 5}
              fill={LABEL}
              fontSize={2.8}
              textAnchor="end"
              stroke={PANEL}
              strokeWidth={1.2}
              paintOrder="stroke"
            >
              dashed circle: direct sound equals the room&apos;s, {g.critical.metres.toFixed(2)} m
            </text>
          ) : (
            <text x={PLAN_W - 4} y={9} fill={LABEL} fontSize={2.8} textAnchor="end">
              no walls: only the floor reflects
            </text>
          )}
          <text x={4} y={PLAN_H - 2.5} fill={LABEL_DIM} fontSize={2.6}>
            {g.room
              ? "seen from above · 5 x 4 m office, 2.7 m high · illustrative"
              : "seen from above · open floor · rings every metre"}
          </text>
        </svg>
        <div className="heard-readout">
          <div className="stat">
            <span>at the chair</span>
            <span className="heard-total">{r.total}</span>
          </div>
          <div className="stat">
            <span>straight from the tower</span>
            <span>{r.direct}</span>
          </div>
          <div className="stat">
            <span>handed back by the room</span>
            <span>{r.room}</span>
          </div>
          <div className="stat">
            <span>Dell&apos;s bystander figure, this step</span>
            <span>{r.dell}</span>
          </div>
          <div className="stat">
            <span>Dell&apos;s sound power, this step</span>
            <span>{r.power}</span>
          </div>
          <p className="mini heard-verdict">{r.verdict}</p>
          <p className="mini">
            The yellow glow is sound straight from the tower, which fades
            with distance. The green tint is sound the room hands back, taken
            to be the same everywhere. In this room, moving the chair from
            1 m to 3 m takes off {data.stepBackGainDb.toFixed(1)} dB.
            Treating the room takes off {data.treatmentGainDb.toFixed(1)} dB
            at {distance} m. A second tower adds{" "}
            {data.secondTowerDb.toFixed(1)} dB anywhere.
          </p>
        </div>
      </div>
      <table className="heard-table">
        <thead>
          <tr>
            <th>This step, heard from</th>
            {data.rooms[0].offsets.map((o) => (
              <th key={o.distanceM}>{o.distanceM} m</th>
            ))}
            <th>Direct equals the room&apos;s at</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(({ room: rm, cells }) => (
            <tr key={rm.id}>
              <td>
                {rm.name}
                {rm.absorption !== null ? ` (absorption ${rm.absorption.toFixed(2)})` : ""}
              </td>
              {cells.map((c, i) => (
                <td key={i}>{c}</td>
              ))}
              <td>
                {rm.criticalDistanceM !== null ? `${rm.criticalDistanceM.toFixed(2)} m` : "nowhere"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">
        {step?.soundAtListenerDba != null
          ? "Levels are sound pressure in dB(A), to the decibel, for the sound power Dell gives this step."
          : "Dell gives no sound power for this step, so the table shows each room's sound pressure relative to sound power."}{" "}
        {data.rooms
          .filter((rm) => rm.id !== "free")
          .map((rm) => `${rm.name}: ${rm.basis}`)
          .join(" ")}
      </p>
      <h3>Dell&apos;s own two numbers, checked against each other</h3>
      <p className="mini">
        Dell prints a sound power and a bystander sound pressure for every
        column of its table. With no room, sound pressure 1 m from a machine
        on a hard floor is its sound power less 8 dB. Each cell shows that
        formula&apos;s result, then Dell&apos;s printed figure. {data.check.length - misfits} of{" "}
        {data.check.length} agree within {data.checkToleranceDb} dB; the{" "}
        {misfits} that do not are marked with the gap. Those are Dell&apos;s
        printed figures, confirmed against the guide. The guide gives no
        reason for the gaps and this twin does not guess one.
      </p>
      <table className="heard-table heard-check">
        <thead>
          <tr>
            <th>Dell column</th>
            {states.map((s) => (
              <th key={s}>{s}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {columns.map((col) => (
            <tr key={col}>
              <td>{col}</td>
              {states.map((s) => {
                const c = data.check.find((x) => x.column === col && x.state === s);
                if (!c) return <td key={s}>—</td>;
                return (
                  <td key={s}>
                    {Math.round(c.freeFieldDba)} · {c.dellDba} dB(A)
                    {c.fits ? "" : ` (Dell ${signed(c.differenceDb)})`}
                  </td>
                );
              })}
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
        Sources:{" "}
        {data.sources.map((s, i) => (
          <span key={s.url}>
            {i > 0 ? "; " : ""}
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

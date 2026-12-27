import { useEffect, useId, useState } from "react";
import { MapFrame, useAccessibleMap } from "@twinsim/twin-ui";
import { fetchOrderable } from "../api";
import { buildHash } from "../buildHash";
import { DEFAULT_ROOM, roomFromHash, roomHash, type Room } from "../roomHash";
import type { OrderableCell, OrderableResponse } from "../types";

// The grid's own units. A cell is one drive configuration at one TDP.
const LABEL_W = 290;
const CELL_W = 92;
const CELL_H = 40;
const HEAD_H = 30;

const metres = (m: number) => `${m.toLocaleString("en-US")} m`;

// What a cell says on its face, and in full to a screen reader.
function cellText(c: OrderableCell): { face: string; full: string } {
  if (!c.supported) return { face: "not supported", full: "not supported (marked * in Dell's table)" };
  if (c.lit) {
    const margin = `+${(c.marginC ?? 0).toFixed(1)} °C`;
    return { face: margin, full: `within Dell's limit, ${margin} to spare on the ${c.limitClass} line` };
  }
  if (c.litUpToM === null) return { face: "too warm", full: "too warm a room at any altitude" };
  return { face: `> ${metres(c.litUpToM)}`, full: `dropped out above ${metres(c.litUpToM)}` };
}

function Grid({ data }: { data: OrderableResponse }) {
  const uid = useId().replace(/:/g, "");
  const width = LABEL_W + data.tdps.length * CELL_W;
  const height = HEAD_H + data.rows.length * CELL_H;
  const place = data.cells.map((c, i) => ({
    cell: c,
    id: `${c.config}@${c.tdpWatts}`,
    x: LABEL_W + (i % data.tdps.length) * CELL_W,
    y: HEAD_H + Math.floor(i / data.tdps.length) * CELL_H,
  }));
  const map = useAccessibleMap({
    name: "Builds within Dell's ambient limit",
    regions: place.map((p) => ({
      id: p.id,
      label: `${p.cell.configLabel} at ${p.cell.tdpWatts} W: ${cellText(p.cell).full}`,
      x: p.x,
      y: p.y,
      w: CELL_W,
      h: CELL_H,
    })),
  });
  const open = (c: OrderableCell) => {
    window.location.hash = buildHash({
      config: c.config,
      tdp: String(c.tdpWatts),
      altitudeM: String(data.altitudeM),
    });
  };
  return (
    <div className="room-grid-scroll">
      <MapFrame map={map}>
        <svg {...map.svgProps} className="tw-map room-grid" viewBox={`0 0 ${width} ${height}`}>
          <defs>
            <pattern id={`${uid}-warm`} width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
              <line className="room-hatch" x1="0" y1="0" x2="0" y2="7" />
            </pattern>
            <pattern id={`${uid}-no`} width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
              <path className="room-hatch" d="M0 0V7M0 0H7" />
            </pattern>
          </defs>
          <rect className="room-ground" width={width} height={height} />
          {data.tdps.map((t, i) => (
            <text key={t} className="room-head" x={LABEL_W + i * CELL_W + CELL_W / 2} y={20} textAnchor="middle">
              {t} W
            </text>
          ))}
          {data.rows.map((r, i) => (
            <text key={r.id} className="room-head" x={0} y={HEAD_H + i * CELL_H + CELL_H / 2 + 5}>
              {r.label}
            </text>
          ))}
          {place.map((p) => {
            const state = !p.cell.supported ? "no" : p.cell.lit ? "lit" : "warm";
            return (
              <g key={p.id} {...map.region(p.id)} className={`room-cell room-cell-${state}`} onClick={() => open(p.cell)}>
                <rect className="room-box" x={p.x + 2} y={p.y + 2} width={CELL_W - 4} height={CELL_H - 4} rx={3} />
                {state !== "lit" && (
                  <rect x={p.x + 2} y={p.y + 2} width={CELL_W - 4} height={CELL_H - 4} rx={3} fill={`url(#${uid}-${state})`} />
                )}
                <text x={p.x + CELL_W / 2} y={p.y + CELL_H / 2 + 5} textAnchor="middle">
                  {cellText(p.cell).face}
                </text>
              </g>
            );
          })}
        </svg>
      </MapFrame>
    </div>
  );
}

export function RoomPage({ level }: { level: number }) {
  const [room, setRoom] = useState<Room>(() => roomFromHash() ?? DEFAULT_ROOM);
  const [data, setData] = useState<OrderableResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let stale = false;
    fetchOrderable(room)
      .then((d) => {
        if (stale) return;
        setError(null);
        setData(d);
      })
      .catch((e) => !stale && setError(String(e)));
    return () => {
      stale = true;
    };
  }, [room, level]);

  useEffect(() => {
    const onHash = () => {
      const named = roomFromHash();
      if (named) setRoom(named);
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  const pick = (next: Room) => {
    setRoom(next);
    window.history.replaceState(null, "", `#${roomHash(next)}`);
  };

  return (
    <div className="room-page">
      <section className="an-card">
        {error && <div className="mini an-error">{error}</div>}
        <h2 className="room-title">{data?.title ?? ""}</h2>
        <p className="room-prose">{data?.intro}</p>
        <div className="room-sliders">
          <label className="field">
            <span>Warmest the room gets: <strong>{room.room} °C</strong></span>
            <input
              type="range"
              aria-label="Room temperature in degrees Celsius"
              min={15}
              max={46}
              step={1}
              value={room.room}
              onChange={(e) => pick({ ...room, room: Number(e.target.value) })}
            />
          </label>
          <label className="field">
            <span>Site altitude: <strong>{metres(room.altitude)}</strong></span>
            <input
              type="range"
              aria-label="Site altitude in metres"
              min={0}
              max={3048}
              step={1}
              value={room.altitude}
              onChange={(e) => pick({ ...room, altitude: Number(e.target.value) })}
            />
          </label>
        </div>
        {data && (
          <>
            <p className="room-count" role="status">
              <strong>
                {data.count} of {data.total}
              </strong>{" "}
              builds are within Dell&apos;s ambient limit at {data.roomC} °C and {metres(data.altitudeM)}.
            </p>
            <Grid data={data} />
            <p className="room-prose">{data.howToRead}</p>
            <p className="mini">{data.reading}</p>
            <p className="mini">
              {data.sourceNote}{" "}
              <a href={data.sourceUrl} target="_blank" rel="noreferrer">
                Installation and Service Manual, thermal restrictions
              </a>
            </p>
          </>
        )}
      </section>
    </div>
  );
}

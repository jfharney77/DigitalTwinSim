import { useEffect, useState } from "react";
import { fetchRadio } from "../api";
import {
  distanceAt,
  dropoutsPerMin,
  findCase,
  marginAt,
  metres,
  rateText,
  stripWindow,
} from "../radioPlan";
import type { RadioResponse } from "../types";

const CALL_MS = 40;
const MUSIC_MS = 200;
const WINDOW_S = 2;
const FAR_M = 100;

// Both drawings share one frame, in SVG units.
const W = 720;
const LEFT = 46;
const RIGHT = 12;
const INNER = W - LEFT - RIGHT;
const LABEL_W = 225; // room for "music needs 15.0 dB: clean to 12 m"

export function RadioPage({ level }: { level: number }) {
  const [data, setData] = useState<RadioResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [motion, setMotion] = useState("turning");
  const [bufferMs, setBufferMs] = useState(CALL_MS);
  const [looks, setLooks] = useState(1);
  const [distance, setDistance] = useState(10);
  const [body, setBody] = useState(10);

  useEffect(() => {
    fetchRadio()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;

  const move = data.motions.find((m) => m.id === motion)!;
  const chosen = findCase(data, motion, bufferMs, looks);
  const margin = marginAt(data, distance, body);
  const rate = dropoutsPerMin(data, chosen, margin);
  const range = distanceAt(data, chosen.neededDb, body);

  return (
    <>
      <div className="stage radio-page">
        <section className="an-card radio-card">
          <h2>{data.title}</h2>
          <p className="radio-text">{data.intro}</p>
          <div className="radio-choice">
            <span>Movement</span>
            <div className="btnrow">
              {data.motions.map((m) => (
                <button
                  key={m.id}
                  className={m.id === motion ? "primary" : ""}
                  aria-pressed={m.id === motion}
                  onClick={() => setMotion(m.id)}
                >
                  {m.label}
                </button>
              ))}
            </div>
          </div>
          <div className="radio-choice">
            <span>Audio held</span>
            <div className="btnrow">
              {data.buffers.map((b) => (
                <button
                  key={b.ms}
                  className={b.ms === bufferMs ? "primary" : ""}
                  aria-pressed={b.ms === bufferMs}
                  title={b.basis}
                  onClick={() => setBufferMs(b.ms)}
                >
                  {b.label}
                </button>
              ))}
            </div>
          </div>
          <div className="radio-choice">
            <span>Channel hopping</span>
            <div className="btnrow">
              {data.looks.map((n) => (
                <button
                  key={n}
                  className={n === looks ? "primary" : ""}
                  aria-pressed={n === looks}
                  onClick={() => setLooks(n)}
                >
                  {n === 1 ? "No help, one channel" : `${n} separate channels`}
                </button>
              ))}
            </div>
          </div>
          <label className="battery-slider">
            <span>Distance {distance} m</span>
            <input
              type="range"
              min={1}
              max={60}
              step={1}
              value={distance}
              onChange={(e) => setDistance(Number(e.target.value))}
            />
          </label>
          <label className="battery-slider">
            <span>Body loss {body} dB</span>
            <input
              type="range"
              min={0}
              max={25}
              step={1}
              value={body}
              onChange={(e) => setBody(Number(e.target.value))}
            />
          </label>
          <p className="radio-result" aria-live="polite">
            <strong>At {distance} m: {rateText(rate)} (estimate).</strong>{" "}
            {margin >= 0
              ? `The average signal is ${margin.toFixed(1)} dB above the weakest the earbuds can use. `
              : `The average signal is ${(-margin).toFixed(1)} dB below the weakest the earbuds can use. `}
            {chosen.atFloor
              ? `Dropouts stay rare all the way to ${metres(range)}, where the average signal itself runs out.`
              : `Dropouts stay under one in ten minutes up to ${metres(range)}, where ${chosen.neededDb.toFixed(1)} dB is left.`}
          </p>
          <div className="radio-drawing" tabIndex={0} role="group" aria-label="Simulated signal">
            <FadeStrip
              data={data}
              looks={looks}
              dopplerHz={move.dopplerHz}
              marginDb={margin}
              bufferMs={bufferMs}
            />
          </div>
          <p className="mini">{data.stripNote}</p>
        </section>

        <section className="an-card radio-card">
          <h2>How far a call and music reach</h2>
          <div className="radio-drawing" tabIndex={0} role="group" aria-label="Signal against distance">
            <MarginChart data={data} motion={motion} looks={looks} body={body} distance={distance} />
          </div>
          <table className="host-table radio-table">
            <thead>
              <tr>
                <th>At most one dropout in ten minutes (estimates)</th>
                <th>Call, one channel</th>
                <th>Music, one channel</th>
                <th>Call, 4 channels</th>
                <th>Music, 4 channels</th>
              </tr>
            </thead>
            <tbody>
              {data.motions.map((m) => (
                <tr key={m.id} className={m.id === motion ? "host-heard" : ""}>
                  <td>
                    {m.label}
                    <span className="host-terms">{m.speed} m/s</span>
                  </td>
                  {[1, 4].flatMap((n) =>
                    [CALL_MS, MUSIC_MS].map((ms) => {
                      const c = findCase(data, m.id, ms, n);
                      return (
                        <td key={`${n}-${ms}`}>
                          {metres(distanceAt(data, c.neededDb, body))}
                          <span className="host-terms">
                            {c.atFloor ? "0 dB or less" : `${c.neededDb.toFixed(1)} dB`}
                          </span>
                        </td>
                      );
                    }),
                  )}
                </tr>
              ))}
            </tbody>
          </table>
          <p className="radio-text">{data.hoppingNote}</p>
        </section>

        <section className="an-card radio-card">
          <h2>What is and is not to blame</h2>
          {data.how.map((p) => (
            <p key={p} className="radio-text">
              {p}
            </p>
          ))}
          <p className="radio-text">{data.multipointNote}</p>
          <p className="radio-text">{data.clearViewNote}</p>
        </section>
      </div>

      <aside className="controls">
        <section className="an-panel">
          <h2>The numbers behind it</h2>
          <p className="an-desc">{data.estimateNote}</p>
          {data.budget.map((f) => (
            <p key={f.id} className="an-desc radio-figure">
              <strong>
                {f.label}: {f.value} {f.unit} ({f.source})
              </strong>
              <br />
              {f.basis}{" "}
              {f.url && <a href={f.url}>Source of the comparison</a>}
            </p>
          ))}
          {data.buffers
            .filter((b) => b.ms === CALL_MS || b.ms === MUSIC_MS)
            .map((b) => (
              <p key={b.ms} className="an-desc radio-figure">
                <strong>
                  Audio held: {b.label} ({b.source})
                </strong>
                <br />
                {b.basis} {b.url && <a href={b.url}>Source of the comparison</a>}
              </p>
            ))}
        </section>
      </aside>
    </>
  );
}

function FadeStrip(props: {
  data: RadioResponse;
  looks: number;
  dopplerHz: number;
  marginDb: number;
  bufferMs: number;
}) {
  const { data, looks, dopplerHz, marginDb, bufferMs } = props;
  const H = 210;
  const top = 10;
  const bottom = 150;
  const x = (t: number) => LEFT + (INNER * t) / WINDOW_S;
  const y = (db: number) =>
    top + ((10 - Math.max(-35, Math.min(10, db))) / 45) * (bottom - top);
  const { strip, lengths } = stripWindow(
    looks === 1 ? data.stripOneLook : data.stripBestOfFour,
    data.stripStepsPerCycle,
    dopplerHz,
    WINDOW_S,
    marginDb,
  );
  const lost = lengths.filter((s) => s * 1000 > bufferMs).length;
  const path = strip.points
    .map(([t, db], i) => `${i ? "L" : "M"}${x(t).toFixed(1)} ${y(db).toFixed(1)}`)
    .join("");
  const limitShown = marginDb <= 35 && marginDb >= -10;
  return (
    <svg
      viewBox={`0 0 ${W} ${H}`}
      className="radio-strip"
      role="img"
      aria-label={`Two seconds of simulated signal: ${lengths.length} fades below the weakest usable signal, ${lost} of them longer than the ${bufferMs} millisecond buffer`}
    >
      <defs>
        <clipPath id="radio-strip-clip">
          <rect x={LEFT} y={top} width={INNER} height={bottom - top} />
        </clipPath>
      </defs>
      <rect x={LEFT} y={top} width={INNER} height={bottom - top} className="radio-frame" />
      {strip.fades.map((f, i) =>
        lengths[i] * 1000 > bufferMs ? (
          <rect
            key={i}
            x={x(f.start)}
            y={top}
            width={Math.max(1.5, x(f.end) - x(f.start))}
            height={bottom - top}
            className="radio-dropout"
          />
        ) : null,
      )}
      <path d={path} className="radio-signal" clipPath="url(#radio-strip-clip)" />
      {limitShown && (
        <line x1={LEFT} x2={W - RIGHT} y1={y(-marginDb)} y2={y(-marginDb)} className="radio-limit" />
      )}
      {[0, -10, -20, -30].map((db) => (
        <text key={db} x={LEFT - 6} y={y(db) + 4} textAnchor="end" className="radio-label">
          {db}
        </text>
      ))}
      <rect x={LEFT} y={160} width={x(bufferMs / 1000) - LEFT} height={8} className="radio-buffer" />
      <text x={x(bufferMs / 1000) + 8} y={168} className="radio-label">
        audio held, {bufferMs} ms
      </text>
      <text x={W - RIGHT} y={168} textAnchor="end" className="radio-label">
        {WINDOW_S} seconds, dB about the average signal
      </text>
      <text x={LEFT} y={196} className="radio-label radio-strip-count">
        {lengths.length} {lengths.length === 1 ? "fade" : "fades"} below the dashed line,{" "}
        {lost} longer than the audio held (shaded)
      </text>
    </svg>
  );
}

function MarginChart(props: {
  data: RadioResponse;
  motion: string;
  looks: number;
  body: number;
  distance: number;
}) {
  const { data, motion, looks, body, distance } = props;
  const H = 260;
  const top = 10;
  const bottom = 220;
  const maxDb = 55;
  const x = (m: number) => LEFT + (INNER * Math.log10(m)) / Math.log10(FAR_M);
  const y = (db: number) => bottom - (Math.max(0, Math.min(maxDb, db)) / maxDb) * (bottom - top);
  const end = Math.min(FAR_M, distanceAt(data, 0, body));
  const here = marginAt(data, distance, body);
  const marks = [
    { name: "call", c: findCase(data, motion, CALL_MS, looks) },
    { name: "music", c: findCase(data, motion, MUSIC_MS, looks) },
  ].map(({ name, c }) => ({ name, need: c.neededDb, at: distanceAt(data, c.neededDb, body) }));
  // Labels sit above the falling line, to the right of their point, or as far
  // right as they fit; the call's is stacked clear of the music's.
  const labels = marks.map((k) => {
    const left = Math.min(x(k.at) + 12, W - RIGHT - LABEL_W);
    const metresThere = FAR_M ** ((left - LEFT) / INNER);
    return { left, top: y(marginAt(data, metresThere, body)) - 12 };
  });
  labels[0].top = Math.max(top + 14, Math.min(labels[0].top, labels[1].top - 18));
  return (
    <svg
      viewBox={`0 0 ${W} ${H}`}
      className="radio-chart"
      role="img"
      aria-label={`Average signal margin falls with distance. A call stays clean to ${metres(marks[0].at)} and music to ${metres(marks[1].at)}.`}
    >
      <rect x={LEFT} y={top} width={INNER} height={bottom - top} className="radio-frame" />
      {[0, 10, 20, 30, 40, 50].map((db) => (
        <text key={db} x={LEFT - 6} y={y(db) + 4} textAnchor="end" className="radio-label">
          {db}
        </text>
      ))}
      {[1, 2, 5, 10, 20, 50, 100].map((m) => (
        <text
          key={m}
          x={x(m)}
          y={bottom + 16}
          textAnchor={m === FAR_M ? "end" : "middle"}
          className="radio-label"
        >
          {m}
        </text>
      ))}
      <text x={LEFT + INNER / 2} y={H - 6} textAnchor="middle" className="radio-label">
        metres from the host (average signal in dB above the weakest usable)
      </text>
      {marks.map((k, i) => {
        const px = Math.min(x(k.at), W - RIGHT);
        return (
          <g key={k.name}>
            <line x1={LEFT} x2={px} y1={y(k.need)} y2={y(k.need)} className="radio-limit" />
            <line x1={px} x2={px} y1={y(k.need)} y2={bottom} className="radio-limit" />
            <text x={labels[i].left} y={labels[i].top} className="radio-label">
              {k.name} needs {k.need.toFixed(1)} dB: clean to {metres(k.at)}
            </text>
          </g>
        );
      })}
      <line
        x1={x(1)}
        y1={y(marginAt(data, 1, body))}
        x2={x(end)}
        y2={y(marginAt(data, end, body))}
        className="radio-signal"
      />
      {marks.map(
        (k) => k.at <= FAR_M && <circle key={k.name} cx={x(k.at)} cy={y(k.need)} r={4} className="radio-dot" />,
      )}
      {here >= 0 && (
        <circle cx={x(distance)} cy={y(here)} r={7} className="radio-here">
          <title>{`${distance} m, ${here.toFixed(1)} dB`}</title>
        </circle>
      )}
    </svg>
  );
}

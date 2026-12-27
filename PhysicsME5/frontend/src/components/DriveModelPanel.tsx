import { useEffect, useState } from "react";
import { fetchDriveModel, fetchQueueDepth } from "../api";
import {
  axisTop, cellSentence, chartDescription, crossover, distinct, readerX, series, sizeLabel, timeCell,
} from "../driveModel";
import type { ChunkCell, DriveModel, QueueDepthTable } from "../driveModel";
import { useLevel } from "../level";
import "../driveModel.css";

// DCI-278: what a 7,200 rpm drive's mechanics say about scattered reads.
// Everything drawn here is served by GET /api/drive-model; the panel picks
// which cells to show and holds no model of its own.

const W = 320, H = 150, LEFT = 34, RIGHT = 312, TOP = 10, BOTTOM = 126;

function Chart({ m, chunkBytes, chosen }: { m: DriveModel; chunkBytes: number; chosen: ChunkCell | null }) {
  const strips = distinct(m.chunks, "stripBytes");
  const readers = distinct(m.chunks, "readers");
  const maxReaders = readers[readers.length - 1];
  const rows = strips.map((s) => series(m.chunks, chunkBytes, s));
  const top = axisTop(Math.max(...rows.flat().map((c) => c.mbs)));
  const x = (r: number) => readerX(r, maxReaders, LEFT, RIGHT);
  const y = (v: number) => BOTTOM - ((BOTTOM - TOP) * v) / top;
  return (
    <svg className="dm-chart" viewBox={`0 0 ${W} ${H}`} role="img"
      aria-label={chartDescription(m.chunks, chunkBytes, m.streaming)}>
      <line className="dm-axis" x1={LEFT} y1={BOTTOM} x2={RIGHT} y2={BOTTOM} />
      <line className="dm-axis" x1={LEFT} y1={BOTTOM} x2={LEFT} y2={TOP} />
      {[0, top / 2, top].map((v) => (
        <text key={v} className="dm-tick" x={LEFT - 4} y={y(v) + 3} textAnchor="end">{v}</text>
      ))}
      {readers.map((r) => (
        <text key={r} className="dm-tick" x={x(r)} y={BOTTOM + 11} textAnchor="middle">{r}</text>
      ))}
      <text className="dm-tick" x={(LEFT + RIGHT) / 2} y={H - 2} textAnchor="middle">
        chunks being read at once
      </text>
      <text className="dm-tick" x={LEFT} y={TOP - 3}>MB/s</text>
      {rows.map((row, i) => (
        <g key={strips[i]} className={i === 0 ? "dm-line dm-small" : "dm-line dm-large"}>
          <polyline points={row.map((c) => `${x(c.readers)},${y(c.mbs)}`).join(" ")} />
          {row.map((c) => (
            <circle key={c.readers} cx={x(c.readers)} cy={y(c.mbs)}
              r={chosen && chosen.stripBytes === c.stripBytes && chosen.readers === c.readers ? 4 : 2} />
          ))}
          <text className="dm-series" x={RIGHT - 4} textAnchor="end"
            y={y(row[row.length - 1].mbs) + (i === 0 ? 18 : -8)}>
            {sizeLabel(strips[i])} strips
          </text>
        </g>
      ))}
    </svg>
  );
}

export function DriveModelPanel({ onClose }: { onClose: () => void }) {
  const level = useLevel();
  const [m, setM] = useState<DriveModel | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [chunkBytes, setChunkBytes] = useState(2 * 1024 * 1024);
  const [stripBytes, setStripBytes] = useState(64 * 1024);
  const [readers, setReaders] = useState(16);

  const [qd, setQd] = useState<QueueDepthTable | null>(null);
  useEffect(() => {
    fetchDriveModel().then(setM).catch((e) => setError(String(e)));
    fetchQueueDepth().then(setQd).catch(() => setQd(null));
  }, [level]);

  if (error) return <div className="an-panel dm-panel"><div className="mini an-error">{error}</div></div>;
  if (!m) return <div className="an-panel dm-panel"><div className="mini">Loading the drive model.</div></div>;

  const chunkSizes = distinct(m.chunks, "chunkBytes");
  const strips = distinct(m.chunks, "stripBytes");
  const readerCounts = distinct(m.chunks, "readers");
  const chosen = m.chunks.find(
    (c) => c.chunkBytes === chunkBytes && c.stripBytes === stripBytes && c.readers === readers) ?? null;
  const cross = crossover(series(m.chunks, chunkBytes, strips[0]), series(m.chunks, chunkBytes, strips[strips.length - 1]));
  const small = m.queue[0];
  const degraded = m.degraded.filter((d) => d.readers === 16);

  return (
    <div className="an-panel dm-panel">
      <div className="btnrow dm-head">
        <h2>{m.title}</h2>
        <button onClick={onClose}>Close</button>
      </div>
      <p className="dm-summary">{m.summary}</p>
      <div className="dm-grid">
        <div>
          <div className="btnrow dm-pick" role="group" aria-label="Chunk size">
            <span className="mini">chunk</span>
            {chunkSizes.map((c) => (
              <button key={c} className={c === chunkBytes ? "active" : ""} aria-pressed={c === chunkBytes}
                onClick={() => setChunkBytes(c)}>{sizeLabel(c)}</button>
            ))}
          </div>
          <div className="btnrow dm-pick" role="group" aria-label="Strip size">
            <span className="mini">strip</span>
            {strips.map((s) => (
              <button key={s} className={s === stripBytes ? "active" : ""} aria-pressed={s === stripBytes}
                onClick={() => setStripBytes(s)}>{sizeLabel(s)}</button>
            ))}
          </div>
          <div className="btnrow dm-pick" role="group" aria-label="Chunks being read at once">
            <span className="mini">readers</span>
            {readerCounts.map((r) => (
              <button key={r} className={r === readers ? "active" : ""} aria-pressed={r === readers}
                onClick={() => setReaders(r)}>{r}</button>
            ))}
          </div>
          <Chart m={m} chunkBytes={chunkBytes} chosen={chosen} />
          {chosen && <p className="dm-cell">{cellSentence(chosen, m.streaming)}</p>}
          <p className="mini">
            Streaming, for scale: {m.streaming.setMbs.toFixed(0)} MB/s
            ({m.streaming.dataDrives} data drives × {m.streaming.meanMbs} MB/s, the whole-drive
            mean between {m.streaming.outerMbs} at the outer edge and {m.streaming.innerMbs} at
            the inner).
            {cross !== null && cross > 1 &&
              ` With one reader the small strip is faster; from ${cross} readers the large strip is.`}
          </p>
          <p className="mini">
            Simulated: {m.seeds} seeds of {m.chunksMeasured.toLocaleString("en-US")} chunks each.
            A two-limit closed form agrees within 2% at one reader and reads up to{" "}
            {m.estimateWorstPct.toFixed(0)}% high elsewhere, so the simulation is what is drawn.
          </p>
        </div>
        <div>
          <h3>One drive</h3>
          {m.figures.map((f) => (
            <div className="stat" key={f.id} title={f.note}>
              <span>{f.label} <span className="dm-basis">{f.basis}</span></span>
              <span>{f.value}{f.unit ? ` ${f.unit}` : ""}</span>
            </div>
          ))}
          <h3>The twin's constants beside the model</h3>
          {m.twinConstants.map((c) => (
            <div key={c.id} className="dm-const">
              <div className="stat">
                <span>{c.label}</span>
                <span>{c.constant} {c.unit} in the twin · {c.derived} derived</span>
              </div>
              <div className="mini">{c.note}</div>
            </div>
          ))}
          <h3>{small.label} random reads by queue depth</h3>
          <div className="stat">
            <span>queue depth {small.points.map((p) => p.queue).join(" / ")}</span>
            <span>{small.points.map((p) => p.iops.toFixed(0)).join(" / ")} IOPS</span>
          </div>
          <div className="mini">
            Close to IOPS at depth 1 × depth^{small.exponent} (within {small.fitWorstPct}%).
          </div>
          {m.datasheet.map((d) => (
            <div className="stat" key={d.published}>
              <span><a href={d.url} target="_blank" rel="noreferrer">{d.drive}</a>, {d.figure}</span>
              <span>{d.published} published · {d.model} model ({d.diffPct}%)</span>
            </div>
          ))}
          <h3>With drives failed, 2 MiB chunks, 16 readers</h3>
          {strips.map((s) => (
            <div className="stat" key={s}>
              <span>{sizeLabel(s)} strips, 0 / 1 / 2 failed</span>
              <span>{degraded.filter((d) => d.stripBytes === s).map((d) => d.mbs.toFixed(0)).join(" / ")} MB/s</span>
            </div>
          ))}
          <div className="mini">
            Small strips already read every drive, so a failed drive costs little. Large strips
            lose the drives they had been skipping.
          </div>
        </div>
      </div>
      {qd && (
        <div className="dm-qd">
          <h3>Queue depth: what the engine reads when you set one</h3>
          <p className="mini">{qd.note}</p>
          <div className="dm-qd-wrap" tabIndex={0} role="region" aria-label="Time at the drive by queue depth">
            <table className="dm-qd-table">
              <caption className="mini">
                Mean time an I/O spends at one 7.2k drive, queued and served, at each rate a
                second. Unset, the engine reads {qd.pinnedIops} IOPS and {qd.pinnedLatencyMs} ms.
                {" "}{qd.basis}.
              </caption>
              <thead>
                <tr>
                  <th scope="col">Queue depth</th>
                  <th scope="col">Ceiling (IOPS)</th>
                  <th scope="col">Alone (ms)</th>
                  {qd.loadIops.map((r) => <th scope="col" key={r}>At {r} IOPS</th>)}
                </tr>
              </thead>
              <tbody>
                {qd.rows.map((row) => (
                  <tr key={row.queueDepth}>
                    <th scope="row">{row.queueDepth}</th>
                    <td>{row.ceilingIops.toFixed(1)}</td>
                    <td>{row.unloadedMs.toFixed(2)}</td>
                    {row.timeAtDriveMs.map((v, i) => <td key={i}>{timeCell(v)}</td>)}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
      <ul className="mini dm-notes">
        {m.notes.map((n) => <li key={n}>{n}</li>)}
      </ul>
    </div>
  );
}

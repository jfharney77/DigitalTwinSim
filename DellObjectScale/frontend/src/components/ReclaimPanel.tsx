import { useEffect, useState } from "react";
import { fetchReclaim } from "../api";
import {
  COLUMNS,
  PATTERN_LABELS,
  cells,
  chunkCaption,
  fractions,
  rowFor,
  statLines,
} from "../reclaimChart";
import type { ReclaimResponse, ReclaimRow } from "../types";

// What deleting objects gives back (TI-130): one chunk as 32 cells for each
// deletion pattern, with the bucket-wide figures under it.

const CELL = 22;
const GAP = 4;

function Chunk({ row, total }: { row: ReclaimRow; total: number }) {
  const dead = cells(row, total);
  const rows = Math.ceil(total / COLUMNS);
  return (
    <svg
      className="rc-chunk"
      viewBox={`0 0 ${COLUMNS * (CELL + GAP) - GAP} ${rows * (CELL + GAP) - GAP}`}
      role="img"
      aria-label={chunkCaption(row, total)}
    >
      {dead.map((isDead, i) => {
        const x = (i % COLUMNS) * (CELL + GAP);
        const y = Math.floor(i / COLUMNS) * (CELL + GAP);
        return (
          <g key={i} className={isDead ? "rc-dead" : "rc-live"}>
            <rect x={x + 1} y={y + 1} width={CELL - 2} height={CELL - 2} rx={3} />
            {/* A cross as well as a colour marks a dead object. */}
            {isDead && (
              <path d={`M${x + 6} ${y + 6}l${CELL - 12} ${CELL - 12}m0 ${12 - CELL}l${12 - CELL} ${CELL - 12}`} />
            )}
          </g>
        );
      })}
    </svg>
  );
}

export function ReclaimPanel() {
  const [data, setData] = useState<ReclaimResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [fraction, setFraction] = useState(0.25);
  const [threshold, setThreshold] = useState<number | null>(null);

  useEffect(() => {
    fetchReclaim()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, []);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;
  const line = threshold ?? data.defaultThreshold;

  return (
    <div className="an-card rc-panel">
      <h3>What the delete gives back</h3>
      <p className="rc-lead">
        {data.chunks.toLocaleString("en-US")} chunks of {data.objectsPerChunk}{" "}
        objects, {data.rawTb} TB raw.
      </p>
      <div className="rc-controls">
        <fieldset>
          <legend>Share of objects deleted</legend>
          {fractions(data).map((f) => (
            <label key={f}>
              <input
                type="radio"
                name="rc-fraction"
                value={f}
                checked={f === fraction}
                onChange={() => setFraction(f)}
              />
              {f * 100}%
            </label>
          ))}
        </fieldset>
        <fieldset>
          <legend>Merge a chunk once it is</legend>
          {data.thresholds.map((t) => (
            <label key={t.value}>
              <input
                type="radio"
                name="rc-threshold"
                value={t.value}
                checked={t.value === line}
                onChange={() => setThreshold(t.value)}
              />
              {t.label}
            </label>
          ))}
        </fieldset>
      </div>
      <div className="rc-patterns">
        {Object.keys(PATTERN_LABELS).map((pattern) => {
          const row = rowFor(data, fraction, pattern, line);
          if (!row) return null;
          return (
            <section key={pattern} data-pattern={pattern}>
              <h4>{PATTERN_LABELS[pattern]}</h4>
              <Chunk row={row} total={data.objectsPerChunk} />
              <p className="mini">{chunkCaption(row, data.objectsPerChunk)}</p>
              {statLines(row).map((s) => (
                <div className="stat" key={s.label}>
                  <span>{s.label}</span>
                  <span data-stat={s.label}>{s.value}</span>
                </div>
              ))}
            </section>
          );
        })}
      </div>
      <p className="mini rc-note">
        {data.note} Copy time assumes {data.mbSPerNode} MB/s on each of{" "}
        {data.nodes} nodes; the rate is {data.rateNote}.
      </p>
    </div>
  );
}

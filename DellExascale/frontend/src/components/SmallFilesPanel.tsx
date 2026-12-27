import { useEffect, useState } from "react";
import { fetchSmallFiles } from "../api";
import type { SmallFileEpoch, SmallFilesResponse } from "../types";

// File size against throughput (DCI-269). Every figure comes from
// backend/app/smallfiles.py; this file only draws it. The stops match
// frontend/static.json, so the hosted build answers them from snapshots.
const RATES = [100_000, 200_000, 500_000, 1_000_000, 2_000_000, 5_000_000];

const W = 640;
const H = 250;
const L = 74;
const R = 18;
const T = 34;
const B = 44;
const X0 = 4; // 10 KB
const X1 = 10; // 10 GB
const Y0 = 9; // 1 GB/s
const Y1 = 13; // 10 TB/s

const x = (bytes: number) =>
  L + ((Math.log10(bytes) - X0) / (X1 - X0)) * (W - L - R);
const y = (rate: number) =>
  H - B - ((Math.log10(rate) - Y0) / (Y1 - Y0)) * (H - T - B);

function size(bytes: number): string {
  const units: [number, string][] = [
    [1e12, "TB"],
    [1e9, "GB"],
    [1e6, "MB"],
    [1e3, "KB"],
  ];
  const [n, u] = units.find(([k]) => bytes >= k) ?? [1, "B"];
  return `${Number((bytes / n).toPrecision(3))} ${u}`;
}

function duration(s: number): string {
  if (s >= 120) return `${Math.round(s / 60)} minutes`;
  return `${s >= 10 ? s.toFixed(1) : s.toFixed(2)} s`;
}

const pace = (e: SmallFileEpoch) =>
  e.bound === "metadata"
    ? "opening files sets the pace"
    : "the data servers set the pace";

export default function SmallFilesPanel() {
  const [stop, setStop] = useState(2);
  const [data, setData] = useState<SmallFilesResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    fetchSmallFiles(RATES[stop])
      .then((d) => {
        if (!live) return;
        setData(d);
        setError(null);
      })
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [stop]);

  if (error) return <div className="mini an-error">{error}</div>;
  if (!data) return null;

  const { loose, packed, crossoverBytes: cross } = data;
  const line = data.curve
    .map((p) => ({ b: p.fileBytes, r: p.throughputBytesPerS }))
    .concat({ b: cross, r: data.dataBytesPerS })
    .filter((p) => p.r >= 10 ** Y0)
    .sort((a, b) => a.b - b.b)
    .map((p) => `${x(p.b).toFixed(1)},${y(p.r).toFixed(1)}`)
    .join(" ");
  const marks = data.rows.filter((r) => ["110 KB", "256 MB"].includes(r.label));

  return (
    <section className="smallfiles">
      <h2>Small files bring the metadata server back</h2>
      <p>
        This job reads large files, so one question per file costs almost
        nothing. Each file must be opened before any of it moves, so throughput
        is the lesser of the data servers' {size(data.dataBytesPerS)}/s and
        files opened per second times file size. At this rate, files smaller
        than {size(cross)} never reach the data servers' limit.
      </p>
      <div className="sf-control">
        <label htmlFor="sf-rate">
          Files opened per second, all metadata servers together
        </label>
        <input
          id="sf-rate"
          type="range"
          min={0}
          max={RATES.length - 1}
          step={1}
          value={stop}
          aria-valuetext={`${RATES[stop].toLocaleString("en-US")} files per second`}
          onChange={(e) => setStop(Number(e.target.value))}
        />
        <span className="sf-rate">
          {data.metaFilesPerS.toLocaleString("en-US")}
        </span>
        <button
          onClick={() => setStop((s) => Math.min(s + 1, RATES.length - 1))}
          disabled={stop === RATES.length - 1}
        >
          Open files faster
        </button>
      </div>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`Throughput rises with file size and goes flat at ${size(data.dataBytesPerS)} per second from ${size(cross)} files upward`}
      >
        {[9, 10, 11, 12, 13].map((d) => (
          <g key={d}>
            <line className="sf-grid" x1={L} x2={W - R} y1={y(10 ** d)} y2={y(10 ** d)} />
            <text x={L - 8} y={y(10 ** d) + 4} textAnchor="end">
              {size(10 ** d)}/s
            </text>
          </g>
        ))}
        {[4, 5, 6, 7, 8, 9, 10].map((d) => (
          <text key={d} x={x(10 ** d)} y={H - B + 18} textAnchor="middle">
            {size(10 ** d)}
          </text>
        ))}
        <text x={(L + W - R) / 2} y={H - 6} textAnchor="middle">
          File size (each mark is ten times the last)
        </text>
        <line className="sf-cross" x1={x(cross)} x2={x(cross)} y1={y(data.dataBytesPerS)} y2={H - B} />
        <text x={x(cross) + 6} y={H - B - 8}>
          {size(cross)} crossover
        </text>
        <polyline className="sf-line" points={line} />
        {marks.map((m) => (
          <g key={m.label}>
            <circle className="sf-dot" cx={x(m.fileBytes)} cy={y(m.throughputBytesPerS)} r={5} />
            <text x={x(m.fileBytes) + 10} y={y(m.throughputBytesPerS) + 18}>
              {m.label}: {size(m.throughputBytesPerS)}/s
            </text>
          </g>
        ))}
      </svg>
      <table>
        <thead>
          <tr>
            <th>File size</th>
            <th>Throughput</th>
            <th>Share of {size(data.dataBytesPerS)}/s</th>
            <th>What sets the pace</th>
          </tr>
        </thead>
        <tbody>
          {data.rows.map((r) => (
            <tr key={r.label}>
              <td>
                {r.label}
                {r.note && ` (${r.note})`}
              </td>
              <td>{size(r.throughputBytesPerS)}/s</td>
              <td>{Number((r.share * 100).toPrecision(2))}%</td>
              <td>{r.bound === "metadata" ? "Opening files" : "Data servers"}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p>
        One pass over a billion 110 KB images ({size(loose.totalBytes)}) takes{" "}
        {duration(loose.epochSeconds)} as separate files: {pace(loose)}. Packed
        into {packed.files.toLocaleString("en-US")} files of 256 MB, the same
        images take {duration(packed.epochSeconds)}, {duration(packed.openSeconds)}{" "}
        of it spent on opens: {pace(packed)}.
      </p>
      <p className="mini">
        The open rate is an illustrative input, not a Dell figure. 6 TB/s is
        Dell's claim for a rack. A client that keeps its layouts between passes
        saves that request but still opens and closes each file. A file smaller
        than one stripe sits on a single data server, so small files use all the
        servers only when many are read at once.
      </p>
    </section>
  );
}

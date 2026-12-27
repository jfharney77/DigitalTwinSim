import { useEffect, useState } from "react";
import { fetchFileSize } from "../api";
import { useLevel } from "../level";
import type { FileAtSize, ProtectionQuery } from "../types";

// The file-size view (TI-134): what one file of a chosen size costs on disk.
// Every number and the placement of every piece come from the backend.

const SIZES_KIB = [
  1, 2, 4, 8, 16, 32, 64, 128, 136, 150, 200, 256, 300, 512, 1024, 4096, 16384, 65536, 262144,
  1048576,
];
const DEFAULT_KIB = 4;
const DEFAULT_POLICY = "+2d:1n";
const DEFAULT_MIX = [
  { fileKib: 4, sharePct: 10 },
  { fileKib: 64, sharePct: 20 },
  { fileKib: 1048576, sharePct: 70 },
];

export function sizeWords(kib: number): string {
  if (kib >= 1048576) return `${(kib / 1048576).toLocaleString("en-US", { maximumFractionDigits: 1 })} GiB`;
  if (kib >= 1024) return `${(kib / 1024).toLocaleString("en-US", { maximumFractionDigits: 1 })} MiB`;
  return `${kib.toLocaleString("en-US")} KiB`;
}

const CELL = 9;
const UNIT = CELL * 4;
const COLUMN = 52;

// One column per node, one 4 x 4 grid per 128 KiB stripe unit or mirror copy;
// a filled square is one 8 KiB block.
function Blocks({ file, nodes }: { file: FileAtSize; nodes: number }) {
  const heights = new Array<number>(nodes).fill(0);
  const placed = file.tiles.map((t) => {
    const slot = heights[t.node]++;
    return { ...t, slot };
  });
  const rows = Math.max(1, ...heights);
  const width = nodes * COLUMN;
  const height = rows * (UNIT + 8) + 22;
  const label =
    `${sizeWords(file.fileKib)} file under ${file.policy} on ${nodes} nodes: ` +
    (file.mirrored
      ? `${file.copies} mirrored copies of ${file.dataBlocks} blocks, each on its own node.`
      : `${file.stripes} stripes of data and parity units spread across the nodes.`);
  return (
    <div className="fs-blocks">
      <svg viewBox={`0 0 ${width} ${height}`} width={width} role="img" aria-label={label}>
        {heights.map((_, n) => (
          <text key={n} x={n * COLUMN + UNIT / 2 + 4} y={12} textAnchor="middle" className="fs-node">
            n{n + 1}
          </text>
        ))}
        {placed.map((t, i) => (
          <g
            key={i}
            className={`fs-unit fs-${t.kind}`}
            data-kind={t.kind}
            transform={`translate(${t.node * COLUMN + 4}, ${20 + t.slot * (UNIT + 8)})`}
          >
            {Array.from({ length: 16 }, (_, b) => (
              <rect
                key={b}
                className={b < t.blocks ? "on" : "off"}
                x={(b % 4) * CELL}
                y={Math.floor(b / 4) * CELL}
                width={CELL - 1.5}
                height={CELL - 1.5}
              />
            ))}
          </g>
        ))}
      </svg>
      <p className="mini fs-legend">
        {file.mirrored ? (
          <span><i className="fs-key fs-copy" /> a copy of the file's 8 KiB blocks</span>
        ) : (
          <>
            <span><i className="fs-key fs-data" /> data</span>
            <span><i className="fs-key fs-parity" /> parity</span>
          </>
        )}
        <span>Which node holds which piece is schematic.</span>
        {file.stripes > file.stripesDrawn && (
          <span>
            The first and last of {file.stripes.toLocaleString("en-US")} stripes are drawn.
          </span>
        )}
      </p>
    </div>
  );
}

function Curve({ file }: { file: FileAtSize }) {
  const W = 420;
  const H = 150;
  const x = (kib: number) => 34 + (Math.log2(kib) / 20) * (W - 44);
  const y = (pct: number) => H - 22 - (pct / 100) * (H - 34);
  const points = file.curve.map((p) => `${x(p.fileKib)},${y(p.efficiencyPct)}`).join(" ");
  return (
    <svg
      className="fs-curve"
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label={`Share of disk space that holds the file, from 1 KiB to 1 GiB under ${file.policy}.`}
    >
      {[0, 50, 100].map((v) => (
        <text key={v} x={28} y={y(v) + 4} textAnchor="end">{v}%</text>
      ))}
      {[1, 128, 1024, 1048576].map((k) => (
        <text key={k} x={x(k)} y={H - 6} textAnchor={k === 1048576 ? "end" : "middle"}>
          {sizeWords(k)}
        </text>
      ))}
      <polyline points={points} />
      {file.efficiencyAtSizePct !== null && (
        <circle cx={x(file.fileKib)} cy={y(file.efficiencyAtSizePct)} r={5} />
      )}
    </svg>
  );
}

export function FileSizeSection({ pool, defaultPool }: { pool: ProtectionQuery; defaultPool: boolean }) {
  const level = useLevel();
  const [kib, setKib] = useState(DEFAULT_KIB);
  const [policy, setPolicy] = useState(DEFAULT_POLICY);
  const [mix, setMix] = useState(DEFAULT_MIX);
  const [file, setFile] = useState<FileAtSize | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    const unchanged = defaultPool && kib === DEFAULT_KIB && policy === DEFAULT_POLICY && mix === DEFAULT_MIX;
    const t = window.setTimeout(() => {
      fetchFileSize(unchanged ? null : { ...pool, fileKib: kib, policy, mix }, DEFAULT_KIB)
        .then((d) => {
          if (live) {
            setFile(d.atSize ?? null);
            setError(null);
          }
        })
        .catch((e) => live && setError(String(e)));
    }, 200);
    return () => {
      live = false;
      window.clearTimeout(t);
    };
  }, [pool, defaultPool, kib, policy, mix, level]);

  // The third class takes whatever the first two leave.
  const share = (i: 0 | 1, value: number) =>
    setMix((m) => {
      const next = m.map((c) => ({ ...c }));
      next[i].sharePct = Math.min(value, 100 - next[1 - i].sharePct);
      next[2].sharePct = 100 - next[0].sharePct - next[1].sharePct;
      return next;
    });
  const resize = (i: number, fileKib: number) =>
    setMix((m) => m.map((c, j) => (j === i ? { ...c, fileKib } : c)));

  return (
    <div className="an-card pr-card fs-card">
      <h3>Small files are mirrored</h3>
      {error && <div className="mini an-error">{error}</div>}
      {file && <p>{file.note}</p>}
      <div className="pr-controls">
        <label className="pr-slider fs-size">
          <span>File size: <strong>{sizeWords(kib)}</strong></span>
          <input
            type="range"
            min={0}
            max={SIZES_KIB.length - 1}
            value={SIZES_KIB.indexOf(kib)}
            aria-label="File size"
            aria-valuetext={sizeWords(kib)}
            onChange={(e) => setKib(SIZES_KIB[Number(e.target.value)])}
          />
        </label>
        <label className="pr-slider">
          <span>Protection policy</span>
          <select className="fs-policy" value={policy} onChange={(e) => setPolicy(e.target.value)}>
            {(file?.byPolicy ?? [{ id: policy }]).map((p) => (
              <option key={p.id} value={p.id}>{p.id}</option>
            ))}
          </select>
        </label>
      </div>
      {file && (
        <>
          <p className="fs-summary" data-efficiency={file.efficiencyAtSizePct?.toFixed(1) ?? ""}>
            {file.summary}
          </p>
          {file.whyNot === null && (
            <>
              <div className="fs-views">
                <Blocks file={file} nodes={pool.nodes} />
                <Curve file={file} />
              </div>
              {file.mix && (
                <div className="fs-mix">
                  <h4>A mix of file sizes on this pool</h4>
                  <p className="mini">
                    Illustrative shares of the data, not a measured mix. The third class takes the
                    rest.
                  </p>
                  <div className="pr-controls">
                    {mix.map((c, i) => (
                      <div key={i} className="pr-slider">
                        <select
                          value={c.fileKib}
                          aria-label={`File size of class ${"ABC"[i]}`}
                          onChange={(e) => resize(i, Number(e.target.value))}
                        >
                          {SIZES_KIB.map((k) => (
                            <option key={k} value={k}>{sizeWords(k)} files</option>
                          ))}
                        </select>
                        <span><strong>{c.sharePct}%</strong> of the data</span>
                        {i < 2 && (
                          <input
                            type="range"
                            min={0}
                            max={100}
                            step={5}
                            value={c.sharePct}
                            aria-label={`Share of class ${"ABC"[i]}`}
                            onChange={(e) => share(i as 0 | 1, Number(e.target.value))}
                          />
                        )}
                      </div>
                    ))}
                  </div>
                  <p className="fs-usable">
                    This mix: <strong>{Math.round(file.mix.usableTb).toLocaleString("en-US")} TB</strong>{" "}
                    of files fit in the raw space ({Math.round(file.mix.efficiencyPct)}%). Large files
                    only: <strong>{Math.round(file.mix.largeFileUsableTb).toLocaleString("en-US")} TB</strong>{" "}
                    ({Math.round(file.mix.largeFileEfficiencyPct)}%). Neither figure sets aside space
                    for metadata, spare capacity or headroom.
                  </p>
                </div>
              )}
            </>
          )}
          <p className="mini fs-packing">{file.packingNote}</p>
        </>
      )}
    </div>
  );
}

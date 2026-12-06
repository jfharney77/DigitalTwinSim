import type { FusedBlock, SimState } from "../types";

// DCI-044: the fused attention op's panels. Q and K stream through in
// blocks; what is new to look at is the online softmax's running row
// maximum m and running sum l beside the partial output O for the current
// query block. Every number comes from the trace's FusedBlock records.

function fmt(v: number): string {
  return Number.isInteger(v) ? String(v) : v.toFixed(2);
}

function Grid({
  title,
  values,
  active,
  className,
}: {
  title: string;
  values: number[][];
  active: (i: number) => boolean;
  className: string;
}) {
  const cols = values[0]?.length ?? 0;
  const compact = cols > 8 || values.length > 8 ? " compact" : "";
  return (
    <div className="matrix">
      <div className="matrix-label">
        {title} · {values.length}×{cols}
      </div>
      <div
        className={`matrix-grid${compact}`}
        style={{ gridTemplateColumns: `repeat(${cols}, 1fr)` }}
      >
        {values.flatMap((row, i) =>
          row.map((v, j) => (
            <div key={`${i}-${j}`} className={`cell ${active(i) ? className : ""}`}>
              {fmt(v)}
            </div>
          )),
        )}
      </div>
    </div>
  );
}

export function FusedPanel({
  q,
  k,
  blocks,
  cursor,
  state,
}: {
  q: number[][];
  k: number[][];
  blocks: FusedBlock[];
  cursor: number;
  state: SimState | null;
}) {
  if (!blocks.length) return null;
  const rowStarts: number[] = [];
  for (const b of blocks) if (!rowStarts.includes(b.row0)) rowStarts.push(b.row0);
  const qi = Math.min(state?.tileRow ?? 0, rowStarts.length - 1);
  const rowBlocks = blocks.filter((b) => b.row0 === rowStarts[qi]);
  const r0 = rowBlocks[0].row0;
  const r1 = rowBlocks[0].row1;
  const seen = rowBlocks.filter((b) => b.stateIndex <= cursor);
  const cur = seen[seen.length - 1] ?? null;
  const phase = state?.phase ?? "idle";
  const final = phase === "writeback" || phase === "done";
  const kj = state?.kTile ?? (cur ? rowBlocks.indexOf(cur) : null);
  const keyBlock = kj != null && phase !== "writeback" ? rowBlocks[kj] ?? null : null;
  const loading = phase === "load";
  const width = q[0]?.length ?? 0;
  const out = cur
    ? cur.o.map((row, li) => (final ? row.map((v) => v / cur.l[li]) : row))
    : Array.from({ length: r1 - r0 }, () => Array(width).fill(0));

  return (
    <div className="panels fused-panel" data-query-block={qi} data-key-block={kj ?? ""}>
      <Grid
        title="Q"
        values={q}
        active={(i) => i >= r0 && i < r1}
        className={loading && kj == null ? "op-loading" : "op-active"}
      />
      <Grid
        title="K"
        values={k}
        active={(i) => keyBlock !== null && i >= keyBlock.col0 && i < keyBlock.col1}
        className={loading ? "op-loading" : "op-active"}
      />
      <div className="matrix fused-stats">
        <div className="matrix-label">running max m and sum ℓ</div>
        <table className="fused-ml">
          <thead>
            <tr>
              <th scope="col">row</th>
              <th scope="col">m</th>
              <th scope="col">ℓ</th>
            </tr>
          </thead>
          <tbody>
            {Array.from({ length: r1 - r0 }, (_, li) => (
              <tr key={li} data-m={cur ? cur.m[li] : ""} data-l={cur ? cur.l[li] : ""}>
                <td>{r0 + li}</td>
                <td>{cur ? fmt(cur.m[li]) : "−∞"}</td>
                <td>{cur ? fmt(cur.l[li]) : "0"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <Grid
        title={final ? "O = Õ ÷ ℓ (written)" : "partial Õ (on chip)"}
        values={out}
        active={() => true}
        className={final ? "c-done" : "c-partial"}
      />
      <p className="fused-caption">
        {cur
          ? `Keys ${cur.col0} to ${cur.col1 - 1} folded into rows ${r0} to ${r1 - 1}. `
          : `Rows ${r0} to ${r1 - 1} start with m = −∞ and ℓ = 0. `}
        {`Each block's scores are computed on chip, used once and dropped: S and P are never written to memory. `}
        {`When a new block raises a row's maximum, the sum and the partial output already gathered are rescaled by exp(old m − new m).`}
      </p>
    </div>
  );
}

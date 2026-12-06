import type { AttentionInfo, AttentionScale } from "../types";

// DCI-044: the two attention kernels' memory books, side by side. The top is
// this run (the toy's on-chip block is the tile size); the table is one fp16
// head with d = 128 at real lengths on this die's on-chip memory, beside the
// spec's reference capacities. Every number is from Summary.attention.

function bytes(v: number): string {
  if (v >= 1e9) return `${(v / 1e9).toFixed(2)} GB`;
  if (v >= 1e6) return `${(v / 1e6).toFixed(1)} MB`;
  if (v >= 1e3) return `${(v / 1e3).toFixed(1)} KB`;
  return `${v} B`;
}

function kib(v: number): string {
  return `${Math.round(v / 1024)} KB`;
}

function Bars({ unfused, fused, mode }: { unfused: number; fused: number; mode: string }) {
  const max = Math.max(unfused, fused, 1);
  const row = (label: string, v: number, cls: string, on: boolean) => (
    <div className={`ab-row${on ? " on" : ""}`} data-bytes={v}>
      <span className="ab-label">{label}</span>
      <span className="ab-track">
        <span className={`ab-bar ${cls}`} style={{ width: `${(100 * v) / max}%` }} />
      </span>
      <span className="ab-value">{bytes(v)}</span>
    </div>
  );
  return (
    <div className="ab-bars">
      {row("three ops", unfused, "ab-unfused", mode === "unfused")}
      {row("fused", fused, "ab-fused", mode === "fused")}
    </div>
  );
}

function verdict(r: AttentionScale): string {
  return r.ratio >= 1
    ? `fused moves ${r.ratio.toFixed(2)}× less`
    : `fused moves ${(1 / r.ratio).toFixed(2)}× more`;
}

export function AttentionBooks({
  books,
  profileName,
}: {
  books: AttentionInfo;
  profileName: string;
}) {
  const mine = books.scale.filter((r) => r.thisDie);
  const refs = books.scale.filter((r) => !r.thisDie);
  const saves = books.fusedBytes < books.unfusedBytes;
  return (
    <div className="an-panel attention-books" data-mode={books.mode}>
      <h2>Attention traffic</h2>
      <p className="mini">
        This run, attention only: blocks of {books.blockRows} query row
        {books.blockRows > 1 ? "s" : ""} by {books.blockCols} key
        {books.blockCols > 1 ? "s" : ""} (the tile size is the toy's on-chip
        block).
      </p>
      <Bars unfused={books.unfusedBytes} fused={books.fusedBytes} mode={books.mode} />
      <p className="mini ab-verdict" data-saves={saves ? "yes" : "no"}>
        {saves
          ? "Fused moves fewer bytes here."
          : "Fused moves more bytes here: every query block re-reads K and V."}{" "}
        Score matrix in memory: {bytes(books.footprintUnfused)} with three ops,
        none fused (its on-chip blocks take {bytes(books.footprintFused)} per SM).
      </p>
      <h3 className="ab-head">At real sizes on {profileName}</h3>
      <p className="mini">
        One fp16 head of N tokens, d = 128, on {kib(books.smemBytesPerSm)} of
        shared memory per SM
        {books.smemSourced
          ? ", the vendor's published figure (sources in the README)."
          : ", an illustrative figure: this teaching die has no published one."}{" "}
        Rows marked ref run the same head on other capacities.
      </p>
      <div className="ab-table-wrap">
      <table className="ab-table">
        <thead>
          <tr>
            <th scope="col">N</th>
            <th scope="col">on chip</th>
            <th scope="col">three ops</th>
            <th scope="col">fused</th>
            <th scope="col">result</th>
          </tr>
        </thead>
        <tbody>
          {[...mine, ...refs].map((r) => (
            <tr
              key={`${r.thisDie}-${r.seqLen}-${r.smemBytes}`}
              className={r.thisDie ? "ab-mine" : "ab-ref"}
              data-ratio={r.ratio}
            >
              <td>{r.seqLen.toLocaleString()}</td>
              <td>
                {kib(r.smemBytes)}
                {r.thisDie ? "" : " ref"}
              </td>
              <td>{bytes(r.unfusedBytes)}</td>
              <td>{bytes(r.fusedBytes)}</td>
              <td>{verdict(r)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      </div>
      <p className="mini">
        The ratio barely moves with length (both kernels grow as N²); it moves
        with on-chip memory. What fusion always removes is the score matrix:{" "}
        {mine.length > 1
          ? `${bytes(mine[mine.length - 1].footprintUnfused)} per head at ${mine[mine.length - 1].seqLen.toLocaleString()} tokens.`
          : "N² values per head."}{" "}
        In decode a single query row re-reads nothing, so fusion saves only
        the small score round trip; decode stays bound by the KV cache.
      </p>
    </div>
  );
}

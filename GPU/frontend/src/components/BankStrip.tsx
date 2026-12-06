import type { SmemInfo } from "../types";

// DCI-019: the 32 shared-memory banks during one A-tile store by its worst
// warp. Each bar is how many distinct words that bank must serve; the
// tallest bar is the number of cycles the store takes (the conflict degree).
// Lit while the trace is on a load state, dim otherwise. All numbers come
// from summary.smem.

const LABEL: Record<SmemInfo["layout"], string> = {
  row: "row-major",
  transposed: "transposed",
  transposed_padded: "transposed + one word of padding",
};

export function BankStrip({ smem, loading }: { smem: SmemInfo; loading: boolean }) {
  const banks = smem.bankLoads.length || smem.banks;
  const peak = Math.max(1, ...smem.bankLoads);
  const W = 320;
  const H = 64;
  const cw = W / banks;
  const barMax = 40;
  return (
    <figure className={`bank-strip${loading ? " loading" : ""}`}>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`Shared-memory banks, ${LABEL[smem.layout]} store: ${
          smem.conflictDegree === 1
            ? "no bank serves more than one word, one cycle per warp store"
            : `one bank serves ${smem.conflictDegree} words, the warp store takes ${smem.conflictDegree} cycles`
        }.`}
      >
        <rect className="bk-bg" x={0} y={0} width={W} height={H} rx={3} />
        {smem.bankLoads.map((v, i) => {
          const h = (v / peak) * barMax;
          return (
            <g key={i} data-bank={i} data-words={v}>
              <rect
                className={`bk-cell${v === 0 ? " empty" : ""}${v === peak && peak > 1 ? " hot" : ""}`}
                x={i * cw + 1}
                y={8 + barMax - h}
                width={cw - 2}
                height={Math.max(h, 1)}
              />
            </g>
          );
        })}
        <text x={4} y={H - 5} className="bk-label">bank 0</text>
        <text x={W - 4} y={H - 5} className="bk-label" textAnchor="end">
          bank {banks - 1}
        </text>
        <text x={W / 2} y={H - 5} className="bk-label" textAnchor="middle">
          tallest bar {peak} word{peak === 1 ? "" : "s"}
        </text>
      </svg>
      <figcaption className="mini bank-caption" data-degree={smem.conflictDegree}>
        {`Shared-memory banks, ${LABEL[smem.layout]} A tile: conflict ×${smem.conflictDegree}`}
        {smem.replayCycles > 0
          ? `, ${smem.replayCycles} extra cycles over the run.`
          : ", no extra cycles."}
        {" "}Each bar is one bank; its height is how many different words one warp's store asks of it.
      </figcaption>
    </figure>
  );
}

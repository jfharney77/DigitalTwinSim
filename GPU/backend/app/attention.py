"""DCI-044: fused attention, the FlashAttention scheme, as arithmetic.

Pure like engine.py: no IO, no clock, same inputs -> same numbers.

Two things live here.

1. `online_softmax_attention`: the fused kernel's numerics. Q is cut into
   query blocks of B_r rows and K, V into key blocks of B_c rows. For each
   query block the kernel keeps a running row maximum m, a running sum l and
   an unnormalised output O, and folds in one key block at a time:

       S   = Q_i K_j^T / sqrt(d)            (on chip only)
       m'  = max(m, rowmax S)
       P~  = exp(S - m')
       l   = exp(m - m') * l + rowsum P~
       O   = exp(m - m') * O + P~ V_j
       m   = m'

   and finally O_i = O / l. Because exp(m - m') rescales everything already
   summed to the new maximum, the result is softmax(Q K^T / sqrt(d)) V
   exactly, up to float rounding (tested against the three-op path).

2. The books (`attention_bytes`, `footprints`, `flash_blocks`): what each
   kernel moves between memory and the chip for one head, in elements times
   bytes per element b.

       unfused = b (2 nq d + 2 nk d + 4 nq nk)
                    Q in, O out; K, V in; S out, S in, P out, P in
       fused   = b (2 nq d + 2 nk d T_r),  T_r = ceil(nq / B_r)
                    Q in and O out once; K and V once per query block

   With nq = nk = N these are the spec's b(4Nd + 4N^2) and b(2Nd + 2Nd T_r).
   The block sizes follow the original paper's rule for M bytes on chip:
   B_c = floor(M / (4 d b)), B_r = min(B_c, d).

What the books leave out (stated in the README too): registers, the split of
K across warps and every later FlashAttention refinement; L2 hits (every
block read counts as memory traffic); causal masking (which would halve the
work); and multiple heads (one head shown; heads multiply both kernels alike).
"""

from __future__ import annotations

import math

MatrixF = list[list[float]]

KB = 1024
# Used when a profile has no sourced smem_bytes_per_sm (the generic dies).
ILLUSTRATIVE_SMEM_BYTES = 100 * KB
# The reference capacities the spec's table compares, and its real sizes.
REFERENCE_SMEM = (48 * KB, 100 * KB, 228 * KB)
SCALE_HEAD_DIM = 128
SCALE_DTYPE_BYTES = 2.0  # fp16
SCALE_SEQ_LENS = (4096, 16384)


# --- the books ----------------------------------------------------------------

def flash_blocks(smem_bytes: int, d: int, b: float) -> tuple[int, int]:
    """(B_r, B_c) from the FlashAttention rule: B_c = floor(M / (4 d b)) so
    the Q, K, V and O blocks fit, B_r = min(B_c, d). At least one row each."""
    b_c = max(1, int(smem_bytes // (4 * d * b)))
    return min(b_c, d), b_c


def attention_bytes(
    nq: int, nk: int, d: int, b: float, b_r: int
) -> tuple[int, int]:
    """(unfused, fused) bytes for one head: nq query rows, nk key rows, head
    dimension d, b bytes per element, query blocks of b_r rows."""
    t_r = -(-nq // b_r)
    unfused = math.ceil(b * (2 * nq * d + 2 * nk * d + 4 * nq * nk))
    fused = math.ceil(b * (2 * nq * d + 2 * nk * d * t_r))
    return unfused, fused


def footprints(
    nq: int, nk: int, d: int, b: float, b_r: int, b_c: int
) -> tuple[int, int]:
    """(unfused, fused) memory footprint: the unfused kernel holds S (P can
    overwrite it) in memory; the fused one holds Q_i, K_j, V_j and S_ij on
    chip, per SM. Blocks larger than the matrix are capped at its size."""
    br, bc = min(b_r, nq), min(b_c, nk)
    return (
        math.ceil(b * nq * nk),
        math.ceil(b * (br * d + 2 * bc * d + br * bc)),
    )


def scale_row(
    seq_len: int, d: int, b: float, smem_bytes: int
) -> dict[str, int | float]:
    """One AttentionScale row's numbers (prefill: nq = nk = seq_len)."""
    b_r, b_c = flash_blocks(smem_bytes, d, b)
    unfused, fused = attention_bytes(seq_len, seq_len, d, b, b_r)
    f_un, f_fu = footprints(seq_len, seq_len, d, b, b_r, b_c)
    return {
        "seq_len": seq_len,
        "head_dim": d,
        "dtype_bytes": b,
        "smem_bytes": smem_bytes,
        "block_rows": b_r,
        "block_cols": b_c,
        "query_blocks": -(-seq_len // b_r),
        "unfused_bytes": unfused,
        "fused_bytes": fused,
        "ratio": unfused / fused,
        "footprint_unfused": f_un,
        "footprint_fused": f_fu,
    }


# --- the numerics -------------------------------------------------------------

def online_softmax_attention(
    q: MatrixF, k: MatrixF, v: MatrixF, b_r: int, b_c: int
) -> tuple[MatrixF, list[dict]]:
    """softmax(q k^T / sqrt(d)) v by the fused, blocked online softmax.

    Returns the output and one record per (i, j) block, in kernel order:
    rows [r0, r1), keys [c0, c1), and m, l, O after that block (O still
    unnormalised; the caller divides by l at the end, as the kernel does).
    S and P exist only inside the loop body, one block at a time."""
    nq, nk = len(q), len(k)
    d = len(q[0]) if q else 0
    dv = len(v[0]) if v else 0
    inv = 1.0 / math.sqrt(d) if d else 0.0
    out: MatrixF = [[0.0] * dv for _ in range(nq)]
    steps: list[dict] = []
    for r0 in range(0, nq, b_r):
        r1 = min(r0 + b_r, nq)
        rows = range(r0, r1)
        m = [-math.inf] * (r1 - r0)
        ell = [0.0] * (r1 - r0)
        o = [[0.0] * dv for _ in rows]
        for c0 in range(0, nk, b_c):
            c1 = min(c0 + b_c, nk)
            for li, i in enumerate(rows):
                s_row = [
                    sum(q[i][t] * k[j][t] for t in range(d)) * inv
                    for j in range(c0, c1)
                ]
                m_new = max(m[li], max(s_row))
                p_row = [math.exp(x - m_new) for x in s_row]
                alpha = math.exp(m[li] - m_new)  # exp(-inf) = 0 on the first block
                ell[li] = alpha * ell[li] + sum(p_row)
                o[li] = [
                    alpha * o[li][c]
                    + sum(p_row[jj] * v[c0 + jj][c] for jj in range(c1 - c0))
                    for c in range(dv)
                ]
                m[li] = m_new
            steps.append({
                "rows": (r0, r1), "cols": (c0, c1),
                "m": list(m), "l": list(ell), "o": [list(r) for r in o],
            })
        for li, i in enumerate(rows):
            out[i] = [x / ell[li] for x in o[li]]
    return out, steps

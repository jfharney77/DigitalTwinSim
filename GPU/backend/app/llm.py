"""spec_26: one token step of a toy transformer block, as a chain of matmuls.

Pure like engine.py and mlp.py -- no timers, no IO, same inputs -> same trace.
Every matmul op reuses engine.simulate() unchanged (tiling, bandwidth stalls
and double-buffering apply per op); this module strips the per-op idle/done
bookends, restamps cycle/mac counters onto one continuous trace, and stamps
the op context (op_index/op_count/op_name/step_index — step_index is the
token). Pointwise ops (cache append, softmax, norm, gelu, residual) are one
flash state each.

The point is the KV cache: each decoded token re-reads the whole cache, so
the attention matmuls multiply while the arithmetic intensity falls. The
numerics are real, mlp.py-style — softmax rows genuinely sum to 1, the cache
contents come from running the seeded prompt through Wk/Wv, gelu and the
residuals are actual arithmetic. Honesty note (spec_26 §2): the *drawn*
attention matmuls share their cache-block operand across the N streams, which
under-charges KV traffic — real streams do not share caches. The trace is the
drawing; analyze_llm's Summary is the accounting.
"""

from __future__ import annotations

import math

from .attention import (
    ILLUSTRATIVE_SMEM_BYTES,
    REFERENCE_SMEM,
    SCALE_DTYPE_BYTES,
    SCALE_HEAD_DIM,
    SCALE_SEQ_LENS,
    attention_bytes,
    footprints,
    online_softmax_attention,
    scale_row,
)
from .engine import (
    analyze,
    effective_macs_per_cycle,
    effective_tile_size,
    simulate,
    tensor_multiplier,
)
from .matrices import MatrixF, make_llm_data
from .models import (
    AttentionInfo,
    AttentionScale,
    CoreState,
    FusedBlock,
    GpuProfile,
    LlmInfo,
    MlpOp,
    SimState,
    Summary,
    Workload,
    dtype_bytes,
    state_power_watts,
)

__all__ = ["online_softmax_attention"]  # DCI-044: re-exported for llm callers

WEIGHT_MATMULS = 6  # Q/K/V projections, O, MLP up, MLP down
POINTWISE_OPS = 5  # cache append, softmax, residual+norm, gelu, residual
PREFILL_MATMULS = 8  # the six weight matmuls + one score + one value matmul


# --- the spec_26 §2 arithmetic ------------------------------------------------

def cache_blocks(s: int, n: int) -> int:
    """B = ceil(S/N): square N×N blocks the cache is drawn as."""
    return -(-s // n)


def matmuls_for_token(s: int, n: int) -> int:
    return WEIGHT_MATMULS + 2 * cache_blocks(s, n)


def ops_for_token(s: int, n: int) -> int:
    return matmuls_for_token(s, n) + POINTWISE_OPS


def llm_intensity(n: int, s: int, dtype_bytes: float) -> float:
    """intensity(S) = (6N + 2S) / (b·(12 + 2S)) — MACs per byte at cache
    length S. Starts near the plain matmul's N/2b, falls monotonically for
    every N > 2, floors at 1/b as S → ∞ (spec_26 §2). b is a float since
    spec_23 (fp4 = 0.5 bytes)."""
    return (6 * n + 2 * s) / (dtype_bytes * (12 + 2 * s))


def mac_total_decode(n: int, kv_len: int, steps: int) -> int:
    """Σ over tokens t=1..steps of (6 + 2·ceil((kv_len+t)/N))·N³ (spec_26 §4)."""
    return sum(matmuls_for_token(kv_len + t, n) for t in range(1, steps + 1)) * n**3


def mac_total_prefill(n: int, steps: int) -> int:
    return steps * PREFILL_MATMULS * n**3


# --- DCI-044: fused attention -------------------------------------------------
FUSED_OPS_PER_TOKEN = WEIGHT_MATMULS + 1 + POINTWISE_OPS - 1  # softmax folds in


def fused_block_sizes(workload: Workload) -> tuple[int, int]:
    """(B_r, B_c) the toy trace draws. The toy's on-chip block is the tile
    size T (spec_03: a tile fits by construction), so the tile slider plays
    the part on-chip memory plays at real sizes. Decode draws all N streams
    as one query block over the (drawn-shared) cache; the books count each
    stream as its own single query row."""
    n = workload.n
    t = effective_tile_size(n, workload.tile_size)
    return (n if not workload.prefill else t), t


def mac_total_decode_fused(n: int, kv_len: int, steps: int) -> int:
    """The fused op multiplies only the true cache rows (no square padding):
    Σ_t 6N³ + 2·N·S_t·N, the same MACs analyze_llm's decode books count."""
    return sum(6 * n**3 + 2 * n * n * (kv_len + t) for t in range(1, steps + 1))


def llm_mac_total(workload: Workload) -> int:
    n, steps = workload.n, workload.steps
    if workload.prefill:
        return mac_total_prefill(n, steps)
    if workload.attention == "fused":
        return mac_total_decode_fused(n, workload.kv_len, steps)
    return mac_total_decode(n, workload.kv_len, steps)


# --- tiny pure-python matrix math (rectangular-capable) -----------------------

def matmul(a: MatrixF, b: MatrixF) -> MatrixF:
    """a is p×q, b is q×r → p×r."""
    q = len(b)
    r = len(b[0]) if b else 0
    return [
        [sum(row[k] * b[k][j] for k in range(q)) for j in range(r)] for row in a
    ]


def transpose(a: MatrixF) -> MatrixF:
    return [list(row) for row in zip(*a)]


def add_m(a: MatrixF, b: MatrixF) -> MatrixF:
    return [[x + y for x, y in zip(ra, rb)] for ra, rb in zip(a, b)]


def scale_m(a: MatrixF, f: float) -> MatrixF:
    return [[v * f for v in row] for row in a]


def softmax_rows(a: MatrixF) -> MatrixF:
    """True exp/normalize per row (max-subtracted for stability): every row
    sums to 1 exactly up to float rounding."""
    out: MatrixF = []
    for row in a:
        hi = max(row)
        e = [math.exp(v - hi) for v in row]
        z = sum(e)
        out.append([v / z for v in e])
    return out


def gelu_m(a: MatrixF) -> MatrixF:
    def g(v: float) -> float:
        return 0.5 * v * (1.0 + math.tanh(0.7978845608028654 * (v + 0.044715 * v**3)))

    return [[g(v) for v in row] for row in a]


def layer_norm(a: MatrixF, eps: float = 1e-6) -> MatrixF:
    out: MatrixF = []
    for row in a:
        mean = sum(row) / len(row)
        var = sum((v - mean) ** 2 for v in row) / len(row)
        inv = 1.0 / math.sqrt(var + eps)
        out.append([(v - mean) * inv for v in row])
    return out


def initial_kv_cache(
    n: int, kv_len: int, seed: int = 0
) -> tuple[MatrixF, MatrixF]:
    """The cache contents are true arithmetic: the seeded prompt really run
    through Wk and Wv (spec_26 §1)."""
    _, (_, wk, wv, _, _, _), prompt = make_llm_data(n, kv_len, seed)
    return matmul(prompt, wk), matmul(prompt, wv)


def _rounded(a: MatrixF) -> MatrixF:
    return [[round(v, 2) for v in row] for row in a]


def _pad_rows(rows: MatrixF, n: int) -> MatrixF:
    """Zero-pad a partial cache block to N rows for the square drawing."""
    out = [list(r) for r in rows]
    while len(out) < n:
        out.append([0.0] * n)
    return out


def _cols_padded(a: MatrixF, c0: int, c1: int, n: int) -> MatrixF:
    """Column slice [c0, c1) of each row, zero-padded to N columns."""
    return [row[c0:c1] + [0.0] * (n - (c1 - c0)) for row in a]


# --- trace assembly (mirrors mlp.py) ------------------------------------------

def _pointwise_state(profile: GpuProfile, n: int) -> SimState:
    """All mapped lanes flash for one cycle; memory idle (spec_06 §2 idiom)."""
    total_cores = profile.total_cores()
    active = min(n * n, total_cores)
    return SimState(
        cycle=0,  # restamped by the caller
        phase="compute",
        k=0,
        mac_done=0,  # restamped
        mac_total=0,  # restamped
        mem_active=False,
        core_state=["computing"] * active + ["idle"] * (total_cores - active),
        active_cores=active,
        utilization=(active / total_cores) if total_cores else 0.0,
        # spec_25: lanes flashing, memory idle.
        power_watts=state_power_watts(
            profile.power, profile.bandwidth.bytes_per_cycle,
            active_cores=active, stalled=False,
            mem_active=False, prefetching=False,
        ),
    )


def simulate_llm(
    profile: GpuProfile, workload: Workload
) -> tuple[list[SimState], LlmInfo]:
    """Full decode-run (or prefill-run) trace plus the op/intensity metadata."""
    n = workload.n
    steps = workload.steps  # tokens generated (decode) / prompt blocks (prefill)
    kv0 = workload.kv_len
    prefill = workload.prefill
    db = dtype_bytes(workload.dtype)
    total_cores = profile.total_cores()
    fused = workload.attention == "fused"  # DCI-044
    grand_total = llm_mac_total(workload)
    if fused:
        op_count = steps * FUSED_OPS_PER_TOKEN
    elif prefill:
        op_count = steps * (PREFILL_MATMULS + POINTWISE_OPS)
    else:
        op_count = sum(ops_for_token(kv0 + t, n) for t in range(1, steps + 1))

    x, (wq, wk, wv, wo, wup, wdown), _prompt = make_llm_data(n, kv0, workload.seed)

    # One matmul sub-trace reused for every matmul op: all ops are N×N, and
    # the schedule depends only on (profile, N, T, dtype, double_buffer).
    matmul_workload = workload.model_copy(update={"kind": "matmul"})
    sub_trace = simulate(profile, matmul_workload)[1:-1]  # strip idle/done

    trace: list[SimState] = []
    ops: list[MlpOp] = []
    ops_per_token: list[int] = []
    kv_lens: list[int] = []
    intensities: list[float] = []
    softmax_row: list[float] = []
    cycle = 0
    mac_offset = 0
    token_idx = 0

    def bookend(phase: str, mac_done: int) -> SimState:
        return SimState(
            cycle=cycle, phase=phase, k=0, mac_done=mac_done,  # type: ignore[arg-type]
            mac_total=grand_total, mem_active=False,
            core_state=["idle"] * total_cores, active_cores=0, utilization=0.0,
            power_watts=profile.power.idle_w,  # spec_25: bookends idle
        )

    def add_matmul(name: str, a: MatrixF, b: MatrixF,
                   a_label: str, b_label: str, c_label: str) -> None:
        nonlocal cycle, mac_offset
        op_index = len(ops)
        ops.append(MlpOp(name=name, kind="matmul", a=_rounded(a), b=_rounded(b),
                         a_label=a_label, b_label=b_label, c_label=c_label))
        for s in sub_trace:
            cycle += 1
            trace.append(s.model_copy(update={
                "cycle": cycle,
                "mac_done": mac_offset + s.mac_done,
                "mac_total": grand_total,
                "op_index": op_index,
                "op_count": op_count,
                "op_name": name,
                "step_index": token_idx,
            }))
        mac_offset += n**3

    fused_blocks: list[FusedBlock] = []
    cores_per_sm = profile.cores_per_sm.rows * profile.cores_per_sm.cols
    num_sms = max(1, total_cores // cores_per_sm)
    bpc = profile.bandwidth.bytes_per_cycle
    mma = tensor_multiplier(profile, workload) is not None
    compute_label: CoreState = "mma" if mma else "computing"

    def fused_state(phase: str, k: int, r0: int, r1: int, d: int,
                    label: CoreState, *, block: int, k_tile: int | None,
                    cost: int, op_index: int) -> SimState:
        """One state of the fused op. The query block's output O_i (rows
        r0..r1 by d) lives on one SM, chosen by its block index as spec_03
        assigns tiles; tensor mode lights the whole SM (spec_23)."""
        cs: list[CoreState] = ["idle"] * total_cores
        sm = block % num_sms
        active: set[int] = set()
        if label == "mma":
            active = set(range(sm * cores_per_sm, (sm + 1) * cores_per_sm))
        else:
            for li in range(r1 - r0):
                for j in range(d):
                    active.add(sm * cores_per_sm + (li * d + j) % cores_per_sm)
        for c in active:
            cs[c] = label
        loading = phase == "load"
        return SimState(
            cycle=cycle, phase=phase, k=k,  # type: ignore[arg-type]
            mac_done=mac_offset, mac_total=grand_total,
            mem_active=phase in ("load", "writeback"),
            core_state=cs, active_cores=len(active),
            utilization=len(active) / total_cores if total_cores else 0.0,
            tile_row=block, tile_col=0, k_tile=k_tile,
            stalled=loading, cycle_cost=cost,
            op_index=op_index, op_count=op_count,
            op_name=ops[op_index].name, step_index=token_idx,
            mma=(label == "mma"), ranks_per_step=(d if label == "mma" else None),
            power_watts=state_power_watts(
                profile.power, bpc, active_cores=len(active), stalled=loading,
                mem_active=phase in ("load", "writeback"), prefetching=False,
            ),
        )

    def add_fused(q: MatrixF, kmat: MatrixF, vmat: MatrixF,
                  b_r: int, b_c: int) -> MatrixF:
        """DCI-044: the fused attention op. Per query block i: LOAD Q_i, then
        per key block j a LOAD of K_j and V_j and one compute state for
        S_ij, the online-softmax update and P~·V_j; then WRITE O_i. No state
        writes S or P: they never leave the chip."""
        nonlocal cycle, mac_offset
        op_index = len(ops)
        ops.append(MlpOp(name="attention (fused)", kind="fused",
                         a=_rounded(q), b=_rounded(kmat),
                         a_label="Q", b_label="K", c_label="A"))
        out, blocks = online_softmax_attention(q, kmat, vmat, b_r, b_c)
        d = len(q[0])
        nk = len(kmat)
        by_rows: dict[tuple[int, int], list[dict]] = {}
        for blk in blocks:
            by_rows.setdefault(blk["rows"], []).append(blk)
        for qi, ((r0, r1), row_blocks) in enumerate(by_rows.items()):
            cycle += 1
            q_cost = max(1, math.ceil((r1 - r0) * d * db / bpc))
            trace.append(fused_state("load", 0, r0, r1, d, "loading", block=qi,
                                     k_tile=None, cost=q_cost, op_index=op_index))
            for kj, blk in enumerate(row_blocks):
                c0, c1 = blk["cols"]
                cycle += 1
                kv_cost = max(1, math.ceil(2 * (c1 - c0) * d * db / bpc))
                trace.append(fused_state("load", c0, r0, r1, d, "loading",
                                         block=qi, k_tile=kj, cost=kv_cost,
                                         op_index=op_index))
                cycle += 1
                mac_offset += 2 * (r1 - r0) * (c1 - c0) * d
                trace.append(fused_state("compute", c1, r0, r1, d, compute_label,
                                         block=qi, k_tile=kj, cost=1,
                                         op_index=op_index))
                fused_blocks.append(FusedBlock(
                    op_index=op_index, state_index=len(trace) - 1,
                    row0=r0, row1=r1, col0=c0, col1=c1,
                    m=[round(x, 3) for x in blk["m"]],
                    l=[round(x, 3) for x in blk["l"]],
                    o=[[round(x, 3) for x in row] for row in blk["o"]],
                ))
            cycle += 1
            trace.append(fused_state("writeback", nk, r0, r1, d, "wrote",
                                     block=qi, k_tile=None, cost=1,
                                     op_index=op_index))
        return out

    def add_pointwise(name: str) -> None:
        nonlocal cycle
        op_index = len(ops)
        ops.append(MlpOp(name=name, kind="pointwise"))
        cycle += 1
        trace.append(_pointwise_state(profile, n).model_copy(update={
            "cycle": cycle,
            "mac_done": mac_offset,
            "mac_total": grand_total,
            "op_index": op_index,
            "op_count": op_count,
            "op_name": name,
            "step_index": token_idx,
        }))

    trace.append(bookend("idle", 0))
    if prefill:
        # The prefill *is* the prompt run — the cache starts empty and each
        # step fills a whole N-token block with full operand reuse.
        k_cache: MatrixF = []
        v_cache: MatrixF = []
    else:
        k_cache, v_cache = initial_kv_cache(n, kv0, workload.seed)
    inv_sqrt = 1.0 / math.sqrt(n)

    for t in range(1, steps + 1):
        token_idx = t - 1
        ops_before = len(ops)

        # a1–a3: Q/K/V projections (shared square weights — the batch trick).
        q = matmul(x, wq)
        add_matmul("Q = X·Wq", x, wq, "X", "Wq", "Q")
        k_new = matmul(x, wk)
        add_matmul("K = X·Wk", x, wk, "X", "Wk", "K")
        v_new = matmul(x, wv)
        add_matmul("V = X·Wv", x, wv, "X", "Wv", "V")

        if prefill:
            # a4: the whole block joins the cache at once.
            k_cache.extend([list(r) for r in k_new])
            v_cache.extend([list(r) for r in v_new])
            add_pointwise("cache append")
            s_len = len(k_cache)
        if fused:
            # DCI-044: a5-a7 become one op; S and P never reach memory.
            if not prefill:
                k_cache.append(list(k_new[0]))
                v_cache.append(list(v_new[0]))
                add_pointwise("cache append")
                s_len = len(k_cache)
            kk, vv = (k_new, v_new) if prefill else (k_cache, v_cache)
            b_r, b_c = fused_block_sizes(workload)
            a_mat = add_fused(q, kk, vv, b_r, b_c)
            p = softmax_rows(scale_m(matmul(q, transpose(kk)), inv_sqrt))
            intensities.append(
                n / (2 * db) if prefill else llm_intensity(n, s_len, db)
            )
        elif prefill:
            # a5–a7: attention over the current block only — one ordinary
            # square matmul each, full reuse. This is the whole contrast.
            scores = scale_m(matmul(q, transpose(k_new)), inv_sqrt)
            add_matmul("S = Q·Kᵀ/√N", q, transpose(k_new), "Q", "Kᵀ", "S")
            p = softmax_rows(scores)
            add_pointwise("softmax")
            a_mat = matmul(p, v_new)
            add_matmul("A = P·V", p, v_new, "P", "V", "A")
            intensities.append(n / (2 * db))
        else:
            # a4: one new K,V row joins the (drawn-shared) cache per token.
            k_cache.append(list(k_new[0]))
            v_cache.append(list(v_new[0]))
            add_pointwise("cache append")
            s_len = len(k_cache)  # kv_len + t
            blocks = cache_blocks(s_len, n)
            # a5: scores over the full cache — drawn as B square matmuls.
            scores = scale_m(matmul(q, transpose(k_cache)), inv_sqrt)
            for i in range(blocks):
                kb = _pad_rows(k_cache[i * n:(i + 1) * n], n)
                add_matmul(
                    f"S = Q·Kᵀ/√N (block {i + 1}/{blocks})", q, transpose(kb),
                    "Q", f"K-cache {i + 1}/{blocks}", f"S {i + 1}/{blocks}",
                )
            # a6: real softmax over the true S positions (no padding).
            p = softmax_rows(scores)
            add_pointwise("softmax")
            # a7: weighted values, drawn per cache block.
            for i in range(blocks):
                c1 = min((i + 1) * n, s_len)
                vb = _pad_rows(v_cache[i * n:(i + 1) * n], n)
                add_matmul(
                    f"A = P·V (block {i + 1}/{blocks})",
                    _cols_padded(p, i * n, c1, n), vb,
                    f"P {i + 1}/{blocks}", f"V-cache {i + 1}/{blocks}", "A",
                )
            a_mat = matmul(p, v_cache)
            intensities.append(llm_intensity(n, s_len, db))
        kv_lens.append(s_len)

        # a8–a13: output projection and the MLP, shared with both regimes.
        o = matmul(a_mat, wo)
        add_matmul("O = A·Wo", a_mat, wo, "A", "Wo", "O")
        h = layer_norm(add_m(x, o))
        add_pointwise("H = norm(X + O)")
        z = matmul(h, wup)
        add_matmul("Z = H·Wup", h, wup, "H", "Wup", "Z")
        g = gelu_m(z)
        add_pointwise("G = gelu(Z)")
        m_mat = matmul(g, wdown)
        add_matmul("M = G·Wdown", g, wdown, "G", "Wdown", "M")
        x = add_m(h, m_mat)
        add_pointwise("X' = H + M")

        ops_per_token.append(len(ops) - ops_before)
        softmax_row = list(p[0])
    trace.append(bookend("done", grand_total))

    info = LlmInfo(
        ops=ops,
        ops_per_token=ops_per_token,
        kv_len=kv_lens,
        intensity=intensities,
        softmax_row=softmax_row,
        prefill=prefill,
        fused_blocks=fused_blocks if fused else None,
    )
    return trace, info


def analyze_llm(profile: GpuProfile, workload: Workload) -> Summary:
    """Roofline accounting for the run (spec_26 §2). Decode charges the K and
    V caches read once per token, unshared — the honest books the drawn trace
    under-charges. Prefill uses the engine's ordinary per-matmul accounting
    (full reuse), so the two regimes differ exactly where reality differs."""
    per_op = analyze(profile, workload.model_copy(update={"kind": "matmul"}))
    n = workload.n
    steps = workload.steps
    b = dtype_bytes(workload.dtype)  # float since spec_23 (fp4 = 0.5)
    bw = profile.bandwidth
    # spec_23: tensor mode scales compute throughput only; bytes are bytes.
    eff_macs = effective_macs_per_cycle(profile, workload)

    if workload.prefill:
        k = steps * PREFILL_MATMULS
        return per_op.model_copy(update={
            "bytes_moved": per_op.bytes_moved * k,
            "load_cycles_total": per_op.load_cycles_total * k,
            "compute_cycles_total": per_op.compute_cycles_total * k,
            "serial_cycles": per_op.serial_cycles * k,
            "pipelined_cycles": per_op.pipelined_cycles * k,
        })

    macs = 0
    bytes_moved = 0
    for t in range(1, steps + 1):
        s = workload.kv_len + t
        macs += n * n * (6 * n + 2 * s)
        # (12 + 2s) is even, so this is integral for every dtype incl. fp4.
        bytes_moved += math.ceil(b * n * n * (12 + 2 * s))
    load_cycles = math.ceil(bytes_moved / bw.bytes_per_cycle)
    compute_cycles = math.ceil(macs / eff_macs)
    intensity = macs / bytes_moved if bytes_moved else 0.0
    regime = "memory" if intensity < per_op.ridge_point else "compute"
    # Same pipelining shape as the engine: one un-hideable prologue load
    # (one matmul's A+B tiles), everything else overlapped.
    first_load = max(1, math.ceil(2 * n * n * b / bw.bytes_per_cycle))
    return per_op.model_copy(update={
        "bytes_moved": bytes_moved,
        "load_cycles_total": load_cycles,
        "compute_cycles_total": compute_cycles,
        "arithmetic_intensity": intensity,
        "regime": regime,
        "serial_cycles": load_cycles + compute_cycles,
        "pipelined_cycles": first_load + max(compute_cycles, load_cycles - first_load),
    })


def attention_info(profile: GpuProfile, workload: Workload) -> AttentionInfo:
    """DCI-044: the two attention kernels' memory books.

    For this run (the toy's on-chip block is the tile size T): prefill is one
    head of N tokens at d = N per step; decode is N streams, each one query
    row against its own S_t-row cache (the books do not share caches, as
    analyze_llm's decode books do not). At real sizes: one fp16 head with
    d = 128 on this die's on-chip memory, beside the spec's reference
    capacities. The headline Summary keeps spec_26's matmul accounting in
    both modes; this is the side-by-side ledger."""
    n = workload.n
    b = dtype_bytes(workload.dtype)
    t = effective_tile_size(n, workload.tile_size)
    unfused = fused = 0
    if workload.prefill:
        b_r, b_c = t, t
        nk_last = n
        un1, fu1 = attention_bytes(n, n, n, b, b_r)
        unfused, fused = un1 * workload.steps, fu1 * workload.steps
        f_un, f_fu = footprints(n, n, n, b, b_r, b_c)
        query_blocks = -(-n // b_r)
    else:
        b_r, b_c = 1, t
        nk_last = workload.kv_len + workload.steps
        for step in range(1, workload.steps + 1):
            un1, fu1 = attention_bytes(1, workload.kv_len + step, n, b, 1)
            unfused += n * un1
            fused += n * fu1
        f_un = math.ceil(b * n * nk_last)  # every stream's score row at once
        f_fu = footprints(1, nk_last, n, b, b_r, b_c)[1]
        query_blocks = 1
    smem = profile.smem_bytes_per_sm or ILLUSTRATIVE_SMEM_BYTES
    rows = [
        AttentionScale(**scale_row(s, SCALE_HEAD_DIM, SCALE_DTYPE_BYTES, smem),
                       this_die=True)
        for s in SCALE_SEQ_LENS
    ] + [
        AttentionScale(**scale_row(SCALE_SEQ_LENS[0], SCALE_HEAD_DIM,
                                   SCALE_DTYPE_BYTES, m), this_die=False)
        for m in REFERENCE_SMEM
    ]
    return AttentionInfo(
        mode=workload.attention,
        block_rows=b_r,
        block_cols=b_c,
        query_blocks=query_blocks,
        key_blocks=-(-nk_last // b_c),
        unfused_bytes=unfused,
        fused_bytes=fused,
        footprint_unfused=f_un,
        footprint_fused=f_fu,
        smem_bytes_per_sm=smem,
        smem_sourced=profile.smem_bytes_per_sm is not None,
        scale=rows,
    )


def with_attention(summary: Summary, profile: GpuProfile, workload: Workload) -> Summary:
    """Attach the books when the run is fused or the request asked."""
    if workload.kind != "llm_decode" or not (
        workload.attention == "fused" or workload.attention_books
    ):
        return summary
    return summary.model_copy(update={"attention": attention_info(profile, workload)})

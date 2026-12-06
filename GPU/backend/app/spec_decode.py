"""DCI-045: speculative decoding. A draft buys tokens with idle arithmetic.

Pure like engine.py: no IO, no clock, no `random` (a seeded LCG instead), same
inputs -> same trace.

The closed form (independence model: each draft token is accepted with the
same probability alpha, independently):

    E[tokens per pass] = sum_{i=0..k} alpha^i = (1 - alpha^(k+1)) / (1 - alpha)
    time per pass      = k c + v(k)           (in plain decode steps)
    speedup S(k)       = E[tokens] / (k c + v(k))

c is a draft token's cost and v(k) the target's k+1-row verification pass,
both relative to one plain decode step. The spec's table uses a constant
v(k) = 1 + (k + 1) eps; the twin takes v(k) from the engine's own cost of the
pass (`pass_cost`), so it bends upward once the pass's intensity crosses the
die's ridge point.

The numerics are real. The target is spec_26's one-block network run on one
sequence, with an output head over a vocabulary of N tokens and an embedding
per token. The draft is the same network with seeded noise of scale
`draft_noise` on its six block weights, which is what makes its proposals
sometimes wrong (a kinder draft than a real smaller model: same architecture,
same vocabulary; the page says so). Its cost is a stated illustrative
DRAFT_COST of a plain step, as for a draft about a twentieth of the target's
size. Verification uses the standard rejection rule: accept proposal x with
probability min(1, p(x)/q(x)); on a reject, sample from max(0, p - q)
normalised, and stop. If every proposal is accepted, sample one more token
from the target. The emitted tokens are then distributed exactly as the
target's own samples (tested by frequency).
"""

from __future__ import annotations

import math

from .engine import effective_macs_per_cycle
from .llm import (
    add_m,
    gelu_m,
    initial_kv_cache,
    layer_norm,
    matmul,
    scale_m,
    softmax_rows,
    transpose,
)
from .matrices import MatrixF, make_llm_data
from .models import (
    GpuProfile,
    LlmInfo,
    MlpOp,
    SimState,
    SpecInfo,
    SpecK,
    SpecPass,
    Workload,
    dtype_bytes,
    state_power_watts,
)

DRAFT_COST = 0.05  # c: illustrative, a draft ~1/20 the target's size
LOGIT_SCALE = 1.0  # sharpens the toy's output distribution (illustrative)
K_RANGE = range(1, 9)


# --- the closed form ----------------------------------------------------------

def expected_tokens(alpha: float, k: int) -> float:
    """sum_{i=0..k} alpha^i: accepted prefix plus the target's own token."""
    if alpha >= 1.0:
        return float(k + 1)
    return (1.0 - alpha ** (k + 1)) / (1.0 - alpha)


def speedup(alpha: float, k: int, c: float, v: float) -> float:
    return expected_tokens(alpha, k) / (k * c + v)


def best_k(alpha: float, c: float, v_of_k) -> int:
    """The k in 1..8 with the highest speedup (the smaller k on a tie)."""
    return max(K_RANGE, key=lambda k: (round(speedup(alpha, k, c, v_of_k(k)), 12), -k))


# --- seeded sampling ----------------------------------------------------------

class Lcg:
    """64-bit linear congruential generator (Knuth's MMIX constants); top 53
    bits as a uniform in [0, 1). Deterministic and pure."""

    def __init__(self, seed: int) -> None:
        self.state = (seed * 0x9E3779B97F4A7C15 + 1) % 2**64

    def uniform(self) -> float:
        self.state = (6364136223846793005 * self.state + 1442695040888963407) % 2**64
        return (self.state >> 11) / 2**53


def sample(dist: list[float], u: float) -> int:
    acc = 0.0
    for i, w in enumerate(dist):
        acc += w
        if u < acc:
            return i
    return max(i for i, w in enumerate(dist) if w > 0)


def residual(p: list[float], q: list[float]) -> list[float]:
    r = [max(0.0, a - b) for a, b in zip(p, q)]
    z = sum(r)
    return [x / z for x in r] if z > 0 else list(p)


def accept_or_resample(
    p: list[float], q: list[float], x: int, u_accept: float, u_resample: float
) -> tuple[bool, int, float]:
    """The rejection rule for one proposal x drawn from q. Returns (accepted,
    the token to emit, the acceptance probability min(1, p(x)/q(x)))."""
    ratio = min(1.0, p[x] / q[x]) if q[x] > 0 else 1.0
    if u_accept < ratio:
        return True, x, ratio
    return False, sample(residual(p, q), u_resample), ratio


# --- the toy language model ---------------------------------------------------

def _lcg_matrix(rows: int, cols: int, seed: int, scale: float) -> MatrixF:
    g = Lcg(seed)
    return [[scale * (2.0 * g.uniform() - 1.0) for _ in range(cols)] for _ in range(rows)]


def _rms(a: MatrixF) -> float:
    vals = [v for row in a for v in row]
    return math.sqrt(sum(v * v for v in vals) / len(vals)) if vals else 0.0


def draft_weights(weights: tuple, noise: float, seed: int) -> tuple:
    """Target block weights plus seeded noise of scale noise·rms(W)."""
    out = []
    for idx, w in enumerate(weights):
        e = _lcg_matrix(len(w), len(w[0]), seed * 101 + idx + 7, 1.0)
        r = noise * _rms(w)
        out.append([[v + r * d for v, d in zip(rw, re)] for rw, re in zip(w, e)])
    return tuple(out)


def forward_row(x_row: list[float], weights: tuple, k_cache: MatrixF,
                v_cache: MatrixF) -> tuple[list[float], list[float], list[float]]:
    """spec_26's block on one position: returns (output row, its K row, its
    V row). The caller appends K and V to the cache when it keeps them."""
    wq, wk, wv, wo, wup, wdown = weights
    n = len(x_row)
    x = [x_row]
    q, k, v = matmul(x, wq), matmul(x, wk), matmul(x, wv)
    kc, vc = k_cache + [k[0]], v_cache + [v[0]]
    p = softmax_rows(scale_m(matmul(q, transpose(kc)), 1.0 / math.sqrt(n)))
    o = matmul(matmul(p, vc), wo)
    h = layer_norm(add_m(x, o))
    out = add_m(h, matmul(gelu_m(matmul(h, wup)), wdown))
    return out[0], k[0], v[0]


def next_token_dist(out_row: list[float], w_out: MatrixF) -> list[float]:
    logits = matmul([out_row], w_out)
    return softmax_rows(scale_m(logits, LOGIT_SCALE))[0]


class ToyLm:
    """One sequence through the toy network: target, draft, head, embedding."""

    def __init__(self, n: int, kv_len: int, seed: int, noise: float) -> None:
        x, weights, _ = make_llm_data(n, kv_len, seed)
        self.n = n
        self.target = weights
        self.draft = draft_weights(weights, noise, seed)
        self.w_out = _lcg_matrix(n, n, seed * 31 + 3, 1.0)
        # The draft's output head is perturbed the same way: after the
        # block's layer norm, block-weight noise alone barely moves q.
        self.d_out = draft_weights((self.w_out,), noise, seed + 17)[0]
        self.embed = _lcg_matrix(n, n, seed * 31 + 5, 1.0)
        kc, vc = initial_kv_cache(n, kv_len, seed)
        self.first_input = list(x[0])
        self.t_cache = ([list(r) for r in kc], [list(r) for r in vc])
        # The draft's own cache: the same prompt through its own Wk and Wv.
        _, _, prompt = make_llm_data(n, kv_len, seed)
        self.d_cache = (matmul(prompt, self.draft[1]), matmul(prompt, self.draft[2]))

    def dist(self, weights, x_row, cache):
        out, k, v = forward_row(x_row, weights, cache[0], cache[1])
        head = self.w_out if weights is self.target else self.d_out
        return next_token_dist(out, head), k, v


def speculative_pass(lm: ToyLm, x_in: list[float], k: int, rng: Lcg):
    """One pass from input row x_in. Returns (emitted tokens, proposals,
    ratios, accepted count, last target distribution). Commits the kept K/V
    rows to both caches."""
    # Draft k tokens autoregressively on a scratch copy of its cache.
    dk, dv = list(lm.d_cache[0]), list(lm.d_cache[1])
    inputs = [x_in]
    proposals: list[int] = []
    qs: list[list[float]] = []
    d_rows: list[tuple] = []
    for _ in range(k):
        q, kr, vr = lm.dist(lm.draft, inputs[-1], (dk, dv))
        dk.append(kr)
        dv.append(vr)
        d_rows.append((kr, vr))
        tok = sample(q, rng.uniform())
        proposals.append(tok)
        qs.append(q)
        inputs.append(lm.embed[tok])
    # The target scores all k+1 positions (one pass; sequential here, the
    # same numbers a batched pass gives).
    tk, tv = list(lm.t_cache[0]), list(lm.t_cache[1])
    ps: list[list[float]] = []
    t_rows: list[tuple] = []
    for row in inputs:
        p, kr, vr = lm.dist(lm.target, row, (tk, tv))
        tk.append(kr)
        tv.append(vr)
        t_rows.append((kr, vr))
        ps.append(p)
    emitted: list[int] = []
    ratios: list[float] = []
    accepted = 0
    for i, x in enumerate(proposals):
        ok, tok, ratio = accept_or_resample(ps[i], qs[i], x, rng.uniform(), rng.uniform())
        ratios.append(ratio)
        emitted.append(tok)
        if not ok:
            break
        accepted += 1
    if accepted == k:
        emitted.append(sample(ps[k], rng.uniform()))
    # Keep the K/V rows of the inputs consumed: x_in and the accepted tokens.
    keep = accepted + 1
    lm.t_cache = (lm.t_cache[0] + [r[0] for r in t_rows[:keep]],
                  lm.t_cache[1] + [r[1] for r in t_rows[:keep]])
    d_keep = d_rows[:keep] if keep <= k else d_rows
    lm.d_cache = (lm.d_cache[0] + [r[0] for r in d_keep],
                  lm.d_cache[1] + [r[1] for r in d_keep])
    if keep > k:
        # every proposal accepted: the draft never saw its last token's input
        q, kr, vr = lm.dist(lm.draft, inputs[-1], lm.d_cache)
        lm.d_cache = (lm.d_cache[0] + [kr], lm.d_cache[1] + [vr])
    return emitted, proposals, ratios, accepted, ps[min(accepted, k)]


def run_passes(n: int, kv_len: int, seed: int, noise: float, k: int, passes: int):
    """The numerics alone (no trace): one SpecPass per pass."""
    lm = ToyLm(n, kv_len, seed, noise)
    rng = Lcg(seed + 1)
    x_in = lm.first_input
    out: list[SpecPass] = []
    last_p: list[float] = []
    for _ in range(passes):
        s0 = len(lm.t_cache[0])
        emitted, props, ratios, acc, last_p = speculative_pass(lm, x_in, k, rng)
        out.append(SpecPass(proposed=props, ratio=[round(r, 4) for r in ratios],
                            accepted=acc, emitted=emitted, kv_len=s0))
        x_in = lm.embed[emitted[-1]]
    return out, last_p


# --- the engine's cost of a pass ----------------------------------------------

def pass_cost(profile: GpuProfile, workload: Workload, rows: int, s: int):
    """(load cycles, compute cycles, bytes, MACs) for a target pass over
    `rows` positions with a cache of s rows: the six weight matrices read
    once, each position's activations in and out of each, the K and V cache
    read once; rows·(6N² + 2·s·N) MACs. The arithmetic overlaps the read
    (spec_05's pipelining): the pass costs pass_cycles() = L + max(1, C - L),
    flat while the read dominates and rising once the arithmetic does."""
    n = workload.n
    b = dtype_bytes(workload.dtype)
    nbytes = math.ceil(b * (6 * n * n + 12 * rows * n + 2 * s * n))
    macs = rows * (6 * n * n + 2 * s * n)
    load = max(1, math.ceil(nbytes / profile.bandwidth.bytes_per_cycle))
    comp = max(1, math.ceil(macs / effective_macs_per_cycle(profile, workload)))
    return load, comp, nbytes, macs


def pass_cycles(load: int, comp: int) -> int:
    """A load state of `load` cycles, then the arithmetic the load did not
    hide (at least one cycle): max(load, comp), plus one when load-bound."""
    return load + max(1, comp - load)


def verify_cost(profile: GpuProfile, workload: Workload, k: int, s: int) -> float:
    """v(k): the k+1-row pass in plain decode steps at cache length s."""
    l1, c1, _, _ = pass_cost(profile, workload, 1, s)
    lk, ck, _, _ = pass_cost(profile, workload, k + 1, s)
    return pass_cycles(lk, ck) / pass_cycles(l1, c1)


# --- the trace ----------------------------------------------------------------

def simulate_speculative(
    profile: GpuProfile, workload: Workload
) -> tuple[list[SimState], LlmInfo, SpecInfo, dict]:
    n, k = workload.n, workload.speculative_k
    passes = workload.steps
    spec_passes, last_p = run_passes(n, workload.kv_len, workload.seed,
                                     workload.draft_noise, k, passes)
    total = profile.total_cores()
    cps = profile.cores_per_sm.rows * profile.cores_per_sm.cols
    bpc = profile.bandwidth.bytes_per_cycle
    draft_lanes = max(1, round(DRAFT_COST * min(n * n, total)))

    # MACs first, so every state can carry the run's macTotal.
    plan = []
    mac_total = 0
    for sp in spec_passes:
        s = sp.kv_len + 1
        l1, c1, b1, m1 = pass_cost(profile, workload, 1, s)
        d_cycles = max(1, math.ceil(DRAFT_COST * pass_cycles(l1, c1)))
        d_macs = math.ceil(DRAFT_COST * m1)
        lv, cv, bv, mv = pass_cost(profile, workload, k + 1, s)
        plan.append((s, d_cycles, d_macs, lv, max(1, cv - lv), bv, mv, cv))
        mac_total += k * d_macs + mv

    trace: list[SimState] = []
    ops: list[MlpOp] = []
    cycle = 0
    mac = 0

    def state(phase, lanes, label, cost, op_index, step, stalled=False, mem=False):
        cs = ["idle"] * total
        for c in lanes:
            cs[c] = label
        return SimState(
            cycle=cycle, phase=phase, k=0, mac_done=mac, mac_total=mac_total,
            mem_active=mem, core_state=cs, active_cores=len(lanes),
            utilization=len(lanes) / total if total else 0.0,
            stalled=stalled, cycle_cost=cost,
            op_index=op_index, op_count=passes * (k + 2),
            op_name=ops[op_index].name if op_index is not None else None,
            step_index=step,
            power_watts=state_power_watts(profile.power, bpc, active_cores=len(lanes),
                                          stalled=stalled, mem_active=mem,
                                          prefetching=False),
        )

    trace.append(state("idle", [], "idle", 1, None, None))
    trace[0] = trace[0].model_copy(update={"power_watts": profile.power.idle_w})
    tokens = 0
    spent = 0
    plain = 0
    bytes_total = 0
    load_total = comp_total = 0
    for pi, (sp, (s, d_cycles, d_macs, lv, cv, bv, mv, c_full)) in enumerate(
            zip(spec_passes, plan)):
        for i in range(k):
            ops.append(MlpOp(name=f"draft {i + 1}/{k}", kind="pointwise"))
            cycle += 1
            mac += d_macs
            trace.append(state("compute", list(range(draft_lanes)), "computing",
                               d_cycles, len(ops) - 1, pi))
        rows_cells = min((k + 1) * n, cps)
        ops.append(MlpOp(name=f"verify {k + 1} positions", kind="pointwise"))
        cycle += 1
        trace.append(state("load", list(range(rows_cells)), "loading", lv,
                           len(ops) - 1, pi, stalled=True, mem=True))
        cycle += 1
        mac += mv
        trace.append(state("compute", list(range(rows_cells)), "computing", cv,
                           len(ops) - 1, pi))
        marks = "".join("✓" for _ in range(sp.accepted)) + ("✗" if sp.accepted < k else "")
        ops.append(MlpOp(name=f"accept {sp.accepted} of {k} {marks} + 1", kind="pointwise"))
        cycle += 1
        trace.append(state("compute", list(range(min(n * n, total))), "computing", 1,
                           len(ops) - 1, pi))
        tokens += len(sp.emitted)
        spent += k * d_cycles + lv + cv + 1  # the accept state's cycle too
        plain += sum(
            pass_cycles(*pass_cost(profile, workload, 1, s + j)[:2])
            for j in range(len(sp.emitted))
        )
        bytes_total += bv + k * math.ceil(DRAFT_COST * pass_cost(profile, workload, 1, s)[2])
        load_total += lv
        comp_total += c_full + k * d_cycles
    cycle += 1
    done = state("done", [], "idle", 1, None, None)
    trace.append(done.model_copy(update={"mac_done": mac_total,
                                         "power_watts": profile.power.idle_w}))

    proposed = sum(len(sp.proposed) for sp in spec_passes)
    evaluated = sum(len(sp.ratio) for sp in spec_passes)
    accepted = sum(sp.accepted for sp in spec_passes)
    # Per tested position: after a rejection the rest are never tested, so
    # dividing by every proposal would understate alpha.
    alpha = accepted / evaluated if evaluated else 0.0
    s0 = workload.kv_len + 1
    by_k = [
        SpecK(k=kk, verify_cost=verify_cost(profile, workload, kk, s0),
              expected_tokens=expected_tokens(alpha, kk),
              speedup=speedup(alpha, kk, DRAFT_COST, verify_cost(profile, workload, kk, s0)))
        for kk in K_RANGE
    ]
    spec_out = SpecInfo(
        k=k, draft_noise=workload.draft_noise, draft_cost=DRAFT_COST,
        passes=passes, proposed=proposed, evaluated=evaluated, accepted=accepted,
        measured_alpha=alpha, tokens=tokens, tokens_per_pass=tokens / passes,
        expected_tokens_per_pass=expected_tokens(alpha, k),
        cycles_per_token=spent / tokens, plain_cycles_per_token=plain / tokens,
        speedup_vs_plain_decode=(plain / tokens) / (spent / tokens),
        best_k=best_k(alpha, DRAFT_COST, lambda kk: verify_cost(profile, workload, kk, s0)),
        by_k=by_k,
    )
    ops_per = [k + 2] * passes
    info = LlmInfo(
        ops=ops, ops_per_token=ops_per,
        kv_len=[sp.kv_len for sp in spec_passes],
        intensity=[p[6] / p[5] for p in plan],
        softmax_row=list(last_p), prefill=False, spec_passes=spec_passes,
    )
    summary_fields = {
        "bytes_moved": bytes_total,
        "load_cycles_total": load_total,
        "compute_cycles_total": comp_total,
        "arithmetic_intensity": mac_total / bytes_total if bytes_total else 0.0,
        "serial_cycles": load_total + comp_total,
        "pipelined_cycles": spent,  # what the trace's states cost
    }
    return trace, info, spec_out, summary_fields

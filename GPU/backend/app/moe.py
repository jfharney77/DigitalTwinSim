"""DCI-208: a mixture-of-experts layer: capacity, router skew, placement. Pure.

Two halves, both proved or bounded in GPU/spec_moe.md.

**The scale case** (64 experts, top-8, 8 GPUs, 32,768 tokens). The router
gives each token k distinct experts; q_e is the chance a token picks expert
e, so sum q = k. Tokens are independent, so expert e's load is exactly
Binomial(T, q_e) (Lemma 1) and the dropped fraction needs only the q_e.

    D(cf) = sum_e E[(X_e - C)+] / (T k),   C = ceil(cf T k / E)

`expected_drop` evaluates it with the normal closed form (Lemma 2) or the
exact binomial sum. `place` assigns experts to GPUs; `replicas` counts the
copies a one-expert-per-GPU layout needs.

**The drawn case** (four experts, two per die, the pipeline's two dies).
Each die gates its half of the tokens (engine.simulate, M x N x 4), the
chosen token rows cross the link (an `exchange` state), each expert runs one
M x N x N matmul on its die (M = its token count, or the capacity C when
padded), and the rows cross back. A real expert is a two-matrix MLP; one
matmul keeps the trace short and changes no comparison here.

The trace is one logical sequence, as in pipeline.py: ops in order of start
time, each state tagged with its die. The clock that counts is the timeline
in MoeInfo, where the two dies overlap.
"""

from __future__ import annotations

import functools
import math

from .engine import simulate
from .leveling import L
from .models import (
    GpuProfile,
    MoeExpert,
    MoeInfo,
    MoeOp,
    MoeParams,
    MoeScaleRow,
    SimState,
    Workload,
)

# The scale case (GPU/spec_moe.md, "Worked tables").
SCALE_EXPERTS = 64
SCALE_TOP_K = 8
SCALE_GPUS = 8
SCALE_TOKENS = 32_768
SCALE_HIDDEN = 7_168  # illustrative hidden width
SCALE_DTYPE_BYTES = 2  # bf16
SCALE_SKEWS = (0.0, 0.25, 0.5, 0.7)
SCALE_CFS = (1.0, 1.25, 1.5, 2.0)

# The drawn case.
EXPERTS = 4
DIES = 2
BIAS_SCALE = 2.0  # how strongly skew tilts the toy gate toward expert 0
MAX_TOKENS = 8
_BITS = {"fp32": 32, "fp16": 16, "bf16": 16, "int8": 8, "fp8": 8, "fp4": 4}


# --- the router's marginals ---------------------------------------------------

def router_q(experts: int, k: int, s: float) -> list[float]:
    """q_e proportional to rank^-s with sum k and no q_e above 1: an expert
    that would exceed 1 is pinned there and the rest rescaled."""
    if not 1 <= k <= experts:
        raise ValueError("need 1 <= k <= experts")
    weights = [(r + 1) ** -s for r in range(experts)]
    pinned = 0
    while True:
        rest = sum(weights[pinned:])
        scale = (k - pinned) / rest
        if pinned < experts and weights[pinned] * scale > 1.0 + 1e-12:
            pinned += 1
            continue
        return [1.0] * pinned + [w * scale for w in weights[pinned:]]


# --- padded mode: expected overflow -------------------------------------------

def capacity(cf: float, tokens: int, k: int, experts: int) -> int:
    """Slots per expert: ceil(cf times the fair share)."""
    return math.ceil(cf * tokens * k / experts - 1e-9)


def overflow_normal(mean: float, sd: float, cap: int) -> float:
    """E[(X - C)+] for X normal (Lemma 2)."""
    if sd == 0.0:
        return max(mean - cap, 0.0)
    z = (cap - mean) / sd
    density = math.exp(-z * z / 2) / math.sqrt(2 * math.pi)
    upper = 0.5 * math.erfc(z / math.sqrt(2))
    return sd * (density - z * upper)


def overflow_exact(tokens: int, p: float, cap: int) -> float:
    """E[(X - C)+] for X ~ Binomial(tokens, p): the first term by log-gamma,
    the rest by the ratio recurrence, out to 12 spreads past the mean."""
    mean = tokens * p
    if cap >= tokens:
        return 0.0
    if p >= 1.0:
        return float(tokens - cap)
    if p <= 0.0:
        return 0.0
    sd = math.sqrt(tokens * p * (1 - p))
    if cap + 1 < mean - 12 * sd:
        return mean - cap  # nothing lands below the capacity
    lo = cap + 1
    hi = min(tokens, max(cap, int(mean)) + int(12 * sd) + 2)
    if lo > hi:
        return 0.0
    pmf = math.exp(
        math.lgamma(tokens + 1) - math.lgamma(lo + 1) - math.lgamma(tokens - lo + 1)
        + lo * math.log(p) + (tokens - lo) * math.log1p(-p)
    )
    total = 0.0
    for x in range(lo, hi + 1):
        total += (x - cap) * pmf
        pmf *= (tokens - x) / (x + 1) * p / (1 - p)
    return total


def _drop_at(q: list[float], tokens: int, cap: int, method: str) -> float:
    routed = tokens * sum(q)
    if method == "exact":
        return sum(overflow_exact(tokens, p, cap) for p in q) / routed
    if method != "normal":
        raise ValueError(f"unknown method {method!r}")
    return sum(
        overflow_normal(tokens * p, math.sqrt(tokens * p * max(0.0, 1 - p)), cap)
        for p in q
    ) / routed


def expected_drop(
    q: list[float], tokens: int, cf: float, method: str = "normal"
) -> float:
    """Expected fraction of routed tokens dropped at capacity factor cf."""
    k = round(sum(q))
    return _drop_at(q, tokens, capacity(cf, tokens, k, len(q)), method)


def deterministic_drop(q: list[float], tokens: int, cf: float) -> float:
    """What would be dropped if every load sat at its mean (Theorem 1's
    lower bound)."""
    k = round(sum(q))
    cap = capacity(cf, tokens, k, len(q))
    return sum(max(tokens * p - cap, 0.0) for p in q) / (tokens * k)


def noise_bound(experts: int, tokens: int, k: int) -> float:
    """Most the randomness adds to the deterministic overflow:
    sqrt(E / (2 pi T k)). Skew does not appear in it. Proved for the normal
    law; GPU/spec_moe.md says how far it is proved for the binomial."""
    return math.sqrt(experts / (2 * math.pi * tokens * k))


def cf_for_drop(
    q: list[float], tokens: int, eps: float, method: str = "normal"
) -> float:
    """Smallest capacity factor whose expected drop is below eps, found by
    bisection on the whole number of slots."""
    k = round(sum(q))
    fair = tokens * k / len(q)
    lo, hi = 0, tokens  # a capacity of T drops nothing
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if _drop_at(q, tokens, mid, method) < eps:
            hi = mid
        else:
            lo = mid
    return hi / fair


# --- dropless mode: placement -------------------------------------------------

def place(
    q: list[float], gpus: int, how: str, per_gpu: int | None = None
) -> list[int]:
    """GPU of each expert. "index" keeps neighbours together (experts are in
    hotness order), "round_robin" deals them out, "lpt" gives the next
    hottest to the least-loaded GPU. per_gpu caps how many experts LPT may
    put on one GPU (a memory limit)."""
    experts = len(q)
    if how == "index":
        size = math.ceil(experts / gpus)
        return [e // size for e in range(experts)]
    if how == "round_robin":
        return [e % gpus for e in range(experts)]
    if how != "lpt":
        raise ValueError(f"unknown placement {how!r}")
    load = [0.0] * gpus
    held = [0] * gpus
    out = [0] * experts
    for e in sorted(range(experts), key=lambda i: (-q[i], i)):
        g = min(
            (g for g in range(gpus) if per_gpu is None or held[g] < per_gpu),
            key=lambda g: (load[g], g),
        )
        out[e] = g
        load[g] += q[e]
        held[g] += 1
    return out


def gpu_loads(q: list[float], gpus: int, assignment: list[int]) -> list[float]:
    load = [0.0] * gpus
    for p, g in zip(q, assignment):
        load[g] += p
    return load


def busiest_ratio(q: list[float], gpus: int, assignment: list[int]) -> float:
    """Busiest GPU's expected load over the mean."""
    return max(gpu_loads(q, gpus, assignment)) / (sum(q) / gpus)


def replicas(q: list[float], k: int, gpus: int) -> list[int]:
    """Copies each expert needs so that no copy carries more than one GPU's
    fair share of the load (T k / G)."""
    return [max(1, math.ceil(gpus * p / k - 1e-9)) for p in q]


def all_to_all_bytes(
    tokens: int, k: int, hidden: int, gpus: int, dtype_bytes: int
) -> int:
    """Dispatch plus combine, per GPU per layer."""
    return round(2 * (tokens / gpus) * k * hidden * dtype_bytes * (1 - 1 / gpus))


@functools.lru_cache(maxsize=1)
def scale_rows() -> tuple[MoeScaleRow, ...]:
    rows = []
    e, k, g, t = SCALE_EXPERTS, SCALE_TOP_K, SCALE_GPUS, SCALE_TOKENS
    for s in SCALE_SKEWS:
        q = router_q(e, k, s)
        drops = [expected_drop(q, t, cf) for cf in SCALE_CFS]
        cf1 = cf_for_drop(q, t, 0.01)
        lpt = place(q, g, "lpt")
        lpt_ratio = busiest_ratio(q, g, lpt)
        copies = replicas(q, k, e)
        rows.append(MoeScaleRow(
            skew=s,
            hottest_over_fair=max(q) * e / k,
            drop_cf100=drops[0], drop_cf125=drops[1],
            drop_cf150=drops[2], drop_cf200=drops[3],
            cf_for_one_percent=cf1,
            busiest_index=busiest_ratio(q, g, place(q, g, "index")),
            busiest_round_robin=busiest_ratio(q, g, place(q, g, "round_robin")),
            busiest_lpt=lpt_ratio,
            busiest_lpt_equal=busiest_ratio(q, g, place(q, g, "lpt", e // g)),
            max_experts_on_a_gpu_lpt=max(lpt.count(i) for i in range(g)),
            padded_over_lpt=cf1 / lpt_ratio,
            one_per_gpu_hottest=max(q) * e / k,
            replicas_hottest=max(copies),
            expert_copies=sum(copies),
        ))
    return tuple(rows)


# --- the drawn case -----------------------------------------------------------

def _value(seed: int, i: int, j: int, stream: int) -> float:
    """A fixed pseudo-random number in [-1, 1): a splitmix64 step over the
    indices, so the trace never touches a random generator."""
    mask = (1 << 64) - 1
    z = (seed * 1_000_003 + i * 7_919 + j * 104_729 + stream * 15_485_863) & mask
    z = (z + 0x9E3779B97F4A7C15) & mask
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & mask
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & mask
    return ((z ^ (z >> 31)) >> 11) / float(1 << 52) - 1.0


def route(tokens: int, hidden: int, moe: MoeParams) -> list[list[int]]:
    """Each token's top-k experts: gate scores X W_g from seeded matrices,
    plus a bias of -BIAS_SCALE * skew * ln(rank) toward low-numbered experts."""
    seed = moe.router_seed
    x = [[_value(seed, i, j, 1) for j in range(hidden)] for i in range(tokens)]
    w = [[_value(seed, j, e, 2) for e in range(EXPERTS)] for j in range(hidden)]
    picks = []
    for row in x:
        score = [
            sum(row[j] * w[j][e] for j in range(hidden))
            - BIAS_SCALE * moe.skew * math.log(e + 1)
            for e in range(EXPERTS)
        ]
        picks.append(sorted(sorted(range(EXPERTS), key=lambda e: (-score[e], e))[: moe.top_k]))
    return picks


def _notes(moe: MoeParams) -> list[str]:
    if moe.mode == "padded":
        first = L(
            standard=(
                "Padded mode: every expert runs the same number of token slots, "
                "the capacity. A token that finds its expert full is dropped and "
                "goes on unchanged through the residual connection."),
            novice=(
                "Padded mode gives every expert the same number of seats. A token "
                "that arrives after the seats are taken is not processed by that "
                "expert: it simply carries on as it was. Empty seats are still "
                "computed, as zeros."),
            technical=(
                "Capacity mode: static C per expert, overflow dropped to the "
                "residual, underfill padded."),
        )
    else:
        first = L(
            standard=(
                "Dropless mode: every routed token is computed, so each die does "
                "the work its experts happen to receive and the layer waits for "
                "the busiest die."),
            novice=(
                "Dropless mode processes every token. The experts then have "
                "unequal queues, and the layer is finished only when the die with "
                "the most work is finished."),
            technical=(
                "Dropless: per-die load L_g as routed; layer latency is max_g L_g."),
        )
    skew = L(
        standard=(
            "The skew control is a teaching knob. A router trained with a balance "
            "loss is close to fair on average and uneven batch by batch."),
        novice=(
            "The skew slider is made up to teach with: it pushes tokens toward "
            "the first experts. Real routers are trained to share the work "
            "evenly on average, and still come out uneven on any one batch."),
        expert=(
            "Skew is a Zipf bias, not a measured router; balance-loss routers sit "
            "near s = 0 in expectation."),
    )
    placement = L(
        standard=(
            "Placement only moves work in dropless mode. When padded, every die "
            "runs two experts at capacity wherever they are, so placement changes "
            "only which bytes cross the link."),
        novice=(
            "Moving experts between dies evens out the work only in dropless "
            "mode. In padded mode each die has two experts with the same number "
            "of seats, so moving them changes only what travels on the link."),
        expert=(
            "Padded: per-die compute is (E/G)C regardless of placement; only the "
            "all-to-all pattern moves."),
    )
    return [first, skew, placement]


def simulate_moe(
    profile: GpuProfile, workload: Workload, moe: MoeParams
) -> tuple[list[SimState], MoeInfo]:
    """The two-die trace of one MoE layer. The caller has checked that the
    profile has a link and that N is at most MAX_TOKENS."""
    n = workload.n  # tokens, and the hidden width d
    total_cores = profile.total_cores()
    picks = route(n, n, moe)
    half = (n + 1) // 2
    die_of_token = [0 if t < half else 1 for t in range(n)]
    routed_to = [[t for t in range(n) if e in picks[t]] for e in range(EXPERTS)]
    routed = n * moe.top_k
    padded = moe.mode == "padded"
    cap = capacity(moe.capacity_factor, n, moe.top_k, EXPERTS) if padded else None
    kept = [r[:cap] if padded else r for r in routed_to]
    rows_run = [cap if padded else len(k) for k in kept]
    # The toy's LPT places on this batch's own counts, two experts per die;
    # a real system places on measured history.
    die_of = place(
        [float(len(r)) for r in routed_to], DIES, moe.placement, EXPERTS // DIES
    )

    base = workload.model_copy(update={
        "kind": "matmul", "gpus": 1, "pipeline": None, "microbatches": 1,
        "roofline": False, "waves": False, "banks": False, "thermal": False,
        "wear": False, "pdn": False,
    })

    @functools.lru_cache(maxsize=None)
    def matmul(rows: int, depth: int, cols: int) -> tuple[SimState, ...]:
        w = base.model_copy(update={
            "n": cols,
            "m": 0 if rows == cols else rows,
            "k_dim": 0 if depth == cols else depth,
        })
        return tuple(simulate(profile, w)[1:-1])

    def cost(states: tuple[SimState, ...]) -> int:
        return sum(s.cycle_cost for s in states)

    gate_rows = [half, n - half]
    gate = [matmul(rows, n, EXPERTS) for rows in gate_rows]
    expert = [matmul(rows, n, n) if rows else () for rows in rows_run]
    gate_cycles = [cost(g) for g in gate]
    expert_cycles = [cost(x) for x in expert]
    die_cycles = [
        sum(expert_cycles[e] for e in range(EXPERTS) if die_of[e] == d)
        for d in range(DIES)
    ]

    link = profile.link
    assert link is not None  # main.py refuses linkless profiles
    bits = _BITS[workload.dtype]
    # Rows that cross, by the die they are sent to; the combine sends the
    # same rows the other way. The link is full duplex.
    crossing = [0] * DIES
    for e in range(EXPERTS):
        for t in kept[e]:
            if die_of_token[t] != die_of[e]:
                crossing[die_of[e]] += 1
    row_bytes = math.ceil(n * bits / 8)
    moved = sum(crossing) * row_bytes
    xfer = math.ceil(max(crossing) * row_bytes / link.bytes_per_cycle)

    mac_total = sum(rows * n * EXPERTS for rows in gate_rows) + sum(
        rows * n * n for rows in rows_run
    )
    trace = [SimState(
        cycle=0, phase="idle", k=0, mac_done=0, mac_total=mac_total,
        mem_active=False, core_state=["idle"] * total_cores, active_cores=0,
        utilization=0.0, power_watts=profile.power.idle_w,
    )]
    timeline: list[MoeOp] = []
    mac_done = 0

    def emit(states, die: int) -> tuple[int, int]:
        nonlocal mac_done
        first = len(trace)
        before = mac_done
        for s in states:
            trace.append(s.model_copy(update={
                "cycle": len(trace), "gpu": die, "mac_total": mac_total,
                "mac_done": before + s.mac_done,
            }))
        if states:
            mac_done = trace[-1].mac_done
        return first, len(trace) - 1

    def exchange() -> tuple[int, int]:
        first = len(trace)
        if xfer:
            trace.append(trace[-1].model_copy(update={
                "cycle": first, "phase": "exchange", "gpu": None,
                "stalled": True, "mem_active": False, "prefetching": False,
                "cycle_cost": xfer, "core_state": ["idle"] * total_cores,
                "active_cores": 0, "utilization": 0.0, "k": 0, "mma": False,
                "ranks_per_step": None, "tile_row": None, "tile_col": None,
                "k_tile": None,
                "power_watts": profile.power.idle_w
                + profile.power.byte_w * link.bytes_per_cycle,
            }))
        return first, len(trace) - 1

    for die in range(DIES):
        first, last = emit(gate[die], die)
        timeline.append(MoeOp(
            op="gate", die=die, rows=gate_rows[die], start=0,
            end=gate_cycles[die], first_state=first, last_state=last,
        ))
    clock = max(gate_cycles)
    first, last = exchange()
    timeline.append(MoeOp(
        op="dispatch", rows=sum(crossing), start=clock, end=clock + xfer,
        first_state=first, last_state=last,
    ))
    clock += xfer

    starts = []
    for die in range(DIES):
        t = clock
        for e in range(EXPERTS):
            if die_of[e] == die and expert[e]:
                starts.append((t, die, e))
                t += expert_cycles[e]
    for start, die, e in sorted(starts):
        first, last = emit(expert[e], die)
        timeline.append(MoeOp(
            op="expert", die=die, expert=e, rows=rows_run[e], start=start,
            end=start + expert_cycles[e], first_state=first, last_state=last,
        ))
    clock += max(die_cycles)
    first, last = exchange()
    timeline.append(MoeOp(
        op="combine", rows=sum(crossing), start=clock, end=clock + xfer,
        first_state=first, last_state=last,
    ))
    step_cycles = clock + xfer
    trace.append(trace[0].model_copy(update={
        "cycle": len(trace), "phase": "done", "mac_done": mac_total,
    }))

    one_die = cost(matmul(n, n, EXPERTS)) + sum(expert_cycles)
    processed = sum(len(k) for k in kept)
    padded_rows = sum(rows_run) - processed
    info = MoeInfo(
        experts=EXPERTS, tokens=n, hidden=n, capacity=cap,
        routed=routed, processed=processed, dropped=routed - processed,
        picks=picks,
        expert_rows=[
            MoeExpert(
                expert=e, die=die_of[e], routed=len(routed_to[e]),
                processed=len(kept[e]), dropped=len(routed_to[e]) - len(kept[e]),
                rows_run=rows_run[e], cycles=expert_cycles[e],
            )
            for e in range(EXPERTS)
        ],
        die_cycles=die_cycles,
        gate_cycles=gate_cycles,
        transfer_cycles=[xfer, xfer],
        transfer_bytes=[moved, moved],
        step_cycles=step_cycles,
        one_die_cycles=one_die,
        speedup=one_die / step_cycles,
        padded_rows=padded_rows,
        timeline=timeline,
        scale=list(scale_rows()),
        scale_all_to_all_bytes=all_to_all_bytes(
            SCALE_TOKENS, SCALE_TOP_K, SCALE_HIDDEN, SCALE_GPUS, SCALE_DTYPE_BYTES
        ),
        notes=_notes(moe),
    )
    return trace, info

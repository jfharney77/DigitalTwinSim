"""When SHARP pays, and which jobs get its trees (DCI-358).

Three ways to run one all-reduce of n bytes among p endpoints, costed in the
usual latency-plus-per-byte form (Thakur, Rabenseifner and Gropp, 2005; cited
from memory, not re-read):

    ring    2(p-1) a + ((p-1)/p) n (2 beta + gamma)
    RHD     2 log2(p) a + ((p-1)/p) n (2 beta + gamma)     p a power of two
    SHARP   alpha_e + 2 d alpha_h + d alpha_r + n beta

with a = alpha_e + h alpha_h. Then the selector (the cheapest that is
available), and an exact allocation of the switches' aggregation trees among
jobs, beside two greedy rules that get it wrong.

Pure closed forms; nothing here feeds the fabric trace, whose typed 1,600 and
2,900 Gb/s are left as they are and read against this model in ``TraceReading``.
Every time constant is an ESTIMATE, so the microseconds are illustrative and
the ratios are what to read. ``tools/collective_tables.py`` is a second
implementation that shares no code with this one; ``tests/test_collective.py``
compares them. The derivation is in ``spec_collective.md``.
"""

from __future__ import annotations

from .leveling import L
from .models import (
    CollectiveConstant,
    CollectiveCost,
    CollectiveLimit,
    CollectiveResponse,
    CollectiveSweep,
    SharpAllocation,
    SharpJob,
    TraceFit,
    TraceReading,
)

LINE_GBPS = 800            # sourced: NVIDIA's Quantum-X800 page, read 2026-12-18
SWITCH_PORTS = 144         # sourced: the same page
EFFICIENCY = 0.95          # estimate: headers, FEC and flow control overhead
ALPHA_ENDPOINT_US = 2.0    # estimate: one message through the endpoint's stack
ALPHA_HOP_US = 0.5         # estimate: one switch, port to port
ALPHA_REDUCE_US = 0.3      # estimate: one switch level's reduction pipeline
GAMMA_TB_PER_S = 3.0       # estimate: a memory-bound add on the GPU
LEAF_DOWN_PORTS = SWITCH_PORTS // 2   # assumption: half the ports face down
MAX_ENDPOINTS = LEAF_DOWN_PORTS ** 2  # the two-level tree this model covers

# Sourced, read 2026-12-18:
#   https://www.nvidia.com/en-us/networking/products/infiniband/quantum-x800/
#     144 ports of 800 Gb/s, SHARP v4.
#   https://networking-docs.nvidia.com/sharpum/3.16.0/nvidia-sharp-collective-library
#     the two streaming-aggregation sizes below.
#   https://networking-docs.nvidia.com/sharpum/3.16.0/general-information
#     trees per switch for Quantum and Quantum-2; none listed for Quantum-3.
#   https://networking-docs.nvidia.com/sharpum/3.16.0/using-nvidia-sharp-with-nvidia-nccl
#     one streaming flow per HCA rail.
SAT_MAX_BYTES = 1_073_741_792   # one streaming-aggregation message
SAT_THRESHOLD_BYTES = 16_384    # below this the library does not stream

KIB, MIB, GIB = 1024, 1024 ** 2, 1024 ** 3
US_PER_BYTE = 1e6 / (EFFICIENCY * LINE_GBPS / 8 * 1e9)   # beta
ADD_US_PER_BYTE = 1e6 / (GAMMA_TB_PER_S * 1e12)          # gamma

# The fabric trace's typed pair (engine.py, collective and sharp steps).
TRACE_HOST_GBPS = 1600
TRACE_SHARP_GBPS = 2900
# The reading this page adopts for it: a small job with large buckets, summed
# over a node's rails. NVIDIA's NCCL plugin runs one streaming flow per rail.
READ_ENDPOINTS = 8
READ_BUCKET_BYTES = 64 * MIB
READ_RAILS = 4             # estimate: four 800 Gb/s ports on a node

TABLE = (
    (8, 64 * KIB), (8, 64 * MIB), (8, GIB), (64, MIB), (64, GIB),
    (512, 64 * KIB), (512, 64 * MIB), (4096, 64 * KIB), (4096, GIB),
)
SWEEP_ENDPOINTS = (8, 64, 512, 4096)
SWEEP_BYTES = tuple(16 * KIB * 4 ** k for k in range(9))   # 16 KiB to 1 GiB


def hops(p: int) -> int:
    """Switches a message crosses: one under a leaf, else leaf, spine, leaf."""
    return 1 if p <= LEAF_DOWN_PORTS else 3


def tree_depth(p: int) -> int:
    """Levels of switches in the aggregation tree: smallest d with 72^d >= p."""
    d = 1
    while LEAF_DOWN_PORTS ** d < p:
        d += 1
    return d


def is_power_of_two(p: int) -> bool:
    return p >= 2 and p & (p - 1) == 0


def _check(p: int, n: int) -> None:
    if not 2 <= p <= MAX_ENDPOINTS:
        raise ValueError(f"p must be 2 to {MAX_ENDPOINTS}, got {p}")
    if n <= 0:
        raise ValueError(f"n must be positive, got {n}")


def message_us(p: int) -> float:
    return ALPHA_ENDPOINT_US + hops(p) * ALPHA_HOP_US


def host_us_per_byte(p: int) -> float:
    """Two passes on the wire and one through the adder, for (p-1)/p of n."""
    return (p - 1) / p * (2 * US_PER_BYTE + ADD_US_PER_BYTE)


def ring_latency_us(p: int) -> float:
    return 2 * (p - 1) * message_us(p)


def rhd_latency_us(p: int) -> float | None:
    if not is_power_of_two(p):
        return None
    return 2 * (p.bit_length() - 1) * message_us(p)


def sharp_latency_us(p: int) -> float:
    d = tree_depth(p)
    return ALPHA_ENDPOINT_US + 2 * d * ALPHA_HOP_US + d * ALPHA_REDUCE_US


def ring_us(p: int, n: int) -> float:
    _check(p, n)
    return ring_latency_us(p) + host_us_per_byte(p) * n


def rhd_us(p: int, n: int) -> float | None:
    _check(p, n)
    latency = rhd_latency_us(p)
    return None if latency is None else latency + host_us_per_byte(p) * n


def sharp_us(p: int, n: int) -> float:
    _check(p, n)
    return sharp_latency_us(p) + US_PER_BYTE * n


def best_host(p: int, n: int) -> tuple[str, float]:
    """The cheaper of ring and RHD; the ring on a tie."""
    ring, rhd = ring_us(p, n), rhd_us(p, n)
    if rhd is not None and rhd < ring:
        return "rhd", rhd
    return "ring", ring


def select(p: int, n: int, sharp_available: bool = True) -> str:
    """What a collective library would run: the cheapest it is allowed."""
    name, t = best_host(p, n)
    if sharp_available and sharp_us(p, n) < t:
        return "sharp"
    return name


def gbps(n: int, t_us: float) -> float:
    """Payload reduced per second at one port."""
    return 8 * n / t_us / 1000


def cost(p: int, n: int) -> CollectiveCost:
    ring, rhd, sharp = ring_us(p, n), rhd_us(p, n), sharp_us(p, n)
    host, host_t = best_host(p, n)
    return CollectiveCost(
        p=p,
        bytes=n,
        ring_us=round(ring, 1),
        rhd_us=None if rhd is None else round(rhd, 1),
        sharp_us=round(sharp, 1),
        host=host,
        chosen=select(p, n),
        ring_over_sharp=round(ring / sharp, 2),
        rhd_over_sharp=None if rhd is None else round(rhd / sharp, 2),
        speedup=round(host_t / sharp, 2),
        host_gbps=round(gbps(n, host_t), 1),
        sharp_gbps=round(gbps(n, sharp), 1),
        over_sat_max=n > SAT_MAX_BYTES,
    )


# --- The two lemmas ------------------------------------------------------------

def limit_ratio(p: int) -> float:
    """Lemma 1. Host time over SHARP time as n grows: the latencies vanish and
    what is left is (p-1)/p (2 + gamma/beta)."""
    return host_us_per_byte(p) / US_PER_BYTE


def half_bytes(latency_us: float, us_per_byte: float) -> float:
    """Lemma 2. The message at which latency equals the per-byte cost."""
    return latency_us / us_per_byte


def limit(p: int) -> CollectiveLimit:
    rhd = rhd_latency_us(p)
    per_byte = host_us_per_byte(p)
    return CollectiveLimit(
        p=p,
        hops=hops(p),
        tree_depth=tree_depth(p),
        limit_ratio=round(limit_ratio(p), 4),
        ring_half_bytes=round(half_bytes(ring_latency_us(p), per_byte)),
        rhd_half_bytes=None if rhd is None else round(half_bytes(rhd, per_byte)),
        sharp_half_bytes=round(half_bytes(sharp_latency_us(p), US_PER_BYTE)),
    )


# --- Reading the trace's pair --------------------------------------------------

def fit_bytes(p: int, against: str, ratio: float) -> float | None:
    """The n at which host time over SHARP time equals ``ratio``, by bisection.
    The quotient falls steadily from latency over latency to Lemma 1's limit,
    so there is one such n or none."""
    latency = ring_latency_us(p) if against == "ring" else rhd_latency_us(p)
    if latency is None:
        return None
    per_byte = host_us_per_byte(p)

    def quotient(n: float) -> float:
        return (latency + per_byte * n) / (sharp_latency_us(p) + US_PER_BYTE * n)

    if not (limit_ratio(p) < ratio < latency / sharp_latency_us(p)):
        return None
    lo, hi = 0.0, 1.0
    while quotient(hi) > ratio:
        hi *= 2
    for _ in range(200):
        mid = (lo + hi) / 2
        if quotient(mid) > ratio:
            lo = mid
        else:
            hi = mid
    return hi


def trace_reading() -> TraceReading:
    ratio = TRACE_SHARP_GBPS / TRACE_HOST_GBPS
    fits = []
    for p in range(2, 65):
        for against in ("ring", "rhd"):
            n = fit_bytes(p, against, ratio)
            if n is None:
                continue
            sharp_rate = 8 * n / (sharp_latency_us(p) + US_PER_BYTE * n) / 1000
            fits.append(TraceFit(
                p=p, against=against, bytes=round(n),
                ports=round(TRACE_SHARP_GBPS / sharp_rate, 2),
            ))
    read = cost(READ_ENDPOINTS, READ_BUCKET_BYTES)
    ring_rate = gbps(READ_BUCKET_BYTES, ring_us(READ_ENDPOINTS, READ_BUCKET_BYTES))
    return TraceReading(
        host_gbps=TRACE_HOST_GBPS,
        sharp_gbps=TRACE_SHARP_GBPS,
        ratio=ratio,
        fits=fits,
        endpoints=READ_ENDPOINTS,
        bucket_bytes=READ_BUCKET_BYTES,
        rails=READ_RAILS,
        model_host_gbps=round(READ_RAILS * ring_rate),
        model_sharp_gbps=round(READ_RAILS * read.sharp_gbps),
        unit=(
            "Gb/s of all-reduce payload finished at one node, summed over "
            f"its {READ_RAILS} ports (an estimate; the trace does not say)"
        ),
    )


# --- Allocating the trees ------------------------------------------------------

def saving_ms(p: int, n: int, per_step: int) -> float:
    """What a tree saves one training step: every all-reduce in it, best host
    algorithm against SHARP."""
    return per_step * (best_host(p, n)[1] - sharp_us(p, n)) / 1000


def _fits(footprint: list[str], left: dict[str, int]) -> bool:
    return all(left[s] >= 1 for s in footprint)


def solve_exact(
    weights: list[float], footprints: list[list[str]], capacity: dict[str, int]
) -> tuple[list[int], float]:
    """Every subset of the jobs, as a bit mask; keep the feasible one that
    saves most. Ties go to the lowest mask. At most 16 jobs."""
    count = len(weights)
    if count > 16:
        raise ValueError("exact search is for 16 jobs or fewer")
    best_mask, best_value = 0, 0.0
    for mask in range(1 << count):
        used: dict[str, int] = {}
        value, ok = 0.0, True
        for j in range(count):
            if not mask >> j & 1:
                continue
            value += weights[j]
            for s in footprints[j]:
                used[s] = used.get(s, 0) + 1
                if used[s] > capacity[s]:
                    ok = False
        if ok and value > best_value + 1e-12:
            best_mask, best_value = mask, value
    return [j for j in range(count) if best_mask >> j & 1], best_value


def solve_greedy(
    weights: list[float],
    footprints: list[list[str]],
    capacity: dict[str, int],
    per_slot: bool = False,
) -> tuple[list[int], float]:
    """Take jobs while they fit, biggest saving first, or biggest saving per
    switch slot first."""
    def key(j: int) -> tuple[float, int]:
        w = weights[j] / len(footprints[j]) if per_slot else weights[j]
        return (-w, j)

    left = dict(capacity)
    taken, value = [], 0.0
    for j in sorted(range(len(weights)), key=key):
        if _fits(footprints[j], left):
            for s in footprints[j]:
                left[s] -= 1
            taken.append(j)
            value += weights[j]
    return sorted(taken), value


# (id, endpoints, bucket bytes, all-reduces per step, footprint)
_FOUR_LEAVES = {"leaf-1": 1, "leaf-2": 1, "leaf-3": 1, "leaf-4": 1, "spine": 2}
_EXAMPLES = (
    (
        "biggest-first-fails",
        "Three jobs, four leaves: the biggest job first is the wrong rule",
        _FOUR_LEAVES,
        (
            ("A", 256, 64 * MIB, 16, ["leaf-1", "leaf-2", "leaf-3", "leaf-4", "spine"]),
            ("B", 128, 64 * MIB, 12, ["leaf-1", "leaf-2", "spine"]),
            ("C", 128, 64 * MIB, 12, ["leaf-3", "leaf-4", "spine"]),
        ),
    ),
    (
        "per-slot-fails",
        "Two jobs, two leaves: the most saving per slot first is wrong too",
        {"leaf-1": 1, "leaf-2": 1, "spine": 2},
        (
            ("X", 64, 64 * MIB, 8, ["leaf-1"]),
            ("Y", 128, 64 * MIB, 12, ["leaf-1", "leaf-2", "spine"]),
        ),
    ),
)


def _names(ids: list[str]) -> str:
    return " and ".join(ids) if ids else "nothing"


def allocation(example: tuple) -> SharpAllocation:
    eid, title, capacity, specs = example
    weights = [saving_ms(p, n, k) for _, p, n, k, _ in specs]
    footprints = [fp for *_, fp in specs]
    ids = [s[0] for s in specs]
    exact, exact_value = solve_exact(weights, footprints, capacity)
    greedy, greedy_value = solve_greedy(weights, footprints, capacity)
    ratio, ratio_value = solve_greedy(weights, footprints, capacity, per_slot=True)
    worse_value, worse_rule, worse = min(
        (greedy_value, "the biggest saving first", greedy),
        (ratio_value, "the most saving per slot first", ratio),
    )
    gain = 100 * (exact_value / worse_value - 1)
    pick = lambda chosen: [ids[j] for j in chosen]
    return SharpAllocation(
        id=eid,
        title=title,
        capacity=dict(capacity),
        jobs=[
            SharpJob(
                id=jid, endpoints=p, bucket_bytes=n, per_step=k, footprint=list(fp),
                saving_ms_per_step=round(w, 2),
                saving_per_slot_ms=round(w / len(fp), 2),
            )
            for (jid, p, n, k, fp), w in zip(specs, weights)
        ],
        chosen=pick(exact),
        saved_ms_per_step=round(exact_value, 2),
        greedy_chosen=pick(greedy),
        greedy_saved_ms=round(greedy_value, 2),
        ratio_chosen=pick(ratio),
        ratio_saved_ms=round(ratio_value, 2),
        gain_percent=round(gain, 1),
        summary=(
            f"Taking {worse_rule} gives trees to {_names(pick(worse))} and saves "
            f"{worse_value:.2f} ms a step. The best choice is {_names(pick(exact))}: "
            f"{exact_value:.2f} ms, {gain:.0f}% more."
        ),
    )


# --- The served answer ----------------------------------------------------------

def _constants() -> list[CollectiveConstant]:
    c = CollectiveConstant
    nvidia = "NVIDIA's Quantum-X800 page, read 2026-12-18"
    sharp_um = "NVIDIA SHARP 3.16.0 user manual, read 2026-12-18"
    return [
        c(label="Port speed", value=LINE_GBPS, unit="Gb/s", basis="sourced", note=nvidia),
        c(label="Ports on a Q3400", value=SWITCH_PORTS, unit="ports", basis="sourced", note=nvidia),
        c(label="Ports facing down on a leaf", value=LEAF_DOWN_PORTS, unit="ports",
          basis="assumption", note="Half of 144, as in a fat tree that does not block."),
        c(label="Share of the line rate that is payload", value=EFFICIENCY * 100, unit="%",
          basis="estimate", note="Headers, error correction and flow control take the rest."),
        c(label="Endpoint cost per message", value=ALPHA_ENDPOINT_US, unit="µs",
          basis="estimate", note="No ConnectX-8 message rate was found to derive it from."),
        c(label="One switch, port to port", value=ALPHA_HOP_US, unit="µs",
          basis="estimate", note="No port-to-port latency for the Q3400 was found."),
        c(label="Reduction pipeline, per switch level", value=ALPHA_REDUCE_US, unit="µs",
          basis="estimate", note="Not published."),
        c(label="Adding on the GPU", value=GAMMA_TB_PER_S, unit="TB/s",
          basis="estimate", note="A memory-bound add."),
        c(label="Largest streaming message", value=SAT_MAX_BYTES, unit="bytes",
          basis="sourced", note=sharp_um + ": 32 bytes less than 1 GiB."),
        c(label="Smallest message the library streams by default", value=SAT_THRESHOLD_BYTES,
          unit="bytes", basis="sourced", note=sharp_um + ": SHARP_COLL_SAT_THRESHOLD."),
        c(label="Ports on a node, for reading the trace", value=READ_RAILS, unit="ports",
          basis="estimate",
          note="NVIDIA's NCCL plugin runs one streaming flow per port; four is this page's guess."),
    ]


def collective() -> CollectiveResponse:
    return CollectiveResponse(
        constants=_constants(),
        unit="Gb/s of all-reduce payload finished at one 800 Gb/s port",
        table=[cost(p, n) for p, n in TABLE],
        sweeps=[
            CollectiveSweep(p=p, rows=[cost(p, n) for n in SWEEP_BYTES])
            for p in SWEEP_ENDPOINTS
        ],
        limits=[limit(p) for p in SWEEP_ENDPOINTS],
        trace=trace_reading(),
        allocations=[allocation(e) for e in _EXAMPLES],
        capacity_note=(
            "The capacities are teaching values. NVIDIA's SHARP 3.16.0 manual "
            "gives the first Quantum switch one active streaming tree per "
            "switch, which is the 1 used for the leaves here, and Quantum-2 "
            "one per port. It lists no figure for the Quantum-3 switch in the "
            "Q3400."
        ),
        note=L(
            novice=(
                "Many graphics processors (GPUs) training one model must keep "
                "adding up their numbers. They can pass them around among "
                "themselves, which takes two trips for every number: one to "
                "add, one to share the total. Or the switches can do the "
                "adding, which takes one trip. So for big batches of numbers "
                "the switches are about twice as fast, and never much more. "
                "For small batches the time goes on waiting for each hand-off, "
                "and the GPUs need many hand-offs while the switches need a "
                "few, so the gain is far bigger. A switch can do this for only "
                "a few jobs at once, so someone has to choose which jobs. "
                "Giving it to the biggest job first can be the wrong choice. "
                "The timings on this page are estimates, not measurements."
            ),
            plain=(
                "An all-reduce adds up the same list of numbers from every "
                "GPU and gives each one the total. Done by the GPUs, every "
                "number crosses the network twice. Done by the switches "
                "(SHARP), it crosses once. That makes SHARP about 2 times "
                "faster for large messages, whatever the job size. For small "
                "messages the fixed delay per hand-off matters more than the "
                "bytes, and SHARP has far fewer hand-offs, so it wins by much "
                "more. Each switch can hold only a few jobs' adding trees. "
                "Picking jobs for them by size alone can waste them. The "
                "times shown are estimates."
            ),
            standard=(
                "SHARP removes the second pass of an all-reduce, not the "
                "first, so for large messages it is about 2 times faster than "
                "the best the endpoints can do, at any job size. For small "
                "messages latency decides, and the gain grows with the number "
                "of endpoints. A job gets this only if every switch under it "
                "has a free aggregation tree, and handing trees to the biggest "
                "job first can leave time on the table. Every time constant "
                "here is an estimate: read the ratios, not the microseconds."
            ),
            technical=(
                "Ring and recursive halving-doubling (RHD) both move "
                "2(p-1)/p of the message per endpoint; streaming aggregation "
                "moves it once, so the large-message gain tends to "
                "2(p-1)/p plus a small term for the endpoint's add. Below a "
                "few MiB the latency terms dominate: 2(p-1) messages for the "
                "ring, 2 log2 p for RHD, one trip up and down the tree for "
                "SHARP. Tree slots per switch are a packing constraint, a "
                "0/1 knapsack in several dimensions, solved here by "
                "enumeration beside two greedy rules. Constants are estimates."
            ),
            expert=(
                "α–β–γ costs: ring 2(p−1)a, RHD 2·log2(p)·a, both plus "
                "((p−1)/p)·n·(2β+γ); SHARP α_e + 2dα_h + dα_r + nβ. Limit "
                "ratio (p−1)/p·(2 + γ/β). Tree allocation is a "
                "multidimensional 0/1 knapsack; exact by enumeration. "
                "Estimated constants."
            ),
        ),
    )

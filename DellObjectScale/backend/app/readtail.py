"""How long a read across a chunk's fragments takes, and when a parity
hedge pays (DCI-138).

A sealed 128 MB chunk is 12 data and 4 coding fragments on different nodes.
A read that spans the chunk waits for every data fragment it touches, so it
finishes at the **maximum** of the per-node read times. Because the code is
maximum-distance separable, any 12 of the 16 fragments rebuild the chunk, so
a reader may issue ``12 + r`` fragment reads (``r <= 4``) and finish on the
twelfth reply. This module computes what that buys and what it costs.

Model (time unit: one fragment's mean service time ``T_s``):

* Each node is an M/M/1 server at utilisation ``rho``. A read's time there is
  exponential with rate ``theta = 1 - rho`` (in units of ``1 / T_s``).
* Slowness that is not load is a mixture: with probability ``s`` a node read
  is ``m`` times slower, ``F(t) = (1-s)(1-e^(-theta t)) + s(1-e^(-theta t/m))``
  (``fragment_cdf``). The trace step uses one named slow node instead: a
  node whose every read is ``m`` times slower (``slow_node_cdf``).
* A read that needs ``k`` of ``n`` issued fragments finishes at the k-th
  order statistic. For identical fragments that is the binomial sum
  (``k_of_n_cdf``); for a mix it is the Poisson-binomial ``at_least``.
* Hedging adds load. An eager hedge issues ``12 + r`` reads for a request
  that touches ``w`` data fragments, so every node's utilisation becomes
  ``rho (12 + r) / w`` with no cancellation (the safe side). It must stay
  below 1, and at ``w = 1`` it cannot.
* A delayed hedge issues the 12 plain reads and, if any is still out at
  ``t_h`` (the single-read 95th percentile), ``r`` parity reads. Its extra
  load is ``r / 12`` times the share of reads still open at ``t_h``. Every
  time in the model scales with ``1 / theta``, so that share does not depend
  on the load and the spec's load fixed point converges on its first step:
  ``rho' = rho (1 + r * open / 12)`` exactly.

What is claimed and what is not. Dell's papers describe the 12 + 4 layout
and say parity is read only to re-create a missing data fragment. They say
nothing about issuing parity reads speculatively, so hedging is shown as a
**design option the code allows, not documented ObjectScale behaviour**, and
the plain read stays the product's default. ``T_s``, the slow fraction, the
slow factor and the load are estimates. That data fragments are contiguous
slices of the chunk (so a 4 MB frame touches one) is this twin's reading.

Pure: arithmetic only, no IO, no clock, no random numbers. The seeded
simulation and the independent re-computation live in
``scripts/hedge_tables.py`` and ``tests/test_readtail.py``.
"""

from __future__ import annotations

import math

from .anatomy import NODE_COUNT
from .engine import CHUNK_MB, CODING_FRAGMENTS, DATA_FRAGMENTS, OBJECT_MB, placement
from .models import ReadOption, ReadPlan, ReadStat, ReadTailResponse

# --- estimates ---------------------------------------------------------------

#: One fragment's mean service time, ms, by node type. Estimates: a
#: 10.7 MB fragment at about 200 MB/s plus a seek on a disk node, at about
#: 3 GB/s on an NVMe node. Dell publishes no per-node read figure.
T_S_MS: dict[str, float] = {"disk": 60.0, "flash": 4.0}
T_S_ESTIMATED = True
#: The trace step's node utilisation. Illustrative.
TRACE_LOAD = 0.5
#: How much slower a slow node read is. Illustrative (a disk in retry, a
#: node busy rebalancing, a garbage-collection pause).
SLOW_FACTOR = 10.0
#: Share of node reads that are slow in the ``reads`` setting. Illustrative.
SLOW_SHARE = 0.02
#: The percentile the twin reports and plans for.
QUANTILE = 0.99
#: The delayed hedge fires at this single-read percentile.
HEDGE_AT = 0.95
#: Loads the panel can be set to.
PANEL_LOADS: tuple[float, ...] = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.85, 0.9)
#: Slowness settings: none, a share of all node reads, or one named node.
SLOWNESS: tuple[str, ...] = ("none", "reads", "node")

#: A 128 MB shard read touches every data fragment.
WIDE = DATA_FRAGMENTS
#: Data fragment ``SLOW_FRAGMENT`` (1-based) sits on the slow node in the
#: trace step; ``placement()`` puts it on node 7 of 16.
SLOW_FRAGMENT = 7

NOTE = (
    "A design option the erasure code allows, not documented ObjectScale "
    "behaviour: Dell's papers say parity is read only to re-create a missing "
    "data fragment. Times are in units of one fragment's mean service time "
    "(an estimate), loads and slowness are illustrative, and each node is "
    "modelled as an M/M/1 queue."
)


# --- fragments and widths ----------------------------------------------------


def fragment_mb() -> float:
    return CHUNK_MB / DATA_FRAGMENTS


def fragments_touched(offset_mb: float, size_mb: float) -> int:
    """Data fragments a byte range of a chunk touches, reading the 12 data
    fragments as contiguous slices of the chunk (this twin's reading)."""
    if size_mb <= 0:
        return 0
    f = fragment_mb()
    first = math.floor(offset_mb / f + 1e-12)
    last = math.ceil((offset_mb + size_mb) / f - 1e-12) - 1
    return min(DATA_FRAGMENTS, last) - first + 1


# --- distributions ------------------------------------------------------------


def fragment_cdf(t: float, rho: float, s: float = 0.0, m: float = SLOW_FACTOR) -> float:
    """P(one fragment read done by t), t in T_s, under the slow mixture."""
    if t <= 0:
        return 0.0
    theta = 1.0 - rho
    return (1 - s) * (1 - math.exp(-theta * t)) + s * (1 - math.exp(-theta * t / m))


def slow_node_cdf(t: float, rho: float, m: float = SLOW_FACTOR) -> float:
    """P(a read on a node m times slower is done by t)."""
    return fragment_cdf(t, rho, 1.0, m)


def k_of_n_cdf(t: float, k: int, n: int, rho: float, s: float = 0.0,
               m: float = SLOW_FACTOR) -> float:
    """P(at least k of n identical, independent fragment reads are done by t):
    the k-th order statistic's CDF."""
    p = fragment_cdf(t, rho, s, m)
    return sum(math.comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(k, n + 1))


def at_least(k: int, probs: list[float]) -> float:
    """P(at least k of independent events with these probabilities happen):
    the Poisson-binomial tail, by dynamic programming."""
    if k <= 0:
        return 1.0
    dist = [1.0]  # dist[j] = P(exactly j so far)
    for p in probs:
        nxt = [0.0] * (len(dist) + 1)
        for j, d in enumerate(dist):
            nxt[j] += d * (1 - p)
            nxt[j + 1] += d * p
        dist = nxt
    return sum(dist[k:])


def quantile(cdf, q: float, rel: float = 1e-10) -> float:
    """Smallest t with cdf(t) >= q, by bisection with a doubling bracket.
    ``cdf`` must be continuous, non-decreasing and reach 1."""
    hi = 1.0
    while cdf(hi) < q:
        hi *= 2.0
    lo = 0.0
    while hi - lo > rel * hi:
        mid = (lo + hi) / 2
        if cdf(mid) < q:
            lo = mid
        else:
            hi = mid
    return hi


def mean_k_of_n(k: int, n: int, rho: float) -> float:
    """E[T_(k:n)] for healthy exponential reads: the gaps between successive
    completions are exponential with rates n*theta, (n-1)*theta, ..., so the
    k-th completion is the sum of the first k gaps."""
    theta = 1.0 - rho
    return sum(1.0 / i for i in range(n - k + 1, n + 1)) / theta


# --- read options -------------------------------------------------------------


def _cdf_for(slow: str, s_override: float | None = None, m: float = SLOW_FACTOR):
    """(per-fragment CDF for a fragment that is slow-by-name or not)."""
    s = SLOW_SHARE if slow == "reads" else 0.0
    if s_override is not None:
        s = s_override

    def cdf(t: float, rho: float, named_slow: bool) -> float:
        if named_slow:
            return slow_node_cdf(t, rho, m)
        return fragment_cdf(t, rho, s, m)

    return cdf


def _slow_flags(width: int, extra: int, slow: str) -> list[bool]:
    """Which issued reads land on the named slow node: data fragment 7 when
    the read touches it; parity reads sit on nodes 13 to 16 and are healthy."""
    flags = [slow == "node" and i + 1 == SLOW_FRAGMENT for i in range(width)]
    return flags + [False] * extra


def _p99(cdf, q: float) -> float:
    return round(quantile(cdf, q), 2)


def plain_option(width: int, rho: float, slow: str, *, s: float | None = None,
                 m: float = SLOW_FACTOR, q: float = QUANTILE) -> ReadOption:
    f = _cdf_for(slow, s, m)
    flags = _slow_flags(width, 0, slow)

    def cdf(t: float) -> float:
        return at_least(width, [f(t, rho, x) for x in flags])

    return ReadOption(id="plain", kind="plain", extra=0, issued=width,
                      load=round(rho, 4), stable=rho < 1, p99=_p99(cdf, q))


def eager_option(width: int, r: int, rho: float, slow: str, *, s: float | None = None,
                 m: float = SLOW_FACTOR, q: float = QUANTILE) -> ReadOption:
    """Issue 12 + r reads at once, finish on the twelfth. Rebuilding a data
    fragment that was not read needs any 12, so a read touching w data
    fragments issues 12 + r, and its load factor is (12 + r) / w."""
    issued = DATA_FRAGMENTS + r
    load = rho * issued / width
    opt = ReadOption(id=f"eager-{r}", kind="eager", extra=issued - width, issued=issued,
                     load=round(load, 4), stable=load < 1, p99=None)
    if not opt.stable:
        return opt
    f = _cdf_for(slow, s, m)
    flags = _slow_flags(DATA_FRAGMENTS, r, slow)

    def cdf(t: float) -> float:
        return at_least(DATA_FRAGMENTS, [f(t, load, x) for x in flags])

    opt.p99 = _p99(cdf, q)
    return opt


def open_share(slow: str, *, s: float | None = None, m: float = SLOW_FACTOR) -> tuple[float, float]:
    """(t_h at theta = 1, share of 12-wide reads still open at t_h). t_h is
    the single-read 95th percentile of a typical (not named-slow) node."""
    f = _cdf_for(slow, s, m)
    t_h = quantile(lambda t: f(t, 0.0, False), HEDGE_AT)
    flags = _slow_flags(DATA_FRAGMENTS, 0, slow)
    done = 1.0
    for x in flags:
        done *= f(t_h, 0.0, x)
    return t_h, 1.0 - done


def delayed_option(r: int, rho: float, slow: str, *, s: float | None = None,
                   m: float = SLOW_FACTOR, q: float = QUANTILE) -> ReadOption:
    """The 12 plain reads, then r parity reads at t_h if any is still out.
    No cancellation. Exact: the parity reads' CDF is shifted by t_h, and a
    read already complete at t_h counts 12 whether or not they are sent."""
    t_h1, share = open_share(slow, s=s, m=m)
    load = rho * (1 + r * share / DATA_FRAGMENTS)
    opt = ReadOption(id=f"delayed-{r}", kind="delayed", extra=r, issued=DATA_FRAGMENTS + r,
                     load=round(load, 4), stable=load < 1, p99=None)
    if not opt.stable:
        return opt
    f = _cdf_for(slow, s, m)
    t_h = t_h1 / (1 - load)  # the same percentile at the loaded rate
    flags = _slow_flags(DATA_FRAGMENTS, 0, slow)

    def cdf(t: float) -> float:
        probs = [f(t, load, x) for x in flags]
        late = f(t - t_h, load, False) if t > t_h else 0.0
        return at_least(DATA_FRAGMENTS, probs + [late] * r)

    opt.p99 = _p99(cdf, q)
    return opt


def plan_read(width: int, rho: float, slow: str = "none", *, s: float | None = None,
              m: float = SLOW_FACTOR, q: float = QUANTILE) -> ReadPlan:
    """Every option for a read touching ``width`` data fragments, and the
    stable one with the lowest q-quantile (the plain read on a tie). The
    delayed hedge is modelled for full-width reads only."""
    options = [plain_option(width, rho, slow, s=s, m=m, q=q)]
    options += [eager_option(width, r, rho, slow, s=s, m=m, q=q)
                for r in range(1, CODING_FRAGMENTS + 1)]
    if width == DATA_FRAGMENTS:
        options += [delayed_option(r, rho, slow, s=s, m=m, q=q)
                    for r in range(1, CODING_FRAGMENTS + 1)]
    best = options[0]
    for o in options[1:]:
        if o.stable and o.p99 is not None and o.p99 < best.p99:
            best = o
    return ReadPlan(width=width, load=rho, slow=slow, choice=best.id,
                    p99=best.p99, plain_p99=options[0].p99, options=options)


# --- the trace step and the panel ---------------------------------------------


def wide_read() -> ReadPlan:
    """The trace's 12-wide read: a 128 MB shard at the trace load with the
    node holding data fragment 7 slow."""
    return plan_read(WIDE, TRACE_LOAD, "node")


def frame_read() -> ReadPlan:
    """The trace's 4 MB frame at offset 0 of chunk 0, at the same load."""
    return plan_read(fragments_touched(0, OBJECT_MB), TRACE_LOAD, "node")


def read_stat(plan: ReadPlan) -> ReadStat:
    """The counters a GET step carries for ``plan``. The slow node is the
    node ``placement()`` gives data fragment 7 of chunk 0 on the grown
    cluster, when the plan has one and the read touches it."""
    chosen = next(o for o in plan.options if o.id == plan.choice)
    slow = plan.slow == "node" and (plan.width >= SLOW_FRAGMENT or chosen.issued > plan.width)
    return ReadStat(
        fragments_touched=plan.width,
        fragments_needed=plan.width if chosen.kind == "plain" else DATA_FRAGMENTS,
        fragments_issued=chosen.issued,
        read_p99_ts=plan.p99,
        read_p99_plain_ts=plan.plain_p99,
        node_load=chosen.load,
        hedge_choice=plan.choice,
        slow_node=placement(0, NODE_COUNT)[SLOW_FRAGMENT - 1] if slow else 0,
    )


def readtail() -> ReadTailResponse:
    """The panel's grid: every load and slowness setting for a 12-wide read,
    plus the frame's plan."""
    return ReadTailResponse(
        t_s_ms=dict(T_S_MS), t_s_estimated=T_S_ESTIMATED,
        quantile=QUANTILE, slow_factor=SLOW_FACTOR, slow_share=SLOW_SHARE,
        trace_load=TRACE_LOAD, slow_node=placement(0, NODE_COUNT)[SLOW_FRAGMENT - 1],
        plans=[plan_read(WIDE, rho, slow) for slow in SLOWNESS for rho in PANEL_LOADS],
        frame=frame_read(),
        note=NOTE,
    )


# --- the spec's three tables ---------------------------------------------------


def eager_table() -> list[dict]:
    """p99 of a 12-wide read, eager hedge, for the spec's loads and s."""
    rows = []
    for s in (0.0, SLOW_SHARE):
        for rho in (0.3, 0.5, 0.7, 0.8, 0.85):
            plan = plan_read(WIDE, rho, "reads" if s else "none")
            eager = {o.extra: o.p99 for o in plan.options if o.kind == "eager"}
            eager[0] = plan.options[0].p99
            best = min((r for r in eager if eager[r] is not None), key=lambda r: (eager[r], r))
            rows.append({"rho": rho, "s": s, "p99": [eager[r] for r in range(5)], "best": best})
    return rows


def delayed_table() -> list[dict]:
    rows = []
    for rho, s, r in ((0.5, 0.0, 1), (0.5, SLOW_SHARE, 2), (0.8, 0.0, 1), (0.8, SLOW_SHARE, 2)):
        o = delayed_option(r, rho, "reads" if s else "none")
        rows.append({"rho": rho, "s": s, "r": r, "p99": o.p99, "load": round(o.load, 3)})
    return rows


def width_table() -> list[dict]:
    rows = []
    for w in (1, 2, 4, 8, 12):
        plain = plain_option(w, 0.3, "reads")
        hedged = eager_option(w, 1, 0.3, "reads")
        rows.append({"w": w, "plain": plain.p99, "load": round(hedged.load, 4),
                     "hedged": hedged.p99})
    return rows

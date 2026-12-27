"""How long the rebalance takes, and what its order costs (DCI-124).

The trace's rebalance step doubles the cluster in one step. This module
gives that step a duration and an order, as arithmetic on the engine's own
placement:

* ``moved_tb()`` is the data on the move: every moved fragment is one
  twelfth of a 128 MB chunk.
* ``duration_h()`` is how long copying it takes when every new node takes in
  data at a fixed rate.
* A chunk survives four node losses only when all of its moved fragments
  have landed; until then it survives two. ``protected_fraction(order, x)``
  is the share of chunks at the higher tolerance when a fraction ``x`` of
  the moves is done, and ``exposure_fraction(order)`` is the mean share of
  the move a chunk spends at the lower one: one minus the area under that
  curve.

Three orders are modelled, for ``m`` moved fragments per chunk:

==========  ================================================  ==============
order       what moves first                                  mean exposure
==========  ================================================  ==============
``index``   every chunk's 9th fragment, then every 10th, ...  (2m - 1) / 2m
``random``  moves drawn in random order (independent workers) m / (m + 1)
``chunk``   one batch of chunks at a time, all its fragments  1 / 2
==========  ================================================  ==============

What is and is not claimed. The rate is illustrative: Dell publishes no
Smart Rebalance rate, and a fixed per-node rate ignores the foreground
traffic a real rebalance competes with. The orders are this twin's model on
its own round-robin placement; Dell does not publish ObjectScale's placement
rule or its rebalance scheduler, so the 1/2 against 8/9 result is a property
of these orders, not a description of what Smart Rebalance does. Hours at
the lower tolerance are not a risk figure: turning them into a probability
of loss needs a node failure rate and a repair model, which this twin does
not have.

Pure: arithmetic only, no IO, no clock, no random numbers. The seeded event
simulation that checks the closed forms lives in ``tests/test_rebalance.py``.
"""

from __future__ import annotations

from .anatomy import INITIAL_NODES, NODE_COUNT
from .engine import (
    CHUNK_MB,
    DATA_FRAGMENTS,
    GROWN_OBJECTS,
    sealed_chunks,
    fragments_moved,
    node_losses_tolerated,
    placement,
)
from .models import RebalanceOrderRow, RebalancePlan

#: MB/s of rebalance traffic each new node takes in. Illustrative, an
#: estimate: Dell publishes no Smart Rebalance rate. The lesson is a ratio
#: between orders and does not depend on it.
REBALANCE_MB_S_PER_NODE = 500
REBALANCE_RATE_ESTIMATED = True
REBALANCE_RATE_NOTE = "illustrative; Dell publishes no Smart Rebalance rate"

#: The three modelled orders, worst first.
ORDERS: tuple[str, ...] = ("index", "random", "chunk")
#: The order the trace's own step reports. The twin's choice, not Dell's.
TRACE_ORDER = "chunk"
#: Chunks moved together in the ``chunk`` order. Eight consecutive chunks
#: take eight fragments out of each old node and put eight on each new one,
#: so a batch keeps every node equally busy (``batch_node_load()``).
CHUNK_BATCH = 8

ORDER_LABELS: dict[str, str] = {
    "index": "by fragment index",
    "random": "random",
    "chunk": f"by chunk, {CHUNK_BATCH} chunks at a time",
}

#: Points on each served curve: the fraction of the move done is i / 16.
CURVE_STEPS = 16

MB_PER_TB = 1_000_000
SECONDS_PER_HOUR = 3_600


def _check(order: str) -> None:
    if order not in ORDERS:
        raise ValueError(f"unknown rebalance order {order!r}; one of {ORDERS}")


def moved_per_chunk(before: int, after: int) -> int:
    """Fragments of one chunk that change node. The same for every chunk
    when the cluster doubles; chunk 0 stands for all of them."""
    return fragments_moved(0, before, after)


def moved_fragments(chunks: int, before: int, after: int) -> int:
    return chunks * moved_per_chunk(before, after)


def moved_tb(chunks: int, before: int, after: int) -> int:
    """Decimal terabytes copied by the rebalance: moved fragments times the
    size of one fragment, a twelfth of a chunk."""
    return moved_fragments(chunks, before, after) * CHUNK_MB // DATA_FRAGMENTS // MB_PER_TB


def per_node_tb(tb: int, nodes: int) -> int:
    """Terabytes leaving each old node, or arriving on each new one."""
    return tb // nodes


def duration_h(tb: float, new_nodes: int, mb_s_per_node: float = REBALANCE_MB_S_PER_NODE) -> float:
    """Hours to copy ``tb`` terabytes when each of ``new_nodes`` takes in
    ``mb_s_per_node``."""
    return tb * MB_PER_TB / (new_nodes * mb_s_per_node) / SECONDS_PER_HOUR


def exposure_fraction(order: str, moved: int = 8, chunks: int | None = None,
                      batch: int = CHUNK_BATCH) -> float:
    """Mean share of the move a chunk spends at the lower tolerance.

    With ``chunks`` left out this is the limit for many chunks, which is
    what the trace reports. With ``chunks`` given it is the exact mean for
    that many chunks moved one fragment at a time (``batch`` chunks landing
    together in the ``chunk`` order), which is what an event simulation
    measures."""
    _check(order)
    m = moved
    if order == "index":
        limit = (2 * m - 1) / (2 * m)
        return limit if chunks is None else limit + 1 / (2 * m * chunks)
    if order == "random":
        # The last of m draws without replacement from 1..M has mean
        # m (M + 1) / (m + 1).
        limit = m / (m + 1)
        return limit if chunks is None else limit * (m * chunks + 1) / (m * chunks)
    return 0.5 if chunks is None else 0.5 + batch / (2 * chunks)


def protected_fraction(order: str, x: float, moved: int = 8) -> float:
    """Share of chunks at the higher tolerance when a fraction ``x`` of the
    moves is done (many chunks)."""
    _check(order)
    x = min(1.0, max(0.0, x))
    m = moved
    if order == "index":
        # Chunks finish only while the last fragment index is landing.
        return max(0.0, m * (x - (m - 1) / m))
    if order == "random":
        # All m of a chunk's moves are among the first x of them.
        return x ** m
    return x


def first_protected_fraction(order: str, moved: int = 8) -> float:
    """Fraction of the move done before any chunk can be fully moved."""
    _check(order)
    return (moved - 1) / moved if order == "index" else 0.0


def exposure_h(order: str, hours: float, moved: int = 8) -> float:
    return exposure_fraction(order, moved) * hours


def curve(order: str, moved: int = 8, steps: int = CURVE_STEPS) -> list[float]:
    """``protected_fraction`` at x = 0, 1/steps, ..., 1."""
    return [round(protected_fraction(order, i / steps, moved), 4) for i in range(steps + 1)]


def batch_node_load(first_chunk: int, before: int, after: int,
                    batch: int = CHUNK_BATCH) -> tuple[dict[int, int], dict[int, int]]:
    """Fragments leaving each node and arriving on each node when ``batch``
    consecutive chunks are moved together. Read from the engine's
    ``placement()``; both come out level across the nodes."""
    out: dict[int, int] = {}
    into: dict[int, int] = {}
    for chunk in range(first_chunk, first_chunk + batch):
        for a, b in zip(placement(chunk, before), placement(chunk, after)):
            if a != b:
                out[a] = out.get(a, 0) + 1
                into[b] = into.get(b, 0) + 1
    return out, into


def tolerances(before: int, after: int) -> tuple[int, int]:
    """Node losses every chunk survives during the move and after it."""
    return node_losses_tolerated(before), node_losses_tolerated(after)


PLAN_NOTE = (
    "The three orders are this twin's model on its own round-robin "
    "placement. Dell does not publish ObjectScale's placement rule or how "
    "Smart Rebalance schedules its moves, so the result compares these "
    "orders and does not describe the product. A fixed rate per node "
    "ignores the foreground traffic a real rebalance competes with. Hours "
    "at the lower tolerance are not a chance of losing data: that needs a "
    "node failure rate and a repair model, which this twin does not have."
)


def hours_1dp(hours: float) -> float:
    return round(hours, 1)


def plan(chunks: int | None = None, before: int = INITIAL_NODES,
         after: int = NODE_COUNT,
         mb_s_per_node: int = REBALANCE_MB_S_PER_NODE) -> RebalancePlan:
    """The trace's rebalance as a job: what moves, how long it takes, and
    what each order costs."""
    if chunks is None:
        chunks = sealed_chunks(GROWN_OBJECTS)
    m = moved_per_chunk(before, after)
    new_nodes = after - before
    tb = moved_tb(chunks, before, after)
    hours = duration_h(tb, new_nodes, mb_s_per_node)
    during, done = tolerances(before, after)
    return RebalancePlan(
        moved_tb=tb,
        per_node_tb=per_node_tb(tb, new_nodes),
        old_nodes=before,
        new_nodes=new_nodes,
        mb_s_per_node=mb_s_per_node,
        rate_estimated=REBALANCE_RATE_ESTIMATED,
        rate_note=REBALANCE_RATE_NOTE,
        hours=hours_1dp(hours),
        tolerance_during=during,
        tolerance_after=done,
        order=TRACE_ORDER,
        orders=[
            RebalanceOrderRow(
                id=order,
                label=ORDER_LABELS[order],
                exposure_fraction=round(exposure_fraction(order, m), 4),
                exposure_hours=hours_1dp(exposure_h(order, hours, m)),
                first_protected_hours=hours_1dp(first_protected_fraction(order, m) * hours),
                protected=curve(order, m),
            )
            for order in ORDERS
        ],
        note=PLAN_NOTE,
    )

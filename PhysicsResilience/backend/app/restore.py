"""Restore order on one shared pipe (DCI-090). Pure: floats in, floats out.

The restore pipe is one machine. A system of ``tb`` terabytes holds it for
``p = tb x 1000 / (gbps x 3600)`` hours, comes back at its completion time
``C``, and costs ``w`` units for every hour it is down. The weights are the
reader's inputs, a relative scale and not money claimed for any business.
The number an order is judged by is ``sum(w x C)``, in unit-hours.

Three ways to spend the same pipe:

- ``as-planned``: Smith's rule under precedence. Among the systems whose
  ``needs`` are all back, restore the one with the largest ``w / p`` next.
  With no dependencies this is optimal (swap any adjacent pair that is out
  of ``w / p`` order and the sum falls by ``w_b x p_a - w_a x p_b > 0``);
  the same swap works when every system needs only one root. For a general
  dependency graph the greedy rule can lose (1|prec|sum wC is NP-hard), so
  ``brute_force_best`` tries every allowed order when there are at most
  ``BRUTE_FORCE_MAX`` systems and the caller reports both.
- ``largest-first``: the same precedence, biggest system next.
- ``shared``: every ready system gets an equal share of the pipe at once
  (processor sharing), which is what starting every restore job together
  does.

Every policy keeps the pipe busy until the last byte, so the last
completion is the same in all of them: the sum of the ``p``.
"""

from __future__ import annotations

from typing import NamedTuple, Sequence

POLICIES = ("as-planned", "largest-first", "shared")
BRUTE_FORCE_MAX = 8          # systems; 8! = 40,320 orders at most
REMAINDER_ID = "everything-else"
REMAINDER_NAME = "Everything else"
_EPS = 1e-9


class Job(NamedTuple):
    """One system as the scheduler sees it."""
    id: str
    tb: float
    cost_per_h: float
    needs: tuple[str, ...] = ()


class Slot(NamedTuple):
    """When one system holds the pipe, in hours after bytes start to move."""
    id: str
    start_h: float
    back_at_h: float


def pipe_hours(tb: float, gbps: float) -> float:
    """Hours the pipe needs for ``tb`` terabytes at ``gbps`` GB/s."""
    return tb * 1000.0 / (gbps * 3600.0)


def problems(jobs: Sequence[Job], estate_tb: float) -> list[str]:
    """Why this list cannot be scheduled; empty when it can."""
    out: list[str] = []
    ids = [j.id for j in jobs]
    if not jobs:
        out.append("systems is empty; leave it unset to restore one block")
    if len(set(ids)) != len(ids):
        out.append("system ids must be unique")
    if REMAINDER_ID in ids:
        out.append(f"'{REMAINDER_ID}' is reserved for the unlisted remainder")
    known = set(ids)
    for j in jobs:
        for need in j.needs:
            if need == j.id:
                out.append(f"{j.id} needs itself")
            elif need not in known:
                out.append(f"{j.id} needs unknown system {need}")
    total = sum(j.tb for j in jobs)
    if total > estate_tb + 1e-6:
        out.append(
            f"systems hold {total:g} TB, more than the {estate_tb:g} TB estate"
        )
    if not out and _has_cycle(jobs):
        out.append("needs form a cycle; dependencies must be a DAG")
    return out


def _has_cycle(jobs: Sequence[Job]) -> bool:
    done: set[str] = set()
    left = list(jobs)
    while left:
        ready = [j for j in left if all(n in done for n in j.needs)]
        if not ready:
            return True
        done.update(j.id for j in ready)
        left = [j for j in left if j.id not in done]
    return False


def with_remainder(jobs: Sequence[Job], estate_tb: float) -> list[Job]:
    """The listed systems plus, when they do not fill the estate, one
    zero-cost system holding the rest, so the pipe still moves every
    terabyte and the last completion is the one-block restore's."""
    out = list(jobs)
    rest = estate_tb - sum(j.tb for j in jobs)
    if rest > 1e-6:
        out.append(Job(REMAINDER_ID, rest, 0.0, ()))
    return out


def _ready(jobs: Sequence[Job], done: set[str]) -> list[Job]:
    return [j for j in jobs if j.id not in done and all(n in done for n in j.needs)]


def schedule(jobs: Sequence[Job], gbps: float, policy: str = "as-planned") -> list[Slot]:
    """Each system's turn on the pipe under ``policy``, in input order.
    Times are hours after bytes start to move; the caller adds the
    decision hours. Ties go to the system listed first."""
    if policy not in POLICIES:
        raise ValueError(f"unknown restore order {policy}")
    p = {j.id: pipe_hours(j.tb, gbps) for j in jobs}
    slots: dict[str, Slot] = {}
    done: set[str] = set()
    clock = 0.0

    if policy == "shared":
        left = dict(p)
        began: dict[str, float] = {}
        while len(done) < len(jobs):
            ready = _ready(jobs, done)
            for j in ready:
                began.setdefault(j.id, clock)
            share = 1.0 / len(ready)
            step = min(left[j.id] for j in ready) / share
            clock += step
            for j in ready:
                left[j.id] -= step * share
                if left[j.id] <= _EPS:
                    done.add(j.id)
                    slots[j.id] = Slot(j.id, began[j.id], clock)
        return [slots[j.id] for j in jobs]

    while len(done) < len(jobs):
        ready = _ready(jobs, done)
        if policy == "as-planned":
            pick = max(ready, key=lambda j: j.cost_per_h / p[j.id])
        else:
            pick = max(ready, key=lambda j: p[j.id])
        slots[pick.id] = Slot(pick.id, clock, clock + p[pick.id])
        clock += p[pick.id]
        done.add(pick.id)
    return [slots[j.id] for j in jobs]


def sequence(jobs: Sequence[Job], gbps: float, order: Sequence[str]) -> list[Slot]:
    """The slots for one explicit order, one system at a time."""
    by_id = {j.id: j for j in jobs}
    clock = 0.0
    out: dict[str, Slot] = {}
    for sid in order:
        h = pipe_hours(by_id[sid].tb, gbps)
        out[sid] = Slot(sid, clock, clock + h)
        clock += h
    return [out[j.id] for j in jobs]


def weighted_downtime(jobs: Sequence[Job], slots: Sequence[Slot], offset_h: float = 0.0) -> float:
    """sum(w x C) in unit-hours, with every completion pushed ``offset_h``
    later (the hours between the restore order and the first byte)."""
    back = {s.id: s.back_at_h for s in slots}
    return sum(j.cost_per_h * (offset_h + back[j.id]) for j in jobs)


def one_block_downtime(jobs: Sequence[Job], gbps: float, offset_h: float = 0.0) -> float:
    """The same sum when nothing is back until everything is."""
    total_h = sum(pipe_hours(j.tb, gbps) for j in jobs)
    return sum(j.cost_per_h for j in jobs) * (offset_h + total_h)


def order_of(slots: Sequence[Slot]) -> list[str]:
    """System ids in the order they come back."""
    return [s.id for s in sorted(slots, key=lambda s: s.back_at_h)]


def brute_force_best(
    jobs: Sequence[Job], gbps: float, offset_h: float = 0.0,
) -> tuple[float, list[str]] | None:
    """The cheapest one-at-a-time order that respects ``needs``, found by
    trying all of them. None above ``BRUTE_FORCE_MAX`` systems. Sharing the
    pipe never beats the best sequence, so sequences are the whole search."""
    if len(jobs) > BRUTE_FORCE_MAX:
        return None
    p = {j.id: pipe_hours(j.tb, gbps) for j in jobs}
    best_cost = float("inf")
    best_order: list[str] = []
    order: list[str] = []
    done: set[str] = set()

    def walk(clock: float, cost: float) -> None:
        nonlocal best_cost, best_order
        if cost >= best_cost:
            return
        if len(order) == len(jobs):
            best_cost, best_order = cost, list(order)
            return
        for j in _ready(jobs, done):
            end = clock + p[j.id]
            order.append(j.id)
            done.add(j.id)
            walk(end, cost + j.cost_per_h * (offset_h + end))
            done.discard(j.id)
            order.pop()

    walk(0.0, 0.0)
    return best_cost, best_order

#!/usr/bin/env python3
"""Steady-state fragmentation tables for NvidiaRunAI's node topology (DCI-103).

An independent, seeded event simulation of a pool of 8-GPU servers, written
for ``NvidiaRunAI/spec_topology.md`` sections 3 and 4, plus an exact check of
the simulator against a continuous-time Markov chain on a small pool.

    python3 NvidiaRunAI/scripts/runai_frag_tables.py            # full tables (minutes)
    python3 NvidiaRunAI/scripts/runai_frag_tables.py --hours 2000   # quicker, noisier
    python3 NvidiaRunAI/scripts/runai_frag_tables.py --ctmc     # the exact check only
    python3 NvidiaRunAI/scripts/runai_frag_tables.py --write    # also rewrite app/topology_tables.py

The model (all of it illustrative; no measured job mix was read):

* ``nodes`` servers of 8 GPUs. Job sizes 1, 2, 4, 8 GPUs with probabilities
  0.30, 0.25, 0.25, 0.20. Work is exponential with mean 60 minutes. Poisson
  arrivals at a rate that makes the offered load ``load`` of the pool.
* Queue: first come, first served, with backfill: every scheduling pass
  walks the queue in arrival order and starts every job that fits, so a
  smaller job may pass a waiting gang.
* Placement: ``flat`` takes the lowest free GPU indices wherever they are;
  ``first``, ``best`` and ``worst`` fit place a job of under 8 GPUs inside
  one server (the lowest server with room, the one with the least room, the
  one with the most room); a gang of 8 needs an empty server.
* Consolidation (section 4): when the oldest waiting gang has at least 8
  idle GPUs and no empty server, empty the server with the fewest busy GPUs
  by moving its jobs, by best fit, onto the other servers. Each moved job of
  ``s`` GPUs loses the work since its last checkpoint ``l`` and a restart
  ``R``. The priced rule moves only when ``8 * H_m * mean_work >
  sum(s * (l + R))``; ``always`` moves whenever it can.

Pure standard library; ``random.Random(seed)`` only.
"""

from __future__ import annotations

import argparse
import heapq
import math
import random
import sys
from pathlib import Path

GPUS = 8
SIZES = (1, 2, 4, 8)
PROBS = (0.30, 0.25, 0.25, 0.20)
MEAN_WORK = 60.0
SEEDS = (1, 2, 3)
WARMUP_MIN = 100 * 60.0


def harmonic(m: int) -> float:
    return sum(1.0 / k for k in range(1, m + 1))


class Pool:
    def __init__(self, nodes: int):
        self.nodes = nodes
        self.free = [GPUS] * nodes  # free GPUs per server
        self.slot_free = [True] * (nodes * GPUS)

    def place(self, size: int, rule: str) -> list[int] | None:
        """Slots for a job, or None. Does not commit."""
        if rule == "flat":
            out = [i for i, f in enumerate(self.slot_free) if f][:size]
            return out if len(out) == size else None
        if size >= GPUS:
            empty = [n for n in range(self.nodes) if self.free[n] == GPUS]
            return self._slots(empty[0], size) if empty else None
        fits = [n for n in range(self.nodes) if self.free[n] >= size]
        if not fits:
            return None
        if rule == "first":
            n = fits[0]
        elif rule == "best":
            n = min(fits, key=lambda k: (self.free[k], k))
        elif rule == "worst":
            n = min(fits, key=lambda k: (-self.free[k], k))
        else:
            raise ValueError(rule)
        return self._slots(n, size)

    def _slots(self, n: int, size: int) -> list[int]:
        base = n * GPUS
        return [base + i for i in range(GPUS) if self.slot_free[base + i]][:size]

    def take(self, slots: list[int]) -> None:
        for s in slots:
            self.slot_free[s] = False
            self.free[s // GPUS] -= 1

    def give(self, slots: list[int]) -> None:
        for s in slots:
            self.slot_free[s] = True
            self.free[s // GPUS] += 1

    def idle(self) -> int:
        return sum(self.free)

    def any_empty(self) -> bool:
        return any(f == GPUS for f in self.free)


def simulate(
    *, nodes: int = 4, load: float = 0.8, rule: str = "best", seed: int = 1,
    hours: float = 33_000.0, sizes=SIZES, probs=PROBS, mean_work: float = MEAN_WORK,
    consolidate: str | None = None, checkpoint: float = 30.0, restart: float = 5.0,
    max_queue: int | None = None,
) -> dict:
    """One seeded run. Returns waits, the stranded share of time, the share of
    gangs that straddle servers, and consolidation's price."""
    rng = random.Random(seed)
    mean_size = sum(s * p for s, p in zip(sizes, probs))
    rate = load * nodes * GPUS / (mean_size * mean_work)  # arrivals per minute
    horizon = hours * 60.0
    pool = Pool(nodes)
    events: list[tuple[float, int, int, str]] = []  # (time, seq, job, kind)
    seq = 0
    jobs: dict[int, dict] = {}
    queue: list[int] = []
    t = 0.0
    nxt = 0

    def push(time: float, job: int, kind: str) -> None:
        nonlocal seq
        seq += 1
        heapq.heappush(events, (time, seq, job, kind))

    push(rng.expovariate(rate), -1, "arrive")
    stats = dict(
        wait8=0.0, n8=0, wait_small=0.0, n_small=0, straddle=0, stranded_time=0.0,
        busy_time=0.0, lost=0.0, moves=0, moved_jobs=0, observed=0.0,
    )

    def start(jid: int, slots: list[int], now: float) -> None:
        job = jobs[jid]
        pool.take(slots)
        job["slots"] = slots
        job["run_start"] = now
        job["version"] += 1
        if job["first_start"] is None:
            job["first_start"] = now
            if now >= WARMUP_MIN:
                if job["size"] >= GPUS:
                    stats["wait8"] += now - job["arrive"]
                    stats["n8"] += 1
                    if len({s // GPUS for s in slots}) > 1:
                        stats["straddle"] += 1
                else:
                    stats["wait_small"] += now - job["arrive"]
                    stats["n_small"] += 1
        push(now + job["remaining"], jid, f"done:{job['version']}")

    def schedule(now: float) -> None:
        i = 0
        while i < len(queue):
            jid = queue[i]
            slots = pool.place(jobs[jid]["size"], rule)
            if slots is not None:
                queue.pop(i)
                start(jid, slots, now)
            else:
                i += 1
        if consolidate and rule != "flat":
            _consolidate(now)

    def stranded() -> bool:
        return (
            rule != "flat"
            and any(jobs[j]["size"] >= GPUS for j in queue)
            and pool.idle() >= GPUS
            and not pool.any_empty()
        )

    def _consolidate(now: float) -> None:
        gangs = [j for j in queue if jobs[j]["size"] >= GPUS]
        if not gangs or pool.idle() < GPUS or pool.any_empty():
            return
        running = [j for j, job in jobs.items() if job["slots"]]
        by_node: dict[int, list[int]] = {}
        for j in running:
            by_node.setdefault(jobs[j]["slots"][0] // GPUS, []).append(j)
        n = min(by_node, key=lambda k: (GPUS - pool.free[k], k))
        movers = sorted(by_node[n], key=lambda j: (-jobs[j]["size"], j))
        # Re-place on the other servers by best fit, on a scratch copy.
        saved_free = list(pool.free)
        saved_slots = list(pool.slot_free)
        for j in movers:
            pool.give(jobs[j]["slots"])
        for k in range(n * GPUS, (n + 1) * GPUS):
            pool.slot_free[k] = False  # the emptied server is not a target
        pool.free[n] = 0
        plan = {}
        for j in movers:
            slots = pool.place(jobs[j]["size"], "best")
            if slots is None:
                plan = {}
                break
            pool.take(slots)
            plan[j] = slots
        pool.free, pool.slot_free = saved_free, saved_slots
        if not plan:
            return
        cost = 0.0
        for j in movers:
            ran = now - jobs[j]["run_start"]
            since = (jobs[j]["done_before"] + ran) % checkpoint
            cost += jobs[j]["size"] * (since + restart)
        if consolidate == "priced":
            benefit = GPUS * harmonic(len(movers)) * mean_work
            if benefit <= cost:
                return
        for j in movers:
            job = jobs[j]
            ran = now - job["run_start"]
            done = job["done_before"] + ran
            since = done % checkpoint
            job["remaining"] = job["remaining"] - ran + since + restart
            job["done_before"] = done - since
            pool.give(job["slots"])
            if now >= WARMUP_MIN:
                stats["lost"] += job["size"] * (since + restart)
        for j in movers:
            jobs[j]["slots"] = []
        for j in movers:
            start_moved(j, plan[j], now)
        if now >= WARMUP_MIN:
            stats["moves"] += 1
            stats["moved_jobs"] += len(movers)
        gang = gangs[0]
        slots = pool.place(jobs[gang]["size"], rule)
        if slots is not None:
            queue.remove(gang)
            start(gang, slots, now)

    def start_moved(jid: int, slots: list[int], now: float) -> None:
        job = jobs[jid]
        pool.take(slots)
        job["slots"] = slots
        job["run_start"] = now
        job["version"] += 1
        push(now + job["remaining"], jid, f"done:{job['version']}")

    while events:
        time, _, jid, kind = heapq.heappop(events)
        if time > horizon:
            break
        if time > WARMUP_MIN:
            span = time - max(t, WARMUP_MIN)
            stats["observed"] += span
            stats["busy_time"] += span * (nodes * GPUS - pool.idle())
            if stranded():
                stats["stranded_time"] += span
        t = time
        if kind == "arrive":
            push(t + rng.expovariate(rate), -1, "arrive")
            size = rng.choices(sizes, probs)[0]
            if max_queue is not None and len(queue) >= max_queue:
                continue  # truncated queue: the arrival is turned away
            jobs[nxt] = dict(
                size=size, arrive=t, remaining=rng.expovariate(1.0 / mean_work),
                slots=[], first_start=None, run_start=None, done_before=0.0, version=0,
            )
            queue.append(nxt)
            nxt += 1
            schedule(t)
        else:
            version = int(kind.split(":")[1])
            job = jobs[jid]
            if version != job["version"]:
                continue  # superseded by a move
            pool.give(job["slots"])
            del jobs[jid]
            schedule(t)
    obs = stats["observed"]
    return dict(
        wait8=stats["wait8"] / max(1, stats["n8"]),
        wait_small=stats["wait_small"] / max(1, stats["n_small"]),
        stranded=stats["stranded_time"] / obs,
        straddle=stats["straddle"] / max(1, stats["n8"]),
        lost_share=stats["lost"] / stats["busy_time"] if stats["busy_time"] else 0.0,
        moves_per_day=stats["moves"] / (obs / 1440.0),
        jobs_moved_per_day=stats["moved_jobs"] / (obs / 1440.0),
    )


def averaged(**kw) -> dict:
    runs = [simulate(seed=s, **kw) for s in SEEDS]
    return {k: sum(r[k] for r in runs) / len(runs) for k in runs[0]}


# --- the exact check ---------------------------------------------------------
#
# Two servers, jobs of 4 or 8 GPUs, best fit, FIFO with backfill, and a
# queue truncated at ``K`` (an arrival that finds K waiting is turned away;
# the simulator is run with the same rule, so the two describe one system).
# A server holds 0, 1 or 2 four-GPU jobs, or one gang ("G"). The state is the
# pair of server states and the queue in arrival order.


def _pass(servers: list, queue: tuple) -> tuple[list, tuple]:
    servers = list(servers)
    left = []
    for size in queue:
        if size == 4:
            # best fit: a half-full server first, then an empty one, lowest first
            spot = next((i for i, s in enumerate(servers) if s == 1), None)
            if spot is None:
                spot = next((i for i, s in enumerate(servers) if s == 0), None)
            if spot is None:
                left.append(size)
            else:
                servers[spot] += 1
        else:
            spot = next((i for i, s in enumerate(servers) if s == 0), None)
            if spot is None:
                left.append(size)
            else:
                servers[spot] = "G"
    return servers, tuple(left)


def ctmc_stranded(load: float, p4: float, mean_work: float = MEAN_WORK, K: int = 6) -> float:
    mean_size = 4 * p4 + 8 * (1 - p4)
    lam = load * 16 / (mean_size * mean_work)
    mu = 1.0 / mean_work

    def canon(servers, queue):
        return (tuple(servers), queue)

    start = canon([0, 0], ())
    states = {start: 0}
    order = [start]
    trans: list[list[tuple[int, float]]] = []
    i = 0
    while i < len(order):
        servers, queue = order[i]
        out: list[tuple[tuple, float]] = []
        if len(queue) < K:
            for size, p in ((4, p4), (8, 1 - p4)):
                s2, q2 = _pass(list(servers), queue + (size,))
                out.append((canon(s2, q2), lam * p))
        for k, s in enumerate(servers):
            if s == "G":
                s2 = list(servers)
                s2[k] = 0
                s2, q2 = _pass(s2, queue)
                out.append((canon(s2, q2), mu))
            elif s:
                s2 = list(servers)
                s2[k] = s - 1
                s2, q2 = _pass(s2, queue)
                out.append((canon(s2, q2), s * mu))
        row = []
        for st, r in out:
            if st not in states:
                states[st] = len(order)
                order.append(st)
            row.append((states[st], r))
        trans.append(row)
        i += 1
    n = len(order)
    outrate = [sum(r for _, r in row) for row in trans]
    incoming: list[list[tuple[int, float]]] = [[] for _ in range(n)]
    for a, row in enumerate(trans):
        for b, r in row:
            incoming[b].append((a, r))
    pi = [1.0 / n] * n
    for _ in range(20_000):
        delta = 0.0
        for b in range(n):
            new = sum(pi[a] * r for a, r in incoming[b] if a != b) / max(
                outrate[b] - sum(r for a, r in incoming[b] if a == b), 1e-300
            )
            delta = max(delta, abs(new - pi[b]))
            pi[b] = new
        total = sum(pi)
        pi = [x / total for x in pi]
        if delta < 1e-14:
            break
    return sum(
        p for (servers, queue), p in zip(order, pi)
        if servers == (1, 1) and 8 in queue
    )


def ctmc_check(load: float = 0.6, p4: float = 0.5, hours: float = 400_000.0, K: int = 6) -> dict:
    exact = ctmc_stranded(load, p4, K=K)
    sims = [
        simulate(
            nodes=2, load=load, rule="best", seed=s, hours=hours,
            sizes=(4, 8), probs=(p4, 1 - p4), max_queue=K,
        )["stranded"]
        for s in SEEDS
    ]
    return dict(exact=exact, simulated=sum(sims) / len(sims), runs=sims)


# --- the tables --------------------------------------------------------------


def tables(hours: float) -> dict:
    frag = []
    for load in (0.6, 0.8):
        for rule in ("flat", "first", "worst", "best"):
            r = averaged(load=load, rule=rule, hours=hours)
            frag.append(dict(load=load, rule=rule, **{k: round(v, 4) for k, v in r.items()}))
    cons = []
    for label, kw in (
        ("none", dict(consolidate=None)),
        ("30 min, 5 min, priced", dict(consolidate="priced", checkpoint=30.0, restart=5.0)),
        ("120 min, 10 min, priced", dict(consolidate="priced", checkpoint=120.0, restart=10.0)),
        ("120 min, 10 min, always", dict(consolidate="always", checkpoint=120.0, restart=10.0)),
    ):
        r = averaged(load=0.8, rule="best", hours=hours, **kw)
        cons.append(dict(label=label, **{k: round(v, 4) for k, v in r.items()}))
    return dict(hours=hours, seeds=list(SEEDS), fragmentation=frag, consolidation=cons)


def write_module(result: dict, ctmc: dict, path: Path) -> None:
    body = (
        '"""Steady-state tables for DCI-103, written by\n'
        "``NvidiaRunAI/scripts/runai_frag_tables.py --write``. Do not edit by hand.\n\n"
        "A seeded event simulation (seeds 1, 2, 3, averaged) of the illustrative\n"
        "job mix in ``spec_topology.md`` section 3; served beside the topology\n"
        'trace as an illustration, not a measurement."""\n\n'
        f"SIM_HOURS = {result['hours']!r}\n"
        f"SEEDS = {tuple(result['seeds'])!r}\n"
        f"FRAGMENTATION = {result['fragmentation']!r}\n"
        f"CONSOLIDATION = {result['consolidation']!r}\n"
        f"CTMC = {ctmc!r}\n"
    )
    path.write_text(body)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--hours", type=float, default=33_000.0)
    ap.add_argument("--ctmc", action="store_true", help="run only the exact check")
    ap.add_argument("--ctmc-hours", type=float, default=400_000.0)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)
    ck = ctmc_check(hours=args.ctmc_hours)
    ck = {k: (round(v, 5) if isinstance(v, float) else [round(x, 5) for x in v]) for k, v in ck.items()}
    print(f"CTMC check (2 servers, sizes 4/8 at 0.5/0.5, load 0.6, queue cap 6): "
          f"exact {ck['exact']:.4f}, simulated {ck['simulated']:.4f} "
          f"(diff {abs(ck['exact'] - ck['simulated']):.4f})")
    if args.ctmc:
        return 0
    res = tables(args.hours)
    print(f"\nFragmentation, {args.hours:,.0f} h x {len(SEEDS)} seeds")
    print("| Load | Placement | Wait, 8-GPU gang | Wait, smaller | Time stranded | Gangs straddling |")
    print("|---|---|---|---|---|---|")
    for r in res["fragmentation"]:
        print(f"| {r['load']} | {r['rule']} | {r['wait8']:.1f} min | {r['wait_small']:.1f} min | "
              f"{r['stranded']:.1%} | {r['straddle']:.1%} |")
    print("\nConsolidation, best fit, load 0.8")
    print("| Checkpoint, restart, rule | 8-GPU wait | Smaller wait | GPU-minutes lost | Consolidations per day | Jobs moved per day |")
    print("|---|---|---|---|---|---|")
    for r in res["consolidation"]:
        print(f"| {r['label']} | {r['wait8']:.1f} min | {r['wait_small']:.1f} min | "
              f"{r['lost_share']:.2%} of busy | {r['moves_per_day']:.1f} | {r['jobs_moved_per_day']:.1f} |")
    if args.write:
        path = Path(__file__).resolve().parents[1] / "backend" / "app" / "topology_tables.py"
        write_module(res, ck, path)
        print(f"\nwrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

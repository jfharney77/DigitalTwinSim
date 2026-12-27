#!/usr/bin/env python3
"""When SHARP pays, and which jobs get its trees: the tables (DCI-358).

    python3 tools/collective_tables.py            # every table
    python3 tools/collective_tables.py --json     # the same, as JSON
    python3 tools/collective_tables.py --quick    # skip the simulations

This is the second implementation of what
``DellQuantumX800/backend/app/collective.py`` computes. It shares no code with
the backend and imports nothing from it:

* the closed forms are evaluated in whole fractions of a microsecond
  (``fractions.Fraction``) and rounded once, where the backend works in floats;
* the allocation is a depth-first search with a bound (take the job or leave
  it, stop a branch that cannot catch the best so far), where the backend
  walks all 2^J subsets as bit masks;
* the trace-fit sizes are solved in closed form here and by bisection there;
* a discrete-event simulation of a ring, of recursive halving-doubling and of
  a SHARP tree moves 4,096-byte chunks through cut-through switches and
  compares the finish time with each closed form. The backend has no
  simulation at all.

``DellQuantumX800/backend/tests/test_collective.py`` runs both and compares.
The derivation is in ``DellQuantumX800/spec_collective.md``.

Every constant below except the line rate and the port count is an ESTIMATE.
The simulations use ``random.Random(358)`` and say so.
"""

from __future__ import annotations

import argparse
import heapq
import json
import random
from fractions import Fraction as F

# --- Constants (microseconds and bytes) --------------------------------------
LINE_BYTES_PER_US = F(100_000)       # 800 Gb/s = 100 GB/s = 100,000 bytes/us
EFFICIENCY = F(95, 100)              # estimate
BETA = 1 / (EFFICIENCY * LINE_BYTES_PER_US)   # us per byte on the wire
ALPHA_E = F(2)                       # estimate: endpoint cost per message
ALPHA_H = F(1, 2)                    # estimate: one switch hop
ALPHA_R = F(3, 10)                   # estimate: reduction pipeline per level
GAMMA = F(1, 3_000_000)              # estimate: 3 TB/s add on the GPU
DOWN = 72                            # half of a 144-port Q3400 (assumption)
MAX_P = DOWN * DOWN                  # the two-level tree this model covers

KIB, MIB, GIB = 1024, 1024 ** 2, 1024 ** 3
SAT_MAX_BYTES = 1_073_741_792        # NVIDIA SHARP 3.16.0: 32 B under 1 GiB
SAT_THRESHOLD_BYTES = 16_384         # NVIDIA SHARP 3.16.0 default

TRACE_HOST_GBPS, TRACE_SHARP_GBPS = 1600, 2900   # the twin's typed pair

#: The spec's worked table.
TABLE = [
    (8, 64 * KIB), (8, 64 * MIB), (8, GIB), (64, MIB), (64, GIB),
    (512, 64 * KIB), (512, 64 * MIB), (4096, 64 * KIB), (4096, GIB),
]
LIMIT_P = (8, 64, 512, 4096)
SIM_SEED = 358
CHUNK = 4096                         # bytes; InfiniBand's largest MTU


# --- Closed forms -------------------------------------------------------------

def hops(p: int) -> int:
    return 1 if p <= DOWN else 3


def depth(p: int) -> int:
    d, reach = 1, DOWN
    while reach < p:
        d, reach = d + 1, reach * DOWN
    return d


def is_pow2(p: int) -> bool:
    return p >= 2 and p & (p - 1) == 0


def a_msg(p: int) -> F:
    return ALPHA_E + hops(p) * ALPHA_H


def per_byte_host(p: int) -> F:
    """Both passes on the wire and one pass through the adder."""
    return F(p - 1, p) * (2 * BETA + GAMMA)


def lat_ring(p: int) -> F:
    return 2 * (p - 1) * a_msg(p)


def lat_rhd(p: int) -> F:
    return 2 * (p.bit_length() - 1) * a_msg(p)


def lat_sharp(p: int) -> F:
    d = depth(p)
    return ALPHA_E + 2 * d * ALPHA_H + d * ALPHA_R


def t_ring(p: int, n: int) -> F:
    return lat_ring(p) + per_byte_host(p) * n


def t_rhd(p: int, n: int) -> F | None:
    return lat_rhd(p) + per_byte_host(p) * n if is_pow2(p) else None


def t_sharp(p: int, n: int) -> F:
    return lat_sharp(p) + BETA * n


def best_host(p: int, n: int) -> tuple[str, F]:
    ring, rhd = t_ring(p, n), t_rhd(p, n)
    return ("rhd", rhd) if rhd is not None and rhd < ring else ("ring", ring)


def select(p: int, n: int, sharp: bool = True) -> str:
    name, t = best_host(p, n)
    return "sharp" if sharp and t_sharp(p, n) < t else name


def limit_ratio(p: int) -> F:
    """Lemma 1: both host algorithms over SHARP as n grows without bound."""
    return per_byte_host(p) / BETA


def half_ring_spec(p: int) -> F:
    """Lemma 2 as the spec writes it: p a / beta (the adder left out)."""
    return p * a_msg(p) / BETA


def half_size(latency: F, per_byte: F) -> F:
    return latency / per_byte


def gbps(n: int, t_us: F) -> F:
    """Bytes reduced per second at one port, in Gb/s."""
    return F(8 * n) / t_us / 1000


# --- The trace's 1,600 and 2,900 ---------------------------------------------

def fit_size(p: int, latency: F, ratio: F) -> F | None:
    """The n at which (latency + per_byte_host n) / T_sharp equals ``ratio``.
    Linear in n, so it is solved directly. None when there is no such n."""
    top = latency - ratio * lat_sharp(p)
    bottom = ratio * BETA - per_byte_host(p)
    if bottom <= 0 or top <= 0:
        return None
    return top / bottom


def trace_fits(max_p: int = 64) -> list[dict]:
    ratio = F(TRACE_SHARP_GBPS, TRACE_HOST_GBPS)
    out = []
    for p in range(2, max_p + 1):
        for alg, lat in (("ring", lat_ring(p)), ("rhd", lat_rhd(p) if is_pow2(p) else None)):
            if lat is None:
                continue
            n = fit_size(p, lat, ratio)
            if n is None:
                continue
            ports = TRACE_SHARP_GBPS / gbps(1, lat_sharp(p) + BETA * n) / n
            out.append({"p": p, "against": alg, "bytes": float(n), "ports": float(ports)})
    return out


# --- Allocation ---------------------------------------------------------------

def saving_us(p: int, n: int, per_step: int) -> F:
    return per_step * (best_host(p, n)[1] - t_sharp(p, n))


def solve_exact(jobs: list[dict], capacity: dict[str, int]) -> tuple[list[str], F]:
    """Depth-first, take-or-leave, with a bound. Ties go to the earlier jobs."""
    order = sorted(range(len(jobs)), key=lambda i: -jobs[i]["w"])
    suffix = [F(0)] * (len(order) + 1)
    for k in range(len(order) - 1, -1, -1):
        suffix[k] = suffix[k + 1] + jobs[order[k]]["w"]
    best: list = [F(-1), ()]
    left = dict(capacity)

    def walk(k: int, value: F, taken: tuple[int, ...]) -> None:
        if value + suffix[k] < best[0]:
            return
        if k == len(order):
            key = tuple(sorted(taken))
            if value > best[0] or (value == best[0] and key < best[1]):
                best[0], best[1] = value, key
            return
        job = jobs[order[k]]
        if all(left[s] >= 1 for s in job["footprint"]):
            for s in job["footprint"]:
                left[s] -= 1
            walk(k + 1, value + job["w"], taken + (order[k],))
            for s in job["footprint"]:
                left[s] += 1
        walk(k + 1, value, taken)

    walk(0, F(0), ())
    return [jobs[i]["id"] for i in best[1]], best[0]


def solve_greedy(jobs: list[dict], capacity: dict[str, int], by: str) -> tuple[list[str], F]:
    """Take jobs in order of saving, or of saving per switch slot, while they fit."""
    def rank(i: int):
        w = jobs[i]["w"]
        return (-(w / len(jobs[i]["footprint"]) if by == "ratio" else w), i)

    left, taken, value = dict(capacity), [], F(0)
    for i in sorted(range(len(jobs)), key=rank):
        fp = jobs[i]["footprint"]
        if all(left[s] >= 1 for s in fp):
            for s in fp:
                left[s] -= 1
            taken.append(i)
            value += jobs[i]["w"]
    return [jobs[i]["id"] for i in sorted(taken)], value


def job(jid: str, p: int, n: int, per_step: int, footprint: list[str]) -> dict:
    return {"id": jid, "p": p, "n": n, "per_step": per_step,
            "footprint": footprint, "w": saving_us(p, n, per_step)}


def examples() -> dict[str, dict]:
    four = {"leaf-1": 1, "leaf-2": 1, "leaf-3": 1, "leaf-4": 1, "spine": 2}
    return {
        "biggest-first-fails": {
            "capacity": four,
            "jobs": [
                job("A", 256, 64 * MIB, 16, ["leaf-1", "leaf-2", "leaf-3", "leaf-4", "spine"]),
                job("B", 128, 64 * MIB, 12, ["leaf-1", "leaf-2", "spine"]),
                job("C", 128, 64 * MIB, 12, ["leaf-3", "leaf-4", "spine"]),
            ],
        },
        "per-slot-fails": {
            "capacity": {"leaf-1": 1, "leaf-2": 1, "spine": 2},
            "jobs": [
                job("X", 64, 64 * MIB, 8, ["leaf-1"]),
                job("Y", 128, 64 * MIB, 12, ["leaf-1", "leaf-2", "spine"]),
            ],
        },
    }


def allocate(example: dict) -> dict:
    jobs, cap = example["jobs"], example["capacity"]
    exact = solve_exact(jobs, cap)
    saving = solve_greedy(jobs, cap, "saving")
    ratio = solve_greedy(jobs, cap, "ratio")
    return {
        "savings_ms": {j["id"]: float(j["w"] / 1000) for j in jobs},
        "exact": (exact[0], float(exact[1] / 1000)),
        "greedy": (saving[0], float(saving[1] / 1000)),
        "ratio": (ratio[0], float(ratio[1] / 1000)),
    }


# --- Discrete-event simulation ------------------------------------------------
# Chunks of CHUNK bytes. A port sends one chunk at a time at the line rate. A
# switch is cut-through: it starts a chunk out ALPHA_H after it starts coming
# in. An endpoint adds a chunk once it has all of it, one chunk at a time. A
# switch that reduces waits for the whole chunk from every child. Every message
# takes the hop count the closed form charges, so this checks the algebra and
# the pipelining, not where a job's endpoints happen to sit.

class Sim:
    def __init__(self) -> None:
        self.heap: list = []
        self.count = 0
        self.now = 0.0
        self.free: dict = {}

    def at(self, t: float, fn, *args) -> None:
        self.count += 1
        heapq.heappush(self.heap, (t, self.count, fn, args))

    def hold(self, key, earliest: float, duration: float) -> tuple[float, float]:
        """Take a one-at-a-time resource from ``earliest`` for ``duration``."""
        start = max(earliest, self.free.get(key, 0.0))
        self.free[key] = start + duration
        return start, start + duration

    def run(self) -> float:
        while self.heap:
            self.now, _, fn, args = heapq.heappop(self.heap)
            fn(*args)
        return self.now


B, G, AE, AH, AR = float(BETA), float(GAMMA), float(ALPHA_E), float(ALPHA_H), float(ALPHA_R)


def chunks(size: int) -> list[int]:
    full, rest = divmod(size, CHUNK)
    return [CHUNK] * full + ([rest] if rest else [])


def send(sim: Sim, rng: random.Random, tag, src: int, dst: int, size: int,
         n_hops: int, reduce: bool, then) -> None:
    """One message, chunk by chunk, event by event; ``then(t)`` when the
    receiver holds (and has added, if ``reduce``) the last byte."""
    parts = chunks(size)
    # A port sends whole messages in turn: this one starts when the endpoint
    # has prepared it and the message before it has left.
    begin = sim.hold(("tx", src), sim.now + AE * rng.uniform(0.9, 1.1), size * B)[0]

    def leave(j: int, start: float) -> None:
        sim.at(start, hop, j, 1, start)
        if j + 1 < len(parts):
            sim.at(start + parts[j] * B, leave, j + 1, start + parts[j] * B)

    def hop(j: int, k: int, head_in: float) -> None:
        s = parts[j]
        key = ("rx", dst) if k == n_hops else (tag, k)
        start, end = sim.hold(key, head_in + AH, s * B)
        if k < n_hops:
            sim.at(start, hop, j, k + 1, start)
        else:
            sim.at(end, arrive, j)

    def arrive(j: int) -> None:
        end = sim.hold(("add", dst), sim.now, parts[j] * G)[1] if reduce else sim.now
        if j + 1 == len(parts):
            sim.at(end, then, end)

    sim.at(begin, leave, 0, begin)


def des_host(p: int, sizes: list[tuple[int, bool]], partner, seed: int) -> float:
    """Rounds of one message per node. ``sizes[r]`` is (bytes, reduce?) and
    ``partner(i, r)`` is who node i sends to. A node starts round r + 1 when it
    has taken in all of round r."""
    sim, rng, n_hops = Sim(), random.Random(seed), hops(p)

    def start(i: int, r: int) -> None:
        size, reduce = sizes[r]
        dst = partner(i, r)
        send(sim, rng, (i, r), i, dst, size, n_hops, reduce,
             lambda t, d=dst, r=r: sim.at(t, start, d, r + 1) if r + 1 < len(sizes) else None)

    for i in range(p):
        sim.at(0.0, start, i, 0)
    return sim.run()


def des_ring(p: int, n: int, seed: int = SIM_SEED) -> float:
    assert n % p == 0
    sizes = [(n // p, True)] * (p - 1) + [(n // p, False)] * (p - 1)
    return des_host(p, sizes, lambda i, r: (i + 1) % p, seed)


def des_rhd(p: int, n: int, seed: int = SIM_SEED) -> float:
    assert is_pow2(p) and n % p == 0
    steps = p.bit_length() - 1
    down = [(n >> k, p >> k) for k in range(1, steps + 1)]     # (bytes, distance)
    plan = [(s, True, d) for s, d in down] + [(s, False, d) for s, d in reversed(down)]
    return des_host(p, [(s, r) for s, r, _ in plan], lambda i, r: i ^ plan[r][2], seed)


def des_sharp(p: int, n: int, seed: int = SIM_SEED) -> float:
    """Up a tree of ``depth(p)`` levels and back down, chunk by chunk."""
    sim, rng, d = Sim(), random.Random(seed), depth(p)
    parts = chunks(n)
    # node ids: level 0 are endpoints; level l node x has children x*72 .. x*72+71
    width = [p] + [-(-p // DOWN ** l) for l in range(1, d + 1)]
    kids = lambda l, x: range(x * DOWN, min((x + 1) * DOWN, width[l - 1]))
    waiting = {}
    finish = [0.0]

    def up(l: int, x: int, j: int) -> None:
        """Chunk j from node x at level l has fully reached its parent."""
        parent = (l + 1, x // DOWN, j)
        waiting[parent] = waiting.get(parent, 0) + 1
        if waiting[parent] == len(kids(l + 1, x // DOWN)):
            del waiting[parent]
            ready = sim.now + AH + AR
            if l + 1 == d:
                sim.at(ready, down, l + 1, x // DOWN, j)
            else:
                end = sim.hold(("up", l + 1, x // DOWN), ready, parts[j] * B)[1]
                sim.at(end, up, l + 1, x // DOWN, j)

    def down(l: int, x: int, j: int) -> None:
        """The head of reduced chunk j is at node x of level l, going down."""
        for c in kids(l, x):
            start, end = sim.hold(("down", l - 1, c), sim.now + AH, parts[j] * B)
            if l - 1 == 0:
                sim.at(end, done, end)
            else:
                sim.at(start, down, l - 1, c, j)

    def done(t: float) -> None:
        finish[0] = max(finish[0], t)

    for e in range(p):
        t = AE * rng.uniform(0.9, 1.1)
        for j, s in enumerate(parts):
            t += s * B
            sim.at(t, up, 0, e, j)
    sim.run()
    return finish[0]


#: (algorithm, p, n): every case is 1 MiB or more.
SIM_CASES = [
    ("ring", 8, MIB), ("ring", 8, 64 * MIB), ("ring", 16, 16 * MIB), ("ring", 128, 4 * MIB),
    ("rhd", 8, MIB), ("rhd", 64, 64 * MIB), ("rhd", 128, 16 * MIB),
    ("sharp", 8, MIB), ("sharp", 64, 16 * MIB), ("sharp", 144, MIB), ("sharp", 144, 16 * MIB),
]


def simulate(cases=SIM_CASES) -> list[dict]:
    closed = {"ring": t_ring, "rhd": t_rhd, "sharp": t_sharp}
    run = {"ring": des_ring, "rhd": des_rhd, "sharp": des_sharp}
    out = []
    for alg, p, n in cases:
        want, got = float(closed[alg](p, n)), run[alg](p, n)
        out.append({"alg": alg, "p": p, "bytes": n, "closed_us": want,
                    "des_us": got, "error_percent": 100 * (got - want) / want})
    return out


# --- Output -------------------------------------------------------------------

def table_rows() -> list[dict]:
    rows = []
    for p, n in TABLE:
        ring, rhd, sharp = t_ring(p, n), t_rhd(p, n), t_sharp(p, n)
        rows.append({
            "p": p, "bytes": n, "ring_us": float(ring),
            "rhd_us": None if rhd is None else float(rhd), "sharp_us": float(sharp),
            "ring_over_sharp": float(ring / sharp),
            "rhd_over_sharp": None if rhd is None else float(rhd / sharp),
            "chosen": select(p, n), "over_sat_max": n > SAT_MAX_BYTES,
        })
    return rows


def limit_rows() -> list[dict]:
    return [{
        "p": p, "limit": float(limit_ratio(p)),
        "ring_half_spec_bytes": float(half_ring_spec(p)),
        "ring_half_bytes": float(half_size(lat_ring(p), per_byte_host(p))),
        "rhd_half_bytes": float(half_size(lat_rhd(p), per_byte_host(p))),
        "sharp_half_bytes": float(half_size(lat_sharp(p), BETA)),
    } for p in LIMIT_P]


def everything(quick: bool = False) -> dict:
    return {
        "table": table_rows(),
        "limits": limit_rows(),
        "trace_ratio": TRACE_SHARP_GBPS / TRACE_HOST_GBPS,
        "trace_fits": trace_fits(),
        "allocation": {k: allocate(v) for k, v in examples().items()},
        "simulation": [] if quick else simulate(),
    }


def size(n: float) -> str:
    for unit, name in ((GIB, "GiB"), (MIB, "MiB"), (KIB, "KiB")):
        if n >= unit:
            return f"{n / unit:,.1f} {name}"
    return f"{n:,.0f} B"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--quick", action="store_true", help="skip the simulations")
    args = ap.parse_args()
    data = everything(args.quick)
    if args.json:
        print(json.dumps(data, indent=1))
        return
    print("Costs, microseconds (estimated constants)")
    print(f"{'p':>6} {'n':>10} {'ring':>10} {'RHD':>10} {'SHARP':>10} {'ring/S':>8} {'RHD/S':>6}  chosen")
    for r in data["table"]:
        print(f"{r['p']:>6,} {size(r['bytes']):>10} {r['ring_us']:>10,.1f} {r['rhd_us']:>10,.1f} "
              f"{r['sharp_us']:>10,.1f} {r['ring_over_sharp']:>8,.2f} {r['rhd_over_sharp']:>6.2f}  "
              f"{r['chosen']}{'  (over one SAT message)' if r['over_sat_max'] else ''}")
    print("\nLimits")
    for r in data["limits"]:
        print(f"  p={r['p']:>5,}  large-n ratio {r['limit']:.4f}   half sizes: ring {size(r['ring_half_bytes'])} "
              f"(spec's p a/beta {size(r['ring_half_spec_bytes'])}), RHD {size(r['rhd_half_bytes'])}, "
              f"SHARP {size(r['sharp_half_bytes'])}")
    print(f"\nWhere the trace's {data['trace_ratio']} is met (p up to 64)")
    for f in data["trace_fits"]:
        print(f"  p={f['p']:>2} against {f['against']:<4} n = {size(f['bytes']):>12}   ports to reach 1,600 Gb/s: {f['ports']:.2f}")
    print("\nAllocation, ms saved per step")
    for name, a in data["allocation"].items():
        print(f"  {name}: savings {a['savings_ms']}")
        for rule in ("exact", "greedy", "ratio"):
            print(f"    {rule:<6} {a[rule][0]} {a[rule][1]:.2f}")
    if data["simulation"]:
        print(f"\nSimulation against the closed forms (seed {SIM_SEED}, {CHUNK}-byte chunks)")
        for s in data["simulation"]:
            print(f"  {s['alg']:<5} p={s['p']:>4} n={size(s['bytes']):>9}  closed {s['closed_us']:>10,.1f}  "
                  f"simulated {s['des_us']:>10,.1f}  {s['error_percent']:+.2f}%")


if __name__ == "__main__":
    main()

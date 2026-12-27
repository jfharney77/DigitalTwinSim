#!/usr/bin/env python3
"""DCI-208: re-compute the mixture-of-experts tables without app/moe.py.

Prints both tables of GPU/spec_moe.md from three routes that share no code
with the app:

  * the exact binomial overflow sum (each pmf term by log-gamma, no
    recurrence),
  * the normal closed form,
  * a seeded Monte Carlo (seed 208) that routes every token to a joint set
    of 8 distinct experts, so it also checks that the drop depends only on
    the marginals (Lemma 1).

Plain Python, standard library only. The Monte Carlo takes a few minutes at
the default 500 trials:

    python3 tools/gpu_moe_tables.py               # everything
    python3 tools/gpu_moe_tables.py --trials 20   # a quick look
    python3 tools/gpu_moe_tables.py --trials 0    # no Monte Carlo
"""

from __future__ import annotations

import argparse
import math
import random
from bisect import bisect_right

E, K, G, T = 64, 8, 8, 32_768
SKEWS = (0.0, 0.25, 0.5, 0.7)
CFS = (1.0, 1.25, 1.5, 2.0)
SEED = 208


def router(s: float, experts: int = E, k: int = K) -> list[float]:
    w = [(r + 1.0) ** -s for r in range(experts)]
    total = sum(w)
    q = [k * x / total for x in w]
    assert max(q) <= 1.0, "this table never needs the cap"
    return q


def slots(cf: float) -> int:
    return math.ceil(cf * T * K / E - 1e-9)


def pmf(x: int, p: float) -> float:
    return math.exp(
        math.lgamma(T + 1) - math.lgamma(x + 1) - math.lgamma(T - x + 1)
        + x * math.log(p) + (T - x) * math.log1p(-p)
    )


def exact_overflow(p: float, c: int) -> float:
    mean, sd = T * p, math.sqrt(T * p * (1 - p))
    if c + 1 < mean - 12 * sd:
        return mean - c
    top = min(T, max(c, int(mean)) + int(12 * sd) + 2)
    return sum((x - c) * pmf(x, p) for x in range(c + 1, top + 1))


def normal_overflow(p: float, c: int) -> float:
    mean, sd = T * p, math.sqrt(T * p * (1 - p))
    z = (c - mean) / sd
    phi = math.exp(-z * z / 2) / math.sqrt(2 * math.pi)
    tail = math.erfc(z / math.sqrt(2)) / 2
    return sd * (phi - z * tail)


def drop(q: list[float], c: int, one=exact_overflow) -> float:
    return sum(one(p, c) for p in q) / (T * K)


def cf_for(q: list[float], eps: float, one=normal_overflow) -> float:
    lo, hi = 0, T
    while hi - lo > 1:
        mid = (lo + hi) // 2
        lo, hi = (lo, mid) if drop(q, mid, one) < eps else (mid, hi)
    return hi / (T * K / E)


# --- placement ----------------------------------------------------------------

def ratio(q: list[float], gpu_of: list[int], gpus: int = G) -> float:
    load = [0.0] * gpus
    for p, g in zip(q, gpu_of):
        load[g] += p
    return max(load) / (sum(q) / gpus)


def longest_first(q: list[float], cap: int | None = None) -> list[int]:
    load, held, out = [0.0] * G, [0] * G, [0] * len(q)
    for e in sorted(range(len(q)), key=lambda i: -q[i]):
        open_gpus = [g for g in range(G) if cap is None or held[g] < cap]
        g = min(open_gpus, key=load.__getitem__)
        out[e], load[g], held[g] = g, load[g] + q[e], held[g] + 1
    return out


def placements(q: list[float]) -> dict[str, list[int]]:
    return {
        "index": [e // (E // G) for e in range(E)],
        "round_robin": [e % G for e in range(E)],
        "lpt": longest_first(q),
        "lpt_equal": longest_first(q, E // G),
    }


# --- Monte Carlo ---------------------------------------------------------------

def monte_carlo_drop(q: list[float], trials: int, orders: int = 997) -> list[float]:
    """Mean dropped fraction at each cf. A token's 8 experts come from
    systematic sampling over a shuffled expert order: the picks are distinct
    and expert e is picked with probability q_e exactly, whatever the order,
    so they are correlated within a token and independent between tokens."""
    rng = random.Random(SEED)
    tables = []
    for _ in range(orders):
        order = list(range(E))
        rng.shuffle(order)
        total, cum = 0.0, []
        for e in order:
            total += q[e]
            cum.append(total)
        cum[-1] = float(K)
        tables.append((order, cum))
    caps = [slots(cf) for cf in CFS]
    sums = [0.0] * len(CFS)
    rand = rng.random
    for _ in range(trials):
        load = [0] * E
        for _token in range(T):
            order, cum = tables[int(rand() * orders)]
            u = rand()
            for i in range(K):
                load[order[bisect_right(cum, u + i)]] += 1
        assert sum(load) == T * K
        for j, c in enumerate(caps):
            sums[j] += sum(x - c for x in load if x > c) / (T * K)
    return [s / trials for s in sums]


def fair_router_noise(trials: int) -> float:
    """Busiest GPU over the mean in dropless mode with a fair router: every
    token takes 8 of 64 experts uniformly, 8 experts to a GPU."""
    rng = random.Random(SEED)
    gpu_of = [e // (E // G) for e in range(E)]
    experts = range(E)
    total = 0.0
    for _ in range(trials):
        load = [0] * G
        for _token in range(T):
            for e in rng.sample(experts, K):
                load[gpu_of[e]] += 1
        total += max(load) / (T * K / G)
    return total / trials


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--trials", type=int, default=500)
    trials = ap.parse_args().trials

    print(f"E={E} k={K} G={G} T={T}; fair share {T * K // E} tokens per expert")
    print("\nDropped tokens, padded mode (percent): exact / closed form"
          + (" / Monte Carlo" if trials else ""))
    for s in SKEWS:
        q = router(s)
        exact = [drop(q, slots(cf)) for cf in CFS]
        closed = [drop(q, slots(cf), normal_overflow) for cf in CFS]
        mc = monte_carlo_drop(q, trials) if trials else None
        cells = []
        for j, cf in enumerate(CFS):
            cell = f"cf {cf}: {100 * exact[j]:.3f} / {100 * closed[j]:.3f}"
            if mc:
                cell += f" / {100 * mc[j]:.3f}"
            cells.append(cell)
        floor = [sum(max(T * p - slots(cf), 0) for p in q) / (T * K) for cf in CFS]
        print(f"  s={s:<4} hottest {max(q) * E / K:.3f}x | " + " | ".join(cells))
        print(f"         deterministic floor: "
              + " ".join(f"{100 * f:.3f}" for f in floor)
              + f" | cf for <1%: exact {cf_for(q, 0.01, exact_overflow):.4f},"
              + f" closed {cf_for(q, 0.01):.4f}")

    print("\nDropless mode, busiest GPU over the mean, by placement")
    for s in SKEWS:
        q = router(s)
        r = {name: ratio(q, a) for name, a in placements(q).items()}
        lpt = placements(q)["lpt"]
        held = [lpt.count(g) for g in range(G)]
        copies = [max(1, math.ceil(64 * p / K - 1e-9)) for p in q]
        print(f"  s={s:<4} index {r['index']:.3f}  round-robin {r['round_robin']:.3f}"
              f"  LPT {r['lpt']:.3f} (experts per GPU {held})"
              f"  LPT with 8 per GPU {r['lpt_equal']:.3f}")
        print(f"         padded at 1% / LPT {cf_for(q, 0.01) / r['lpt']:.2f}"
              f" (/ LPT 8 per GPU {cf_for(q, 0.01) / r['lpt_equal']:.2f})"
              f" | one expert per GPU: hottest {max(q) * E / K:.2f}x,"
              f" replicas {max(copies)}, copies in all {sum(copies)}")

    bytes_ = 2 * (T / G) * K * 7168 * 2 * (1 - 1 / G)
    print(f"\nAll-to-all per GPU per layer (h=7168, bf16): {bytes_ / 1e9:.3f} GB")
    bound = math.sqrt(E / (2 * math.pi * T * K))
    print(f"Noise bound sqrt(E / 2 pi T k): {100 * bound:.3f}%")
    if trials:
        print(f"Fair router, busiest GPU over mean from noise alone "
              f"({trials} trials): {100 * (fair_router_noise(trials) - 1):.2f}%")


if __name__ == "__main__":
    main()

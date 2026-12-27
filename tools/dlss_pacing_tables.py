#!/usr/bin/env python3
"""The NvidiaDLSS frame-pacing tables, worked independently (DCI-353).

    python3 tools/dlss_pacing_tables.py

Imports nothing from the twin: NVIDIA's three per-frame times and the panel
rate are typed here a second time on purpose, so ``test_pacing.py`` can
compare the two. This file works on whole lists in separate passes (draw the
render times, plan every frame, apply the panel, then measure); the twin's
``app/pacing.py`` is one streaming loop. The two share a seed and a draw
order, nothing else.

Every figure printed is an estimate from the twin's own model. NVIDIA does
not publish its pacing predictor or a render-time distribution.
"""

from __future__ import annotations

import math
import random
import sys

# NVIDIA, RTX 5090 at 3840 x 2160 (ms): the twin's standard scene render at
# Performance mode, Super Resolution Preset M, frame generation 2X and 4X.
RENDER_MS = 12.5
SR_MS = 1.05
FG_MS = {2: 1.72, 4: 3.32}
FG_MS[3] = (FG_MS[2] + FG_MS[4]) / 2  # the twin's straight line; not NVIDIA's
MEAN_MS = RENDER_MS + SR_MS + FG_MS[4]  # 16.87
HZ = 240
SLOT = 1000.0 / HZ
SPEED_PX_S = 3840
SEED = 351
N = 20_000
WARM = 100
ALPHA = 0.25


def intervals(mean, cv, n, seed, ar1=0.0, limiter=None):
    """n render intervals: normal about ``mean``, floored at mean / 4, drawn
    in order from one seeded generator. ``ar1`` correlates neighbours without
    changing the spread; ``limiter`` is a frame limiter that waits."""
    rng = random.Random(seed)
    out, x = [], 0.0
    for i in range(n):
        z = rng.gauss(0.0, 1.0)
        x = z if i == 0 or ar1 == 0.0 else ar1 * x + math.sqrt(1 - ar1 * ar1) * z
        t = max(mean * (1 + cv * x), mean / 4)
        if limiter is not None:
            t = max(t, limiter)
        out.append(t)
    return out


def run(m=4, mean=MEAN_MS, cv=0.10, beta=1.0, policy="queue", refresh="vrr",
        alpha=ALPHA, n=N, seed=SEED, ar1=0.0, limiter=None, warm=WARM, hz=HZ,
        delay_first=False):
    """``delay_first`` is DCI-353's reading: the first frame of a batch waits
    one planned interval. The default presents it at once, as NVIDIA's guide
    says to, so the rendered frame is held back m - 1 intervals."""
    slot = 1000.0 / hz
    ts = intervals(mean, cv, n, seed, ar1, limiter)

    # Pass 1: completions and the predictor each batch is planned with.
    done, pred, c, p = [], [], 0.0, mean
    for t in ts:
        c += t
        done.append(c)
        pred.append(p)
        p = alpha * t + (1 - alpha) * p

    # Pass 2: plan. Each entry: (batch, planned display, content instant).
    frames, end = [], -math.inf
    for k in range(n):
        start = done[k] if policy == "preempt" else max(done[k], end)
        end = start + beta * pred[k]
        prev_done = done[k] - ts[k]
        for j in range(1, m + 1):
            lead = j if delay_first else j - 1
            frames.append((k, start + lead * beta * pred[k] / m, prev_done + j * ts[k] / m))

    # Pass 3: the panel, then (preempt) drop what the next batch overtakes.
    shown, last, dropped = [], -math.inf, 0
    for k, d, content in frames:
        if refresh == "fixed":
            d = max(math.ceil(d / slot - 1e-9) * slot, last + slot)
        else:
            d = max(d, last + slot)
        if policy == "preempt" and k + 1 < n and d > done[k + 1]:
            dropped += k >= warm
            continue
        last = d
        if k >= warm:
            shown.append((d, d - content))

    lat = sorted(x for _, x in shown)
    mean_lat = sum(lat) / len(lat)
    judder = math.sqrt(sum((x - mean_lat) ** 2 for x in lat) / len(lat))
    span = shown[-1][0] - shown[0][0]
    return {
        "latency": mean_lat,
        "judder": judder,
        "p99": lat[min(len(lat) - 1, math.ceil(0.99 * len(lat)) - 1)],
        "dropped": dropped / (dropped + len(lat)),
        "shown_per_s": (len(lat) - 1) / span * 1000.0,
        "judder_px": judder * SPEED_PX_S / 1000.0,
    }


# ---- closed forms ---------------------------------------------------------

def predictor_sd(sigma, alpha=ALPHA):
    return sigma * math.sqrt(alpha / (2 - alpha))


def sigma_e(sigma, alpha=ALPHA):
    return sigma * math.sqrt(2 / (2 - alpha))


def judder_no_carry(sigma, m, alpha=ALPHA, delay_first=False):
    """RMS of display minus content when every batch starts at its own
    completion: frame j waits T(1 - j/m) + P lead/m, lead = j - 1 (or j when
    the first frame is delayed). T and P are independent."""
    vp = predictor_sd(sigma, alpha) ** 2
    total = 0.0
    for j in range(1, m + 1):
        lead = j if delay_first else j - 1
        total += sigma ** 2 * (1 - j / m) ** 2 + vp * (lead / m) ** 2
    return math.sqrt(total / m)


def drop_late_delayed(sigma, m, alpha=ALPHA):
    """DCI-353's reading only (first frame delayed one interval), late frames
    dropped, no panel limit: (latency under the mean interval, judder).
    Worked group by group: frames
    1..m-1 are shown (nearly) always; frame m is shown when P < T', half the
    time, and those P are the short ones."""
    vp = predictor_sd(sigma, alpha) ** 2
    se = math.sqrt(sigma ** 2 + vp)
    delta = vp / se * math.sqrt(2 / math.pi)   # E[P] - E[P | P < T']
    groups = [(1.0, 0.0, sigma ** 2 * (1 - j / m) ** 2 + vp * (j / m) ** 2)
              for j in range(1, m)]
    groups.append((0.5, -delta, vp - delta ** 2))
    weight = sum(w for w, _, _ in groups)
    mean = sum(w * mu for w, mu, _ in groups) / weight
    var = sum(w * (v + (mu - mean) ** 2) for w, mu, v in groups) / weight
    return -mean, math.sqrt(var)


def _phi(z):
    return math.exp(-z * z / 2) / math.sqrt(2 * math.pi)


def _cdf(z):
    return 0.5 * math.erfc(-z / math.sqrt(2))


def service_moments(mean, cv, beta, m, alpha=ALPHA, hz=HZ):
    """Mean and sd of S = max(beta P, m slots), P normal."""
    floor = m * 1000.0 / hz
    mu, sd = beta * mean, beta * predictor_sd(cv * mean, alpha)
    if sd == 0:
        return max(mu, floor), 0.0
    z = (floor - mu) / sd
    first = floor * _cdf(z) + mu * (1 - _cdf(z)) + sd * _phi(z)
    second = floor * floor * _cdf(z) + (mu * mu + sd * sd) * (1 - _cdf(z)) + sd * (floor + mu) * _phi(z)
    return first, math.sqrt(max(0.0, second - first * first))


def kingman(mean, cv, beta, m, alpha=ALPHA, hz=HZ):
    """(utilisation, wait ms). None for the wait at utilisation >= 1."""
    s, sd = service_moments(mean, cv, beta, m, alpha, hz)
    rho = s / mean
    if rho >= 1:
        return rho, None
    return rho, rho / (1 - rho) * (cv * cv + (sd / s) ** 2) / 2 * s


def fixed_floor(hz=HZ):
    slot = 1000.0 / hz
    return slot / 2, slot / math.sqrt(12)


ROWS = [
    ("4X, show every frame", dict(beta=1.0)),
    ("4X, plan 5% short", dict(beta=0.95)),
    ("4X, drop late frames", dict(policy="preempt")),
    ("4X capped at 225/s, plan 5% short", dict(beta=0.95, mean=4000 / 225)),
    ("3X at the same rendered rate, plan 5% short", dict(m=3, beta=0.95)),
    ("4X, no wobble, show every frame", dict(cv=0.0)),
    # The rows after this one are not in DCI-353.
    ("4X, no wobble, plan 5% short", dict(cv=0.0, beta=0.95)),
    ("3X at its own cost (16.07 ms), plan 5% short",
     dict(m=3, beta=0.95, mean=RENDER_MS + SR_MS + FG_MS[3])),
    ("4X, limiter that waits to 225/s, plan 5% short",
     dict(beta=0.95, limiter=4000 / 225)),
]


def main() -> None:
    quick = "--quick" in sys.argv
    print(f"Pacing table, seed {SEED}, {N:,} rendered frames, CV 10%, alpha {ALPHA}")
    print("  latency / judder / p99 ms, judder px, dropped, shown per s; VRR then (fixed)")
    for label, kw in ROWS:
        a, b = run(**kw), run(refresh="fixed", **kw)
        print(f"  {label:<48} {a['latency']:6.2f} ({b['latency']:6.2f})  "
              f"{a['judder']:5.2f} ({b['judder']:5.2f})  {a['p99']:6.2f}  "
              f"{a['judder_px']:5.1f}px  {a['dropped']:6.2%}  {a['shown_per_s']:6.1f}")

    sigma = 0.10 * MEAN_MS
    print("\nClosed forms at CV 10%")
    print(f"  predictor sd {predictor_sd(sigma):.3f} ms, error sd {sigma_e(sigma):.3f} ms")
    for m in (2, 3, 4, 6):
        free = run(m=m, policy="preempt", hz=1_000_000)
        print(f"  judder without carry-over, M={m}: {judder_no_carry(sigma, m):.3f} ms "
              f"(simulated, no panel limit: {free['judder']:.3f}, "
              f"{free['dropped']:.2%} dropped)")
    for beta in (1.0, 0.95):
        rho, w = kingman(MEAN_MS, 0.10, beta, 4)
        print(f"  Kingman beta {beta}: utilisation {rho:.4f}, wait "
              + ("none (not below 1)" if w is None else f"{w:.2f} ms"))
    half, rms = fixed_floor()
    print(f"  fixed-refresh floor: +{half:.3f} ms latency, {rms:.3f} ms judder")

    print("\nDCI-353's reading: the first frame of a batch waits one interval")
    for label, kw in ROWS[:6]:
        a, b = run(delay_first=True, **kw), run(delay_first=True, refresh="fixed", **kw)
        print(f"  {label:<48} {a['latency']:6.2f} ({b['latency']:6.2f})  "
              f"{a['judder']:5.2f} ({b['judder']:5.2f})  {a['dropped']:6.2%}")
    under, j = drop_late_delayed(sigma, 4)
    free = run(policy="preempt", hz=1_000_000, delay_first=True)
    print(f"  drop late, no panel limit: closed {MEAN_MS - under:.3f} / {j:.3f} ms, "
          f"simulated {free['latency']:.3f} / {free['judder']:.3f}; "
          f"no-carry form {judder_no_carry(sigma, 4, delay_first=True):.3f}")

    print("\nWalk at the trace's operating point (show every frame / plan 5% short)")
    for cv in (0.0, 0.05, 0.10, 0.20):
        a, b = run(cv=cv), run(cv=cv, beta=0.95)
        print(f"  CV {cv:4.0%}: {a['latency']:6.2f} / {a['judder']:5.2f}    "
              f"{b['latency']:6.2f} / {b['judder']:5.2f}")

    if quick:
        return
    print("\nRun length, 4X show every frame (latency ms): does it settle?")
    for n in (2_000, 20_000, 200_000):
        cells = [run(n=n, seed=s)["latency"] for s in (351, 352, 353)]
        b = [run(n=n, seed=s, beta=0.95)["latency"] for s in (351, 352, 353)]
        print(f"  n {n:>7,}: beta 1 " + ", ".join(f"{x:.1f}" for x in cells)
              + "   beta 0.95 " + ", ".join(f"{x:.1f}" for x in b))

    print("\nCorrelated render times (AR(1)), 4X plan 5% short")
    for phi in (0.0, 0.5, 0.8):
        a = run(beta=0.95, ar1=phi)
        print(f"  phi {phi}: {a['latency']:6.2f} / {a['judder']:5.2f} ms")


if __name__ == "__main__":
    main()

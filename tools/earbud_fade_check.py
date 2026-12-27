#!/usr/bin/env python3
"""A second, independent count of the earbuds' fades (DCI-233).

``tools/earbud_fade_tables.py`` adds 24 waves in the time domain. This file
shares no code with it and works from the other end: it shapes Gaussian noise
to the Doppler spectrum of a Rayleigh channel, ``1 / (pi * sqrt(1 - f^2))``,
and inverse-transforms it, so it has some 500 waves on a fixed comb instead of 24. Crossings are read from the sampled power, not from
the complex signal. It also has the two closed forms the counts must approach:
Rice's crossing rate and mean fade length, and the deep-fade law for the
length of a fade.

    python3 tools/earbud_fade_check.py --blocks 160    # about two minutes

Time is in Doppler cycles. Standard library only.
"""

from __future__ import annotations

import argparse
import cmath
import math
import random
from functools import lru_cache
from pathlib import Path

TABLES = (Path(__file__).resolve().parents[1]
          / "DellProPlusEarbuds/backend/app/radio_tables.py")

STEPS = 256         # samples per Doppler cycle; power is read sample by sample
SIZE = 1 << 16      # samples per block: 256 cycles, joined end to end


def crossing_rate(margin_db: float, looks: int = 1) -> float:
    """Fades per Doppler cycle (Rice), for the best of ``looks`` channels."""
    r2 = 10 ** (-margin_db / 10)
    one = math.sqrt(2 * math.pi * r2) * math.exp(-r2)
    return looks * one * (1 - math.exp(-r2)) ** (looks - 1)


def mean_fade(margin_db: float, looks: int = 1) -> float:
    """Mean fade length in Doppler cycles."""
    return (1 - math.exp(-10 ** (-margin_db / 10))) ** looks / crossing_rate(margin_db, looks)


def bessel_i1(x: float) -> float:
    total, term, k = 0.0, x / 2, 0
    while term > 1e-17 * max(total, 1e-300):
        total += term
        k += 1
        term *= (x / 2) ** 2 / (k * (k + 1))
    return total


def deep_fade_tail(u: float, margin_db: float) -> float:
    """P(one channel's fade lasts longer than u cycles), in the deep-fade limit."""
    t = u / mean_fade(margin_db)
    if t == 0:
        return 1.0
    x = 2 / (math.pi * t * t)
    if x > 600:
        return 1.0
    return 2 / t * bessel_i1(x) * math.exp(-x)


@lru_cache(maxsize=None)
def _twiddles(n: int) -> tuple[complex, ...]:
    return tuple(cmath.rect(1, 2 * math.pi * k / n) for k in range(n // 2))


def inverse_fft(a: list[complex]) -> list[complex]:
    """Unscaled inverse transform of a list whose length is a power of two."""
    n = len(a)
    if n == 1:
        return a
    even, odd = inverse_fft(a[::2]), inverse_fft(a[1::2])
    odd = [w * x for w, x in zip(_twiddles(n), odd)]
    return [x + y for x, y in zip(even, odd)] + [x - y for x, y in zip(even, odd)]


def power(rng: random.Random) -> list[float]:
    """One block of received power, mean 1."""
    cycles = SIZE // STEPS
    spectrum = [0j] * SIZE
    for k in range(-cycles, cycles + 1):
        lo, hi = max(-1.0, (k - 0.5) / cycles), min(1.0, (k + 0.5) / cycles)
        share = (math.asin(hi) - math.asin(lo)) / math.pi
        s = math.sqrt(share / 2)
        spectrum[k % SIZE] = complex(rng.gauss(0, s), rng.gauss(0, s))
    return [z.real * z.real + z.imag * z.imag for z in inverse_fft(spectrum)]


def fade_lengths(p: list[float], threshold: float) -> list[float]:
    """Length in cycles of every fade in a block that is joined end to end."""
    n = len(p)
    starts = [i for i in range(n) if p[i] < threshold <= p[i - 1]]
    out = []
    for i in starts:
        a, b = p[i - 1], p[i]
        length = (threshold - b) / (a - b)          # part of the step before i
        j = i
        while p[(j + 1) % n] < threshold:
            j += 1
        a, b = p[j % n], p[(j + 1) % n]
        out.append((length + (j - i) + (threshold - a) / (b - a)) / STEPS)
    return out


def run(blocks: int, margins, u_grid, seed: int = 11) -> tuple[dict, dict]:
    """Counts[looks][(u, margin)] for 1 and 4 looks, and the cycles watched."""
    rng = random.Random(seed)
    counts = {m: {(u, d): 0 for u in u_grid for d in margins} for m in (1, 4)}
    for _ in range(blocks):
        four = [power(rng) for _ in range(4)]
        for m, signals in ((1, four), (4, [[max(x) for x in zip(*four)]])):
            for p in signals:
                for d in margins:
                    lengths = fade_lengths(p, 10 ** (-d / 10))
                    for u in u_grid:
                        counts[m][u, d] += sum(x > u for x in lengths)
    watched = blocks * SIZE // STEPS
    return counts, {1: 4 * watched, 4: watched}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--blocks", type=int, default=160)
    args = ap.parse_args()
    t: dict = {}
    exec(compile(TABLES.read_text(), str(TABLES), "exec"), t)
    margins = t["MARGINS_DB"]
    counts, watched = run(args.blocks, margins, t["U_GRID"])
    worst = 0.0
    print("looks     u  margin  table/cycle  check/cycle  ratio  z   deep-fade law")
    for m in (1, 4):
        for i, u in enumerate(t["U_GRID"]):
            for k, d in enumerate(margins):
                a, b = t["COUNTS"][m][i][k], counts[m][u, d]
                if b < 50 or a < 50:
                    continue
                ra, rb = a / t["CYCLES"][m], b / watched[m]
                z = (rb / ra - 1) / math.sqrt(1 / a + 1 / b)
                worst = max(worst, abs(z))
                law = crossing_rate(d) * deep_fade_tail(u, d) if m == 1 else float("nan")
                print(f"{m:5d} {u:6.4f} {d:6d} {ra:12.3e} {rb:12.3e} {rb / ra:6.3f} {z:5.1f} {law:12.3e}")
    print(f"largest |z| {worst:.1f}")


if __name__ == "__main__":
    main()

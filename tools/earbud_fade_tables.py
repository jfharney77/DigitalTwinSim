#!/usr/bin/env python3
"""Fade counts for the earbuds' radio page (DCI-233).

Regenerates ``DellProPlusEarbuds/backend/app/radio_tables.py``: how often a
Rayleigh-fading signal drops below a threshold, and how often it stays there
longer than a given time. Time is counted in Doppler cycles, so one set of
runs serves every walking speed and every buffer: a buffer of B seconds at
Doppler f is ``u = B * f`` cycles long.

The signal is a sum of 24 waves from random directions (Clarke's model, the
one Jakes' simulator is built on), drawn afresh for every block so that the
average runs over many rooms and not over one fixed pattern. Each wave's
amplitude and phase are a complex Gaussian number, and one wave comes from
each twenty-fourth of the circle. Both matter: with equal strengths the deep
fades of four channels came out 6% too rare, and with directions drawn freely
every fade came out 2.4% too rare. Crossings are found on the straight line between two complex
samples, so a fade shorter than one sample step is still seen.

"Looks" stands for frequency hopping. With m looks the audio survives if any
one of m independently fading channels is above the threshold, so a fade is a
time when all m are below it.

    python3 tools/earbud_fade_tables.py --check            # one block against the file
    python3 tools/earbud_fade_tables.py --write --jobs 4   # about four minutes

Standard library only. ``tools/earbud_fade_check.py`` is the second,
independent implementation.
"""

from __future__ import annotations

import argparse
import cmath
import math
import random
import sys
from bisect import bisect_right
from multiprocessing import Pool
from pathlib import Path

OUT = (Path(__file__).resolve().parents[1]
       / "DellProPlusEarbuds/backend/app/radio_tables.py")

SEED = 7
PATHS = 24
STEPS_PER_CYCLE = 32
BLOCK_CYCLES = 256
#: Run on past the block so that a fade which starts inside it can finish.
GUARD_CYCLES = 8
BLOCKS = 8000
LOOKS = (1, 2, 4)

MARGINS_DB = (0, 2, 4, 6, 8, 10, 12, 15, 18, 21, 24, 27, 30)

WAVELENGTH_M = 299_792_458 / 2.44e9
SPEEDS = (1.2, 0.3, 0.05)          # m/s: walking, turning the head, sitting
BUFFERS_MS = (20, 40, 100, 200, 300)
#: 0 counts every fade; the rest are the page's buffers at the page's speeds.
U_GRID = (0.0, *sorted(round(b / 1000 * v / WAVELENGTH_M, 4)
                       for v in SPEEDS for b in BUFFERS_MS))

#: The recording drawn on the page: 20 cycles, every second sample.
STRIP_CYCLES = 20
STRIP_STEPS_PER_CYCLE = 16

Interval = tuple[float, float]


def wave(rng: random.Random, samples: int) -> list[complex]:
    """One channel: ``samples`` complex values with mean power 1."""
    s = math.sqrt(0.5 / PATHS)
    z = [complex(rng.gauss(0, s), rng.gauss(0, s)) for _ in range(PATHS)]
    turn = [cmath.rect(1, 2 * math.pi * math.cos(2 * math.pi * (k + rng.random()) / PATHS)
                       / STEPS_PER_CYCLE) for k in range(PATHS)]
    out = []
    for _ in range(samples):
        out.append(sum(z))
        z = [a * b for a, b in zip(z, turn)]
    return out


def fades(h: list[complex], thresholds: list[float]) -> list[list[Interval]]:
    """For each power threshold, the times (in samples) spent below it."""
    n = len(h) - 1
    p = [x.real * x.real + x.imag * x.imag for x in h]
    low = []
    for i in range(n):
        d = h[i + 1] - h[i]
        a = d.real * d.real + d.imag * d.imag
        b = h[i].real * d.real + h[i].imag * d.imag
        low.append(p[i] - b * b / a if 0 < -b < a else min(p[i], p[i + 1]))
    result = []
    for t in thresholds:
        spans: list[Interval] = []
        start = 0.0 if p[0] < t else None
        for i in [k for k in range(n) if low[k] < t]:
            below0, below1 = p[i] < t, p[i + 1] < t
            if below0 and below1:
                continue
            d = h[i + 1] - h[i]
            a = d.real * d.real + d.imag * d.imag
            b = h[i].real * d.real + h[i].imag * d.imag
            root = math.sqrt(max(0.0, b * b - a * (p[i] - t)))
            if not below0:
                start = i + (-b - root) / a
            if not below1:
                spans.append((start, i + (-b + root) / a))
                start = None
        if start is not None:
            spans.append((start, float(n)))
        result.append(spans)
    return result


def both(a: list[Interval], b: list[Interval]) -> list[Interval]:
    """The times that are in ``a`` and in ``b``."""
    out, i, j = [], 0, 0
    while i < len(a) and j < len(b):
        lo, hi = max(a[i][0], b[j][0]), min(a[i][1], b[j][1])
        if lo < hi:
            out.append((lo, hi))
        if a[i][1] < b[j][1]:
            i += 1
        else:
            j += 1
    return out


def block(index: int) -> dict[int, list[list[int]]]:
    """Counts[looks][u][margin] of fades longer than u that start in the block."""
    rng = random.Random(SEED * 1_000_003 + index)
    samples = (BLOCK_CYCLES + GUARD_CYCLES) * STEPS_PER_CYCLE + 1
    thresholds = [10 ** (-m / 10) for m in MARGINS_DB]
    channels = [fades(wave(rng, samples), thresholds) for _ in range(max(LOOKS))]
    counts = {m: [[0] * len(MARGINS_DB) for _ in U_GRID] for m in LOOKS}
    edges = [u * STEPS_PER_CYCLE for u in U_GRID]
    for k in range(len(MARGINS_DB)):
        ones = [c[k] for c in channels]
        pairs = [both(ones[0], ones[1]), both(ones[2], ones[3])]
        for m, groups in ((1, ones), (2, pairs), (4, [both(*pairs)])):
            for spans in groups:
                for a, b in spans:
                    if 0 < a < BLOCK_CYCLES * STEPS_PER_CYCLE:
                        for j in range(bisect_right(edges, b - a)):
                            counts[m][j][k] += 1
    return counts


def cycles(blocks: int) -> dict[int, int]:
    """Doppler cycles watched for each number of looks."""
    return {m: blocks * BLOCK_CYCLES * (max(LOOKS) // m) for m in LOOKS}


def strip() -> tuple[list[float], list[float]]:
    """One recording in dB about the mean: one channel, and the best of four."""
    rng = random.Random(SEED)
    samples = STRIP_CYCLES * STEPS_PER_CYCLE + 1
    waves = [wave(rng, samples)[:: STEPS_PER_CYCLE // STRIP_STEPS_PER_CYCLE]
             for _ in range(max(LOOKS))]
    db = [[20 * math.log10(max(abs(x), 1e-3)) for x in w] for w in waves]
    return [round(x, 1) for x in db[0]], [round(max(x), 1) for x in zip(*db)]


def _rows(values, per_line: int = 16) -> str:
    cells = [str(v) for v in values]
    lines = [", ".join(cells[i:i + per_line]) for i in range(0, len(cells), per_line)]
    return "(\n    " + ",\n    ".join(lines) + ",\n)"


def _nested(counts: dict[int, list[list[int]]]) -> str:
    out = ["{"]
    for m in LOOKS:
        out.append(f"    {m}: (")
        out += [f"        ({', '.join(map(str, row))})," for row in counts[m]]
        out.append("    ),")
    return "\n".join([*out, "}"])


def render(total, first, blocks: int) -> str:
    one, four = strip()
    return f'''"""Generated by tools/earbud_fade_tables.py. Do not edit by hand.

Fades of a simulated Rayleigh channel, counted by how long they last. Times
are in Doppler cycles. ``COUNTS[looks][i][k]`` is the number of fades longer
than ``U_GRID[i]`` cycles, with the mean signal ``MARGINS_DB[k]`` above the
threshold, in ``CYCLES[looks]`` cycles. ``FIRST_BLOCK`` is the same count for
the first block alone, which ``--check`` and the tests run again.
"""

SEED = {SEED}
PATHS = {PATHS}
BLOCKS = {blocks}

MARGINS_DB = {MARGINS_DB}

U_GRID = {U_GRID}

CYCLES = {cycles(blocks)}

COUNTS = {_nested(total)}

FIRST_BLOCK = {_nested(first)}

#: A recording for the page, in dB about the mean power.
STRIP_STEPS_PER_CYCLE = {STRIP_STEPS_PER_CYCLE}
STRIP_ONE_LOOK = {_rows(one)}
STRIP_BEST_OF_FOUR = {_rows(four)}
'''


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true", help="run every block and write the module")
    ap.add_argument("--check", action="store_true", help="run the first block and compare")
    ap.add_argument("--jobs", type=int, default=1)
    args = ap.parse_args()
    if args.write:
        total = {m: [[0] * len(MARGINS_DB) for _ in U_GRID] for m in LOOKS}
        first = None
        with Pool(args.jobs) as pool:
            for c in pool.imap(block, range(BLOCKS), chunksize=8):
                first = first or c
                for m in LOOKS:
                    for i, row in enumerate(c[m]):
                        for k, v in enumerate(row):
                            total[m][i][k] += v
        OUT.write_text(render(total, first, BLOCKS))
        print(f"wrote {OUT}")
        return 0
    scope: dict = {}
    exec(compile(OUT.read_text(), str(OUT), "exec"), scope)
    got = block(0)
    same = all(tuple(map(tuple, got[m])) == scope["FIRST_BLOCK"][m] for m in LOOKS)
    same = same and strip() == (list(scope["STRIP_ONE_LOOK"]), list(scope["STRIP_BEST_OF_FOUR"]))
    print("the first block matches the file" if same else "the first block differs from the file")
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())

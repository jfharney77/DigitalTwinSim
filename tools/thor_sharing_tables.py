#!/usr/bin/env python3
"""The NvidiaJetsonAGXThor second-model tables, worked independently
(TI-040).

    python3 tools/thor_sharing_tables.py

Imports nothing from the twin: the stage times are typed here a second time
on purpose, so ``test_sharing.py`` can compare the two. The break-even share
and the longest kernel are found by walking the values one at a time, and the
free GPU time by marking every 100 µs slot of a long run.
"""

from __future__ import annotations

PERIOD = 50_000
# µs
BEFORE = 500 + 2_000 + 1_500  # tick, sense, ingest
CALL = 13_600 + 26_300  # the policy call
AFTER = 2_000 + 1_000  # check, actuate


def stretched(share_permille: int) -> int:
    """Smallest whole µs in which the call's share of the GPU does the work."""
    us = CALL * 1000 // (1000 - share_permille)
    while us * (1000 - share_permille) < CALL * 1000:
        us += 1
    return us


def misses(call: int = CALL, wait: int = 0) -> bool:
    return BEFORE + wait + call + AFTER > PERIOD


def break_even_share() -> int:
    s = 0
    while not misses(call=stretched(s + 1)):
        s += 1
    return s


def longest_kernel() -> int:
    b = 0
    while not misses(wait=b + 1):
        b += 1
    return b


def free_per_100ms(h: int, ticks: int = 80, slot: int = 100) -> int:
    """µs with no policy call on the GPU, per 100 ms, over ``ticks`` ticks
    (80 is a whole number of intervals for every h that divides it)."""
    ticks -= ticks % h
    busy = set()
    for first in range(0, ticks, h):
        start = first * PERIOD + BEFORE
        busy.update(range(start // slot, (start + CALL) // slot))
    free = ticks * PERIOD // slot - len(busy)
    return free * slot * 100_000 // (ticks * PERIOD)


def main() -> None:
    print(f"work {BEFORE + CALL + AFTER} µs, slack {PERIOD - BEFORE - CALL - AFTER} µs")
    print("\nTime-slice: share (permille), call µs, misses")
    for s in (0, 72, 73, 200):
        c = stretched(s)
        print(f"  {s:>3}  {c}  {misses(call=c)}")
    print(f"  break-even {break_even_share()} permille")
    print(f"\nLongest uninterruptible kernel: {longest_kernel()} µs")
    print("\nChunked: h, GPU µs with no policy call per 100 ms")
    for h in (1, 2, 4, 8, 16):
        print(f"  {h:>2}  {free_per_100ms(h)}")
    print("\nMulti-Instance GPU: not computed (no published policy time on a slice).")


if __name__ == "__main__":
    main()

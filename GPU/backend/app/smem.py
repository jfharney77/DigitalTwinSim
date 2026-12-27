"""Shared-memory banks and the one-column padding fix (DCI-019). Pure.

Shared memory is BANKS banks of BANK_BYTES-byte words; word w lives in bank
w mod BANKS. A warp's request takes as many shared-memory cycles as the
largest number of *distinct* words any one bank must serve; lanes touching
the same word are served together (broadcast). For a warp of 32 lanes at a
word stride s that is gcd(s, 32), which the tests check against the
brute-force count below for every stride 1..64.

Where it bites in a tiled matmul: when the A tile is *written transposed*
into shared memory (lane tx stores A_s[tx][ty], the usual way to get
coalesced global reads of a column-major operand), consecutive lanes are a
whole tile row apart. Row length T gives a stride of T words; padding each
row by one word (T + 1) makes the stride odd and every bank distinct.

Scope, stated in the UI too: 32-bit words only (no 64/128-bit access modes),
the B tile stays row-major (its stores are conflict-free), and the inner
product's reads (A_s[ty][k] is a broadcast, B_s[k][tx] consecutive) are
clean in every layout, so only the A-tile store is charged. Every profile in
the twin uses 32 banks of 4 bytes (NVIDIA SMs and AMD CDNA LDS alike), so the
constants live here rather than on GpuProfile.
"""

from __future__ import annotations

from typing import Literal

SmemLayout = Literal["row", "transposed", "transposed_padded"]

BANKS = 32
BANK_BYTES = 4
WARP = 32
WORD_BITS = BANK_BYTES * 8


def bank_conflict_degree(words: list[int], banks: int = BANKS) -> int:
    """Shared-memory cycles one warp request takes: the most distinct words
    any bank serves. Repeated words are a broadcast. An empty warp costs 0."""
    per_bank: dict[int, set[int]] = {}
    for w in words:
        per_bank.setdefault(w % banks, set()).add(w)
    return max((len(v) for v in per_bank.values()), default=0)


def bank_loads(words: list[int], banks: int = BANKS) -> list[int]:
    """Distinct words each bank serves for one warp request (the bank strip)."""
    per_bank: list[set[int]] = [set() for _ in range(banks)]
    for w in words:
        per_bank[w % banks].add(w)
    return [len(s) for s in per_bank]


def pad_elements(dtype_bits: int) -> int:
    """One word of padding, in elements: 1 for fp32, 2 for fp16, 8 for fp4."""
    return max(1, WORD_BITS // dtype_bits)


def row_length(layout: SmemLayout, tile: int, dtype_bits: int = 32) -> int:
    """Elements per stored row of the A tile: T, or T plus one word when
    padded (the `[T][T+1]` trick for fp32)."""
    if layout == "transposed_padded":
        return tile + pad_elements(dtype_bits)
    return tile


def store_warps(
    layout: SmemLayout, tile: int, rows: int, depth: int, dtype_bits: int
) -> list[list[int]]:
    """Word addresses each warp writes when a T x T thread block stores an
    A tile of `rows` x `depth` elements (edge tiles are smaller; threads past
    the edge store nothing). Thread (ty, tx), linear id ty*T + tx, warp
    id // 32. Row-major: thread stores A[ty][tx] at ty*L + tx. Transposed:
    thread reads A[tx][ty] (row tx) and stores it at tx*L + ty."""
    length = row_length(layout, tile, dtype_bits)
    warps: dict[int, list[int]] = {}
    for ty in range(tile):
        for tx in range(tile):
            if layout == "row":
                r, c = ty, tx
            else:
                r, c = tx, ty
            if r >= rows or c >= depth:
                continue
            elem = r * length + c
            word = elem * dtype_bits // WORD_BITS
            warps.setdefault((ty * tile + tx) // WARP, []).append(word)
    return [warps[k] for k in sorted(warps)]


def tile_store(
    layout: SmemLayout, tile: int, rows: int, depth: int, dtype_bits: int
) -> tuple[int, int, list[int]]:
    """(worst degree, replay cycles, the worst warp's bank loads) for one A
    tile store. Replay cycles are the extra shared-memory cycles over a
    conflict-free store: Σ over warps of (degree - 1)."""
    warps = store_warps(layout, tile, rows, depth, dtype_bits)
    degrees = [bank_conflict_degree(w) for w in warps]
    if not warps:
        return 1, 0, [0] * BANKS
    worst = max(range(len(warps)), key=lambda i: (degrees[i], -i))
    return degrees[worst], sum(d - 1 for d in degrees), bank_loads(warps[worst])


def replay_cycles(
    layout: SmemLayout, tile: int, rows: int, depth: int, dtype_bits: int
) -> int:
    """Extra cycles a load state pays for its A-tile store. 0 for row-major."""
    if layout == "row":
        return 0
    return tile_store(layout, tile, rows, depth, dtype_bits)[1]


def tile_bytes(layout: SmemLayout, tile: int, dtype_bits: int) -> int:
    """Shared memory one full A + B tile pair occupies (padding adds one word
    to each of A's T rows)."""
    elems = tile * row_length(layout, tile, dtype_bits) + tile * tile
    return -(-elems * dtype_bits // 8)

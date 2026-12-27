"""An illustrative L2 cache and the tile launch order (DCI-029). Pure.

Without a cache every operand load goes to memory (spec_04). With one, how
much it saves depends on the order the output tiles are visited. The model
works in *blocks*: an A block is A's slice at one (tile row, k-step), a B
block B's slice at one (k-step, tile column). A tile visit (ti, tj) touches,
for each k-step tk in order, A(ti, tk) then B(tk, tj). The cache holds
`capacity` blocks, least recently used out first.

Orders:
- row: (ti, tj) with tj fastest (the engine's order before this spec).
- col: tj outer, ti fastest.
- grouped(G): bands of G tile rows; inside a band tj outer, ti fastest (the
  grouped launch order of tiled GEMM kernels).

Closed forms (square nt x nt tiles, nk k-steps), pinned in the tests:
- no cache: 2 nt^2 nk misses; compulsory: 2 nt nk.
- row, cache big enough for one A strip and one B strip but not all of B:
  A compulsory, B re-read every tile row: nt nk + nt nt nk.
- grouped(G), cache holding the band's G A strips and about two B strips:
  nt nk + (nt / G) nt nk.

Toy scale: capacity is in blocks and illustrative, and the trace is serial
(one tile at a time), while real grouped orders matter most because many SMs
share L2 at once. The working-set lesson holds; the speed-ups of real kernels
are not claimed.
"""

from __future__ import annotations

from collections import OrderedDict
from typing import Literal

TileOrder = Literal["row", "col", "grouped"]

L2_SPEEDUP = 4  # illustrative: an L2 hit streams 4x faster than memory


def tile_order(
    nt_m: int, nt_n: int, order: TileOrder = "row", group_rows: int = 2
) -> list[tuple[int, int]]:
    """Output tiles (ti, tj) in visit order."""
    if order == "row":
        return [(i, j) for i in range(nt_m) for j in range(nt_n)]
    if order == "col":
        return [(i, j) for j in range(nt_n) for i in range(nt_m)]
    g = max(1, group_rows)
    out = []
    for g0 in range(0, nt_m, g):
        for j in range(nt_n):
            for i in range(g0, min(g0 + g, nt_m)):
                out.append((i, j))
    return out


class L2:
    """LRU over block keys. capacity 0 = no cache (every access misses)."""

    def __init__(self, capacity: int) -> None:
        self.capacity = capacity
        self._lines: OrderedDict = OrderedDict()
        self.hits = 0
        self.misses = 0

    def access(self, key) -> bool:
        """True on a hit. A miss installs the block, evicting the LRU one."""
        if key in self._lines:
            self._lines.move_to_end(key)
            self.hits += 1
            return True
        self.misses += 1
        if self.capacity > 0:
            self._lines[key] = True
            if len(self._lines) > self.capacity:
                self._lines.popitem(last=False)
        return False


def replay_order(
    nt_m: int,
    nt_n: int,
    nk: int,
    capacity: int,
    order: TileOrder = "row",
    group_rows: int = 2,
) -> list[tuple[int, int, int, bool, bool]]:
    """(ti, tj, tk, a_hit, b_hit) for every load in visit order."""
    cache = L2(capacity)
    out = []
    for ti, tj in tile_order(nt_m, nt_n, order, group_rows):
        for tk in range(nk):
            a = cache.access(("A", ti, tk))
            b = cache.access(("B", tk, tj))
            out.append((ti, tj, tk, a, b))
    return out


def misses(nt_m: int, nt_n: int, nk: int, capacity: int,
           order: TileOrder = "row", group_rows: int = 2) -> int:
    return sum(
        (not a) + (not b)
        for *_k, a, b in replay_order(nt_m, nt_n, nk, capacity, order, group_rows)
    )

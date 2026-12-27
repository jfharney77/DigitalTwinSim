"""The capacity arithmetic of a mirrored pool that loses two nodes in turn.

Units are one node's raw capacity (nodes are assumed equal). A pool of
``n`` nodes keeps one node's worth in reserve, and two copies of everything
fit in the rest, so usable data is ``(n - 1) / 2`` units. At fill ``f`` (the
share of usable capacity written) the two copies occupy ``f * (n - 1)`` raw.

After one node is lost there are ``n - 1`` units left, which holds the copies
at any legal fill. The spare is then gone. After a second loss, arriving once
the first rebuild has finished, ``n - 2`` units are left, so the copies fit
only while ``f <= (n - 2) / (n - 1)``.

**Assumed:** every free raw unit can take a rebuilt copy, up to nodes that are
completely full. Dell's spare percentage (1 / n of the pool) is the reserve
read from Dell; that a rebuild also borrows unreserved free space comes from
Dell Community replies, not from a Dell document.

Exact fractions, so the threshold is exact. Pure.
"""

from __future__ import annotations

from fractions import Fraction

#: Nodes in the drawn pool.
POOL_NODES = 6
#: Nodes' worth of raw capacity reserved as spare.
SPARE_NODES = 1
#: The fill levels the scenario offers, percent of usable. Illustrative.
FILLS = (70, 90)
#: Pool sizes the threshold card shows.
CARD_NODES = (6, 11, 100)


def usable_data(nodes: int = POOL_NODES) -> Fraction:
    return Fraction(nodes - SPARE_NODES, 2)


def data_stored(fill_pct: float, nodes: int = POOL_NODES) -> Fraction:
    return usable_data(nodes) * Fraction(str(fill_pct)) / 100


def shortfall(raw_online: int, fill_pct: float, nodes: int = POOL_NODES) -> Fraction:
    """Raw units the two copies need beyond what is left."""
    return max(Fraction(0), 2 * data_stored(fill_pct, nodes) - raw_online)


def protected_after_rebuild(raw_online: int, fill_pct: float,
                            nodes: int = POOL_NODES) -> Fraction:
    """Share of the data (0..1) holding two copies once the rebuild has done
    all it can. Each missing raw unit leaves one unit of data single-copy."""
    data = data_stored(fill_pct, nodes)
    if data == 0:
        return Fraction(1)
    return 1 - shortfall(raw_online, fill_pct, nodes) / data


def protected_at_loss(nodes_before: int) -> Fraction:
    """Share still holding two copies the moment one node of a fully protected
    pool dies: each node holds one of the two copies of ``2 / n`` of chunks."""
    return 1 - Fraction(2, nodes_before)


def second_loss_threshold(nodes: int) -> Fraction:
    """Highest fill (0..1 of usable) at which a second loss, after the first
    rebuild, can still be repaired in full."""
    return Fraction(nodes - 2, nodes - 1)


def split(raw_online: int, fill_pct: float, protected: Fraction, spare_free: int,
          nodes: int = POOL_NODES) -> dict[str, float]:
    """The pool's raw capacity as the bar draws it. ``data``, ``copies``,
    ``spare``, ``free`` and ``lost`` add up to ``nodes``; ``missing`` is the
    second copies that do not exist at this moment, outside that sum."""
    data = data_stored(fill_pct, nodes)
    copies = data * protected
    empty = max(Fraction(0), raw_online - data - copies)
    spare = min(empty, Fraction(spare_free))
    values = {
        "data": data,
        "copies": copies,
        "spare": spare,
        "free": empty - spare,
        "lost": Fraction(nodes - raw_online),
        "missing": data - copies,
    }
    return {k: round(float(v), 3) for k, v in values.items()}

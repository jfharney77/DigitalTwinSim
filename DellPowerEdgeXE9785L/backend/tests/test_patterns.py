"""The traffic patterns drawn on the mesh (app/patterns.py, DCI-166)."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import pytest

from app.anatomy import ANATOMY
from app.engine import simulate
from app.patterns import PATTERNS, cycle_arcs, directed_cycles, walecki_cycles

FIXTURES = Path(__file__).parents[2] / "frontend" / "test" / "fixtures"
BY_ID = {p.id: p for p in PATTERNS}


def _arcs(pattern):
    """The directed (from, to) region pairs a pattern uses."""
    ends = {l.id: (l.a, l.b) for l in ANATOMY.links}
    arcs = []
    for use in pattern.uses:
        a, b = ends[use.link_id]  # KeyError: a link the map does not draw
        arcs += [(a, b)] * use.forward + [(b, a)] * use.backward
    return arcs


@pytest.mark.parametrize("pattern", PATTERNS, ids=lambda p: p.id)
def test_counts_match_the_drawn_links(pattern):
    arcs = _arcs(pattern)
    assert len(arcs) == len(set(arcs)) == pattern.arcs_used
    assert pattern.links_used == len(pattern.uses) == len({frozenset(a) for a in arcs})


@pytest.mark.parametrize("pattern", PATTERNS, ids=lambda p: p.id)
def test_rate_is_the_share_of_the_engines_figures(pattern):
    meshed = simulate()[-1]
    out = max(Counter(a for a, _ in _arcs(pattern)).values())
    assert pattern.gpu_egress_share == pytest.approx(out / 7)
    assert pattern.gpu_egress_gbps == pytest.approx(out / 7 * meshed.gpu_fabric_gbps / 2)
    # One link one way is half the pair figure.
    assert pattern.gpu_egress_gbps == pytest.approx(out * meshed.pair_gbps / 2)


def test_pair_uses_one_link_both_ways():
    p = BY_ID["pair"]
    assert (p.links_used, p.arcs_used) == (1, 2)


def test_ring_is_eight_links_one_way_each():
    p = BY_ID["ring"]
    assert (p.links_used, p.arcs_used) == (8, 8)
    arcs = _arcs(p)
    assert set(Counter(a for a, _ in arcs).values()) == {1}
    assert set(Counter(b for _, b in arcs).values()) == {1}


def test_three_rings_leave_a_perfect_matching():
    p = BY_ID["three-rings"]
    assert (p.links_used, p.arcs_used) == (24, 48)
    used = {u.link_id for u in p.uses}
    idle = [l for l in ANATOMY.links if l.id not in used]
    assert len(idle) == 4
    assert len({g for l in idle for g in (l.a, l.b)}) == 8
    for c in walecki_cycles():
        assert sorted(c) == list(range(8))


def test_seven_directed_rings_use_every_arc_once():
    cycles = directed_cycles()
    assert len(cycles) == 7
    for c in cycles:
        assert sorted(c) == list(range(8))  # one 8-cycle each
    arcs = [arc for c in cycles for arc in cycle_arcs(c)]
    assert len(arcs) == len(set(arcs)) == 56
    assert BY_ID["seven-rings"].links_used == 28
    # Pinned: the search has no randomness.
    assert cycles == [
        (0, 1, 2, 3, 4, 5, 6, 7),
        (0, 2, 1, 3, 5, 4, 7, 6),
        (0, 3, 1, 4, 6, 2, 7, 5),
        (0, 4, 1, 5, 7, 2, 6, 3),
        (0, 5, 3, 6, 1, 7, 4, 2),
        (0, 6, 5, 2, 4, 3, 7, 1),
        (0, 7, 3, 2, 5, 1, 6, 4),
    ]


def test_the_map_fixtures_match_the_backend():
    """frontend/test/linkUse.test.ts draws from these files."""
    anatomy = ANATOMY.model_dump(by_alias=True)
    wanted = {k: anatomy[k] for k in ("name", "width", "height", "links")}
    wanted["regions"] = [
        {k: r[k] for k in ("id", "kind", "label", "x", "y", "w", "h")} for r in anatomy["regions"]
    ]
    assert json.loads((FIXTURES / "anatomy.json").read_text()) == wanted
    assert json.loads((FIXTURES / "patterns.json").read_text()) == [
        p.model_dump(by_alias=True) for p in PATTERNS
    ]
